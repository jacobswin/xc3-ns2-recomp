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

<p align="center"><img src="https://raw.githubusercontent.com/mamcjr/Swap2-Native/fb6be3b7c3ad93ed5610daf74d909eb4788ced18/docs/images/xenoblade-chronicles-3.jpg" width="640" alt="异度神剑 3 英文战斗界面参考图"></p>

<p align="center"><img src="docs/assets/progress-zh.svg" width="420" alt="34.0% · 开发进度"></p>

> [!IMPORTANT]
> **仓库不包含游戏文件。** 请使用本人合法购买并自行转储的未加密游戏。启动器直接读取明文 `.nup` 容器，不提供解密功能。游戏文件、密钥、生成的代码和游戏程序、着色器缓存及存档只留在本机，禁止上传至问题报告、GitHub 或 Cloud。

> [!TIP]
> **[下载 0.1.0 · Windows x64](https://github.com/jacobswin/xc3-ns2-recomp/releases/tag/v0.1.0)** · 在 Assets 选择 `XC3-Recomp-0.1.0-Windows-x64.zip`，校验后完整解压到新目录，运行 `xc3-launcher.exe`。保留旧安装与存档。

## 功能

- **编译** · nxrecomp 将 ARM64 NSO 模块转译为 C++，Zig 在本机编译并链接生成 `xc3_boot.exe`。
- **运行时** · `xc3_rt.dll` 通过 NXRT 提供输入、文件和音频服务。图形层将 NVN 指令映射到 Vulkan 1.3，使用本地翻译的 SPIR-V 着色器。
- **启动器** · 负责配置与启动。可在 [F1 设置](docs/SETTINGS.md)中调整渲染选项，包括兼容显示器的 HDR 设置。

## 快速开始

**玩家** · 先查看[硬件兼容性](docs/COMPATIBILITY.md)和[设置指南](https://github.com/jacobswin/xc3-ns2-recomp/blob/v0.1.0/docs/WINDOWS-PORTABLE.md)。请仅信任[本仓库发布页](https://github.com/jacobswin/xc3-ns2-recomp/releases)提供的软件包。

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
| --- | ---: | :---: |
| 原生转译与运行时 | 9.6% | ![52.5%](docs/assets/module-01.svg) |
| 核心游戏与 DLC | 12.8% | ![39.2%](docs/assets/module-02.svg) |
| 图形渲染 | 12.0% | ![30.0%](docs/assets/module-03.svg) |
| 着色器与管线 | 11.2% | ![39.2%](docs/assets/module-04.svg) |
| 超分与抗锯齿 | 6.4% | ![29.2%](docs/assets/module-05.svg) |
| 帧生成与低延迟 | 5.6% | ![12.5%](docs/assets/module-06.svg) |
| 帧率与游戏速度 | 4.8% | ![20.8%](docs/assets/module-07.svg) |
| 超宽屏与 HUD | 4.8% | ![12.5%](docs/assets/module-08.svg) |
| HDR 与色彩 | 4.0% | ![27.5%](docs/assets/module-09.svg) |
| 远景与画质增强 | 4.0% | ![0.0%](docs/assets/module-10.svg) |
| 输入与动态界面 | 3.2% | ![45.0%](docs/assets/module-11.svg) |
| 音频与语言 | 3.2% | ![38.3%](docs/assets/module-12.svg) |
| 存档管理 | 2.8% | ![47.5%](docs/assets/module-13.svg) |
| 模组管理 | 2.8% | ![51.7%](docs/assets/module-14.svg) |
| 启动器 | 2.4% | ![70.0%](docs/assets/module-15.svg) |
| 自动更新 | 2.4% | ![38.3%](docs/assets/module-16.svg) |
| 性能监控 | 4.0% | ![19.2%](docs/assets/module-17.svg) |
| 稳定性与兼容性 | 4.0% | ![45.8%](docs/assets/module-18.svg) |

[评分与依据](docs/STATUS.md) · v0.1.0 · 含开发分支及一份 Windows 实机游玩反馈。

Windows 11 与 RTX 5080 上已有 RC1 流畅游玩的反馈。正式版沿用相同的运行时。其他硬件、全流程和扩展剧情仍需验证。

**[后续开发](docs/NEXT.md)** · 增量升级、问题报告、独立确认键和手柄图示。

## 常见问题

**能直接下载游戏吗？**

项目仅提供工具和运行时。游戏程序和着色器缓存由你在本地生成。

**遇到问题怎么反馈？**

先看[故障排查](docs/TROUBLESHOOTING.md)。提交问题时请注明提交号、显卡、驱动和复现步骤，删除日志片段里的私人路径和游戏数据。

## 技术架构

<img src="docs/assets/pipeline.svg" width="100%" alt="本地编译与渲染流程">

## 文档导航
[架构详解](docs/ARCHITECTURE.md) · [故障排查](docs/TROUBLESHOOTING.md) · [媒体](docs/MEDIA.md) · [模组](docs/MODS.md) · [运行约束](docs/INVARIANTS.md) · [版本记录](https://github.com/jacobswin/xc3-ns2-recomp/releases) · [反馈问题](https://github.com/jacobswin/xc3-ns2-recomp/issues)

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

**游戏数据与权利归属**　请仅在当地法律允许的范围内使用自己合法取得并自行转储的未加密副本。本项目不提供游戏包、密钥或解密服务。请勿上传或再分发转译生成的游戏代码、链接后的游戏程序、转译后的着色器及其他游戏数据。存档和完整日志仅保留在本机。截图仅作游戏展示，相关权利归各自权利人所有。项目的非商业性质不改变代码的 GPL 许可条款。

权利人可[指出具体页面或文件](https://github.com/jacobswin/xc3-ns2-recomp/issues/new?template=rights.yml)，也可使用 [GitHub 版权投诉流程](https://docs.github.com/en/site-policy/content-removal-policies/dmca-takedown-policy)。公开反馈仅需提供链接和简短说明，请勿填写私人联系方式。
