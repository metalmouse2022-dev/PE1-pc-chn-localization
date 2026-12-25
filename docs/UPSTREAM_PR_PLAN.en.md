# Upstream PR Evaluation & Plan for `khasinski/parasite-eve-pc`

[简体中文](UPSTREAM_PR_PLAN.md) | **English**

> Audited on: 2026-12-25.  
> Upstream target: [`khasinski/parasite-eve-pc`](https://github.com/khasinski/parasite-eve-pc) **`main` (`0.18`)**.  
> Local patch baseline: `v0.17.3` (`f00b6f95f`).

> [!NOTE]
> When opening PRs, issues, commits, or review comments upstream, **write in English only** following upstream conventions. Do not include personal signatures, hard-coded Chinese UI strings, third-party fonts, or `MITNC-1.1`.

## Summary Table

| ID | Area | Status in Upstream `0.18` | Priority | Status / Action |
|---|---|---|---|---|
| **[PR #436](https://github.com/khasinski/parasite-eve-pc/pull/436)** | Android JP save prefix (`BISLPS-01230`) | `LauncherActivity.java` matched `BASLUS-00662000000[01][A-O]` only; upstream `0.18` already lists `.cue` entry images only | **High** | **Submitted (open)** · `fix/android-jp-saves` (`+5 / -4`) |
| **[PR #437](https://github.com/khasinski/parasite-eve-pc/pull/437)** | `src/main/boot/main.c` `mount_images:` C11 compatibility fix | Declaration followed label directly (fails Clang `-std=c11`) | **High** | **Submitted (open)** · `fix/c11-mount-images-label` (`+1 / -1`) |
| **[PR #438](https://github.com/khasinski/parasite-eve-pc/pull/438)** | Desktop portable relative disc paths | Upstream `main.c` applied `Host_DataPath` on `PE_PS5` only | **High** | **Submitted (open)** · `fix/portable-relative-disc-paths` (`+244 / -25`, incl. `welcome.h` & `test-host-settings`) |
| **PR #4** | Android 5-button top bar + orientation toggle + 11-element pad drag/scale editor | Upstream `#397` only hides Settings when a physical controller is active | **Medium** | Translate to English, drop branding, reconcile `#397` |
| **PR #5** | On-demand external CJK fallback font for F1/Escape + UI zh-Hans strings | `pe_ui_raster.c` hooks `pe_l10n_ui` but has no CJK fallback; `settings_overlay.h` lacks UTF-8 decoding & CJK fallback | **Discuss first** | Open an issue on font-loading policy; adapt strings to `mod/ui/<FNV1a>` |
| **PR #6** | Zero-copy APK STORED CHD streaming (`AAsset_openFileDescriptor64` + `funopen` + `DeleteLocalRef`) | Not present upstream | **Optional** | Gauge maintainer interest via an issue first |
| **—** | Windows UTF-8 Chinese path fix (`pe_utf8_file.h` / `pe_file_io.h`) | Already resolved in `0.18` via `include/pe1/host_file_io.h` (wide APIs + `\\?\` long paths) | **Skip** | Drop local patch when rebasing onto `0.18` |
| **—** | In-game Chinese dialogue/item translation | Upstream `localization/translations/` forbids source text & requires clear authorship | **Do not PR** | Derived from a third-party PS1 fan-translated disc; cannot submit without permission |
| **—** | `mods/pe_qol/pe_hidden_sparkles.c` JP enablement | Upstream keeps the `PE_JAPAN` guard | **Hold** | Audit all room bitmasks in `pe_hidden_sparkle_catalog.h` first |
| **—** | Local toolchain downgrade (AGP 8.5.2 / SDK 34 / NDK 26.3), cover icons, RC credits, splash card | Personal build/packaging preferences | **Skip** | Keep local only |

---

## Scoping Details

### PR #1 → Submitted: [PR #436](https://github.com/khasinski/parasite-eve-pc/pull/436) (Android JP Save Prefix)
- **Branch / State**: `metalmouse2022-dev:fix/android-jp-saves` → `OPEN` (`MERGEABLE`, 1 file, `+5 / -4`).
- **File**: `android/app/src/main/java/com/khasinski/parasiteeve/LauncherActivity.java`.
- **Submitted scope**:
  - Extracted `SAVE_NAME_PATTERN = "(?:BASLUS-00662|BISLPS-01230)000000[01][A-O]"` across raw save import, ZIP entry validation, and save export, and updated the missing-save error message.
  - Upstream `0.18` already lists `.cue` entry images only in `LauncherActivity.java`, so `.bin`/`.chd`/auto-launch tweaks were intentionally left out for a minimal diff.
- **Local verification**: full `javac` build of app + SDL Java sources against `android-34/android.jar` (exit 0); regex check `4 accepted / 6 rejected`.

### PR #2 → Submitted: [PR #437](https://github.com/khasinski/parasite-eve-pc/pull/437) (`mount_images:` C11 Label Fix)
- **Branch / State**: `metalmouse2022-dev:fix/c11-mount-images-label` → `OPEN` (`MERGEABLE`, 1 file, `+1 / -1`).
- **File**: `src/main/boot/main.c`.
- **Change**: Added an empty statement (`mount_images:;`), matching `images_ready:;` later in the same function, fixing Clang `-std=c11` (Android NDK r26).
- **Local verification**: NDK r26 Clang `-std=c11 -fsyntax-only` on the exact construct (before: exit 1, after: exit 0).

### PR #3 → Submitted: [PR #438](https://github.com/khasinski/parasite-eve-pc/pull/438) (Desktop Portable Relative Disc Paths)
- **Branch / State**: `metalmouse2022-dev:fix/portable-relative-disc-paths` → `OPEN` (`MERGEABLE`, 3 files, `+244 / -25`).
- **Files**: `src/main/boot/main.c`, `src/main/boot/welcome.h`, `tests/original_input_rules.c`.
- **Changes**:
  - Added `Host_PortableRoot()` (handles macOS `.app/Contents/` and strips trailing separators except roots) and `host_portable_active` for `--portable`, `portable.txt`, and existing `userdata/`.
  - Resolved relative `[discs]` paths against the portable root via `Host_ResolveDiscPath()` in `Host_OpenDisc()`, falling back to the original path so cwd-relative CLI invocations keep working.
  - Unified `Host_FormatDiscPath()` across `Host_ChooseDiscs()`, `Host_InstallImage()`, `main()`, and `Host_WelcomeApplyDiscs()` with separator-boundary checks and Windows slash/case equivalence; added `TestPortableDiscPaths()` in `tests/original_input_rules.c`.
- **Local verification**: Windows MinGW GCC 16.2.0 (`-DPE_MODS=OFF -DPE_DESKTOP_MOD_DOWNLOADS=OFF`), `ctest -R "^host-settings$"` passed (1/1, 2.21s).
- **Note**: Optional local `hd/manifest.json` auto-detection was kept out of PR #438 to keep the PR focused.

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
