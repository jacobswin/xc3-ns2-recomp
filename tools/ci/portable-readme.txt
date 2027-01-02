XC3 · Windows 11 x64 独立安装包

1. 将整个 ZIP 解压至本机可写的短路径，例如 F:\XC3Test。保留 ZIP 内的独立目录及 xc3-isolated.flag。
   不要覆盖既有安装，也不要在压缩包内运行。请预留约 60 GB 磁盘空间、16 GB 内存和 Vulkan 1.3 驱动。
2. 双击 xc3-launcher.exe。首次选择自己合法取得的明文 NS2 Edition 3.0.0 .nup，或选已展开的自有文件夹。
   必须含程序 040074F013262001 和数据包 010074F013263009。1–4 号 DLC 可选。启动器在本机自动开始设置。
3. 等待提取、静态转译、本机编译与链接、着色器翻译和预热完成。首次设置耗时较长。若中断，可在设置页继续。
   完成后点“开始游戏”。F1 打开游戏内选项，F10 切换性能面板。

版本见侧栏、关于页和 PAYLOAD-VERSION。可通过“更新”手动检查正式版，再将完整包解压到新目录。
链接失败时，请在此目录用 PowerShell 7 运行 pwsh -NoProfile -File .\Get-XC3Evidence.ps1 -LinkOnly。
只分享该命令输出的摘要。不要分享原始日志。等待任务停止后再重试。

本包未进行数字签名，请核对 SHA-256。包含启动器、通用运行库、FFmpeg 和本机工具链。无需自行安装开发工具或手动编译。
本包没有游戏、密钥、转译后的程序或游戏缓存，也不会解密文件。请勿上传游戏内容、存档、缓存、生成的代码或完整日志。
仅在本机查阅 setup.log、setup\setup.log、setup\status.json、setup\prefill.log 和 work\logs。
如需诊断，在测试目录用 PowerShell 7 运行 pwsh -NoProfile -File .\Get-XC3Evidence.ps1，只显示本机摘要。
版本和源码见 SOURCE.txt，许可及依赖来源见 licenses。SHA256SUMS 记录初始文件，不含运行后生成的数据。

Windows x64 portable release · Extract the whole ZIP to a fresh, writable local folder. Keep xc3-isolated.flag.
Run xc3-launcher.exe and select your own unencrypted NS2 Edition 3.0.0 .nup or unpacked folder.
The program and data add-on 9 are required. DLC 1–4 is optional. Setup runs locally using the included tools.
Allow about 60 GB free space and 16 GB RAM. Use a current Vulkan 1.3 driver. Press Play once Setup finishes.
Keep your original installation separate. Do not share game data, generated code, shaders, saves or raw logs.

Existing manifested installation: see INCREMENTAL-UPDATE.md before using Update-XC3.ps1.
