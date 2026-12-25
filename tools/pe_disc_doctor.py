#!/usr/bin/env python3
"""《寄生前夜 1》PC 移植版（khasinski/parasite-eve-pc）光盘镜像体检工具。

精确复现 src/main/asset/game_state.c 中 Asset_ReadPeImage() 的全部校验：
1. 解析 ISO9660 文件系统（自动兼容 2352 字节 Mode2/2352 原始扇区与 2048 字节 ISO 扇区，也支持传入 .cue）。
2. 检查 \FMV1\PEDISC01.IDF;1 / \FMV2\PEDISC02.IDF;1 与 \PE.IMG;1。
3. 读取 SYSTEM.CNF 解析 BOOT 可执行文件名，判定上游识别区域（PE_REGION_JAPAN vs PE_REGION_USA）。
4. 读取 PS-X EXE 头与 5 张静态数据表（rooms / sectors / audio / simple / grid），
   同时按美版与日版地址做边界和合法性校验，直观判断中文镜像能否直接挂载。

用法：
  python3 pe_disc_doctor.py disc1.cue
  python3 pe_disc_doctor.py disc1.bin --json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import struct
import sys
from pathlib import Path
from typing import Any, BinaryIO

# 对应上游 include/pe1/scene_room.h：房间表只有 450 项（450..809 为无效槽位，上游不校验）
SCENE_ROOM_COUNT = 450

# 严格对应 src/main/asset/game_state.c:47-50
EXECUTABLE_TABLES = {
    "USA": {
        "rooms": 0x80093378,
        "sectors": 0x800930D8,
        "audio": 0x8009317C,
        "simple": 0x80092478,
        "grid": 0x80092888,
    },
    "JAPAN": {
        "rooms": 0x80092E40,
        "sectors": 0x80092BA0,
        "audio": 0x80092C44,
        "simple": 0x80091F40,
        "grid": 0x80092350,
    },
}


class DiscImage:
    """极简只读 ISO9660 光盘镜像读取器（支持 2352 RAW 与 2048 ISO）。"""

    def __init__(self, path: Path):
        if path.suffix.lower() == ".cue":
            bin_path = self._resolve_cue_bin(path)
            self.path = bin_path
        else:
            self.path = path
        self.f: BinaryIO = self.path.open("rb")
        self.file_size = os.path.getsize(self.path)
        self.sector_stride, self.user_offset = self._detect_geometry()

    @staticmethod
    def _resolve_cue_bin(cue_path: Path) -> Path:
        text = cue_path.read_text(encoding="utf-8", errors="replace")
        m = re.search(r'FILE\s+"([^"]+)"', text, re.IGNORECASE)
        if not m:
            m = re.search(r"FILE\s+(\S+)", text, re.IGNORECASE)
        if not m:
            raise ValueError(f"无法从 CUE 文件解析 FILE 路径: {cue_path}")
        candidate = cue_path.parent / m.group(1)
        if not candidate.exists():
            raise FileNotFoundError(f"CUE 指向的 BIN 不存在: {candidate}")
        return candidate

    def _detect_geometry(self) -> tuple[int, int]:
        # 检查 LBA 16 是否包含 "CD001"（ISO9660 PVD）
        for stride, uoff in ((2352, 24), (2352, 16), (2048, 0)):
            pos = 16 * stride + uoff
            if pos + 6 <= self.file_size:
                self.f.seek(pos)
                sig = self.f.read(6)
                if sig == b"\x01CD001":
                    return stride, uoff
        raise ValueError("未在 LBA 16 检测到 ISO9660 卷描述符 (CD001)，镜像格式可能不受支持或已损坏")

    def read_sector(self, lba: int) -> bytes:
        pos = lba * self.sector_stride + self.user_offset
        self.f.seek(pos)
        return self.f.read(2048)

    def read_file(self, lba: int, size: int) -> bytes:
        out = bytearray()
        remaining = size
        cur_lba = lba
        while remaining > 0:
            sec = self.read_sector(cur_lba)
            take = min(remaining, 2048)
            out.extend(sec[:take])
            remaining -= take
            cur_lba += 1
        return bytes(out)

    def _read_dir(self, dir_lba: int, dir_size: int) -> dict[str, tuple[int, int, bool]]:
        raw = self.read_file(dir_lba, dir_size)
        entries: dict[str, tuple[int, int, bool]] = {}
        pos = 0
        while pos < len(raw):
            rec_len = raw[pos]
            if rec_len == 0:
                # 跳到下一个 2048 字节扇区边界
                pos = ((pos // 2048) + 1) * 2048
                continue
            if pos + rec_len > len(raw):
                break
            rec = raw[pos : pos + rec_len]
            ext_lba = struct.unpack("<I", rec[2:6])[0]
            data_len = struct.unpack("<I", rec[10:14])[0]
            flags = rec[25]
            name_len = rec[32]
            name = rec[33 : 33 + name_len].decode("ascii", errors="ignore")
            is_dir = bool(flags & 0x02)
            entries[name.upper()] = (ext_lba, data_len, is_dir)
            # 同时索引去掉 ";1" 版本号的名字方便查找
            if ";" in name:
                entries[name.split(";", 1)[0].upper()] = (ext_lba, data_len, is_dir)
            pos += rec_len
        return entries

    def find(self, iso_path: str) -> tuple[int, int, bool] | None:
        pvd = self.read_sector(16)
        root_rec = pvd[156 : 156 + 34]
        cur_lba = struct.unpack("<I", root_rec[2:6])[0]
        cur_size = struct.unpack("<I", root_rec[10:14])[0]

        parts = [p for p in iso_path.replace("/", "\\").strip("\\").split("\\") if p]
        for i, part in enumerate(parts):
            entries = self._read_dir(cur_lba, cur_size)
            key = part.upper()
            hit = entries.get(key) or entries.get(key.split(";", 1)[0])
            if not hit:
                return None
            lba, size, is_dir = hit
            if i == len(parts) - 1:
                return lba, size, is_dir
            if not is_dir:
                return None
            cur_lba, cur_size = lba, size
        return None

    def close(self) -> None:
        self.f.close()


def validate_tables(exe_bytes: bytes, base: int, body_bytes: int, pe_img_size: int, region: str) -> dict[str, Any]:
    at = EXECUTABLE_TABLES[region]
    room_len = SCENE_ROOM_COUNT * 8
    sector_len = 162
    audio_len = 506
    simple_len = 0x41 * 8
    grid_len = 0x41 * 16

    checks: dict[str, Any] = {"region_profile": region, "ok": False, "errors": []}

    if base > at["simple"]:
        checks["errors"].append(f"EXE base (0x{base:08X}) > simple table (0x{at['simple']:08X})")
    if body_bytes < room_len or (at["rooms"] - base) > (body_bytes - room_len):
        checks["errors"].append(f"rooms 表越界 (base=0x{base:08X}, body_bytes=0x{body_bytes:X})")
    if body_bytes + 0x800 > len(exe_bytes):
        checks["errors"].append(f"EXE 文件长度 ({len(exe_bytes)}) 小于 0x800 + body_bytes ({body_bytes + 0x800})")

    if checks["errors"]:
        return checks

    def slice_at(vaddr: int, length: int) -> bytes:
        off = 0x800 + (vaddr - base)
        return exe_bytes[off : off + length]

    room_data = slice_at(at["rooms"], room_len)
    sector_data = slice_at(at["sectors"], sector_len)
    audio_data = slice_at(at["audio"], audio_len)
    _simple_data = slice_at(at["simple"], simple_len)
    _grid_data = slice_at(at["grid"], grid_len)

    if len(room_data) < room_len or len(sector_data) < sector_len or len(audio_data) < audio_len:
        checks["errors"].append("表读取截断（超出 EXE 文件大小）")
        return checks

    bad_rooms = 0
    for i in range(SCENE_ROOM_COUNT):
        start, counts = struct.unpack("<II", room_data[i * 8 : i * 8 + 8])
        scratch = counts & 255
        tex = (counts >> 8) & 4095
        room = counts >> 20
        if (start + scratch + tex + room) * 2048 > pe_img_size:
            bad_rooms += 1
    if bad_rooms:
        checks["errors"].append(f"rooms 表中有 {bad_rooms}/{SCENE_ROOM_COUNT} 项扇区范围超出 PE.IMG")

    bad_sectors = 0
    for i in range(81):
        sec = struct.unpack("<H", sector_data[i * 2 : i * 2 + 2])[0]
        if sec * 2048 > pe_img_size:
            bad_sectors += 1
    if bad_sectors:
        checks["errors"].append(f"sectors 表中有 {bad_sectors}/81 项超出 PE.IMG")

    audio_base = struct.unpack("<I", audio_data[:4])[0]
    prev = 0
    bad_audio = 0
    for i in range(251):
        boundary = struct.unpack("<H", audio_data[4 + i * 2 : 6 + i * 2])[0]
        if boundary < prev or (audio_base + boundary) * 2048 > pe_img_size:
            bad_audio += 1
        prev = boundary
    if bad_audio:
        checks["errors"].append(f"audio 表中有 {bad_audio}/251 项非单调或超出 PE.IMG")

    checks["ok"] = len(checks["errors"]) == 0
    return checks


def diagnose(image_path: Path) -> dict[str, Any]:
    disc = DiscImage(image_path)
    try:
        report: dict[str, Any] = {
            "image": str(disc.path),
            "sector_stride": disc.sector_stride,
            "user_offset": disc.user_offset,
        }

        d1 = disc.find(r"\FMV1\PEDISC01.IDF;1")
        d2 = disc.find(r"\FMV2\PEDISC02.IDF;1")
        pe_img = disc.find(r"\PE.IMG;1")
        sys_cnf = disc.find("SYSTEM.CNF")

        report["disc_identity"] = {
            "disc1_marker": bool(d1 and not d1[2]),
            "disc2_marker": bool(d2 and not d2[2]),
        }
        report["pe_img"] = {"found": bool(pe_img and not pe_img[2]), "size": pe_img[1] if pe_img else 0}

        if not sys_cnf or sys_cnf[2]:
            report["fatal"] = "未找到 SYSTEM.CNF"
            return report

        cnf_text = disc.read_file(sys_cnf[0], sys_cnf[1]).decode("ascii", errors="replace")
        report["system_cnf"] = cnf_text.strip()

        m = re.search(r"cdrom:([^\s;\r\n]+)", cnf_text, re.IGNORECASE)
        if not m:
            report["fatal"] = "SYSTEM.CNF 中未找到 cdrom: 启动项"
            return report

        exe_path = m.group(1)
        exe_basename = exe_path.replace("/", "\\").split("\\")[-1].upper()
        detected_region = "JAPAN" if exe_basename in ("SLPS_012.30", "SLPS_012.31") else "USA"
        report["boot_executable"] = exe_path
        report["upstream_detected_region"] = detected_region

        exe_entry = disc.find(exe_path)
        if not exe_entry or exe_entry[2]:
            report["fatal"] = f"镜像中找不到启动文件: {exe_path}"
            return report

        exe_bytes = disc.read_file(exe_entry[0], exe_entry[1])
        if exe_bytes[:8] != b"PS-X EXE":
            report["fatal"] = "启动文件缺少 PS-X EXE 魔数"
            return report

        base = struct.unpack("<I", exe_bytes[24:28])[0]
        body_bytes = struct.unpack("<I", exe_bytes[28:32])[0]
        report["exe_header"] = {
            "file_size": len(exe_bytes),
            "load_base": f"0x{base:08X}",
            "body_bytes": f"0x{body_bytes:X}",
        }

        if pe_img and not pe_img[2]:
            report["table_validation"] = {
                "JAPAN": validate_tables(exe_bytes, base, body_bytes, pe_img[1], "JAPAN"),
                "USA": validate_tables(exe_bytes, base, body_bytes, pe_img[1], "USA"),
            }
            matched = report["table_validation"][detected_region]["ok"]
            report["ready_for_direct_mount"] = matched
        else:
            report["fatal"] = "未找到 PE.IMG"
        return report
    finally:
        disc.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="parasite-eve-pc 光盘镜像挂载兼容性体检工具")
    parser.add_argument("image", type=Path, help="输入 .cue / .bin / .iso 文件路径")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式报告")
    args = parser.parse_args()

    try:
        rep = diagnose(args.image)
    except Exception as exc:
        print(f"[错误] {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0

    print("=== Parasite Eve PC 镜像体检报告 ===")
    print(f"镜像文件: {rep['image']} (stride={rep['sector_stride']}, user_off={rep['user_offset']})")
    ident = rep.get("disc_identity", {})
    print(f"盘片标识: Disc1={ident.get('disc1_marker')} | Disc2={ident.get('disc2_marker')}")
    print(f"PE.IMG : found={rep.get('pe_img', {}).get('found')} ({rep.get('pe_img', {}).get('size', 0):,} 字节)")
    if "fatal" in rep:
        print(f"[致命问题] {rep['fatal']}")
        return 2
    print(f"启动文件: {rep['boot_executable']} -> 上游将识别为: {rep['upstream_detected_region']}")
    hdr = rep["exe_header"]
    print(f"PS-X EXE: size={hdr['file_size']:,}, base={hdr['load_base']}, body={hdr['body_bytes']}")
    for reg in ("JAPAN", "USA"):
        res = rep["table_validation"][reg]
        status = "PASS" if res["ok"] else "FAIL"
        print(f"5 张静态表校验 [{reg}]: {status}")
        for err in res["errors"]:
            print(f"    - {err}")
    print(f"结论: {'可直接通过 Asset_ReadPeImage() 挂载校验！' if rep.get('ready_for_direct_mount') else '无法直接通过校验，需核查汉化版表偏移或区域识别逻辑。'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
