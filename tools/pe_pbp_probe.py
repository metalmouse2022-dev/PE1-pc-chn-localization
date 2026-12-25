#!/usr/bin/env python3
"""《寄生前夜 1》专属 PBP 探针：在通用 pbp_probe 之上加 PE1 的 5 张静态挂载表校验。

需配合外部通用模块 pbp_probe.py 使用（可通过 --pbp-probe-dir 或环境变量 $ANDROID_TOOLCHAIN 指定）。
若没有通用 pbp_probe.py，可直接使用同目录独立免依赖的 pbp_inspect_and_extract.py + pe_disc_doctor.py。

用法：
  python tools/pe_pbp_probe.py inspect "disc.pbp" --pbp-probe-dir /path/to/toolchain
"""

from __future__ import annotations

import argparse
import os
import re
import struct
import sys
from pathlib import Path

# 对应上游 include/pe1/scene_room.h —— 房间表共 450 项
SCENE_ROOM_COUNT = 450
EXECUTABLE_TABLES = {
    "USA": {"rooms": 0x80093378, "sectors": 0x800930D8, "audio": 0x8009317C,
            "simple": 0x80092478, "grid": 0x80092888},
    "JAPAN": {"rooms": 0x80092E40, "sectors": 0x80092BA0, "audio": 0x80092C44,
              "simple": 0x80091F40, "grid": 0x80092350},
}


def load_pbp_probe(extra_dir: Path | None):
    candidates = []
    if extra_dir:
        candidates.append(extra_dir)
    if os.environ.get("ANDROID_TOOLCHAIN"):
        candidates.append(Path(os.environ["ANDROID_TOOLCHAIN"]))
    candidates.append(Path(__file__).resolve().parent)
    for cand in candidates:
        if (cand / "pbp_probe.py").exists():
            sys.path.insert(0, str(cand))
            break
    try:
        import pbp_probe  # type: ignore
    except ImportError as exc:
        raise SystemExit(
            "pbp_probe.py not found. Pass --pbp-probe-dir / set ANDROID_TOOLCHAIN, "
            "or use standalone tools/pbp_inspect_and_extract.py + tools/pe_disc_doctor.py."
        ) from exc
    return pbp_probe


def validate_tables(exe: bytes, base: int, body: int, pe_img_size: int, region: str):
    at = EXECUTABLE_TABLES[region]
    room_len = SCENE_ROOM_COUNT * 8
    errs = []
    if base > at["simple"]:
        errs.append(f"base 0x{base:08X} > simple 表地址")
    if (at["rooms"] - base) > body - room_len:
        errs.append("rooms 表越界")
    if 0x800 + body > len(exe):
        errs.append(f"EXE 长度 {len(exe):,} < 0x800+body")
    if errs:
        return {"region": region, "ok": False, "errors": errs}

    def sl(v: int, n: int) -> bytes:
        o = 0x800 + (v - base)
        return exe[o : o + n]

    rooms = sl(at["rooms"], room_len)
    sectors = sl(at["sectors"], 162)
    audio = sl(at["audio"], 506)

    bad = 0
    for i in range(SCENE_ROOM_COUNT):
        start, counts = struct.unpack("<II", rooms[i * 8 : i * 8 + 8])
        if (start + (counts & 255) + ((counts >> 8) & 4095) + (counts >> 20)) * 2048 > pe_img_size:
            bad += 1
    if bad:
        errs.append(f"rooms 越界 {bad}/{SCENE_ROOM_COUNT}")

    bad = sum(
        1 for i in range(81)
        if struct.unpack("<H", sectors[i * 2 : i * 2 + 2])[0] * 2048 > pe_img_size
    )
    if bad:
        errs.append(f"sectors 越界 {bad}/81")

    abase = struct.unpack("<I", audio[:4])[0]
    prev, bad = 0, 0
    for i in range(251):
        b = struct.unpack("<H", audio[4 + i * 2 : 6 + i * 2])[0]
        if b < prev or (abase + b) * 2048 > pe_img_size:
            bad += 1
        prev = b
    if bad:
        errs.append(f"audio 非单调/越界 {bad}/251")

    return {"region": region, "ok": not errs, "errors": errs}


def cmd_inspect(args):
    probe = load_pbp_probe(args.pbp_probe_dir)
    pbp = Path(args.pbp)
    with pbp.open("rb") as f:
        _, secs = probe.parse_pbp_header(f)
        po, ps = secs["DATA.PSAR"]
        discs = probe.parse_psar_discs(f, po, po + ps)
    print(f"PBP: {pbp.name}，共 {len(discs)} 张盘")

    for idx, off in discs:
        d = probe.PbpDisc(pbp, off)
        print(f"\n===== Disc {idx} (off=0x{off:X}, {d.size / (1 << 20):.1f} MB) =====")
        try:
            pe = d.find(r"\PE.IMG;1") or d.find("PE.IMG")
            cnf_e = d.find("SYSTEM.CNF")
            print(f"  PE.IMG: {'缺失' if not pe else f'{pe[1]:,} 字节'}")
            if not cnf_e or not pe:
                continue
            cnf = d.read_file(cnf_e[0], cnf_e[1]).decode("ascii", "replace")
            for ln in cnf.strip().splitlines():
                print("   " + ln)
            m = re.search(r"cdrom:([^\s;\r\n]+)", cnf, re.I)
            if not m:
                continue
            exe_path = m.group(1)
            eb = exe_path.replace("/", "\\").split("\\")[-1].upper()
            region = "JAPAN" if eb in ("SLPS_012.30", "SLPS_012.31") else "USA"
            ee = d.find(exe_path)
            if not ee:
                print(f"  找不到启动文件 {exe_path}")
                continue
            exe = d.read_file(ee[0], ee[1])
            base = struct.unpack("<I", exe[24:28])[0]
            body = struct.unpack("<I", exe[28:32])[0]
            print(f"  EXE {exe_path} size={len(exe):,} base=0x{base:08X} body=0x{body:X}")
            print(f"  上游识别区域: {region}")
            for reg in ("JAPAN", "USA"):
                r = validate_tables(exe, base, body, pe[1], reg)
                print(
                    f"  表校验 [{reg}]: {'PASS' if r['ok'] else 'FAIL'}"
                    + ("" if r["ok"] else " — " + "; ".join(r["errors"]))
                )
        finally:
            d.close()


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("inspect")
    p.add_argument("pbp")
    p.add_argument("--pbp-probe-dir", type=Path, default=None, help="Directory containing pbp_probe.py")
    p.set_defaults(func=cmd_inspect)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
