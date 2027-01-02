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

<p align="center"><img src="https://raw.githubusercontent.com/mamcjr/Swap2-Native/fb6be3b7c3ad93ed5610daf74d909eb4788ced18/docs/images/xenoblade-chronicles-3.jpg" width="640" alt="Xenoblade Chronicles 3 combat with English HUD (reference screenshot)"></p>

<p align="center"><img src="docs/assets/progress.svg" width="420" alt="34.0% · Development progress"></p>

> [!IMPORTANT]
> **No game files are included.** Use only your own legally acquired, unencrypted dump. The launcher reads plaintext `.nup` containers and performs no decryption. Keep game files, keys, generated code, game executables, shader caches and saves on your PC. Never upload them to issues, GitHub or Cloud.

> [!TIP]
> **[Download 0.1.0 · Windows x64](https://github.com/jacobswin/xc3-ns2-recomp/releases/tag/v0.1.0)** · Choose `XC3-Recomp-0.1.0-Windows-x64.zip` under Assets. Verify it, extract the full archive to a fresh folder and run `xc3-launcher.exe`. Keep the old installation and saves.

## Features

- **Build** · nxrecomp lifts ARM64 NSO modules to C++. Zig compiles and links them into `xc3_boot.exe` locally.
- **Runtime** · `xc3_rt.dll` supplies NXRT services for input, storage and audio. The graphics layer maps NVN commands to Vulkan 1.3 and uses locally translated SPIR-V shaders.
- **Launcher** · Coordinates setup and launch. Explore [F1 settings](docs/SETTINGS.md) for rendering options, including HDR on compatible displays.

## Get started

**Players** · Check [hardware compatibility](docs/COMPATIBILITY.md) and the [setup guide](https://github.com/jacobswin/xc3-ns2-recomp/blob/v0.1.0/docs/WINDOWS-PORTABLE.md). Only trust packages published on [this repository’s Releases page](https://github.com/jacobswin/xc3-ns2-recomp/releases).

**Developers** · Start with Windows 10/11 x64, Vulkan 1.3, 16 GB or more of RAM and about 60 GB of free space. Follow the [toolchain guide](docs/ENVIRONMENT.md) and [build instructions](docs/BUILD.md).

<details>
<summary>Package IDs and PowerShell 7 commands</summary>

Program `040074F013262001` · Required data `010074F013263009` (~27 GB) · DLC `010074F013263001`–`4` (~5 GB)

```powershell
.\tools\setup\doctor.ps1
.\tools\build\build-release.ps1
```

</details>

* **In-game hotkeys**: `F1` settings overlay · `F10` FPS counter
* **Reporting a bug**: follow the [reporting guidelines](CONTRIBUTING.md#reporting-a-problem). Include your build and GPU driver with short, redacted error excerpts only.

## Status

| Area | Share | Progress |
| --- | ---: | :---: |
| Native recompilation | 9.6% | ![52.5%](docs/assets/module-01.svg) |
| Core game and DLC | 12.8% | ![39.2%](docs/assets/module-02.svg) |
| Graphics rendering | 12.0% | ![30.0%](docs/assets/module-03.svg) |
| Shaders and pipelines | 11.2% | ![39.2%](docs/assets/module-04.svg) |
| Upscaling and AA | 6.4% | ![29.2%](docs/assets/module-05.svg) |
| Frame generation | 5.6% | ![12.5%](docs/assets/module-06.svg) |
| Frame pacing | 4.8% | ![20.8%](docs/assets/module-07.svg) |
| Ultrawide and HUD | 4.8% | ![12.5%](docs/assets/module-08.svg) |
| HDR and color | 4.0% | ![27.5%](docs/assets/module-09.svg) |
| LOD and visuals | 4.0% | ![0.0%](docs/assets/module-10.svg) |
| Controls and dynamic UI | 3.2% | ![45.0%](docs/assets/module-11.svg) |
| Audio and languages | 3.2% | ![38.3%](docs/assets/module-12.svg) |
| Save management | 2.8% | ![47.5%](docs/assets/module-13.svg) |
| Mods | 2.8% | ![51.7%](docs/assets/module-14.svg) |
| Launcher | 2.4% | ![70.0%](docs/assets/module-15.svg) |
| Updates | 2.4% | ![38.3%](docs/assets/module-16.svg) |
| Performance tools | 4.0% | ![19.2%](docs/assets/module-17.svg) |
| Stability and CI | 4.0% | ![45.8%](docs/assets/module-18.svg) |

[Scoring and evidence](docs/STATUS.md) · v0.1.0 · Includes development branches and one Windows play report.

A tester reported smooth play with RC1 on Windows 11 and an RTX 5080. The final build uses the same runtime. Other hardware, the full story and expansion content need more testing.

**[Next milestones](docs/NEXT.md)** · Incremental upgrades, issue reports, independent confirm buttons and controller diagrams.

## FAQ

**Can I download a ready-to-play game?**

No. This project supplies tools and a runtime. The executable and shader cache are generated locally.

**Where do I report a problem?**

Check [troubleshooting](docs/TROUBLESHOOTING.md) first. Include the commit, GPU, driver and steps to reproduce in an issue. Remove private paths and game data from any excerpts.

## Architecture

<img src="docs/assets/pipeline.svg" width="100%" alt="Local build and rendering paths">

## Field guide
[Architecture](docs/ARCHITECTURE.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Media](docs/MEDIA.md) · [Mods](docs/MODS.md) · [Invariants](docs/INVARIANTS.md) · [Release notes](https://github.com/jacobswin/xc3-ns2-recomp/releases) · [Issues](https://github.com/jacobswin/xc3-ns2-recomp/issues)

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

**Game data and rights.** Use only your own legally obtained, unencrypted dump where permitted by law. We do not supply game packages, keys or decryption services. Do not upload or redistribute generated game code, linked game executables, translated shaders or other game data. Keep saves and full logs local. Screenshots illustrate the game and remain subject to their respective owners’ rights. The project’s non-commercial purpose does not change the GPL terms for its code.

Rights holders can [flag a specific page or file](https://github.com/jacobswin/xc3-ns2-recomp/issues/new?template=rights.yml) for review or use [GitHub’s copyright process](https://docs.github.com/en/site-policy/content-removal-policies/dmca-takedown-policy). Public reports should contain only the URL and a brief description, without private contact details.
