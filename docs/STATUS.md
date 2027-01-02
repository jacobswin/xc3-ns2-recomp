# Development status · 项目进度

[v0.1.0](https://github.com/jacobswin/xc3-ns2-recomp/releases/tag/v0.1.0) · [Windows CI](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/53224932526) · [Next milestones](NEXT.md)

One tester reported smooth play on Windows 11 with an RTX 5080 using RC1. The final release keeps the same runtime and setup engine. Scores reflect engineering evidence across branches. They do not predict frame rates or story completion.

实机依据来自一次 RC1 测试，覆盖本机构建、进入游戏、菜单与游玩。正式版沿用同一运行时和安装引擎。未推断通关、所有 DLC、多显卡覆盖或实测帧率。着色器评分仅指安装和首个可玩场景。更新签名校验尚未完成签名实包验收，发布包本身未签名。跨目录增量升级仍在调研。

权重按 250 等效人日估算，尚未按实耗校准。每组内六项等权，按单项成熟度求平均，再按模块权重求和。未四舍五入的数值参与总分。0 表示未计分，可能缺少证据。提交链接指向评估快照，未开发或不完整的功能是后续工作。

| Score | Evidence / 依据 |
|---:|---|
|0|No credit / 暂无依据|
|10|Research / 调研|
|25|Partial implementation / 初步实现|
|50|Build or upstream run / 构建或上游运行记录|
|65|Targeted tests / 对应测试通过|
|80|Windows hardware / 实机通过|
|90|Multiple scenarios / 多场景验证|
|100|Acceptance and regression / 验收及回归通过|

Sources · [Architecture](ARCHITECTURE.md) · [Known issues](../TODO-XC3.md) · [Input and settings](SETTINGS.md) · [Source data](modules.psv)

## Native recompilation · 原生转译与运行时

24 d · 52.5% · [407e029](https://github.com/jacobswin/xc3-ns2-recomp/commit/407e029)

- ARM64 lift — 80%
- native linking — 80%
- NXRT services — 65%
- alias mapping — 65%
- thread tuning — 25%
- VRAM budgeting — 0%

## Core game and DLC · 核心游戏与 DLC

32 d · 39.2% · [407e029](https://github.com/jacobswin/xc3-ns2-recomp/commit/407e029)

- opening — 80%
- first battle — 50%
- menus — 80%
- DLC mounting — 25%
- full story — 0%
- Future Redeemed playthrough — 0%

## Graphics rendering · 图形渲染

30 d · 30.0% · [407e029](https://github.com/jacobswin/xc3-ns2-recomp/commit/407e029)

- NVN replay — 80%
- target scaling — 50%
- textures — 25%
- particles — 25%
- motion blur switch — 0%
- SMAA — 0%

## Shaders and pipelines · 着色器与管线

28 d · 39.2% · [407e029](https://github.com/jacobswin/xc3-ns2-recomp/commit/407e029)

- extraction — 80%
- SPIR-V translation — 80%
- live translation — 25%
- pipeline reuse — 50%
- asynchronous compilation — 0%
- cache recovery — 0%

## Upscaling and AA · 超分与抗锯齿

16 d · 29.2% · [358890a](https://github.com/jacobswin/xc3-ns2-recomp/commit/358890a)

- TAAU — 50%
- DLSS — 25%
- FSR3 — 25%
- model selector — 50%
- sharpening — 25%
- DLAA verification — 0%

## Frame generation · 帧生成与低延迟

14 d · 12.5% · [358890a](https://github.com/jacobswin/xc3-ns2-recomp/commit/358890a)

- DLSS FG — 25%
- FSR FG — 25%
- latency settings — 25%
- multi-frame generation — 0%
- HUD exclusion — 0%
- fallback tests — 0%

## Frame pacing · 帧率与游戏速度

12 d · 20.8% · [7fac0b9](https://github.com/jacobswin/xc3-ns2-recomp/commit/7fac0b9)

- 60 Hz — 50%
- dual clock — 25%
- cutscene cap — 25%
- VSync — 25%
- VRR pacing tests — 0%
- high-rate gameplay tests — 0%

## Ultrawide and HUD · 超宽屏与 HUD

12 d · 12.5% · [7fac0b9](https://github.com/jacobswin/xc3-ns2-recomp/commit/7fac0b9)

- output modes — 50%
- aspect controls — 25%
- Hor+ projection — 0%
- HUD anchors — 0%
- world markers — 0%
- cutscene borders — 0%

## HDR and color · HDR 与色彩

10 d · 27.5% · [6fffb95](https://github.com/jacobswin/xc3-ns2-recomp/commit/6fffb95)

- HDR math — 65%
- adapter matching — 25%
- HDR10 — 25%
- scRGB — 25%
- tone mapping — 25%
- monitor hot swap — 0%

## LOD and visuals · 远景与画质增强

10 d · 0.0% · [7fac0b9](https://github.com/jacobswin/xc3-ns2-recomp/commit/7fac0b9)

- terrain — 0%
- trees — 0%
- grass — 0%
- NPC range — 0%
- shadow quality — 0%
- distant geometry tests — 0%

## Controls and dynamic UI · 输入与动态界面

8 d · 45.0% · [407e029](https://github.com/jacobswin/xc3-ns2-recomp/commit/407e029)

- active pad selection — 65%
- live glyphs — 25%
- F1 diagrams — 50%
- launcher preview — 65%
- native help diagram — 0%
- remap verification — 65%

## Audio and languages · 音频与语言

8 d · 38.3% · [407e029](https://github.com/jacobswin/xc3-ns2-recomp/commit/407e029)

- movie playback — 50%
- surround — 25%
- language selection — 65%
- subtitles — 25%
- separate mixers — 0%
- complete Chinese launcher — 65%

## Save management · 存档管理

7 d · 47.5% · [4bb915e](https://github.com/jacobswin/xc3-ns2-recomp/commit/4bb915e)

- snapshot — 65%
- restoration — 65%
- import — 25%
- automatic backup — 65%
- rotation — 65%
- thumbnail checks — 0%

## Mods · 模组管理

7 d · 51.7% · [4bb915e](https://github.com/jacobswin/xc3-ns2-recomp/commit/4bb915e)

- RomFS — 25%
- code patches — 25%
- folder import — 65%
- toggles — 65%
- priority — 65%
- conflict detection — 65%

## Launcher · 启动器

6 d · 70.0% · [407e029](https://github.com/jacobswin/xc3-ns2-recomp/commit/407e029)

- setup UI — 80%
- configuration tabs — 65%
- INI editor — 65%
- save and play — 80%
- controller settings — 65%
- controller navigation — 65%

## Updates · 自动更新

6 d · 38.3% · [407e029](https://github.com/jacobswin/xc3-ns2-recomp/commit/407e029)

- GitHub checks — 65%
- release selection — 65%
- signature verification — 25%
- restart failure rollback — 65%
- runtime update — 0%
- incremental tools — 10%

## Performance tools · 性能监控

10 d · 19.2% · [4ea2acf](https://github.com/jacobswin/xc3-ns2-recomp/commit/4ea2acf)

- FPS overlay — 25%
- timings — 25%
- percentile metrics — 65%
- session replay — 0%
- map tour — 0%
- benchmarks — 0%

## Stability and CI · 稳定性与兼容性

10 d · 45.8% · [407e029](https://github.com/jacobswin/xc3-ns2-recomp/commit/407e029)

- source guard — 65%
- portable tests — 65%
- Windows workflow — 65%
- GPU matrix — 0%
- soak tests — 0%
- release acceptance — 80%
