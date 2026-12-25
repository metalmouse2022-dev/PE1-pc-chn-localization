# Patch Guide (`patches/`)

[简体中文](README.md) | **English**

This directory holds plain-text unified diffs against [`khasinski/parasite-eve-pc`](https://github.com/khasinski/parasite-eve-pc) **`v0.17.3` (commit `f00b6f95f`)**. No binary assets (fonts, PNG icons, `.ico`) or full upstream source copies are included.

## Files

| File | Baseline & Scope | Stats | Summary |
|---|---|---|---|
| `pe1-pc-zh-0.17.3.patch` | `f00b6f95f` → PC changes | 73 files, `+1,140 / -391` | Windows UTF-8 file I/O (`pe_utf8_file.h` / `pe_file_io.h`), desktop portable relative disc paths & local `hd/` detection, Escape overlay UTF-8 decoding + CJK font fallback, F1 mod panel `ui_zh.tsv` + `pe_fmt` integration, Windows RC hook, startup credit card |
| `pe1-android-zh-0.17.3.patch` | Incremental Android layer on top of PC patch | 12 files, `+704 / -178` | Clang C11 `mount_images:` empty statement, zero-copy APK CHD reading via `AAsset_openFileDescriptor64` + `funopen` (+ `DeleteLocalRef`), JP/US save prefixes (`BISLPS-01230` / `BASLUS-00662`), excluding `.bin` from entry images, default 2× Android internal resolution, 5-button top bar + orientation toggle overriding `setOrientationBis` + 11-element virtual pad drag/scale editor, adaptive icon XML, local toolchain pin (AGP 8.5.2 / SDK 34 / NDK 26.3 / CMake 3.31.6) |
| `pe1-windows-rc.in` | Standalone reference | 28 lines | Windows `.rc.in` template for icon group and `VERSIONINFO` |

## Deliberately Excluded

- `fonts/ui_cjk.ttf`, `fonts/ui_pixel.ttf`: third-party font binaries — supply locally under their respective licenses.
- `packaging/windows/parasite-eve.ico`, `icon_master.png`, `android/app/src/main/res/mipmap-*/*.png`: cover artwork / bitmap icons — supply your own.
- Experimental 1-line edit in `mods/pe_qol/pe_hidden_sparkles.c` (removing `PE_JAPAN` guard): excluded pending full room bitmask audit.

## Applying the Patches

```powershell
git clone https://github.com/khasinski/parasite-eve-pc.git
cd parasite-eve-pc
git checkout f00b6f95f

# Check and apply the PC patch first
git apply --check ../PE1-pc-chn-localization/patches/pe1-pc-zh-0.17.3.patch
git apply ../PE1-pc-chn-localization/patches/pe1-pc-zh-0.17.3.patch

# Optional: apply the incremental Android ARM64 patch
git apply --check ../PE1-pc-chn-localization/patches/pe1-android-zh-0.17.3.patch
git apply ../PE1-pc-chn-localization/patches/pe1-android-zh-0.17.3.patch
```

> [!WARNING]
> **Upstream licensing boundary:** `khasinski/parasite-eve-pc`'s `LICENSE.md` states no open-source license has been selected yet. These patches are provided solely for reference and reproducing your own build, and context lines remain subject to upstream copyright. When contributing to upstream `0.18`+, cherry-pick and rebase topic-by-topic following [`docs/UPSTREAM_PR_PLAN.en.md`](../docs/UPSTREAM_PR_PLAN.en.md).
