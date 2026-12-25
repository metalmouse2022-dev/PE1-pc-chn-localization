# Parasite Eve 1 — PS1 to PC / Android Localization & Porting Notes

[简体中文](LOCALIZATION_AND_PORT_NOTES.md) | **English**

Lessons verified while adapting a Japanese-base PS1 Chinese fan-translated PBP disc onto the native PsyZ port (`khasinski/parasite-eve-pc`) for both a **portable Windows PC build** and an **Android ARM64 APK**. All private paths and keystore details are removed.

## 1. Shared Disc Pipeline (PC & Android)

| Step | Command | Notes |
|---|---|---|
| Extract | `python tools/pbp_inspect_and_extract.py extract <your.pbp> -o discs --disc N` | Produces `discN.bin` + `discN.cue` |
| Validate | `python tools/pe_disc_doctor.py discs/discN.bin` | Checks the 5 static EXE tables before mounting |
| Compress | `chdman createcd -i discs/discN.cue -o discs/discN.chd -f` | Roughly halves disc image size |

- `pe_disc_open` detects CHD by the `MComprHD` magic header rather than file extension; PC and Android share the same `libchdr` reader.
- **SSD hygiene**: avoid keeping PBP + BIN + CUE + CHD simultaneously. Remove intermediate BIN/CUE files after generating CHD, and stage Android `assets/discs/*.chd` with NTFS hard links instead of copying.

## 2. Portable Windows Pack & Chinese-Path Bugs

```text
PE1cn/
├── parasite-eve-pc.exe   ~42 MB stripped static build
├── portable.txt          Enables portable mode
├── discs/*.chd
├── hd/                   Optional HD background pack (with manifest.json)
├── fonts/                ui_cjk.ttf + ui_pixel.ttf + ui_zh.tsv
└── userdata/             parasite-eve.toml + memory cards
```

- Store relative `[discs]` paths (`disc1 = "discs/disc1.chd"`); rewriting TOML preserves relative form when the image sits inside the executable folder.
- Strip the executable (keeping resource sections so icon & version info survive). Do not launch inside the staging folder before zipping, or `logs/` / `bu00/` / `bu10/` will be left behind.
- Prefer an ASCII top folder name (`PE1cn`) for distribution even though Chinese paths are fixed.

**Three Windows Chinese-path bugs** (caused by ANSI file APIs decoding UTF-8 paths with the system code page and failing silently):

| Area | Symptom |
|---|---|
| `pe_mods.ini` read | Writes succeed, reads fail → "enable All mods → restart → still off" loop |
| `pe_mod_save_publish` | Save publishing fails in-game |
| `pe_mods.log` / `pe_play.log` | Logs silently dropped |

- **Fix on 0.17.3**: added `PeUtf8_Fopen()` in `mods/host/pe_utf8_file.h` and switched `mods/host/pe_file_io.h` to wide APIs (`_wfopen`, `MoveFileExW`, `GetFileAttributesW`, `_wremove`). `SDL_IOFromFile` is already UTF-8 safe.
- **Upstream `0.18` status**: upstream now provides `include/pe1/host_file_io.h` with full wide-character and `\\?\` long-path support; drop the local patch when rebasing onto `0.18`.
- **Fast check**: create a Chinese-named NTFS Junction (`New-Item -ItemType Junction`) pointing to the pack folder (zero copy) and confirm `pe_mods.log` is created.

## 3. UI Localization (Shared Across Escape, F1 & Android)

- `pe_ui_raster.c` selects glyphs per code point (IBM Plex → `ui_cjk.ttf` fallback) and translates strings at runtime through `fonts/ui_zh.tsv` (stored here as [`i18n/ui_zh.tsv`](../i18n/ui_zh.tsv)). Edits take effect without recompiling.
- CJK wraps per character while English wraps on spaces; letter-spaced headings translate whole before drawing per glyph.
- Use a pixel font (`ui_pixel.ttf`) at ≤12 px without scaling, and a clean sans-serif CJK font (`ui_cjk.ttf`) above 12 px.
- Lookup is exact + case-insensitive; prefixed strings such as `PE Enhancements: Better AI` require their own row.
- `tools/extract_menu_text.py` handles `sub` placeholder parameters in registration calls, struct initializers, and field definitions.
- Dynamic format strings route through `pe_fmt(out, size, fmt, ...)` (277 call sites rewritten via `tools/use_pe_fmt.py`), translating the format template before `vsnprintf`; unused plural args can be absorbed with `%.0s`.
- Runtime-assembled status sentences (`s_all_note` / `s_mod_note`) need direct template edits.
- Use `scripts/scan_menu_gaps.py` to spot untranslated Android Java literals.

## 4. Windows Executable Icon & Version Block

- Provide 7 icon sizes with transparent rounded corners (otherwise black corners show on the taskbar); use numeric ID `1 ICON` + `VERSIONINFO` in `.rc.in` (see [`patches/pe1-windows-rc.in`](../patches/pe1-windows-rc.in)) and wire it via CMake `enable_language(RC)`.
- Verify with `python tools/pe_resources.py <parasite-eve-pc.exe>` (`RT_ICON ×7`, `RT_GROUP_ICON ×1`, `RT_VERSION`).

## 5. Android Pitfalls Summary (Full Guide: [`ANDROID_BUILD_GUIDE.en.md`](ANDROID_BUILD_GUIDE.en.md))

- Clang `-std=c11` rejects a variable declaration right after `mount_images:` → insert an empty statement `;`.
- Mark `noCompress ['chd','cue','bin','ttf','tsv']` and wrap `AAsset_openFileDescriptor64` with bionic `funopen` (`_BSD_SOURCE` before the first include) into `chd_open_file()` to stream bundled CHDs with zero copy.
- Always call `DeleteLocalRef` on the local ref returned by `SDL_GetAndroidActivity()`.
- Match both JP (`BISLPS-01230`) and US (`BASLUS-00662`) save prefixes; exclude `.bin` from `--disc` entry checks.
- Override `SDLActivity.setOrientationBis()` as a no-op so SDL stops fighting orientation persistence.
- Adaptive icon (108dp canvas, ~74dp foreground + 108dp full-bleed background) removes the white ring created by legacy square PNGs.

## 6. Verification & Hygiene Tips

- F1/Escape hotkeys check **scancodes**: `PostMessage` without scancodes will not open them; inject real key events. Confirm uses Space rather than Enter.
- Run minimal targeted checks per change; avoid redundant full rebuilds or duplicate disc images.
- Never commit keystores, disc images, font binaries, build artifacts, or unauthorized game dialogue translations to Git.
