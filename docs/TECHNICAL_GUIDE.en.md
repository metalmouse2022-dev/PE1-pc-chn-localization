# Parasite Eve 1 — PC & Android Technical Reference Guide

[简体中文](TECHNICAL_GUIDE.md) | **English**

Derived from source inspection of [`khasinski/parasite-eve-pc`](https://github.com/khasinski/parasite-eve-pc) (`v0.17.3`) and the final patches in this repository. Covers disc mounting & 5-table checks, Chinese localization routes, dual-overlay UI i18n, and portable relative paths.

## 1. Upstream Architecture & Disc Loading

`parasite-eve-pc` is **not** a PS1 emulator; it compiles decompiled C11 sources natively on top of PsyZ:

- **Code side**: main logic and room overlays run natively on PC / Android. The PS-X EXE machine code on the disc is **never executed**.
- **Data side**: reads `PE.IMG`, FMVs, audio tracks, and **5 static tables** inside the PS-X EXE from user-supplied **CUE/BIN** or **CHD** images (`third_party/libchdr`; **`.pbp` is not supported directly**).

### 1.1 Built-in USA vs. Japan Differences

| Item | USA (`PE_REGION_USA`) | Japan (`PE_REGION_JAPAN`) | Source |
|---|---|---|---|
| `SYSTEM.CNF` boot ID | Default (`SLUS_006.62` / `.68`) | `SLPS_012.30` / `SLPS_012.31` | `src/main/asset/game_state.c` |
| `rooms` table | `0x80093378` | `0x80092e40` (`-0x538`) | `src/main/asset/game_state.c` |
| `sectors` table | `0x800930d8` | `0x80092ba0` | `src/main/asset/game_state.c` |
| `audio` table | `0x8009317c` | `0x80092c44` | `src/main/asset/game_state.c` |
| `simple` menu table | `0x80092478` | `0x80091f40` | `src/main/asset/game_state.c` |
| `grid` menu table | `0x80092888` | `0x80092350` | `src/main/asset/game_state.c` |
| Glyph pitch / line height | 12 px / 12 px | 14 px / 14 px (12×12 glyphs) | `src/main/draw/text_render.c` |
| Memory card prefix | `BASLUS-00662` | `BISLPS-01230` | `src/main/memcard/card_profile.c` |
| `pe_lang` mod | Active | Auto-disabled | Upstream `docs/LOCALIZATION.md` |

### 1.2 `Asset_ReadPeImage()` Validation Checklist

1. Locate `\FMV1\PEDISC01.IDF;1` (Disc 1) or `\FMV2\PEDISC02.IDF;1` (Disc 2) and `\PE.IMG;1`.
2. Read `SYSTEM.CNF` and extract the `cdrom:` executable path.
3. Verify the `"PS-X EXE"` magic header, load address `base` (offset 24), and `bytes` (offset 28).
4. Read the 5 static tables from file offset `0x800 + (table_addr - base)` and confirm all sector indices stay within `PE.IMG`.

Reproduce this offline with [`tools/pe_disc_doctor.py`](../tools/pe_disc_doctor.py).

## 2. Localization Routes Compared

| Route | Base Disc | Notes |
|---|---|---|
| **Route A: Mount JP-base Chinese disc directly** (used here) | `SLPS_012.30` / `.31` fan-translated disc (extracted from `.pbp` → `.chd`) | Reuses native JP 12×12 double-byte glyph rendering; works immediately when the 5 EXE tables are unmoved. Baked-in FMV subtitles remain Japanese and `pe_lang` stays inactive |
| **Route B: Upstream `pe_lang` CJK v2 `.pelang` pack** | Retail USA `SLUS_006.62` / `.68` | Dynamically caches glyphs into free VRAM slots 250..440 (`F1 C5 hi lo`, up to 57,600 chars) with untouched discs; best path for **original**, redistributable community translations |

## 3. Dual-Overlay UI Localization (Final Patch State)

Both native overlays share the external runtime table [`i18n/ui_zh.tsv`](../i18n/ui_zh.tsv) (1,536 pairs):

1. **Escape settings overlay** (`src/main/boot/settings_overlay.h`):
   - Upgraded from single-byte traversal to UTF-8 code-point decoding.
   - Keeps embedded `ibm_plex_sans` for Latin/symbols and falls back per code point to `fonts/ui_cjk.ttf` (>12 px) and `fonts/ui_pixel.ttf` (≤12 px pixel font).
   - Reference snippet: [`tools/c_snippets/utf8_cjk_fallback_example.h`](../tools/c_snippets/utf8_cjk_fallback_example.h).
2. **F1 mod panel** (`mods/host/ui/pe_ui_raster.c`, `pe_mod_panel.c`):
   - Builds on upstream `pe_utf8_next()` and `pe_l10n_ui()`; adds dual-font fallback, runtime `ui_zh.tsv` loading, per-character CJK wrapping, and `pe_fmt()` dynamic format translation (277 call sites via [`tools/use_pe_fmt.py`](../tools/use_pe_fmt.py)).

## 4. Portable Relative-Path Layout

Placing an empty `portable.txt` next to the executable (or passing `--portable`) redirects settings and memory cards into `userdata/`:

```toml
[discs]
disc1 = "discs/disc1.chd"
disc2 = "discs/disc2.chd"
```

Because upstream desktop builds (`0.17.3` / `0.18`) do not resolve non-absolute `[discs]` paths against `SDL_GetBasePath()`, the PC patch adds `Host_ExecutableDir()`, `Host_DataPath()`, and `Host_PortablePath()` so relative paths resolve against the executable directory and stay relative when rewritten — keeping the folder portable after moving or renaming.
