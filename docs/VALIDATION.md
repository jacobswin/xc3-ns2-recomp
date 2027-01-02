# Development validation · 开发验证记录

[Development snapshot](https://github.com/jacobswin/xc3-ns2-recomp/tree/534c24118b563841d3f275665f358288cdbbd7a2) · [Windows CI](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/52935613949) · [Module scores](STATUS.md)

The development branch contains the launcher, controller and update changes. The checks below use only source, virtual devices and synthetic fixtures. Windows 11 gameplay, GPU performance and real controller behavior still need local verification. No game data, private keys, saves or translated game modules were used.

## Software Vulkan on Windows · Windows 软件图形测试

[Validation run on b1acae7](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/53227510138/job/164832569658) passed all 17 graphics groups with a pinned Lavapipe software Vulkan driver and the Khronos validation layer. This branch brings the same tests into the integrated launcher tree. CI checks the test inventory and requires every group. A physical GPU, display behavior, DLSS and frame generation still require separate hardware testing.

Windows 托管机原先缺少 Vulkan 环境。提供经过哈希验证的测试驱动后，还修正了异步截图读取时序、队列同步、悬停用例缺少实际面板，以及合成纹理与测试平台布局不一致的问题。图形用例全部纳入必检，保留集成分支的 XC3 附加内容测试。软件驱动只安装在一次性 CI 机器。以下旧快照保留当时的测试数字。

## Windows checks on 534c241 · 历史验证

| Check | Result |
|---|---|
| [Source guard and Python](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/52935613949/job/163888997954) | Clean tree and 48 tests passed. |
| [Launcher](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/52935613949/job/163888997502) | Frontend, MSVC controller selection and PowerShell update tests passed. All 54 Rust tests passed with no filters, including missing interpreter and locked file recovery. |
| [P0 and required runtime groups](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/52935613949/job/163888997816) | All 75 P0 cases passed with no skips. All 129 other required groups passed, including virtual controllers, wheel timing, six F1 categories and two XC3 add-on listing cases using empty directories. |
| Non-blocking runtime groups | 1 of 23 passed (launcher_bindings_edit). **22 groups still failed**, down from 27 on bc6349c. |
| [Windows x64 diagnostic build](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/52935613949/job/163890801494) | The native job packages the generic runtime and launcher. See the run for the build status and short-lived artifact. |

The public release check no longer requires GitHub CLI or an account. A live check returned no stable release. Tests cover the empty channel, HTTP errors, changed selections, cancellation, a corrupt download and rollback. Real signed installation remains unverified. Only the **GitHub checks** score rises from 25 to 65 under the [scoring rules](STATUS.md). The estimated update module score rises to 36.7% and the weighted project score to 27.9%.

本轮把 7 个恢复通过的组移入必检，并新增独立的 XC3 附加内容索引组。手柄测试使用 SDL 虚拟设备，F1 测试模拟肩键切换六个页面。它们不证明真实手柄、原生说明页图示或实机游戏已通过。自动更新仅检查公开正式版，下载与重启需要用户确认。真实签名安装、运行时和工具更新仍未验收。

**剩余 22 组失败**　17 个图形组的日志出现 `vulkan-1.dll` 缺失，另有 2 个纹理组报告测试构建关闭 ASTC 转码。这些日志不能排除其他问题。其余 3 组需要继续排查。

- `gfx_nvn_device` 的 NVN API 次版本断言与模块配置不一致。
- `play_config` 有 28 个用例失败，涉及旧动作名、默认键位、配置迁移和序列化等。
- `svc_misc` 有 1 个用例仍要求旧标题过滤索引 98。该断言保留。XC3 的新测试分别检查目录扫描和清单，验证只列出完整的匹配项。尚未测试真实 DLC 挂载。

## Cloud checks · 源码检查

| Suite | Passed | Evidence |
|---|---:|---|
| Python | 48 | Incremental setup, stale shader markers, DLL cleanup, frame statistics, archive boundary |
| C++ | 63 | HDR math 14, paced audio 6, gamepad mapping 32, orientation 8, settings hints 3 |
| Rust | 30 | Portable launcher logic, backup retention, priority and path conflicts, manifest cache |
| Node | 5 | Language keys and substitutions, controller identity, hotplug, input preview |
| **Total** | **146** | **No skipped tests in these four suites** |

Additional checks passed separately. The custom input executable exercises 16 SDL and raw sources, held keys and overrides. Chromium tested the Vite build with simulated Tauri calls, including failed and successful language saves and a controller connection and disconnection. PowerShell 7 on Linux tested release selection, executable headers and simulated restart failures. The Windows GNU target passed Rust type checking. The Cloud tests do not exercise real Authenticode validation, Windows linking or physical devices.

本轮复现并修正了两项沿用旧面键默认布局的测试。启动器可写入 16 个物理位置的重映射。显示设备可能受 Steam Input 或其他虚拟手柄影响。启动器预览和 F1 示意图不能证明游戏内原生说明页已替换。简体中文已内置，后端诊断仍可能显示英文。自动备份开启后保留最近 5 份，手动备份、导入和恢复前快照不自动清理。冲突扫描仅检查已启用且无需重新构建的 RomFS 同路径文件，不解析归档内部记录或代码补丁。

To reproduce on Linux, use a clean checkout of the source snapshot and run these commands. The last check needs Python Playwright and Chromium.

```bash
bash tools/cloud/bootstrap.sh
bash tools/cloud/check.sh
npm --prefix launcher run build
python tools/cloud/launcher_smoke.py
```

## Windows CI history · Windows 构建记录

- [First run](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/52875499208) exposed a CMake escape error on Windows. The CMake entry point now normalizes the workspace path.
- [Second run](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/52875761653) passed Python, the MSVC controller executable, the launcher and four P0 groups (31 memory, 26 service memory, 14 HDR, 4 display). One of 121 other required groups failed. The paced audio test assumed that a 50 ms sleep always returned on time.
- The paced queue now has a deterministic test clock. Production keeps the monotonic host clock. All six audio cases passed 100 consecutive Cloud runs. One of those cases covers the invalid-open state. The older workflow on bc6349c filtered two launcher migration cases. Both now run on the development branch.

### Required and non-blocking checks on bc6349c

| Windows 2022 runner | Result |
|---|---|
| Python | 48 passed, source guard clean |
| Launcher | Frontend, MSVC pad selector and PowerShell update checks passed. Rust 52 passed, 2 filtered out. |
| P0 | 31 memory, 26 service memory, 14 HDR, 4 display passed. No skips. |
| Other required runtime groups | 121 of 121 passed, including svc_audio_paced and play_pad. |
| Known issues, reported separately | 3 of 30 passed. **27 failed**. See [runtime log](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/52877785287/job/163698777322). |

Windows 上 27 个非阻断组仍然失败，包括 svc_misc、play_config、play_engine、play_pad_live、play_ui、launcher_bindings_edit、launcher_tweaks 与 20 个 gfx 组。缺少真实 GPU 和 CI 测试配置关闭 ASTC 转码可能影响部分图形测试，未逐项确定原因。服务、按键、界面等失败不能由图形硬件缺失一概解释。工作流通过不代表这些问题已解决。

### Earlier Windows x64 diagnostic build · 历史诊断构建 bc6349c

[GitHub Actions artifact](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/52877785287/artifacts/18295755295) · [Build log](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/52877785287/job/163704484608)

The native job linked the generic runtime DLL and the Tauri launcher from source. The downloaded archive passed CRC, SHA-256, source revision and exact file-list checks. The DLL and EXE are Windows x64 PE32+ files. The package includes the import library, 19 notices, SOURCE.txt and SHA256SUMS. It contains no game, translated modules, setup payload or FFmpeg acceleration. Artifact retention is seven days, through 2027-01-07 01:46 UTC. Rebuild using the pinned source when the link expires.

| Archive | SHA-256 |
|---|---|
| GitHub outer ZIP | `996955138289cfdf806cadf1a6c9137306617dfd3c804aa28f13bca2fbf72138` |
| Inner p0-x64.zip | `844d7dcefe38c3d09d4379816a9a329ec7e8f35055aef4063067dc8d2df0e2bb` |

已核对解压后的 23 条哈希、版本来源和文件清单。该诊断构建不提供完整安装功能，不能作为正式发行版或签名更新包使用。下载后请解压到新目录，首次打开启动器前在其旁创建空文件 `xc3-isolated.flag`。

## Windows 11 x64 · 隔离验收

在 Windows 11 和 RTX 5080 上使用 PowerShell 7.4+。先确认 [工具链和本地包依赖](https://github.com/jacobswin/xc3-ns2-recomp/blob/534c241/docs/P0-VALIDATION.md)。使用全新的本地目录，禁止指向现有安装。仅在本机使用合法自有文件，保留全部原始日志在本机。

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$lab = "F:\XC3-Validation-$([guid]::NewGuid().ToString('N').Substring(0,8))"
New-Item -ItemType Directory -Path $lab | Out-Null
$src = Join-Path $lab src
$run = Join-Path $lab run
git clone --branch feature/windows-validation https://github.com/jacobswin/xc3-ns2-recomp.git $src
Set-Location $src
git switch --detach 534c24118b563841d3f275665f358288cdbbd7a2
pwsh -NoProfile -File tools\ci\test-launcher-update.ps1
npm --prefix launcher ci
npm --prefix launcher test
```

在同一个终端继续 [P0 验收指南](https://github.com/jacobswin/xc3-ns2-recomp/blob/534c241/docs/P0-VALIDATION.md) 的第二个 PowerShell 代码块，从 `Set-Location $src` 开始。跳过旧分支的 bundle 导入。先执行原生测试和构建，检查 `native.log`。完整本地包依次检查 `package.log`、`xc3-isolated.flag`、`setup/status.json`、`build/install-manifest.json`、运行日志和两次冷启动。按指南检查 PR81 内存别名、PR83 F1 持久化和 PR84 HDR 适配器。诊断压缩包不能代替完整本地包。

| Area | Windows checks still required |
|---|---|
| Launcher | Switch UI language while editing, restart, check unrelated INI comments and F1 changes. Test a clean install with no controls.ini. |
| Controllers | DualSense, Edge, DS4, Xbox and Switch. Test USB, Bluetooth, hotplug, two devices and virtual input. Check remaps, held buttons, HUD, battle prompts and native help separately. |
| Updates | On an isolated signed test install, reject wrong publisher and wrong product, check successful restart and recovery after startup failure. No public release. |
| Saves and mods | Use disposable data. Check six automatic saves, manual and imported snapshots, restoration and overlapping files after priority changes. |
| Graphics | Compare SDR/HDR, window modes, wide aspect ratios, frame generation off/on, VRR and low latency on the same scene. Record driver and actual swapchain mode. |

## Frame times · 帧时间

Use one local PresentMon v1-style CSV per configuration, filtered to one process and swap chain. Use identical routes and capture lengths. Run from the source directory after recording the CSV. Only aggregate numbers are printed.

```powershell
python tools\perf\frame_report.py "$lab\frames.csv" --metric present --target 60
python tools\perf\frame_report.py "$lab\frames.csv" --metric display --target 120
```

前者读取 MsBetweenPresents，后者读取 MsBetweenDisplayChange。按实际帧率目标调整参数。报告使用最近秩法计算 P50、P95、P99，并记录超过两倍目标帧间隔的次数。显示帧率不代表游戏逻辑帧率。所有 Windows 实测项目完成前不发布正式版。
