<p align="center"><img src="docs/assets/banner.jpg" alt="XC3 · Xenoblade Chronicles 3 — Native PC Recompilation" width="640"></p>

<p align="center">
  <a href="#get-started"><b>Get started</b></a> ·
  <a href="#status">Status</a> ·
  <a href="docs/COMPATIBILITY.md">Compatibility</a> ·
  <a href="#faq">FAQ</a> ·
  <a href="https://github.com/jacobswin/xc3-ns2-recomp/issues">Issues</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

**XC3 Recomp** is a work-in-progress static recompilation of *Xenoblade Chronicles 3 – Nintendo Switch 2 Edition* **v3.0.0** for Windows x64. The launcher builds a native executable on your PC from your own copy of the game.

<p align="center">
  <a href="https://github.com/Danrus1100/xb3-ru-ai-translate/blob/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_1.jpg"><img src="https://raw.githubusercontent.com/Danrus1100/xb3-ru-ai-translate/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_1.jpg" width="24%" alt="Title"></a>
  <a href="https://github.com/Danrus1100/xb3-ru-ai-translate/blob/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_4.jpg"><img src="https://raw.githubusercontent.com/Danrus1100/xb3-ru-ai-translate/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_4.jpg" width="24%" alt="Field"></a>
  <a href="https://github.com/Danrus1100/xb3-ru-ai-translate/blob/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_3.jpg"><img src="https://raw.githubusercontent.com/Danrus1100/xb3-ru-ai-translate/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_3.jpg" width="24%" alt="Party menu"></a>
  <a href="https://github.com/Danrus1100/xb3-ru-ai-translate/blob/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_5.jpg"><img src="https://raw.githubusercontent.com/Danrus1100/xb3-ru-ai-translate/72533b04ca074a66cead8dc5f07c834c6032b44f/assets/screenshot_5.jpg" width="24%" alt="Cutscene"></a>
</p>
<p align="center"><sub>Screenshots from <a href="https://github.com/Danrus1100/xb3-ru-ai-translate/tree/72533b04ca074a66cead8dc5f07c834c6032b44f">Danrus1100 / xb3-ru-ai-translate</a> (Russian fan translation), not captured in this port. © Nintendo / MONOLITHSOFT</sub></p>

<p align="center"><img src="docs/assets/progress.svg" width="420" alt="60% · documented project milestones"></p>

> [!IMPORTANT]
> **No game files are included.** Use only your own legally acquired, unencrypted dump. The launcher reads plaintext `.nup` containers and performs no decryption. Keep game files, keys, generated code, game executables, shader caches and saves on your PC. Never upload them to issues, GitHub or Cloud.

> [!WARNING]
> This fork has no validated release yet. Windows setup, rendering and gameplay remain unverified.

## Features

- **Build** · nxrecomp lifts ARM64 NSO modules to C++. Zig compiles and links them into `xc3_boot.exe` locally.
- **Runtime** · `xc3_rt.dll` supplies NXRT services for input, storage and audio. The graphics layer maps NVN commands to Vulkan 1.3 and uses locally translated SPIR-V shaders.
- **Launcher** · Coordinates setup and launch. Explore [F1 settings](docs/SETTINGS.md) for rendering options, including HDR on compatible displays.

## Get started

**Players** · Check [hardware compatibility](docs/COMPATIBILITY.md) and the [setup guide](docs/QUICKSTART.md). Only trust packages published on [this repository’s Releases page](https://github.com/jacobswin/xc3-ns2-recomp/releases).

**Developers** · Start with Windows 10/11 x64, Vulkan 1.3, 16 GB or more of RAM and about 60 GB of free space. Follow the [toolchain guide](docs/ENVIRONMENT.md) and [build instructions](docs/BUILD.md).

<details>
<summary>Package IDs and PowerShell 7 commands</summary>

Program `040074F013262001` · Required data `010074F013263009` (~27 GB) · DLC `010074F013263001`–`4` (~5 GB)

```powershell
.\tools\setup\doctor.ps1
.\tools\build\build-release.ps1
```

</details>

## Status

| Area | Share | Progress |
| --- | :---: | :---: |
| Core game | 20% | ![60%](docs/assets/60pct.svg) |
| Build & launcher | 20% | ![80%](docs/assets/80pct.svg) |
| Graphics | 20% | ![60%](docs/assets/60pct.svg) |
| Performance | 20% | ![40%](docs/assets/40pct.svg) |
| Player features | 20% | ![60%](docs/assets/60pct.svg) |

[15 of 25 documented milestones](docs/STATUS.md) across five modules. Full playthrough coverage is unknown.

Cloud checks covered Python, C++ HDR logic, Rust and the launcher frontend. The upstream project reported reaching the opening sequence with a 60 fps target. This fork still needs a full Windows build and gameplay test.

**P0** · Validate memory aliasing, F1 settings across restarts and HDR adapter selection on Windows. Test the entire path from setup to first launch before release.

**Next** · Measure frame times and image quality in repeatable scenes. Track portability and maintenance work in the [roadmap](TODO-XC3.md).

## FAQ

**Can I download a ready-to-play game?**

No. This project supplies tools and a runtime. The executable and shader cache are generated locally.

**Where do I report a problem?**

Check [troubleshooting](docs/TROUBLESHOOTING.md) first. Include the commit, GPU, driver and steps to reproduce in an issue. Remove private paths and game data from any excerpts.

## Architecture

<img src="docs/assets/pipeline.svg" width="100%" alt="Local build and rendering paths">

## Field guide
[Architecture](docs/ARCHITECTURE.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Media](docs/MEDIA.md) · [Mods](docs/MODS.md) · [Invariants](docs/INVARIANTS.md) · [Release notes](docs/RELEASE-NOTES.md) · [Issues](https://github.com/jacobswin/xc3-ns2-recomp/issues)

## Credits and legal notice

Based on the work of [eyeshield117](https://github.com/eyeshield117) and upstream contributors.

* **[weile10000/xc2-ns2-recomp](https://github.com/weile10000/xc2-ns2-recomp)** (GPL-3.0-or-later): the *Xenoblade Chronicles 2 – Nintendo Switch 2 Edition* static recompilation this project descends from (through the *Xenoblade Chronicles: Definitive Edition – Nintendo Switch 2 Edition* port). The launcher, the setup and packaging flow, the runtime integration and most of the tooling come from it
* **[drakolordx7/nxrecomp](https://github.com/drakolordx7/nxrecomp)**: static ARM64 → C++ recompiler
* **`Goldoire/fefw-recomp`** *(upstream repository no longer available)*: base Switch runtime, NVN → Vulkan replay and shader pipeline; the vendored fork, with its patch log, is kept in [`third_party/fefw-recomp/`](third_party/fefw-recomp/MODIFICATIONS.md)
* **[capibawa/nxnative](https://github.com/capibawa/nxnative/tree/xc2-ns2-profile)** (`xc2-ns2-profile` branch): launch switches, host media patterns and the Opus HLE ported into `xc3/src/opus301.cpp` (MIT, see [LICENSE.nxnative.MIT](LICENSE.nxnative.MIT))
* **[AksharDP/xc2-recomp](https://github.com/AksharDP/xc2-recomp)** and **[zortos293/Lichii](https://github.com/zortos293/Lichii)**: address and reference findings credited by the XC2 project
* **[KazimeirzOdnowiciel](https://github.com/KazimeirzOdnowiciel)**: contributor of the pull requests merged here (code-cave exefs patches, stream-out and particle fixes, paired `programs.bin`, native HDR, live shader translation, pipeline skipping, FSR/DLSS plumbing, the Frame Generation selector, setup and language fixes)
* **[oakosb/xc3-ns2-recomp](https://github.com/oakosb/xc3-ns2-recomp)**: another XC3 recompilation on the same runtime family; its shader block extractor, the SM86 `SURED` translation, the live button-prompt patcher and the texture patch calls were taken with attribution in [`MODIFICATIONS.md`](third_party/fefw-recomp/MODIFICATIONS.md)
* **[metrist38/fefw-recomp](https://github.com/metrist38/fefw-recomp)**: the *Fire Emblem: Fortune's Weave* recompilation built on the same runtime base; its fixes are followed and compared
* **[Cybermoon14/xc3-ns2-recomp](https://github.com/Cybermoon14/xc3-ns2-recomp)** and **[Duck912/xcde-ns2-recomp](https://github.com/Duck912/xcde-ns2-recomp)**: independent Xenoblade recompilations, read for ideas and cross-checks
* **[Ivanprestef2/Monado-Reborn9](https://github.com/Ivanprestef2/Monado-Reborn9)**: related project
* **Ryujinx** (MIT): Maxwell shader translator behind the shader tooling
* **Vendored libraries**: SDL3, Vulkan-Headers, VMA, dav1d, FFmpeg, Dear ImGui and others, listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

**Licence:** project code is licensed under **GPL-3.0-or-later** ([LICENSE](LICENSE)). Third-party dependencies keep their own licences. **No licence here grants any rights to Nintendo's copyrighted game code or assets; binaries lifted from your own dump remain the property of their respective rights holders.**

**Legal notice:** independent, non-commercial fan project. Not affiliated with, sponsored by, or endorsed by Nintendo or MONOLITH SOFT. *Xenoblade Chronicles*, *Xenoblade Chronicles 3*, *Nintendo Switch* and *Nintendo Switch 2* are trademarks of Nintendo. You must own the game and dump it yourself.
