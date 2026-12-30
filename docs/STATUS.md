# Project status · 项目功能进度

This snapshot uses the implementation and upstream observations documented in [the baseline](https://github.com/jacobswin/xc3-ns2-recomp/tree/7fac0b97571aa35a7ed76e72290a4c076c163a1e). Each row lists five milestones. A documented implementation counts for a feature, while a gameplay or performance outcome requires an observed result. Unverified outcomes receive no credit. No Cloud test or P0 task contributes points.

五个模块各占 20%，每组五项等权。功能项按已有实现计，运行效果按已有观察记录计。待确认项暂不计入，未计入不代表功能缺失。分母是本页选定的功能清单，不能推算剩余工时、剧情通关比例或 Windows 实机稳定性。上游记录尚未在本分支独立复测。

| Area / 模块 | Documented / 已有证据 | Open or unverified / 尚有缺口或待核实 |
| --- | --- | --- |
| [Core game / 核心游戏](../TODO-XC3.md) · 3/5 | Boot, opening cinematics with subtitles, first battle / 启动、带字幕开场、初战 | Save and reload, full story playthrough / 存读档闭环、主线通关 |
| [Build & launcher / 构建与启动器](ARCHITECTURE.md) · 4/5 | Local package setup, ARM64 lifting, native linking, launcher orchestration / 本地配置、静态转译、原生链接、启动器编排 | [Self-host pinned compiler dependency](../TODO-XC3.md) / 本项目托管固定版本转译器依赖 |
| [Graphics / 图形渲染](ARCHITECTURE.md) · 3/5 | NVN Replay on Vulkan, offline SPIR-V generation, runtime shader collection / Vulkan 回放、离线着色器翻译、运行时收集 | [First-visit shader completeness and cinematic effect fidelity](COMPATIBILITY.md) / 新区域首次渲染完整性、过场特效正确性 |
| [Performance / 性能优化](../TODO-XC3.md) · 2/5 | Pipeline key reuse, reduced internal resolution / 管线记录复用、降低内部渲染分辨率 | Nonblocking pipeline creation, sustained late-game frame pacing, validated frame generation / 无阻塞管线创建、后期帧时间稳定性、帧生成实测 |
| [Player features / 玩家功能](SETTINGS.md) · 3/5 | Keyboard controls, gamepad controls, F1 options / 键盘、手柄、F1 设置 | [Save thumbnails](../TODO-XC3.md), HDR switching on real hardware / 存档缩略图、实机 HDR 切换 |

**Overall / 合计** = (3 + 4 + 3 + 2 + 3) / 25 = 60%.

The [shader extraction estimate](ARCHITECTURE.md) concerns file-backed programs only. It does not measure graphics completion. Keep the checklist, both READMEs and the SVG bars in sync when evidence changes.

着色器文件提取比例不能代表整体图形完成度。新增证据时同步更新本清单、双语首页和进度图。
