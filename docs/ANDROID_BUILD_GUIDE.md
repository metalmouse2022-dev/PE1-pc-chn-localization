# 《寄生前夜 1》Android ARM64 构建与增强说明

**简体中文** | [English](ANDROID_BUILD_GUIDE.en.md)

> 基于上游 `khasinski/parasite-eve-pc` `0.17.3`（`f00b6f95f`）+ [`patches/pe1-pc-zh-0.17.3.patch`](../patches/pe1-pc-zh-0.17.3.patch) + [`patches/pe1-android-zh-0.17.3.patch`](../patches/pe1-android-zh-0.17.3.patch)。

## 1. 本地工具链对齐说明

| 项 | 上游 `0.17.3` | 补丁适配（对齐常见离线工具链） |
|---|---|---|
| AGP | 8.7.3 | 8.5.2 |
| `compileSdk` / `targetSdk` | 35 | 34 |
| NDK | 28.2.13676358 | 26.3.11579264（r26d） |
| CMake（AGP 外部构建） | 默认 3.22.1 | 指定 `3.31.6`（避免自动下载卡住） |
| `main.c` `mount_images:` | 标签后直接声明变量 | 补空语句 `;`（修复 Clang `-std=c11` 报错） |

> 如你的环境已安装上游新版 AGP 8.7 / SDK 35 / NDK 28，应用补丁后可按需还原 `android/build.gradle` 与 `android/app/build.gradle` 中的版本字段。

## 2. 资产挂载与打包原则

- `androidResources.noCompress += ['chd', 'cue', 'bin', 'ttf', 'tsv']`：大镜像与字体保持 `STORED`（不压缩），既满足免复制直读，也让回退流式复制保持磁盘速度。
- 使用 [`scripts/link_android_assets.ps1`](../scripts/link_android_assets.ps1) 以 **NTFS 硬链接** 将自备 `ui_cjk.ttf`、`ui_pixel.ttf`、`ui_zh.tsv` 与可选的 `disc1.chd`/`disc2.chd` 挂入 `android/app/src/main/assets/`，并生成 `pe1_assets_manifest.json`（不复制大文件，保护 SSD）。
- 高清背景包（约 343 MB）默认不并入 APK。

## 3. 免复制直读 APK 内 CHD（零首启写入）

APK 内的 `STORED` CHD 镜像无需复制到 `filesDir`：

- **C 原生层**（`src/main/cdrom/scene_assets.c` + `src/main/boot/main.c`）：
  - 在文件首个 `#include` 之前定义 `_BSD_SOURCE`，以暴露 bionic 的 `funopen`。
  - `Disc_Utf8File` 识别 `assets:<path>` 前缀，通过 `AAsset_openFileDescriptor64` 获取 fd、起始偏移与长度，用 `pread(fd, buf, n, start + pos)` 封装为只读 `FILE*`，直接交给 `libchdr` 现成的 `chd_open_file(FILE*)`（零第三方库改动）。
  - `Host_DataPath` 放行 `assets:` 前缀；末尾调用 `DeleteLocalRef(env, activity)` 释放 `SDL_GetAndroidActivity()` 返回的局部引用。
- **Java 层**（`LauncherActivity.java` / `GameActivity.java`）：
  - `bundledAssetsReadable()` 通过 `openFd` 探测镜像是否 `STORED`；若可读则直接传 `assets:discs/xxx.chd` 给 `GameActivity`，否则自动回退为流式复制到 `filesDir/discs/`（`.part` → 校验空间与长度 → 重命名），两套路径共存。
- **收益**：首启不写入数百 MB 数据，节省约 1.1 GB 临时/双份空间，秒进游戏；只读访问不影响记忆卡存档。

## 4. 启动器、存档与默认值修正

- **首启直进**：首次 `onCreate` 自动 `autoChoose()` 启动游戏，不弹选盘框；游戏中按返回退出后才停留在中文启动器界面（提供开始游戏 / 导入光盘镜像 / 导出诊断报告 / 导出存档 / 导入存档）。`requiredDisc > 已备盘数` 时停留在界面提示。
- **默认 2× 内分辨率**：无 `parasite-eve.toml` 时，`Host_InitOptions` 在 `__ANDROID__` 下默认 `scale = 2`（避免 1× 下中文小字发糊）；之后仍由玩家设置覆盖。
- **双区域存档前缀**：导入/导出/扫描统一匹配 `(?:BASLUS-00662|BISLPS-01230)000000[01][A-O]`（兼容美版 `BASLUS-00662` 与日版底盘 `BISLPS-01230`），支持单文件（8192 B）与 ZIP（`bu[01]0/<name>`），保留 CCITT CRC16 校验与 `CREATE_NEW` 原子写入。
- **入口镜像过滤**：`isImageName` 剔除 `.bin`（仅 `.cue`/`.chd` 可作 `--disc`/`--disc2` 入口）；文件夹导入仍接收 `.cue`/`.bin`/`.chd`。

## 5. 顶部 5 键系统栏、横竖屏与虚拟手柄编辑器

画面顶部居中常驻 5 个半透明按键：

| 按键 | 功能 |
|---|---|
| `设置` | 等价 `Esc`，呼出游戏设置菜单 |
| `F1` | 注入 `KEYCODE_F1`，呼出原生 F1 模组面板 |
| `横竖` | 切换 `SENSOR_LANDSCAPE` ↔ `SENSOR_PORTRAIT` 并持久化至 SharedPreferences（`pe_touch/portrait`）；覆写 `SDLActivity.setOrientationBis()` 为空防止 SDL 抢方向 |
| `手柄` | 显隐虚拟手柄（`pe_touch/padVisible`）；隐藏时清空触摸状态防粘连 |
| `调整` | 进入编辑模式（第二行出现 `－ ＋ 重置 完成`），拖拽 11 个元素（△○×□ L1 L2 R1 R2 SELECT START + 摇杆），横竖屏独立保存归一化坐标（`layout_land` / `layout_port`）与缩放系数（0.5–2×） |

## 6. 自适应图标去白边方案

- 若仅提供旧式方形 `ic_launcher.png`，Android 启动器会套白底圆盘并缩小图标导致白边过厚。
- 补丁内已包含 `res/mipmap-anydpi-v26/ic_launcher.xml` 与 `ic_launcher_round.xml`（`<adaptive-icon>`）；自备 PNG 时将前景缩放至 ~74dp 居中（108dp 画布，72dp 可视区，多留 1dp 防抗锯齿露底），背景铺满 108dp 即可与系统其他满幅圆标一致。

## 7. 复现构建步骤

```powershell
# 1) 参考 scripts/env.example.ps1 配置工具链与个人签名环境变量（密钥严禁入库）
$env:ANDROID_TOOLCHAIN = "X:\path\to\android_toolchain"
$env:PE_ANDROID_KEYSTORE = "X:\path\to\your-private-keystore.p12"
$env:PE_ANDROID_KEYSTORE_PASSWORD = "<your-password>"
$env:PE_ANDROID_KEY_ALIAS = "<your-alias>"

# 2) 用 NTFS 硬链接挂载自备字体、本仓库 i18n/ui_zh.tsv 与可选光盘 CHD
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/link_android_assets.ps1 `
    -FontsSrcDir "X:\path\to\fonts" `
    -AssetsDir "X:\path\to\parasite-eve-pc\android\app\src\main\assets" `
    -DiscFiles "X:\path\to\discs\disc1.chd","X:\path\to\discs\disc2.chd" -ComputeSha1

# 3) Release 构建并列出 APK 内 .so 与资产存储方式
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/build_android_apk.ps1 `
    -RepoRoot "X:\path\to\parasite-eve-pc" `
    -DistDir "X:\path\to\dist\android"
```

> 更换签名 keystore 将无法覆盖升级已安装 APK；请妥善私密保管自己的 keystore 并长期沿用同一份。

## 8. 已知限制与待验证项

- 上游曾记录部分设备黑屏有声问题（issue #352），首次在目标设备运行时请优先确认画面正常渲染。
- 完整换盘点切换、长时间游玩稳定性与各比例屏幕下的触控手感仍待更多实机通关验证。
- 原 PS1 民间汉化盘的 CG 内嵌日文字幕未被改动。
