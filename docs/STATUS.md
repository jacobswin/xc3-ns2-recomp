# P0 validation · P0 验收记录

Snapshot of the local P0 branch at `6fffb95`. Each of the ten checks below contributes 10 percentage points. Five have evidence, so overall progress is 50%. Pending checks include untested work. This metric measures validation coverage only.

本地 P0 分支 `6fffb95` 的验收快照。每项验收占 10%，每组两项，共完成 5/10。未验证项暂不计分。此比例仅记录验收进度，无法推算游戏完成度、帧率或兼容性。

| Area / 项目 | Check 1 / 第一项 | Check 2 / 第二项 |
| --- | --- | --- |
| Cloud | ✅ 75 tests passed / 41 Python + 14 C++ HDR + 20 Rust 通过 | ✅ Vite production build / 前端生产构建 |
| Memory / 内存 | ✅ PR81 alias release review / 别名释放代码复核 | ⏳ Windows map, release and remap / 实机映射、释放与重映射 |
| Settings / 设置 | ✅ PR83 configuration preservation review / 配置保留逻辑复核 | ⏳ Restart with saved F1 options / 重启验证 F1 设置 |
| HDR | ✅ PR84 portable adapter tests / 适配器逻辑测试 | ⏳ Windows HDR and SDR fallback / 实机 HDR 与 SDR 回退 |
| Windows | ⏳ Native runtime and launcher build / 原生运行时与启动器构建 | ⏳ Local setup, translation, linking and launch / 本地配置、转译、链接与启动 |

Update both READMEs and their progress graphics with this checklist when new evidence is available. Keep private logs and game-derived files local.

获得新证据后同步更新本表、双语首页及进度图。私人日志及游戏衍生文件仅保存在本机。
