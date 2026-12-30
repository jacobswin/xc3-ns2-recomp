<p align="center"><img src="docs/assets/banner.jpg" alt="XC3 · Xenoblade Chronicles 3 — Native PC Recompilation" width="640"></p>

<p align="center">
  <a href="#快速开始"><b>快速开始</b></a> ·
  <a href="#当前进度">当前进度</a> ·
  <a href="docs/COMPATIBILITY.md">兼容性</a> ·
  <a href="#常见问题">常见问题</a> ·
  <a href="https://github.com/jacobswin/xc3-ns2-recomp/issues">反馈问题</a> ·
  <a href="README.md">English</a>
</p>

**XC3 Recomp** 是开发中的《异度神剑 3 Nintendo Switch 2 Edition》**v3.0.0** 静态转译项目。启动器使用你自己的游戏副本，在本机生成 Windows x64 原生程序。

<p align="center">
  <a href="https://github.com/Danrus1100/xb3-ru-ai-translate/blob/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_1.jpg"><img src="https://raw.githubusercontent.com/Danrus1100/xb3-ru-ai-translate/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_1.jpg" width="24%" alt="标题"></a>
  <a href="https://github.com/Danrus1100/xb3-ru-ai-translate/blob/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_4.jpg"><img src="https://raw.githubusercontent.com/Danrus1100/xb3-ru-ai-translate/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_4.jpg" width="24%" alt="野外"></a>
  <a href="https://github.com/Danrus1100/xb3-ru-ai-translate/blob/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_3.jpg"><img src="https://raw.githubusercontent.com/Danrus1100/xb3-ru-ai-translate/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_3.jpg" width="24%" alt="队伍菜单"></a>
  <a href="https://github.com/Danrus1100/xb3-ru-ai-translate/blob/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_5.jpg"><img src="https://raw.githubusercontent.com/Danrus1100/xb3-ru-ai-translate/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_5.jpg" width="24%" alt="过场"></a>
</p>
<p align="center"><sub>截图来源为 <a href="https://github.com/Danrus1100/xb3-ru-ai-translate/tree/72533b04ca074a66cead8dc5f07c834c6032b44f">Danrus1100 / xb3-ru-ai-translate</a>（俄语汉化版），非本项目运行画面。 © Nintendo / MONOLITHSOFT</sub></p>

<p align="center"><img src="docs/assets/progress-zh.svg" width="420" alt="项目功能里程碑覆盖率 60%"></p>

> [!IMPORTANT]
> **仓库不包含游戏文件。** 请使用本人合法购买并自行转储的未加密游戏。启动器直接读取明文 `.nup` 容器，不提供解密功能。游戏文件、密钥、生成的代码和游戏程序、着色器缓存及存档只留在本机，禁止上传至问题报告、GitHub 或 Cloud。

> [!WARNING]
> 本分支尚无通过验收的发行版。Windows 上的安装、渲染与实际游玩仍需验证。

## 功能

- **编译** · nxrecomp 将 ARM64 NSO 模块转译为 C++，Zig 在本机编译并链接生成 `xc3_boot.exe`。
- **运行时** · `xc3_rt.dll` 通过 NXRT 提供输入、文件和音频服务。图形层将 NVN 指令映射到 Vulkan 1.3，使用本地翻译的 SPIR-V 着色器。
- **启动器** · 负责配置与启动。可在 [F1 设置](docs/SETTINGS.md)中调整渲染选项，包括兼容显示器的 HDR 设置。

## 快速开始

**玩家** · 先查看[硬件兼容性](docs/COMPATIBILITY.md)和[设置指南](docs/QUICKSTART.md)。请仅信任[本仓库发布页](https://github.com/jacobswin/xc3-ns2-recomp/releases)提供的软件包。

**开发者** · 准备 Windows 10/11 x64、支持 Vulkan 1.3 的显卡、至少 16 GB 内存和约 60 GB 可用空间。按[工具链指南](docs/ENVIRONMENT.md)和[构建说明](docs/BUILD.md)配置环境。

<details>
<summary>软件包编号与 PowerShell 7 命令</summary>

程序 `040074F013262001` · 必需数据 `010074F013263009` (~27 GB) · DLC `010074F013263001`–`4` (~5 GB)

```powershell
.\tools\setup\doctor.ps1
.\tools\build\build-release.ps1
```

</details>

## 当前进度

| 项目模块 | 权重 | 功能进度 |
| --- | :---: | :---: |
| 核心游戏 | 20% | ![60%](docs/assets/60pct.svg) |
| 构建与启动器 | 20% | ![80%](docs/assets/80pct.svg) |
| 图形渲染 | 20% | ![60%](docs/assets/60pct.svg) |
| 性能优化 | 20% | ![40%](docs/assets/40pct.svg) |
| 玩家功能 | 20% | ![60%](docs/assets/60pct.svg) |

五个模块合计[达成 15/25 项功能里程碑](docs/STATUS.md)。尚无完整通关记录。

Cloud 检查覆盖 Python、C++ HDR 逻辑、Rust 和启动器前端。上游曾报告可进入开场，目标为 60 fps。本分支仍需完成 Windows 全流程构建与实际游玩测试。

**P0** · 在 Windows 上验证内存别名映射、重启后 F1 设置保留及 HDR 适配器选择。发布前完整测试从配置到首次启动的流程。

**后续** · 在可复现的场景中测量帧时间和画质，通过[开发路线图](TODO-XC3.md)跟踪兼容性与维护工作。

## 常见问题

**能直接下载游戏吗？**

项目仅提供工具和运行时。游戏程序和着色器缓存由你在本地生成。

**遇到问题怎么反馈？**

先看[故障排查](docs/TROUBLESHOOTING.md)。提交问题时请注明提交号、显卡、驱动和复现步骤，删除日志片段里的私人路径和游戏数据。

## 技术架构

<img src="docs/assets/pipeline.svg" width="100%" alt="本地编译与渲染流程">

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
