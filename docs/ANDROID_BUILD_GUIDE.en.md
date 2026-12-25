# Parasite Eve 1 — Android ARM64 Build & Enhancement Guide

[简体中文](ANDROID_BUILD_GUIDE.md) | **English**

> Based on upstream `khasinski/parasite-eve-pc` `0.17.3` (`f00b6f95f`) + [`patches/pe1-pc-zh-0.17.3.patch`](../patches/pe1-pc-zh-0.17.3.patch) + [`patches/pe1-android-zh-0.17.3.patch`](../patches/pe1-android-zh-0.17.3.patch).

## 1. Local Toolchain Alignment

| Item | Upstream `0.17.3` | Patch Setting (Common Offline Toolchain) |
|---|---|---|
| AGP | 8.7.3 | 8.5.2 |
| `compileSdk` / `targetSdk` | 35 | 34 |
| NDK | 28.2.13676358 | 26.3.11579264 (r26d) |
| CMake (AGP native build) | default 3.22.1 | pinned `3.31.6` (avoids stalling auto-download) |
| `main.c` `mount_images:` | declaration after label | empty statement `;` (fixes Clang `-std=c11`) |

> If your machine already ships AGP 8.7 / SDK 35 / NDK 28, adjust the version lines in `android/build.gradle` and `android/app/build.gradle` after applying the patch.

## 2. Asset Staging Principles

- `androidResources.noCompress += ['chd', 'cue', 'bin', 'ttf', 'tsv']` keeps images and fonts `STORED` (uncompressed), enabling zero-copy asset streaming as well as fast copy-out fallback.
- [`scripts/link_android_assets.ps1`](../scripts/link_android_assets.ps1) stages your local `ui_cjk.ttf`, `ui_pixel.ttf`, `ui_zh.tsv`, and optional `disc1.chd`/`disc2.chd` into `android/app/src/main/assets/` using **NTFS hard links** and writes `pe1_assets_manifest.json` (zero extra SSD duplication).
- The optional ~343 MB HD background pack is excluded from APK builds by default.

## 3. Zero-Copy APK CHD Streaming

`STORED` CHD images inside the APK are read in place without copying to `filesDir`:

- **Native C layer** (`src/main/cdrom/scene_assets.c` + `src/main/boot/main.c`):
  - Define `_BSD_SOURCE` before the very first `#include` so bionic exposes `funopen`.
  - `Disc_Utf8File` recognizes `assets:<path>`, calls `AAsset_openFileDescriptor64`, and wraps `pread(fd, buf, n, start + pos)` into a read-only `FILE*` passed straight to `libchdr`'s `chd_open_file(FILE*)` (no third-party library edits).
  - `Host_DataPath` passes `assets:` through; release `SDL_GetAndroidActivity()` with `DeleteLocalRef(env, activity)`.
- **Java layer** (`LauncherActivity.java` / `GameActivity.java`):
  - `bundledAssetsReadable()` probes `openFd` to confirm `STORED` access; if readable it passes `assets:discs/xxx.chd` directly, otherwise it falls back to streaming copy into `filesDir/discs/` (`.part` → free-space & length checks → rename).
- **Benefit**: avoids writing ~567 MB on first launch, saving ~1.1 GB peak storage and starting instantly without affecting save files.

## 4. Launcher, Save Compatibility & Defaults

- **Auto-start on first launch**: initial `onCreate` runs `autoChoose()` directly into the game with no disc-picker dialog; pressing Back returns to the launcher (Play / Import discs / Export diagnostics / Export saves / Import saves). When `requiredDisc > available discs`, it stays on the launcher.
- **Default 2× internal resolution**: when no `parasite-eve.toml` exists yet, `Host_InitOptions` sets `scale = 2` under `__ANDROID__` so small CJK text stays crisp; user changes persist normally thereafter.
- **Dual-region save names**: import/export/scan accept `(?:BASLUS-00662|BISLPS-01230)000000[01][A-O]` (US `BASLUS-00662` and JP `BISLPS-01230`), both raw 8192 B files and ZIPs (`bu[01]0/<name>`), keeping CCITT CRC16 validation and `CREATE_NEW` atomic writes.
- **Entry image filtering**: `isImageName` excludes `.bin` (only `.cue`/`.chd` are valid `--disc`/`--disc2` entry points); folder import still accepts `.cue`/`.bin`/`.chd`.

## 5. Top 5-Button Bar, Orientation Toggle & Touch Pad Editor

Five translucent buttons stay centered along the top edge:

| Button | Behavior |
|---|---|
| `设置` (Settings) | Same as `Esc` (opens PC settings overlay) |
| `F1` | Injects `KEYCODE_F1` (opens native F1 mod panel) |
| `横竖` (Rotate) | Toggles `SENSOR_LANDSCAPE` ↔ `SENSOR_PORTRAIT`, persists in SharedPreferences (`pe_touch/portrait`), overrides `SDLActivity.setOrientationBis()` as a no-op |
| `手柄` (Pad) | Shows/hides the virtual pad (`pe_touch/padVisible`), clearing active touches when hidden |
| `调整` (Edit) | Reveals `－ ＋ 重置 完成` row; drag any of 11 elements (△○×□ L1 L2 R1 R2 SELECT START + stick) with separate landscape/portrait normalized layouts (`layout_land` / `layout_port`) and 0.5–2× scaling |

## 6. Adaptive Icon (No White Ring)

- Legacy square `ic_launcher.png` icons get shrunk inside a white circle by Android launchers.
- The patch adds `res/mipmap-anydpi-v26/ic_launcher.xml` and `ic_launcher_round.xml` (`<adaptive-icon>`). Supply your own PNGs sized with ~74dp foreground centered on a 108dp canvas (72dp safe circle + 1dp anti-alias bleed) and a full-bleed 108dp background.

## 7. Build Steps

```powershell
# 1) Set toolchain & private signing env vars (see scripts/env.example.ps1; never commit keys)
$env:ANDROID_TOOLCHAIN = "X:\path\to\android_toolchain"
$env:PE_ANDROID_KEYSTORE = "X:\path\to\your-private-keystore.p12"
$env:PE_ANDROID_KEYSTORE_PASSWORD = "<your-password>"
$env:PE_ANDROID_KEY_ALIAS = "<your-alias>"

# 2) Stage your fonts, i18n/ui_zh.tsv, and optional CHD discs via NTFS hard links
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/link_android_assets.ps1 `
    -FontsSrcDir "X:\path\to\fonts" `
    -AssetsDir "X:\path\to\parasite-eve-pc\android\app\src\main\assets" `
    -DiscFiles "X:\path\to\discs\disc1.chd","X:\path\to\discs\disc2.chd" -ComputeSha1

# 3) Build release APK and inspect bundled .so / asset storage modes
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/build_android_apk.ps1 `
    -RepoRoot "X:\path\to\parasite-eve-pc" `
    -DistDir "X:\path\to\dist\android"
```

> Changing signing keystores prevents in-place APK upgrades; store your keystore privately and reuse it across releases.

## 8. Known Limits & Open Verification

- Upstream previously tracked a black-screen/audio-only issue on some devices (issue #352); verify video rendering on your target device on first launch.
- Full disc-swap playthroughs, extended sessions, and aspect-ratio touch tuning require further device testing.
- Japanese subtitles baked into FMVs from the original PS1 fan-patch disc are untouched.
