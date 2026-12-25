# 《寄生前夜 1》PS1 → PC / Android 汉化移植经验

**简体中文** | [English](LOCALIZATION_AND_PORT_NOTES.en.md)

PS1 日版汉化盘（PBP）→ PsyZ 原生移植 → **PC 绿色便携版** + **Android ARM64 单 APK**。以下为实际排查并验证过的工程结论（已脱敏，不含本机私有路径与签名密钥信息）。

## 1. 镜像链路（PC / Android 共用）

| 步骤 | 命令 | 备注 |
|---|---|---|
| 解包 | `python tools/pbp_inspect_and_extract.py extract <your.pbp> -o discs --disc N` | 产出 `discN.bin` + `discN.cue` |
| 体检 | `python tools/pe_disc_doctor.py discs/discN.bin` | 挂载前先校验 5 张静态表 |
| 压制 | `chdman createcd -i discs/discN.cue -o discs/discN.chd -f` | 体积约压到一半 |

- `pe_disc_open` 按文件头 `MComprHD` 识别 CHD，**不依赖扩展名**；Android 与 PC 共用同一套 `libchdr` 读取层。
- **保护固态硬盘**：不同时长期保留 PBP + BIN + CUE + CHD；BIN/CUE 为中间物，压出 CHD 后即可删除；Android `assets/discs/*.chd` 用 NTFS 硬链接挂入，不复制大文件。

## 2. PC 绿色包与中文路径三连 Bug

```text
PE1cn/
├── parasite-eve-pc.exe   strip 后 ~42 MB（静态链接）
├── portable.txt          便携标记
├── discs/*.chd
├── hd/                   高清背景包（可选，含 manifest.json）
├── fonts/                ui_cjk.ttf + ui_pixel.ttf + ui_zh.tsv
└── userdata/             parasite-eve.toml + 存档
```

- `[discs]` 使用**相对路径**（`disc1 = "discs/disc1.chd"`），重存 TOML 时若镜像在程序目录内则原样保留相对路径，移动整个文件夹不失效。
- **exe 必须 strip**（保留资源节，图标/版本块不受影响）；打包前不要先启动游戏（避免混入 `logs/`、`bu00/`、`bu10/`）。
- 交付目录推荐用纯英文（`PE1cn`），虽然中文路径已修好，但可减少外部工具兼容隐患。

**中文路径三连 bug**（根因：Windows ANSI 入口按系统代码页解释路径，在中文目录下静默失败）：

| 位置 | 症状 |
|---|---|
| `pe_mods.ini` 读取 | 能写不能读 → 「打开总开关 → 提示重启 → 重启还是关」死循环 |
| `pe_mod_save_publish` | 存档发布失败 → 游戏内提示存档失败 |
| `pe_mods.log` / `pe_play.log` | 日志全部静默丢弃，难以定位问题 |

- **基线 0.17.3 修法**：新增 `mods/host/pe_utf8_file.h` 的 `PeUtf8_Fopen()`，并将 `mods/host/pe_file_io.h` 整层改为宽字符 `_wfopen` / `MoveFileExW` / `GetFileAttributesW` / `_wremove`。SDL 的 `SDL_IOFromFile` 本身已 UTF-8 安全。
- **上游 `0.18` 进展**：上游已在 `include/pe1/host_file_io.h` 原生实现 UTF-8 宽字符与 `\\?\` 长路径支持，升级到 `0.18` 后可直接去掉本地补丁。
- **低成本验证**：用目录联接（`New-Item -ItemType Junction`）把打包目录挂成中文名启动，零拷贝，检查 `pe_mods.log` 是否正常生成。

## 3. 菜单汉化（Escape / F1 面板与 Android 共用词表）

**架构**：`pe_ui_raster.c` 按码点选字体（IBM Plex → `ui_cjk.ttf` 回退）；文本统一经 `pe_ui_translate()` 查外部词表 `fonts/ui_zh.tsv`（英文 → 中文，TAB 分隔，本仓库置于 [`i18n/ui_zh.tsv`](../i18n/ui_zh.tsv)）。**运行时加载，改词无需重编。**

- 中文按字换行、英文按空格；字距展开的标题先整串翻译再逐字绘制。
- ≤12 px 使用点阵字体 `ui_pixel.ttf`（不拉伸），>12 px 使用无衬线中文字体（`ui_cjk.ttf`）。
- 精确 + 忽略大小写匹配：`PE Enhancements: Better AI` 这类带前缀整串需单独加词条。
- `tools/extract_menu_text.py` 已覆盖注册函数的 `sub` 占位参数、`{ "label", "desc" }` 数组与字段定义盲区。
- 动态值：`pe_fmt(out, size, fmt, ...)` 先翻译格式串再 `vsnprintf`（与 `snprintf` 返回值兼容），由 `tools/use_pe_fmt.py` 批量接入 277 处；复数多余参数可用 `%.0s` 吞掉。
- 运行时拼接的状态句（`s_all_note` / `s_mod_note`）无法靠整串查表命中，直接改中文模板。
- Java / 启动器硬编码英文可用 `scripts/scan_menu_gaps.py` 扫描补齐。

## 4. Windows 可执行文件图标与版本块

- `.ico` 含 7 个尺寸，圆角外必须透明（否则任务栏露黑角）；`.rc.in` 使用数字资源 ID `1 ICON` + `VERSIONINFO`（参考 [`patches/pe1-windows-rc.in`](../patches/pe1-windows-rc.in)）；CMake 启用 `enable_language(RC)` + `target_sources` 注入。
- 校验：`python tools/pe_resources.py <parasite-eve-pc.exe>`，预期包含 `RT_ICON ×7`、`RT_GROUP_ICON ×1`、`RT_VERSION`。

## 5. Android 核心踩坑摘要（完整见 [`ANDROID_BUILD_GUIDE.md`](ANDROID_BUILD_GUIDE.md)）

- Clang `-std=c11` 拒绝 `mount_images:` 后直接声明变量 → 标签后补空语句 `;`。
- APK 内 `noCompress ['chd','cue','bin','ttf','tsv']` 保持 STORED，配合 `AAsset_openFileDescriptor64` + bionic `funopen`（文件首个 include 前定义 `_BSD_SOURCE`）包装只读 `FILE*` 直传 `chd_open_file()`，免去首启复制 567 MB。
- `SDL_GetAndroidActivity()` 返回局部引用，使用后必须 `DeleteLocalRef`。
- 存档名正则需同时支持日版 `BISLPS-01230` 与美版 `BASLUS-00662`；入口镜像 `isImageName` 剔除 `.bin`。
- 覆写 `SDLActivity.setOrientationBis()` 为空以防 SDL 抢横竖屏方向。
- 自适应图标：108dp 画布，前景封面 ~74dp 居中、背景封面铺满 108dp，消除旧式方形 PNG 带来的白边。

## 6. 自动化与实测注意事项

- PC 模组面板快捷键判定 **scancode**：`PostMessage` 不带扫描码无法打开，需用带扫描码的真实按键注入；确认键为 Space 而非 Enter。
- 每次改动只做最小针对性抽查，不反复跑昂贵全量编译或生成多份大体积中间镜像。
- 不要把 keystore、光盘镜像、字体二进制、生成产物或未授权游戏译文提交进 Git。
