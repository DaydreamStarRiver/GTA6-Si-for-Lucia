# Building from Source / 从源码构建

Use the matching **Si-Source-v1.0.3.zip** archive for native rebuilds. The Git repository alone omits the pinned upstream snapshot and model-derived face table. The stock VODKA launcher is installed separately.

## Rebuild / 重新编译运行时与插件

On x64 Windows, place the following tools on `PATH`. The reference build used standalone Rust **1.100.1** targeting `x86_64-pc-windows-gnu`, Cargo, MinGW-w64 GCC/G++ **16.2**, DXC, and Python 3.11+. If using `rustup`, select the GNU toolchain explicitly via `RUSTUP_TOOLCHAIN` (keep the upstream MSVC toolchain file unmodified because it participates in shader source hashing). Point `DXC` at `dxc.exe` and supply a ViceHook 0.37.0 SDK directory containing `inc/nativecaller.h` and `lib/ViceHook.lib`. Choose a short empty output path outside the game directory:

Fetch the 13 pinned FidelityFX files into a separate directory. The fetch script verifies SHA-256. Keep `LARP_FFX_DIR` set for both builds.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\snapshot\vodka\scripts\fetch-ffx.ps1 -Dest D:\Build\ffx
$env:LARP_FFX_DIR = 'D:\Build\ffx'
python -B .\scripts\runtime.py build .\snapshot D:\SDK\ViceHook D:\Build\SiBuild -j 8
python -B .\tests\test_install.py
```

Add `--offline` to the runtime.py build command when all `Cargo.lock` dependencies are already cached. No game installation is required to compile. Run `vodka-si.exe config` in an isolated empty directory to smoke-test the binary before deployment.

The build copies the pinned upstream snapshot, applies the project Rust overlays (including all three facial integration points), and rebuilds `si.bin` from the four mesh records in `snapshot/face-table.json`. Each record defines a byte offset, packed vertex positions in hex, and per-vertex deltas for `blink`, `wide`, `round`, and `open`. The expected binary digest is verified before compilation; modifying the rig requires regenerating the table and updating the digest and stream-layout checks together.

The build locates the workspace marker at runtime to avoid embedding absolute build paths, retains destination ancestor checks, and statically links MinGW C++ and threading libraries for the GPU crate so no third-party runtime DLLs are needed. `built.json` records SHA-256 digests of both build outputs (`vodka-si.exe` and `SiFace.asi`).

## Maintainer Inputs / 维护者准备输入

```powershell
python -B .\scripts\runtime.py prepare D:\Source\vodka D:\Assets\si.bin D:\Build\snapshot
python -B .\scripts\character.py D:\Assets\Si.character D:\Assets\Si-Jaw.glb D:\Build\Si.character
```

- `prepare` copies only the files pinned in `scripts/runtime-inputs.json` from a matching VODKA Continued `1.1.3` (`b2676aa6`) tree with original line endings. The full-file overlays under `source/vodka`, `source/larp-gpu`, and `source/larp-opus` replace the corresponding paths. The snapshot inside `Si-Source-v1.0.3.zip` is already prepared.
- `character.py` updates gaze weights and refreshes the embedded character digest. For repacking without modifying the rig, reuse `payload/core/Si.character` from the matching Core archive. Model and face table terms are documented in [CREDITS.md](CREDITS.md).

## Packaging / 打包发行归档

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\Make-ReleaseZips.ps1 `
  -Build D:\Build\SiBuild `
  -Snapshot .\snapshot `
  -SiCharacter D:\Build\Si.character `
  -OutDir D:\Build\Release
```

Always target a fresh output directory and publish both archives together with `SHA256SUMS.txt` and notices.

## 复核步骤 / Verification Checklist

1. 按上文准备 Windows GNU 工具链与独立 ViceHook SDK，在游戏目录之外执行源码构建。
2. 运行 `python -B .\tests\test_install.py` 通过安装器回归测试，并将 `Si-Core` 解压到空目录后按 [中文 README](README_zh-CN.md) 预检、安装并单独替换 Lucia。
3. 检查 VicePeds 回读校验结果与 `SiFace04 mesh=` 日志；如需观察实时权重，可在启动前设置 `SI_FACE_LOG_CSV` 指向临时 CSV 文件（默认不写入日志）。
4. 在开场近景中确认眨眼、口型与切镜正常；还原原版 Lucia 后执行卸载，确认导入器脚本哈希恢复且原版启动器与用户文件未受影响。


## DualRC02 / 组合构建

先按上文生成单人版 Core 和 Source 到一个新目录（下例为 Solo）。再从此版 Source 执行以下两步。输出目录需不存在。配套的女管理员 ZIP 仅用于核对模型。

Generate fresh standalone archives with the root scripts first. From this Source archive, build the dual runtime separately, then merge it with the standalone pair. Supply the matching female Core ZIP. Use new output directories.

~~~powershell
python -B .\dual\scripts\runtime.py build .\dual\snapshot D:\SDK\ViceHook D:\Build\Dual
python -B .\dual\scripts\extend.py D:\Build\Solo D:\Build\Dual D:\Downloads\AdminF-Core-v1.0.0-beta.1.zip D:\Build\Combined
~~~
