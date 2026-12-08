# NVand — Pocket Mojave workspace

Workspace for porting Fallout: New Vegas to Android (target: Mangmi Air X, SD662 / Adreno 610 / 4 GB)
via the Impulse-FONV static recompiler. **Contains no game data.** You need your own legal copy.

## Layout
| Path | What | In this repo? |
|---|---|---|
| `Impulse-FONV/` | Fork of ImpulsiveFun/Impulse-FONV, branch `linux-build-and-texture-mods` (all port work) | no, own repo |
| `OpenNevada-Android/` | Reference clone of RedZeroGotcha/OpenNevada-Android | no, own repo |
| `tools/` | Workspace scripts: texture repacking, root discovery, rebuild helpers | yes |
| `tools/roots/` | Extra recompiler roots (function addresses only) | yes |
| `tools/toolchain/` | `setup.sh` (fetch JDK/Ghidra/Gradle/SDK/NDK/Steamless) and `env.sh` | yes |
| `toolchain/` | Unpacked toolchain (~7 GB) | no |
| `refs/` | `units.json`/`image_check.json` from momusdigital/fnv_decomp `build/` | no |
| `work/`, `out/` | Your exe, generated C, APKs | no, never commit |

## Rebuild from scratch
1. `git clone` this repo, then clone the Impulse-FONV fork into `Impulse-FONV/` (branch `linux-build-and-texture-mods`).
2. `tools/toolchain/setup.sh`, then `source tools/toolchain/env.sh`.
3. Fetch `build/units.json` and `build/image_check.json` from momusdigital/fnv_decomp into `refs/`.
4. Unpack your Steam `FalloutNV.exe` (1.4.0.525) with Steamless under wine-mono into `work/FalloutNV.steam.exe.unpacked.exe`.
5. `tools/build_until_clean.sh`. Output goes to `out/` (private).
