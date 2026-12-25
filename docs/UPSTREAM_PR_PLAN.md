# 向上游 `khasinski/parasite-eve-pc` 提交 PR 的评估与计划

**简体中文** | [English](UPSTREAM_PR_PLAN.en.md)

> 核查日期：2026-12-25。  
> 对照上游分支：[`khasinski/parasite-eve-pc`](https://github.com/khasinski/parasite-eve-pc) **`main`（`0.18`）**。  
> 本项目补丁基线：`v0.17.3`（`f00b6f95f`）。

> [!NOTE]
> 向上游仓库提交 PR、Issue、Commit 或 Review 评论时，**一律使用英文**，遵循上游工程惯例；不附带个人署名、中文硬编码、第三方字体或 `MITNC-1.1` 协议。

## 总览表

| 编号 | 改动模块 | 上游 `0.18` 核查现状 | 推荐程度 | 建议动作 |
|---|---|---|---|---|
| **PR #1** | Android 日版存档前缀（`BISLPS-01230`）+ 入口镜像排除 `.bin` | `LauncherActivity.java` 仍仅匹配 `BASLUS-00662000000[01][A-O]` | **高推荐** | 拆成独立小 PR（英文） |
| **PR #2** | `src/main/boot/main.c` `mount_images:` C11 兼容修复 | 标签后仍紧接 `unsigned mounted_region = ~0u;`，Clang `-std=c11` 报错 | **高推荐** | 独立 1 行修复 PR |
| **PR #3** | 桌面端便携模式相对路径解析/回写 + 可选本地 `hd/` 自动探测 | 上游 `main.c` 仅 `PE_PS5` 走 `Host_DataPath` | **高推荐** | 独立 PR（参考便携相对路径设计） |
| **PR #4** | Android 顶部 5 键栏 + 横竖屏切换 + 11 元素虚拟手柄拖拽/缩放编辑器 | 上游 `#397` 仅在连实体手柄时隐藏 Settings 按钮 | **中推荐** | 去除中文与署名，兼容 `#397` 后再提 |
| **PR #5** | F1 / Escape 面板按需加载外部 CJK 回退字体 + UI 简体中文词条 | `pe_ui_raster.c` 已接 `pe_l10n_ui`，但缺 CJK 回退字体；`settings_overlay.h` 缺 UTF-8 解码与回退字体 | **需先讨论** | 先开 Issue 确认加载策略，再将原创词表转为 `mod/ui/<FNV1a>` |
| **PR #6** | Android 免复制直读 APK 内 STORED CHD（`AAsset_openFileDescriptor64` + `funopen` + `DeleteLocalRef`） | 上游尚未支持 | **可选进阶** | 先开 Issue 询问上游是否需要内置盘支持 |
| **—** | Windows UTF-8 中文路径修复（`pe_utf8_file.h` / `pe_file_io.h`） | 上游 `0.18` **已内置** `include/pe1/host_file_io.h`（完整宽字符 + `\\?\` 长路径） | **无需再提** | 移植到 `0.18` 时直接删除本地补丁 |
| **—** | 游戏本体剧情/对话/道具中文翻译 | 上游 `localization/translations/` 严禁含原版文本且须版权清晰 | **严禁提交** | 当前游戏正文来自第三方 PS1 民间汉化盘，未经授权不可上传上游 |
| **—** | `mods/pe_qol/pe_hidden_sparkles.c` 日版启用实验 | 上游仍保留 `PE_JAPAN` 判断 | **暂缓** | 需先审计 `pe_hidden_sparkle_catalog.h` 全部日版房间位掩码 |
| **—** | 本地工具链降级（AGP 8.5.2 / SDK 34 / NDK 26.3）、封面图标、Windows RC 个人署名、启动署名卡片 | 属个人环境/打包定制 | **不提** | 保留在本地构建或补丁文档中 |

---

## 各候选项拆分细节

### PR #1：Android 日版存档前缀与入口镜像过滤
- **涉及文件**：`android/app/src/main/java/com/khasinski/parasiteeve/LauncherActivity.java`（及 `GameActivity.java` 的 `bundledAsset` 校验）。
- **核心改动**：
  - 将存档名匹配正则由 `BASLUS-00662000000[01][A-O]` 扩展为 `(?:BASLUS-00662|BISLPS-01230)000000[01][A-O]`，支持日版底盘记忆卡的导入/导出/扫描。
  - 从入口镜像判定 `isImageName` 中剔除 `.bin`（`.bin` 仅是 `.cue` 配套数据，不应直接作为 `--disc` / `--disc2` 入口）；文件夹导入流程仍保留接受 `.cue`/`.bin`/`.chd`。
- **提 PR 注意**：同步更新英文提示文案，确保不混入中文或本地自动选盘改动。

### PR #2：`mount_images:` C11 标签后声明修复
- **涉及文件**：`src/main/boot/main.c`。
- **核心改动**：在 `mount_images:` 后补空语句 `;`，消除 Clang `-std=c11`（如 Android NDK r26）编译错误（GCC 默认容忍该语法扩展，Clang 报错）。
- **验证方式**：用 Clang `-std=c11` 编译 `main.c` 并跑通桌面/Android 构建。

### PR #3：PC 便携模式相对路径与可选本地 `hd/` 探测
- **涉及文件**：`src/main/boot/main.c`。
- **核心改动**：桌面端增加 `Host_ExecutableDir()`、`Host_IsAbsolutePath()`、`Host_DataPath()`、`Host_PortablePath()`：
  - 读取 `[discs]` 中非绝对路径时，按 `SDL_GetBasePath()`（可执行文件所在目录）解析，而非当前工作目录（CWD）。
  - 保存配置时，若所选镜像位于程序目录下，则回写为相对路径，保证整个便携文件夹移动或改名后不失效。
  - 可选拆分为独立提交：探测程序同级 `hd/manifest.json` 作为本地预览包，免除手动设环境变量。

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
