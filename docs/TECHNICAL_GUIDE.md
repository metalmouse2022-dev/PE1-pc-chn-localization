# 《寄生前夜 1》PC / Android 中文版技术参考指南

**简体中文** | [English](TECHNICAL_GUIDE.en.md)

本文档基于对 [`khasinski/parasite-eve-pc`](https://github.com/khasinski/parasite-eve-pc)（`v0.17.3`）及其 `psyz` 运行时的源码分析与本项目终版补丁整理而成，覆盖光盘读取与 5 表校验、中文适配路线、双面板 UI 中文化及便携相对路径规范。

## 1. 上游架构与光盘读取机制

`parasite-eve-pc` **不是** PS1 模拟器，而是基于反编译 C11 代码 + PsyZ 运行时的原生移植：

- **代码侧**：主逻辑与场景 Overlay 直接编译为原生 PC / Android 可执行代码，光盘里的 PS-X EXE 机器码**永远不会被执行**。
- **数据侧**：运行时从用户提供的光盘镜像（支持 **CUE/BIN** 与 **CHD**，通过 `third_party/libchdr` 读取；**不支持 `.pbp`**）加载 `PE.IMG`、FMV、音轨及 PS-X EXE 中的 **5 张静态数据表**。

### 1.1 美版与日版原生区域差异

| 项目 | 美版 (`PE_REGION_USA`) | 日版 (`PE_REGION_JAPAN`) | 源码位置 |
|---|---|---|---|
| `SYSTEM.CNF` 识别名 | 除日版外默认美版（`SLUS_006.62` / `.68`） | `SLPS_012.30` / `SLPS_012.31` | `src/main/asset/game_state.c` |
| `rooms` 表地址 | `0x80093378` | `0x80092e40`（前移 `0x538`） | `src/main/asset/game_state.c` |
| `sectors` 表地址 | `0x800930d8` | `0x80092ba0` | `src/main/asset/game_state.c` |
| `audio` 表地址 | `0x8009317c` | `0x80092c44` | `src/main/asset/game_state.c` |
| `simple` 菜单表地址 | `0x80092478` | `0x80091f40` | `src/main/asset/game_state.c` |
| `grid` 菜单表地址 | `0x80092888` | `0x80092350` | `src/main/asset/game_state.c` |
| 文本步进 / 行高 | 12 px / 12 px | 14 px / 14 px（12×12 字模） | `src/main/draw/text_render.c` |
| 记忆卡存档前缀 | `BASLUS-00662` | `BISLPS-01230` | `src/main/memcard/card_profile.c` |
| `pe_lang` 语言包 | 启用 | 自动禁用（不介入钩子） | 上游 `docs/LOCALIZATION.md` |

### 1.2 `Asset_ReadPeImage()` 挂载校验清单

挂载镜像时，`src/main/asset/game_state.c` 执行以下检查：
1. 查找 `\FMV1\PEDISC01.IDF;1`（Disc 1）或 `\FMV2\PEDISC02.IDF;1`（Disc 2）以及 `\PE.IMG;1`。
2. 读取 `SYSTEM.CNF` 并解析 `cdrom:` 启动可执行文件名。
3. 校验 PS-X EXE 魔数 `"PS-X EXE"`，读取加载基址 `base`（偏移 24）与体积 `bytes`（偏移 28）。
4. 从文件偏移 `0x800 + (table_addr - base)` 读取 5 张静态表，校验所有扇区索引未越界 `PE.IMG`。

使用本仓库免依赖脚本 [`tools/pe_disc_doctor.py`](../tools/pe_disc_doctor.py) 可离线复现全部校验。

## 2. 两条中文适配路线对比

| 路线 | 适用底盘 | 优缺点与说明 |
|---|---|---|
| **路线 A：直读日版中文镜像**（本项目终版采用） | 日版 `SLPS_012.30` / `.31` 汉化盘（需先从 `.pbp` 解包并转 `.chd`） | 日版原生支持 12×12 双字节字模，若汉化组未挪动 5 张静态表即可直接挂载显示中文；缺憾是 CG 内嵌字幕仍保留日版状态且 `pe_lang` 不参与 |
| **路线 B：上游 `pe_lang` CJK v2 `.pelang` 语言包** | 原版美版 `SLUS_006.62` / `.68` | 复用美版字库 250..440 空闲槽位（`F1 C5 hi lo` 索引最多 57,600 字），不改光盘镜像；适合拥有美版盘且希望制作**合规原创**语言包的贡献者 |

## 3. 内置双面板中文化实现（终版状态）

`parasite-eve-pc` 有两套独立原生 UI 面板，终版补丁已全部接通中文显示与共用外部词表 [`i18n/ui_zh.tsv`](../i18n/ui_zh.tsv)（1,536 条）：

1. **Escape 设置菜单**（`src/main/boot/settings_overlay.h`）：
   - 补齐 UTF-8 码点解码（替换原单字节遍历）。
   - 保留内置 `ibm_plex_sans` 处理拉丁/按键字符，缺字时按码点回退到外部 `fonts/ui_cjk.ttf`（>12px）与 `fonts/ui_pixel.ttf`（≤12px 点阵）。
   - 参考实现片段见 [`tools/c_snippets/utf8_cjk_fallback_example.h`](../tools/c_snippets/utf8_cjk_fallback_example.h)。
2. **F1 模组面板**（`mods/host/ui/pe_ui_raster.c`、`pe_mod_panel.c`）：
   - 上游已含 `pe_utf8_next()` 与 `pe_l10n_ui()` 接口；本补丁接入双字体回退、运行时加载 `ui_zh.tsv`、中文按字换行以及 `pe_fmt()` 动态格式串翻译（277 处调用，通过 [`tools/use_pe_fmt.py`](../tools/use_pe_fmt.py) 批量接入）。

## 4. 相对路径便携模式设计

只要程序同级存在空文件 `portable.txt`（或传入 `--portable`），配置与记忆卡会自动写入 `userdata/`：

```toml
[discs]
disc1 = "discs/disc1.chd"
disc2 = "discs/disc2.chd"
```

上游 `0.17.3` / `0.18` 桌面端尚未按 `SDL_GetBasePath()` 解析非绝对光盘路径。本项目补丁新增 `Host_ExecutableDir()` / `Host_DataPath()` / `Host_PortablePath()`：读取时以可执行文件目录为基准解析相对路径，保存时若文件位于程序目录下则保留为相对路径，确保便携文件夹在任意工作目录启动或整体移动改名后仍可正常运行。
