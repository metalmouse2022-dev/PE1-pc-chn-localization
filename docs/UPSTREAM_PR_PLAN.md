# 向上游 `khasinski/parasite-eve-pc` 提交 PR 的评估与计划

**简体中文** | [English](UPSTREAM_PR_PLAN.en.md)

> 核查日期：2026-12-25。  
> 对照上游分支：[`khasinski/parasite-eve-pc`](https://github.com/khasinski/parasite-eve-pc) **`main`（`0.18`）**。  
> 本项目补丁基线：`v0.17.3`（`f00b6f95f`）。

> [!NOTE]
> 向上游仓库提交 PR、Issue、Commit 或 Review 评论时，**一律使用英文**，遵循上游工程惯例；不附带个人署名、中文硬编码、第三方字体或 `MITNC-1.1` 协议。

## 总览表

| 编号 | 改动模块 | 上游 `0.18` 核查现状 | 推荐程度 | 状态 / 建议动作 |
|---|---|---|---|---|
| **[PR #436](https://github.com/khasinski/parasite-eve-pc/pull/436)** | Android 日版存档前缀（`BISLPS-01230`） | `LauncherActivity.java` 原仅匹配 `BASLUS-00662000000[01][A-O]`；上游 `0.18` 原本就只以 `.cue` 列入口 | **高推荐** | **已提交（待审核）** · `fix/android-jp-saves`（`+5 / -4`） |
| **[PR #437](https://github.com/khasinski/parasite-eve-pc/pull/437)** | `src/main/boot/main.c` `mount_images:` C11 兼容修复 | 标签后紧接 `unsigned mounted_region = ~0u;`，Clang `-std=c11` 报错 | **高推荐** | **已提交（待审核）** · `fix/c11-mount-images-label`（`+1 / -1`） |
| **[PR #438](https://github.com/khasinski/parasite-eve-pc/pull/438)** | 桌面端便携模式相对光盘路径解析与回写 | 上游 `main.c` 仅 `PE_PS5` 走 `Host_DataPath` | **高推荐** | **已提交（待审核）** · `fix/portable-relative-disc-paths`（`+244 / -25`，含 `welcome.h` 与 `test-host-settings` 单测） |
| **PR #4** | Android 顶部 5 键栏 + 横竖屏切换 + 11 元素虚拟手柄拖拽/缩放编辑器 | 上游 `#397` 仅在连实体手柄时隐藏 Settings 按钮 | **中推荐** | 去除中文与署名，兼容 `#397` 后再提 |
| **PR #5** | F1 / Escape 面板按需加载外部 CJK 回退字体 + UI 简体中文词条 | `pe_ui_raster.c` 已接 `pe_l10n_ui`，但缺 CJK 回退字体；`settings_overlay.h` 缺 UTF-8 解码与回退字体 | **需先讨论** | 先开 Issue 确认加载策略，再将原创词表转为 `mod/ui/<FNV1a>` |
| **PR #6** | Android 免复制直读 APK 内 STORED CHD（`AAsset_openFileDescriptor64` + `funopen` + `DeleteLocalRef`） | 上游尚未支持 | **可选进阶** | 先开 Issue 询问上游是否需要内置盘支持 |
| **—** | Windows UTF-8 中文路径修复（`pe_utf8_file.h` / `pe_file_io.h`） | 上游 `0.18` **已内置** `include/pe1/host_file_io.h`（完整宽字符 + `\\?\` 长路径） | **无需再提** | 移植到 `0.18` 时直接删除本地补丁 |
| **—** | 游戏本体剧情/对话/道具中文翻译 | 上游 `localization/translations/` 严禁含原版文本且须版权清晰 | **严禁提交** | 当前游戏正文来自第三方 PS1 民间汉化盘，未经授权不可上传上游 |
| **—** | `mods/pe_qol/pe_hidden_sparkles.c` 日版启用实验 | 上游仍保留 `PE_JAPAN` 判断 | **暂缓** | 需先审计 `pe_hidden_sparkle_catalog.h` 全部日版房间位掩码 |
| **—** | 本地工具链降级（AGP 8.5.2 / SDK 34 / NDK 26.3）、封面图标、Windows RC 个人署名、启动署名卡片 | 属个人环境/打包定制 | **不提** | 保留在本地构建或补丁文档中 |

---

## 各候选项拆分细节

### PR #1 → 已提交：[PR #436](https://github.com/khasinski/parasite-eve-pc/pull/436)（Android 日版存档前缀）
- **分支 / 状态**：`metalmouse2022-dev:fix/android-jp-saves` → `OPEN`（`MERGEABLE`，1 文件，`+5 / -4`）。
- **涉及文件**：`android/app/src/main/java/com/khasinski/parasiteeve/LauncherActivity.java`。
- **实际提交范围**：
  - 抽出 `SAVE_NAME_PATTERN = "(?:BASLUS-00662|BISLPS-01230)000000[01][A-O]"`，替换单文件导入、ZIP 条目校验与导出扫描 3 处正则，并同步更新英文错误提示。
  - 上游 `0.18` 的 `LauncherActivity.java` 原本就只以 `.cue` 列入口，未混入 `.bin` / `.chd` 或自动选盘改动，保持最小干净 diff。
- **本地验证**：JDK 17 + `android-34/android.jar` 全量编译 app + SDL Java 源码通过；正则正反例 `4 accepted / 6 rejected`。

### PR #2 → 已提交：[PR #437](https://github.com/khasinski/parasite-eve-pc/pull/437)（`mount_images:` C11 标签后声明修复）
- **分支 / 状态**：`metalmouse2022-dev:fix/c11-mount-images-label` → `OPEN`（`MERGEABLE`，1 文件，`+1 / -1`）。
- **涉及文件**：`src/main/boot/main.c`。
- **核心改动**：在 `mount_images:` 后补空语句 `;`，与同文件 `images_ready:;` 一致，消除 Clang `-std=c11`（如 Android NDK r26）编译错误。
- **本地验证**：NDK r26 Clang `-std=c11 -fsyntax-only` 复现最小用例（修复前 exit 1，修复后 exit 0）。

### PR #3 → 已提交：[PR #438](https://github.com/khasinski/parasite-eve-pc/pull/438)（PC 便携模式相对光盘路径）
- **分支 / 状态**：`metalmouse2022-dev:fix/portable-relative-disc-paths` → `OPEN`（`MERGEABLE`，3 文件，`+244 / -25`）。
- **涉及文件**：`src/main/boot/main.c`、`src/main/boot/welcome.h`、`tests/original_input_rules.c`。
- **核心改动**：
  - 新增 `Host_PortableRoot()`（处理 macOS `.app/Contents/` 与末尾分隔符）与 `host_portable_active` 标记（覆盖 `--portable`、`portable.txt` 与已有 `userdata/`）。
  - 非 `PE_PS5` 下通过 `Host_ResolveDiscPath()` 优先按便携根解析相对 `[discs]` 路径，未命中则回退原路径以保持 CWD 相对命令行兼容。
  - 在 `Host_ChooseDiscs()`、`Host_InstallImage()`、`main()` 与 `Host_WelcomeApplyDiscs()` 统一调用 `Host_FormatDiscPath()`，严格校验分隔符边界并兼容 Windows 斜杠/大小写；同时在 `tests/original_input_rules.c` 新增 `TestPortableDiscPaths()` 白盒单测。
- **本地验证**：Windows MinGW GCC 16.2.0（`-DPE_MODS=OFF -DPE_DESKTOP_MOD_DOWNLOADS=OFF`）构建并运行 `ctest -R "^host-settings$"` 通过（1/1，2.21s）。
- **说明**：可选本地 `hd/manifest.json` 自动探测未混入 PR #438，保持 PR 主题单一。

### PR #4：Android 顶部系统栏、横竖屏与虚拟手柄编辑器
- **涉及文件**：`android/app/src/main/java/com/khasinski/parasiteeve/GameActivity.java`。
- **核心改动**：
  - 顶部居中增加 5 个轻量按钮：`Settings` (Esc) / `F1` / `Rotate` / `Pad` / `Edit`。
  - 覆写 `SDLActivity.setOrientationBis()` 为空以防 SDL 抢占横竖屏，方向持久化至 SharedPreferences。
  - 11 个虚拟元素（△○×□ L1 L2 R1 R2 SELECT START + 摇杆）支持横竖各存一套归一化坐标与 0.5–2× 缩放。
- **提 PR 注意**：上游 `0.18`（提交 `#397`）已新增「连实体手柄时隐藏 Settings 按钮、触屏再恢复」逻辑，提 PR 前必须保留该行为并改为英文按钮标签。

### PR #5：F1 / Escape 面板 CJK 回退字体与简体中文界面
- **涉及文件**：`mods/host/ui/pe_ui_raster.c`、`src/main/boot/settings_overlay.h`、上游本地化接口 `pe_l10n_ui`。
- **避坑要点**：
  1. **严禁**向上游 PR 提交任何第三方 `.ttf` 字体二进制。应改为仅在运行时检测到外部 `fonts/ui_cjk.ttf`（或系统字体路径）且选中 CJK 语言时按需加载，避免增大仓库体积与字体许可争议。
  2. 将本项目原创的 `i18n/ui_zh.tsv`（1,536 条）映射为上游既有的 `pe_l10n_ui()` / `mod/ui/<FNV1a>` 键机制，而非直接替换 `snprintf` 为自建 `pe_fmt`。

### PR #6：Android 免复制直读 APK 内 CHD（可选）
- **涉及文件**：`src/main/cdrom/scene_assets.c`、`src/main/boot/main.c`、`LauncherActivity.java`、`GameActivity.java`。
- **核心价值**：利用 `AAsset_openFileDescriptor64` + bionic `funopen` 包装只读 `FILE*`（并在文件最前定义 `_BSD_SOURCE`），直传 `chd_open_file()`，免去首次启动将数百 MB 镜像复制进 `filesDir`；末尾务必 `DeleteLocalRef(activity)` 防 JNI 引用泄漏。
- **建议**：因上游官方包不内置光盘镜像，先开 Issue 询问维护者是否有意愿合并。

---

## 为什么游戏本体中文翻译不能直接提给上游？

上游 `localization/translations/` 有一套严格的 CI 与版权规则（见上游 `docs/TRANSLATING.md`）：
1. 只接受由 `pelang.py export` 导出的 `(key, translation, notes)` 纯原创翻译 CSV，CI 会自动拒绝包含原版英文/日文文本的提交。
2. 本项目使用的游戏内对话与道具中文源自第三方 **PS1 日版民间汉化盘（PBP）**，并非原创翻译，未经原汉化作者/组明确授权，**绝不可**抽取后提交给上游仓库。
3. 本仓库中的 **`i18n/ui_zh.tsv`**（1,536 条）完全是针对 PC/Android 端口自身新增菜单与模组面板的原创简体中文翻译，**版权清晰**，适合在解决 CJK 回退字体问题后提交上游。
