@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem SPDX-License-Identifier: GPL-3.0-or-later
rem Temporary workaround for the 0.1.0 headless Streamline failure.
rem No configuration changes. Only this launcher session inherits the overrides.
if not exist "%~dp0xc3-isolated.flag" goto wrongdir
if not exist "%~dp0xc3-launcher.exe" goto wrongdir
if not exist "%~dp0app\engine\xc3_setup.py" goto wrongdir
if not exist "%~dp0PAYLOAD-VERSION" goto wrongdir
"%SystemRoot%\System32\findstr.exe" /L /X /C:"0.1.0" "%~dp0PAYLOAD-VERSION" >nul || goto wrongdir

echo Close the game and all XC3 launcher windows before continuing.
echo In the launcher, resume Setup. Close it after Setup completes.
echo Start xc3-launcher.exe normally to play with your usual settings.
pause
set "NXRT_DLSS_UPSCALER=taau"
set "NXRT_DLSS_FRAME_GEN=0"
set "NXRT_UPSCALE_MODE=off"
set "NXRT_UPSCALE_FRAME_GENERATION=0"
start "" /D "%~dp0." /wait "%~dp0xc3-launcher.exe"
exit /b %errorlevel%

:wrongdir
echo Place this file beside xc3-launcher.exe in the extracted 0.1.0 portable folder.
pause
exit /b 1
