# P0 验证记录与 Windows 11 x64 验收

**状态为 Cloud 源码检查通过，Windows 原生构建和 RTX 5080 实机验收待做。禁止据此发布正式版或合并到稳定分支。** 本轮没有推送、创建 PR、触发远端 Actions 或接触本地游戏目录。

## 复现依据

Cloud 初始检出为空，未发现预装缓存。按 origin 的 cloud/dev 恢复并核对 HEAD 后，在干净工作树运行 `bash tools/cloud/bootstrap.sh` 和 `bash tools/cloud/check.sh`，再从 cloud/dev 创建 dev/p0-validation。基线和下表的代码快照均通过，原始 main、upstream-sync 和 candidate/p0 未移动。

| Git 快照 | Python | C++ HDR 用例 | Rust | Vite | 已跟踪文件检查 |
|---|---:|---:|---:|---|---:|
| `e21378a4c6c7f987a99fa58a1b8d5e1e7d8814e0` | 33 | 12 | 6 | 通过 | 1728 |
| `a57d51f05182e91764bbcbc0bbf69b0f9184a077` | 41 | 14 | 20 | 通过 | 1739 |

合计由 51 增至 75，失败和跳过均为 0。C++ 用例由一个 CTest 组汇总。Rust 覆盖实际的 CPU、INI、settings、dump、setup 模块，不含完整 Tauri。工具为 Python 3.12.14、G++ 14.2、CMake 4.5.2、Rust 1.99.1、Node 24.22.3。安装阶段预取锁定依赖，检查阶段 Cargo 和 npm 离线运行。日志在 `.xc3-cloud/logs/check-<SHA>.log`。另通过 actionlint 1.7.9 和 Linux PowerShell 7.4.13 语法检查，已核对 Windows CPython 3.12 测试轮子和 3.13 嵌入式轮子哈希。尚未在 Windows 导入这些轮子。

## 数据流和改动来源

Tauri 启动器管理路径、设置、setup 和 Play。用户本地的 nxrecomp 负责七个 ARM64 NSO 到 C++ 的静态转译，Zig 在本地链接出导入通用 `xc3_rt.dll` 的 `xc3_boot.exe`。DLL 内的 NXRT 提供内存、内核和系统服务，并把 NVN/NVN2 命令回放到 Vulkan。shader 工具单独生成 SPIR-V，prefill 补充运行时才能收集的块。仓库 checkout 模式缺少 shaders 步骤，下文采用独立的本地 package 模式。

三个 PR 均由 linkmati 提交，沿用原 cherry-pick 历史。变更记录见 [MODIFICATIONS.md](../third_party/fefw-recomp/MODIFICATIONS.md)，许可见 [LICENSE](../LICENSE) 和 [第三方声明](../THIRD_PARTY_NOTICES.md)。

| 范围 | 仓库提交 ← 原提交 | 核查与残余风险 |
|---|---|---|
| PR81 | `dae2ded` ← `0d1069caa93749c283945f677aea2a968bacee8f` | 启动时预留 128 GiB 虚拟地址窗口，按 64 KiB 拆分、替换和合并 placeholder。重复释放可能再次拆开空闲区。新增非法范围、重复释放拒绝及跨邻区重用测试。尚需实测首选地址被占、延迟释放、写跟踪和内存压力下的失败恢复。旧系统的普通预留回退不具有相同保证。 |
| PR83 | `eb6e97c` ← `6f02cc1d5e41670f4f22bcf450b254c3724edbc9` | 新配置不再钉死 F1 的宽高、HDR 和会话日志。复现旧 setup 删掉 1920×1200 的宽或 2560×1080 的高，已改为成对迁移，保留重复、不完整及自定义项目。用户显式指定的完整 1920×1080 或 HDR auto 与旧默认无法区分，迁移仍会移除。启动器主动修改分辨率仍可覆盖 F1。 |
| PR84 | `ffe6d2e` ← `c5b567320e67d8cb6fb024897370f70b4fd87a28` | CCD/DXGI 显示适配器与 Vulkan 设备的有效 LUID 不同，Auto 回退 SDR。修正从强制模式切回 Auto 绕过检查的问题。未知 LUID 不单独否决 HDR，仍要求 Windows HDR 开启。判断缓存于初始查询，换屏或切换系统 HDR 后需重启复测。 |

## Windows CI 和产物边界

[现有 Check 工作流](../.github/workflows/check.yml) 使用只读权限。P0 分支推送或手动运行会执行完整检查。Windows 2022 测试构建与原生 DLL 使用同一固定提交的 ARM astc-encoder，两个 CPU 纹理测试组纳入必检，单独强制运行 memory、svc_memory、hdr_math、win_display，任何组缺失或失败即失败。win_display 无显示器时可能跳过硬件数据检查。其余运行时测试也必须通过。[17 组图形测试](../tools/ci/ctest_vulkan.txt) 在一次性 Windows 托管环境准备并核验 Lavapipe 软件 Vulkan 和 Khronos 验证层后单独运行，失败同样阻断 CI。软件渲染结果无法替代实机显卡、显示器和游戏验收。驱动和 SDK 不进入玩家测试包。启动器迁移测试通过临时移走解释器和 Windows 独占文件句柄模拟失败。Rust 测试全量执行，不过滤迁移用例。

原生任务在三项上游任务成功后，使用固定版本的 vcpkg、ASTC 源码、静态 libvpx/libvorbis、clang-cl、MSVC SDK、Ninja 和 Tauri CLI 构建 DLL 与内嵌前端。仅 dev/p0-validation、dev/integration 和 feature/windows-validation 的非 PR 运行可上传 `p0-x64-<SHA>`，保留 7 天。压缩包仅含 x64 DLL、导入库、启动器、出处、许可和 SHA256SUMS，未含 FFmpeg 硬件解码和 setup 工具链。只供诊断。文件名检查与 PE 校验无法证明任意二进制的来源，必须从干净检出构建。未做逐位可复现性验证。

## 本地 PowerShell 7 操作

用 x64 PowerShell 7.4+，先按 [ENVIRONMENT.md](ENVIRONMENT.md) 安装 VS 2022 C++ Build Tools、Windows SDK、LLVM、CMake、Ninja、Python 3.12、Git、Node 24.22.3、rustup，完整本地包另需 .NET SDK 10、Vulkan SDK 和 Zig。FFmpeg 共享版的目录变量应指向含 bin、include、lib 的根，需该文档列出的五个 DLL。只使用本地未同步磁盘。新开终端，关闭原启动器和游戏，勿继承指向旧安装的 NXRT、XC3 或游戏路径变量。至少为游戏预留 60 GB，另留工具链和源码编译空间。

将增量包保存为 `$HOME\Downloads\xc3-p0.bundle`。以下代码块在同一个终端按顺序执行。若已取得所交付分支的全新检出，可从第二段开始并设置独立的 $lab、$src 和 $run。任何命令失败均停下检查。

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$bundle = (Resolve-Path "$HOME\Downloads\xc3-p0.bundle").Path
$lab = "F:\XC3-P0-$([guid]::NewGuid().ToString('N').Substring(0,8))"
New-Item -ItemType Directory -Path $lab | Out-Null
$src = Join-Path $lab src
$run = Join-Path $lab run
git clone -b cloud/dev https://github.com/jacobswin/xc3-ns2-recomp.git $src
Set-Location $src
git bundle verify $bundle
git fetch $bundle refs/heads/dev/p0-validation:refs/heads/dev/p0-validation
git switch dev/p0-validation
git merge-base --is-ancestor e21378a4c6c7f987a99fa58a1b8d5e1e7d8814e0 HEAD
git rev-parse HEAD
```

先跑不需要游戏输入的构建。测试脚本和打包脚本均通过子进程启动，避免继承 PowerShell 的原生命令错误偏好影响 robocopy 等工具的正常非零返回值。

```powershell
Set-Location $src
Start-Transcript -Path "$lab\native.log" -NoClobber
try {
    rustup toolchain install 1.99.1-x86_64-pc-windows-msvc --profile minimal
    $env:RUSTUP_TOOLCHAIN = '1.99.1-x86_64-pc-windows-msvc'
    python -m venv tools\.venv
    $env:XC3_PYTHON = "$src\tools\.venv\Scripts\python.exe"
    & $env:XC3_PYTHON -m pip install --only-binary=:all: --require-hashes -r tools\ci\requirements-win.txt
    & $env:XC3_PYTHON tools\ci\check_no_game_data.py
    & $env:XC3_PYTHON -m unittest discover -s tools/tests -p 'test_*.py' -v
    pwsh -NoProfile -File tools\ci\windows-p0.ps1 -Stage Test
    pwsh -NoProfile -File tools\ci\windows-p0.ps1 -Stage Build
    cargo test --locked --manifest-path launcher/src-tauri/Cargo.toml
    & $env:XC3_PYTHON tools\ci\stage_p0.py "$lab\p0-x64.zip"
} finally { Stop-Transcript }
```

本次从 Cloud 请求 deps.lock.json 中原 nxrecomp 归档时收到 HTTP 404。保留原锁定记录。下列命令显式选择当前 Git 中的 fefw-recomp 转译器，用当前 profile、0001 的 CFI/NEON 部分和 0004，已有指令处理沿用仓库版本。已验证从 Git 暂存、导入、七模块配置与拒绝覆盖已有目录。未证明与旧归档等效。不要再对这个替代目录运行旧整套补丁。外部 Ryubing 归档若不可用，可给 setup_ryujinx.ps1 传入 `-Ryubing` 指向本地同一源码提交 `a82350bb774f70fcbd41c9987bf67a3775409963`。

```powershell
if (Test-Path -LiteralPath $run) { throw '需全新 run 目录，make-package 会清理已有目标' }
$env:XC3_ENV = "$src\tools\setup\xc3-env.ps1"
$env:XC3_VCPKG_ROOT = "$src\build\vcpkg"
$env:XC3_ZIG = (Get-Command zig.exe).Source
$env:NXRT_FFMPEG_DIR = (Resolve-Path (Read-Host 'FFmpeg 共享版根目录')).Path
if (!(Test-Path "$env:NXRT_FFMPEG_DIR\bin\avcodec-63.dll")) { throw 'FFmpeg 路径不正确' }
$env:CMAKE_BUILD_PARALLEL_LEVEL = '4'
Start-Transcript -Path "$lab\package.log" -NoClobber
try {
    & $env:XC3_PYTHON tools\lifter\stage-vendored.py
    pwsh -NoProfile -File third_party\fefw-recomp\tools\shaders\scripts\setup_ryujinx.ps1
    pwsh -NoProfile -File tools\build\build-release.ps1 -SkipExe
    pwsh -NoProfile -File tools\build\make-package.ps1 -Out $run
    pwsh -NoProfile -File tools\build\verify-package.ps1 -Path $run -Mode package
    New-Item -ItemType File -Path "$run\xc3-isolated.flag" | Out-Null
} finally { Stop-Transcript }
Start-Process -FilePath "$run\xc3-launcher.exe" -WorkingDirectory $run -Wait
```

**隔离要求**　绝不把 `F:\Xenoblade Chronicles 3` 用作输出、运行目录或打包目标。首次启动前保留 `xc3-isolated.flag`，让启动器使用新目录下的 `work\launcher\launcher.json`，不读取原用户配置。只在新启动器选择自有的明文 v3.0.0 .nup，确认运行目录为 $run，使用 Set up。检查数据包索引 9，观察 ingest、lift、link、shaders、prefill 和 done。退出启动器后运行下列检查。不得上传任何游戏、密钥、衍生代码、shader、缓存、存档、原始日志或测试目录。

```powershell
pwsh -NoProfile -File tools\build\verify-package.ps1 -Mode installed -Path $run
$status = Get-Content "$run\setup\status.json" -Raw | ConvertFrom-Json
if ($status.state -ne 'done') { throw 'setup 未完成' }
$status.steps | Format-Table name,state,seconds
foreach ($m in 'main','sdk','subsdk0','subsdk1','subsdk2','subsdk3','rtld') {
    if (!(Test-Path "$run\build\lift\$m\module_$m.cpp")) { throw "缺少 $m" }
}
$spv = @(Get-ChildItem "$run\shader_cache\spirv" -File -Filter *.spv).Count
if (!$spv) { throw '未发现本地 shader 翻译产物' }
$spv
$gate = & "$run\app\tools\python\python.exe" "$run\app\engine\xc3_setup.py" --check-manifest --package --repo "$run\app" --install $run | ConvertFrom-Json
if (!$gate.ok -or $gate.upgrade_needed -or $gate.stale_steps) { throw $gate.reason }
nvidia-smi --query-gpu=name,driver_version --format=csv
vulkaninfo --summary
Start-Process -FilePath "$run\xc3-launcher.exe" -WorkingDirectory $run -Wait
Get-ChildItem "$run\work\logs\play-*.log" | Select-String 'alias window|MapPhysicalMemory|HDR:|swapchain|window [0-9]+x|DEVICE_LOST|VUID|487'
```

## 实机放行清单

- **构建和启动**　核对 native.log、package.log、setup.log、setup/setup.log、setup/status.json、build/install-manifest.json、setup/prefill.log（执行 prefill 时）、shader_cache/spirv/results.tsv 和每次 play 的 .log、.err.txt。确认加载同一构建的 DLL，记录缺失 shader、跳过和首次预热。非零 shader 数量只是初筛。
- **PR81**　确认日志出现 alias window 和 placeholders。至少两次冷启动，进标题、过场及可操作场景。退出后等 25 秒再启动。检查异常 487、提交失败、地址冲突、访问异常、长时间卡死、设备丢失。记录 CTest 组内的跳过项。
- **PR83**　窗口模式下用 F1 改尺寸和 HDR，正常退出两次再进，检查 controls.ini、nxrt.ini、启动日志的尺寸来源和每次独立日志。重复 setup 后再次核对。自定义尺寸、日志及保存目录应保留，存档只在隔离目录做新建与读取。
- **F1 语言**　新建隔离配置，启动器跟随系统时逐一验证简中、繁中、英、日、法、葡、瑞典语和德语。检查 F1 六页、帮助、按键名称与详细性能面板。用顶部菜单指定另一种语言，确认未保存的画质编辑仍在，重启后 F1 保留单独选择。切回“跟随启动器”，确认 controls.ini 的 [fps] menu_lang 保持 auto，切换启动器语言再开游戏后 F1 随之改变。另测 --play、缺少系统字体、手柄选择及现有 zh 和 en 配置。
- **PR84**　同屏测试 Windows HDR 关闭和开启下的 Auto、Off，支持时测试 On 回 Auto。记录显示器、接口、驱动、两端 LUID（不一致时）、实际 swapchain 格式与色彩空间。有第二适配器时测试跨 GPU 的 Auto 回退 SDR，强制模式仍受表面能力限制。无相应硬件标为未测。
- **启动器手柄导航**　在 WebView2 中分别连接 DualSense、DualShock 4、Xbox 与 Switch 标准映射手柄。按 Options、Menu 或 + 开关导航，验证十字键和左摇杆移动、肩键切页、左右调整、×/A 确认与 ○/B 返回。下载弹窗内按返回应取消，另一只手柄不得抢占。拔出、切出窗口和游戏运行时应停用导航。记录 Steam Input 暴露的设备类型，另测 F1 和游戏内图标。
- **稳定性**　相同场景记录首次及再次启动耗时、帧时间、卡顿、音画同步和错误。保存本地记录，外部只分享经脱敏的结果摘要。任一核心项缺证据均保持待验收。
