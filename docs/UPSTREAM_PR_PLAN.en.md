# Upstream PR Evaluation & Plan for `khasinski/parasite-eve-pc`

[简体中文](UPSTREAM_PR_PLAN.md) | **English**

> Audited on: 2026-12-25.  
> Upstream target: [`khasinski/parasite-eve-pc`](https://github.com/khasinski/parasite-eve-pc) **`main` (`0.18`)**.  
> Local patch baseline: `v0.17.3` (`f00b6f95f`).

> [!NOTE]
> When opening PRs, issues, commits, or review comments upstream, **write in English only** following upstream conventions. Do not include personal signatures, hard-coded Chinese UI strings, third-party fonts, or `MITNC-1.1`.

## Summary Table

| ID | Area | Status in Upstream `0.18` | Priority | Action |
|---|---|---|---|---|
| **PR #1** | Android JP save prefix (`BISLPS-01230`) + exclude `.bin` from entry images | `LauncherActivity.java` still matches `BASLUS-00662000000[01][A-O]` only | **High** | Submit as a small English PR |
| **PR #2** | `src/main/boot/main.c` `mount_images:` C11 compatibility fix | Declaration still follows label directly (fails Clang `-std=c11`) | **High** | 1-line standalone PR |
| **PR #3** | Desktop portable relative disc paths + optional local `hd/` detection | Upstream `main.c` applies `Host_DataPath` on `PE_PS5` only | **High** | Focused PR |
| **PR #4** | Android 5-button top bar + orientation toggle + 11-element pad drag/scale editor | Upstream `#397` only hides Settings when a physical controller is active | **Medium** | Translate to English, drop branding, reconcile `#397` |
| **PR #5** | On-demand external CJK fallback font for F1/Escape + UI zh-Hans strings | `pe_ui_raster.c` hooks `pe_l10n_ui` but has no CJK fallback; `settings_overlay.h` lacks UTF-8 decoding & CJK fallback | **Discuss first** | Open an issue on font-loading policy; adapt strings to `mod/ui/<FNV1a>` |
| **PR #6** | Zero-copy APK STORED CHD streaming (`AAsset_openFileDescriptor64` + `funopen` + `DeleteLocalRef`) | Not present upstream | **Optional** | Gauge maintainer interest via an issue first |
| **—** | Windows UTF-8 Chinese path fix (`pe_utf8_file.h` / `pe_file_io.h`) | Already resolved in `0.18` via `include/pe1/host_file_io.h` (wide APIs + `\\?\` long paths) | **Skip** | Drop local patch when rebasing onto `0.18` |
| **—** | In-game Chinese dialogue/item translation | Upstream `localization/translations/` forbids source text & requires clear authorship | **Do not PR** | Derived from a third-party PS1 fan-translated disc; cannot submit without permission |
| **—** | `mods/pe_qol/pe_hidden_sparkles.c` JP enablement | Upstream keeps the `PE_JAPAN` guard | **Hold** | Audit all room bitmasks in `pe_hidden_sparkle_catalog.h` first |
| **—** | Local toolchain downgrade (AGP 8.5.2 / SDK 34 / NDK 26.3), cover icons, RC credits, splash card | Personal build/packaging preferences | **Skip** | Keep local only |

---

## Scoping Details

### PR #1: Android JP Save Prefix & Entry Image Filter
- **Files**: `android/app/src/main/java/com/khasinski/parasiteeve/LauncherActivity.java` (and `bundledAsset` validation in `GameActivity.java`).
- **Changes**:
  - Broaden save regex from `BASLUS-00662000000[01][A-O]` to `(?:BASLUS-00662|BISLPS-01230)000000[01][A-O]` so Japanese-base saves import/export/scan cleanly.
  - Drop `.bin` from `isImageName` used for `--disc`/`--disc2` entry points (`.bin` is track data paired with `.cue`); keep `.cue`/`.bin`/`.chd` accepted in the folder importer.
- **Note**: Keep all messages in English and leave out auto-launch tweaks.

### PR #2: `mount_images:` C11 Label-Declaration Fix
- **File**: `src/main/boot/main.c`.
- **Change**: Add an empty statement `;` right after `mount_images:` so strict Clang `-std=c11` (e.g., Android NDK r26) compiles cleanly without relying on GCC's extension.

### PR #3: Desktop Portable Relative Disc Paths & Local `hd/` Discovery
- **File**: `src/main/boot/main.c`.
- **Change**: Add `Host_ExecutableDir()`, `Host_IsAbsolutePath()`, `Host_DataPath()`, and `Host_PortablePath()`:
  - Resolve non-absolute `[discs]` paths against `SDL_GetBasePath()` instead of the current working directory.
  - Write paths back as relative when located inside the executable folder so portable installs survive being moved or renamed.
  - Optionally in a separate commit: auto-detect `hd/manifest.json` next to the executable as a local preview pack.

### PR #4: Android Top System Bar, Orientation Toggle & Virtual Pad Editor
- **File**: `android/app/src/main/java/com/khasinski/parasiteeve/GameActivity.java`.
- **Changes**:
  - Compact 5-button top bar (`Settings` / `F1` / `Rotate` / `Pad` / `Edit`).
  - Override `SDLActivity.setOrientationBis()` as a no-op so SDL does not fight orientation persistence.
  - Per-orientation normalized positions + 0.5–2× scale editor for 11 touch controls.
- **Note**: Preserve upstream `#397` behavior (hiding touch buttons while a physical controller is active, restoring on screen touch) and use English labels.

### PR #5: External CJK Fallback Font & Original UI Translation
- **Files**: `mods/host/ui/pe_ui_raster.c`, `src/main/boot/settings_overlay.h`, `pe_l10n_ui` table.
- **Pitfalls to avoid**:
  1. Never commit third-party `.ttf` binaries upstream. Load an external `fonts/ui_cjk.ttf` (or system font) lazily when needed.
  2. Adapt the original `i18n/ui_zh.tsv` (1,536 strings) into upstream's `mod/ui/<FNV1a>` mechanism rather than replacing `snprintf` with `pe_fmt`.

### PR #6: Zero-Copy APK CHD Streaming (Optional)
- **Files**: `src/main/cdrom/scene_assets.c`, `src/main/boot/main.c`, `LauncherActivity.java`, `GameActivity.java`.
- **Value**: Wraps `AAsset_openFileDescriptor64` via bionic `funopen` (defining `_BSD_SOURCE` before the first include) into a read-only `FILE*` passed straight to `chd_open_file()`, avoiding a 567 MB first-launch copy. Always call `DeleteLocalRef(activity)` on `SDL_GetAndroidActivity()`.
- **Recommendation**: Since upstream does not bundle discs, confirm interest in an issue before opening a PR.

---

## Why In-Game Chinese Dialogue Cannot Be Sent Upstream

Upstream enforces strict copyright and formatting rules in `localization/translations/` (see upstream `docs/TRANSLATING.md`):
1. Only original `(key, translation, notes)` CSV files produced by `pelang.py export` are accepted; CI rejects embedded English/Japanese source text.
2. The in-game Chinese dialogue and item names used locally come from a third-party **PS1 Japanese fan-translation disc (PBP)**, not an original translation, and must **not** be extracted and sent upstream without the original fan translators' permission.
3. By contrast, **`i18n/ui_zh.tsv`** (1,536 pairs) is an original translation of the PC/Android port's own menus and mod panels, with clear authorship suitable for upstream adaptation once CJK font fallback is agreed upon.
