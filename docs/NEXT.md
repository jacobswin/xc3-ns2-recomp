# After 0.1.0 · 后续开发

These are planned changes. The 0.1.0 package retains RC1 controls and the isolated installation model.

## 1. Incremental upgrades · 增量升级

Prioritize local reuse before tuning download size. A full package can still support a fast upgrade. Replace only managed files after verification, preserve the existing local build, caches, settings and saves, then check which stages must run again. Keep an isolated clean install as a separate choice.

- [ ] Record download, extraction, lift, compile, link, shader translation and warm-up times separately. Compare clean setup, resume, a launcher-only update, a compatible runtime refresh and an incompatible toolchain change on the same PC.
- [ ] Build on the [local install manifest](https://github.com/jacobswin/xc3-ns2-recomp/blob/407e029/tools/setup/xc3_setup.py#L939). Reuse verified local outputs only when input and ABI checks pass. Download changed tools only after checking authenticity. Fall back to full setup on missing or incompatible data.
- [ ] Stage changes next to the working installation. Test interruption, rollback, save integrity and low disk space. Never send generated content to the update service.

当前便携版解压到新目录时读不到原目录的安装清单和缓存。先做“完整下载、按需重建”，只替换受管文件，保留本机安装成果、设置、缓存、存档和回退能力。再根据分阶段计时决定是否引入差量下载。

## 2. About → Report a problem · 关于 → 录制问题报告

- [ ] Add explicit start, stop, preview and discard actions. Record bounded diagnostic events, version, OS, GPU driver, frame timing summaries, setup stage and error codes. Provide fields for reproduction steps and expected behavior.
- [ ] Build the report from an allowlist. Exclude raw logs, account names, paths, tokens, file hashes of user inputs, memory dumps, screenshots, game data, derived code, shaders and saves. Test with synthetic sensitive values.
- [ ] Offer a local export and an Issue draft with editable text. The user reviews the exact public content and submits on GitHub. No data leaves the device during recording or preview.

录制前明确说明范围，用户可随时停止、检查或丢弃。只在用户选择后打开可编辑的 GitHub Issue 草稿，由用户确认提交。

## 3. Confirm and cancel · 两套独立的确认与取消键

- [ ] Share one menu preference between the launcher and F1. Default for PlayStation controllers is × confirm and ○ cancel. Keep a separate game preference with ○ confirm and × cancel.
- [ ] Preserve existing mappings during upgrade. Switching one preference must leave the other untouched. Verify prompts, focus, F1 open and close without input leaking to the game, hotplug and persistence.

启动器与 F1 共用一套，默认 × 确认、○ 取消。游戏独立一套，默认 ○ 确认、× 取消。提示图案跟随各自设置。

## 4. Controller views · 精细手柄图示

- [ ] Draw original model-specific views for DualSense, DualShock 4, Xbox and Switch Pro with correct stick positions, button shapes, textures, shadows and trigger depth.
- [ ] Show live press highlights, stick movement, analog trigger travel and separate remapping focus. Test reconnection, unknown-device fallback, high DPI, narrow windows and all eight UI languages. Keep rendering independent of input mapping.

按手柄型号绘制独立外观，区分实际按下状态与改键焦点。检查摇杆行程、扳机和热插拔反馈。

## Every release · 每次发布

1. Compare with the previous tag and confirm the version in About, EXE metadata, launcher manifests, update selection and package markers.
2. Reassess all 108 entries in [modules.psv](modules.psv) against the [scoring criteria](STATUS.md). Record the source revision for each changed module and update the hardware and CI evidence in [status.py](status.py). Run `python docs/status.py` twice and verify identical output. Include the previous and current weighted percentages in the release notes even when unchanged.
3. Publish a bilingual change list on the GitHub Release page. Distinguish shipped changes from future work. Explain migration, compatibility, known failures, actual test coverage, signature status, ZIP name and SHA-256. Include source and CI links.
4. Verify the published bytes and update both homepages together through the protected documentation branch workflow.

每版复核 18 组、108 项，重新计算加权总分，同步中英文首页与进度条。发布页列明相对上一版的变化、升级方式、实测范围、已知问题、校验值和来源。
