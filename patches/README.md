# 补丁包说明（`patches/`）

**简体中文** | [English](README.en.md)

本目录存放相对于 [`khasinski/parasite-eve-pc`](https://github.com/khasinski/parasite-eve-pc) **`v0.17.3`（提交 `f00b6f95f`）** 的纯文本源码补丁，不包含任何二进制资产（字体、PNG 图标、`.ico`）或上游整仓副本。

## 文件清单

| 文件 | 基线与范围 | 规模 | 主要内容 |
|---|---|---|---|
| `pe1-pc-zh-0.17.3.patch` | `f00b6f95f` → PC 端改动 | 73 文件，`+1,140 / -391` | Windows UTF-8 文件 IO（`pe_utf8_file.h` / `pe_file_io.h`）、桌面便携相对路径解析/回写与本地 `hd/` 探测、Escape 设置面板 UTF-8 解码与双字体回退、F1 模组面板 `ui_zh.tsv` + `pe_fmt` 接入（277 处动态格式串）、Windows RC 资源挂接、启动署名卡片 |
| `pe1-android-zh-0.17.3.patch` | PC 补丁之上 → Android 端增量 | 12 文件，`+704 / -178` | Clang C11 `mount_images:` 空语句修复、APK 内 `AAsset_openFileDescriptor64` + `funopen` 免复制直读 CHD（+ `DeleteLocalRef` 修复）、日/美双存档前缀 `BISLPS-01230` / `BASLUS-00662`、入口镜像剔除 `.bin`、Android 首次启动默认 2× 内分辨率、顶部 5 键系统栏 + 横竖屏覆写 `setOrientationBis` + 11 元素虚拟手柄拖拽缩放编辑器、自适应图标 XML、本地工具链版本对齐（AGP 8.5.2 / SDK 34 / NDK 26.3 / CMake 3.31.6） |
| `pe1-windows-rc.in` | 独立参考 | 28 行 | Windows `.rc.in` 模板，提供 `RT_GROUP_ICON` 与 `VERSIONINFO` |

## 刻意排除项

- `fonts/ui_cjk.ttf`、`fonts/ui_pixel.ttf`：第三方字体文件，请用户自行准备并遵循对应字体许可。
- `packaging/windows/parasite-eve.ico`、`icon_master.png`、`android/app/src/main/res/mipmap-*/*.png`：含封面艺术或位图图标，需自行准备。
- `mods/pe_qol/pe_hidden_sparkles.c` 的 1 行未提交实验改动（移除 `PE_JAPAN` 判断）：尚未审计全部房间位掩码，未打入正式补丁。

## 应用步骤

```powershell
git clone https://github.com/khasinski/parasite-eve-pc.git
cd parasite-eve-pc
git checkout f00b6f95f

# 先检查再应用 PC 端补丁
git apply --check ../PE1-pc-chn-localization/patches/pe1-pc-zh-0.17.3.patch
git apply ../PE1-pc-chn-localization/patches/pe1-pc-zh-0.17.3.patch

# 如需构建 Android ARM64 版本，继续应用增量补丁
git apply --check ../PE1-pc-chn-localization/patches/pe1-android-zh-0.17.3.patch
git apply ../PE1-pc-chn-localization/patches/pe1-android-zh-0.17.3.patch
```

> [!WARNING]
> **注意上游协议边界：** 上游 `khasinski/parasite-eve-pc` 的 `LICENSE.md` 声明未选择开源协议，补丁文件仅用于个人学习和对照复现，受上游原始版权约束。若将改动提交回上游 `0.18` 或更新分支，请参考 [`docs/UPSTREAM_PR_PLAN.md`](../docs/UPSTREAM_PR_PLAN.md) 按主题拆分移植，切勿整份强推。
