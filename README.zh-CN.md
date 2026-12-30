<div align="center">

[English](README.md) · **简体中文**

<img src="docs/assets/horizon.jpg" width="100%" alt="晨光穿过双峰，红蓝光轨交汇于云海之上">

<img src="launcher/icon/icon.png" width="60" alt="XC3">

# Xenoblade Chronicles 3 · Nintendo Switch 2 Edition

**将 ARM64 程序提前编译为 Windows 原生程序。**

![Windows x64](https://img.shields.io/badge/Windows-x64-176798?style=flat-square)
![Vulkan](https://img.shields.io/badge/Vulkan-1.3-b22449?style=flat-square)
![ARM64](https://img.shields.io/badge/ARM64-Static_Recompilation-17556b?style=flat-square)
[![GPL](https://img.shields.io/badge/License-GPL--3.0--or--later-405471?style=flat-square)](LICENSE)

[快速开始](#快速开始) · [技术架构](#技术架构) · [开发路线](#开发路线) · [兼容性](docs/COMPATIBILITY.md)

</div>

这个独立维护的分支面向 **Nintendo Switch 2 版 v3.0.0**。启动器在你的电脑上读取自备的游戏转储，生成原生可执行文件。运行时负责系统服务和 Vulkan 渲染。

> **P0 · 等待 Windows 实机验收**
> 本地 Cloud 检查覆盖 Python、C++ HDR 逻辑、Rust 和启动器前端。上游曾报告可进入开场，目标为 60 fps。本分支仍需完成 Windows 全流程构建与实际游玩测试。

## 快速开始

**玩家** · 先查看[硬件兼容性](docs/COMPATIBILITY.md)和[设置指南](docs/QUICKSTART.md)。本分支尚无通过验收的发行版。请仅信任[本仓库发布页](https://github.com/jacobswin/xc3-ns2-recomp/releases)提供的软件包。

**开发者** · 准备 Windows 10/11 x64、支持 Vulkan 1.3 的显卡、至少 16 GB 内存和约 60 GB 可用空间。按[工具链指南](docs/ENVIRONMENT.md)和[构建说明](docs/BUILD.md)配置环境。

请使用本人合法购买并自行转储的未加密游戏。启动器直接读取明文 `.nup` 容器，不提供解密功能。游戏文件、密钥、生成的代码和游戏程序、着色器缓存及存档只留在本机，禁止上传至问题报告、GitHub 或 Cloud。

<details>
<summary>软件包编号与 PowerShell 7 命令</summary>

程序 `040074F013262001` · 必需数据 `010074F013263009` (~27 GB) · DLC `010074F013263001`–`4` (~5 GB)

```powershell
.\tools\setup\doctor.ps1
.\tools\build\build-release.ps1
```

</details>

## 技术架构

![本地编译与渲染流程](docs/assets/pipeline.svg)

- **编译** · nxrecomp 将 ARM64 NSO 模块转译为 C++，Zig 在本机编译并链接生成 `xc3_boot.exe`。
- **运行时** · `xc3_rt.dll` 通过 NXRT 提供输入、文件和音频服务。图形层将 NVN 指令映射到 Vulkan 1.3，使用本地翻译的 SPIR-V 着色器。
- **启动器** · 负责配置与启动。可在 [F1 设置](docs/SETTINGS.md)中调整渲染选项，包括兼容显示器的 HDR 设置。

## 开发路线

**P0** · 在 Windows 上验证内存别名映射、重启后 F1 设置保留及 HDR 适配器选择。发布前完整测试从配置到首次启动的流程。

**后续** · 在可复现的场景中测量帧时间和画质，通过[开发路线图](TODO-XC3.md)跟踪兼容性与维护工作。

## 文档导航
[架构详解](docs/ARCHITECTURE.md) · [故障排查](docs/TROUBLESHOOTING.md) · [媒体](docs/MEDIA.md) · [模组](docs/MODS.md) · [运行约束](docs/INVARIANTS.md) · [版本记录](docs/RELEASE-NOTES.md) · [反馈问题](https://github.com/jacobswin/xc3-ns2-recomp/issues)

## 致谢与法律声明

本分支基于 [eyeshield117](https://github.com/eyeshield117) 和上游贡献者的工作。

* **[weile10000/xc2-ns2-recomp](https://github.com/weile10000/xc2-ns2-recomp)** (GPL-3.0-or-later) — 源自 XC2 静态转译项目，经由异度神剑决定版移植，沿用其启动器、配置、打包、运行时集成与工具链。
* **[drakolordx7/nxrecomp](https://github.com/drakolordx7/nxrecomp)** — ARM64 到 C++ 静态转译器。
* **`Goldoire/fefw-recomp`** — 原仓库已下线，提供基础运行时、NVN 回放与着色器管线。 [`third_party/fefw-recomp/`](third_party/fefw-recomp/MODIFICATIONS.md)
* **[capibawa/nxnative](https://github.com/capibawa/nxnative/tree/xc2-ns2-profile)** (`xc2-ns2-profile` branch) — 启动参数、媒体处理与 Opus 高层模拟。 [LICENSE.nxnative.MIT](LICENSE.nxnative.MIT)
* **[AksharDP/xc2-recomp](https://github.com/AksharDP/xc2-recomp)** 与 **[zortos293/Lichii](https://github.com/zortos293/Lichii)** — 地址和引用分析。
* **[KazimeirzOdnowiciel](https://github.com/KazimeirzOdnowiciel)** — 贡献补丁、粒子与流输出修复、HDR、实时着色器翻译、管线跳过、FSR/DLSS 接入、帧生成选择、安装及语言修复。
* **[oakosb/xc3-ns2-recomp](https://github.com/oakosb/xc3-ns2-recomp)** — 贡献着色器提取、SM86 SURED 翻译、按键提示及纹理补丁。 [`MODIFICATIONS.md`](third_party/fefw-recomp/MODIFICATIONS.md)
* **[metrist38/fefw-recomp](https://github.com/metrist38/fefw-recomp)** — 同源运行时项目，供修复对照。
* **[Cybermoon14/xc3-ns2-recomp](https://github.com/Cybermoon14/xc3-ns2-recomp)** 与 **[Duck912/xcde-ns2-recomp](https://github.com/Duck912/xcde-ns2-recomp)** — 独立转译项目，供参考与交叉验证。
* **[Ivanprestef2/Monado-Reborn9](https://github.com/Ivanprestef2/Monado-Reborn9)** — 相关项目。
* **Ryujinx** (MIT) — Maxwell 着色器翻译器。
* **第三方库** — 依赖库及许可。 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

项目代码采用 [GPL-3.0-or-later](LICENSE)，第三方依赖保留各自许可。许可不授予任何游戏代码或素材权利，转译产物的权利归原权利人所有。

本项目由爱好者独立维护，非商业用途，与任天堂及 MONOLITH SOFT 无关联，未获其赞助或背书。Xenoblade Chronicles、Xenoblade Chronicles 3、Nintendo Switch 和 Nintendo Switch 2 均为任天堂商标。必须拥有游戏并自行转储。
