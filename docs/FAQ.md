# 常见问题与排错 / Troubleshooting

### 找不到安装脚本 / Missing Install-SiMod.ps1

请完整解压 `Si-Core-v1.0.3.zip`，打开其中的 `installer` 文件夹，在地址栏输入 `powershell` 后回车。运行 `Test-Path .\Install-SiMod.ps1` 应返回 `True`。如果只有 `SHA256SUMS.txt`，还需要下载 Core 包。此步骤仅适用于祀单人模式。

Extract all of `Si-Core-v1.0.3.zip`. Open its `installer` folder, type `powershell` in the address bar and press Enter. `Test-Path .\Install-SiMod.ps1` should return `True`. The checksum list alone contains no installer. These steps are for Si alone.

### 找不到 `importer.json` 或指向旧目录 / Missing or outdated `importer.json`

如果报错包含 `[Errno 2]` 和 `mods\Custom Characters\loader\importer.json`，先检查当前 VODKA 目录。这个文件由 VicePeds Importer 生成，请勿手动创建或从旧目录复制。

1. 确认当前 VODKA 已安装 ViceHook。从 [VicePeds 1.0.4](https://github.com/FrosttysBots/VicePeds/releases/tag/v1.0.4) 下载 `VicePeds-Mod-1.0.4.zip` 和 `VicePeds-Importer-1.0.4.zip`。将 Mod 安装到当前 VODKA，并完整解压 Importer。
2. 在命令提示符运行 `python -m pip install pillow`。打开 `VicePeds Importer.exe`，点击右上角齿轮，确认 `Game folder` 和 `VODKA folder` 都显示 `Found`。即使显示 `Found`，也要核对 VODKA 目录是否包含本次选用的 `vodka-continued.exe` 和 `mods`。
3. 关闭并重新打开 Importer，等几秒再退出。确认上述文件已生成后，单人模式重新运行 `Check-Si.cmd`，双角色模式按[双角色指南](DUAL.md)重新预检。

If you see `[Errno 2]` for `mods\Custom Characters\loader\importer.json`, check your current VODKA folder. VicePeds Importer generates this file. Do not create it by hand or copy it from another installation.

1. Check that ViceHook is installed. Download `VicePeds-Mod-1.0.4.zip` and `VicePeds-Importer-1.0.4.zip` from [VicePeds 1.0.4](https://github.com/FrosttysBots/VicePeds/releases/tag/v1.0.4). Install the Mod in the current VODKA installation and fully extract the Importer.
2. Run `python -m pip install pillow` in Command Prompt. Open `VicePeds Importer.exe` and click the gear icon. Both `Game folder` and `VODKA folder` should show `Found`. Even if both do, check that the selected VODKA folder contains the `vodka-continued.exe` and `mods` you want to use.
3. Close and reopen Importer, wait a few seconds, then exit. Once the file appears, rerun `Check-Si.cmd` for Si alone or repeat the [dual preflight](DUAL.md) for a pairing.

### 双角色参数不识别 / Unknown dual installer option

`-SiZip` 只能由男版 AdminM 的 `Install-Dual.ps1` 接收，`-AdminZip` 只能由祀包的同名脚本接收。请回到正确的解压目录，按[双角色指南](DUAL.md)预检。下文为祀单人模式。

Run AdminM’s `Install-Dual.ps1` with `-SiZip` for the male pairing. Run Si’s `Install-Dual.ps1` with `-AdminZip` for the female pairing. Check your folder and follow the [dual guide](DUAL.md). The remaining steps cover Si alone.

### 换了模型，但眼睛和嘴不动 / Model loads without facial animation

1. 确认启动器当前运行的是同目录下的 `vodka-si.exe`，而不是原版 `vodka-continued.exe`。
2. 检查 `mods/ViceHook.log`，确认其中存在 `plugin SiFace.asi loaded`。
3. 旧版角色缓存或同时替换 Jason 可能导致网格结构变化。请先在 VicePeds 中将两位主角都还原为原版，再单独选择 `Si.character` 并等待重建完成。请勿手动删除存档或整个 `mods/rpf`。

1. Confirm your launcher is running `vodka-si.exe` rather than stock `vodka-continued.exe`.
2. Check `mods/ViceHook.log` for `plugin SiFace.asi loaded`.
3. Stale caches or a custom Jason model can alter expected mesh layouts. Restore both protagonists to stock in VicePeds, then select only `Si.character` and wait for the rebuild to finish. Never delete saves or the entire `mods/rpf` folder manually.

---

### PowerShell 提示禁止运行脚本 / PowerShell blocks `.ps1` execution

Windows 默认执行策略可能阻止直接运行 `.ps1` 脚本。请在命令前加上 `-ExecutionPolicy Bypass`：

Windows' default execution policy may block `.ps1` scripts. Run them with `-ExecutionPolicy Bypass`:

```powershell
powershell -ExecutionPolicy Bypass -File .\installer\Install-SiMod.ps1 -Vodka 'D:\Games\VODKA\App' -CoreOnly -DryRun
```

---

### 提示导入器版本不符 / Unsupported VicePeds Importer

安装器会校验 `mods/Custom Characters/loader/importer.json` 中 `places` 指向的 VicePeds Importer 脚本（基准为 Importer `1.0.4`）。如果你修改过这些脚本或使用了其他版本，安装器会主动中止以避免覆盖你的本地改动。建议在干净的独立目录中安装测试。

The installer hashes the target VicePeds Importer scripts referenced by `mods/Custom Characters/loader/importer.json` (baseline: Importer `1.0.4`). If you customized those scripts or use a different version, the installer stops safely instead of overwriting your changes. Test on a clean separate installation to keep your existing edits intact.

---

### 卸载被拦截 / Uninstall stopped

- **仍在使用祀模型**：请先在 VicePeds 中将 Lucia 还原为原版，退出并等待 `places-built.txt` 更新后再执行卸载。
- **受管文件被外部修改**：安装器检测到受管文件哈希变化时会中止卸载。请保留 `.si-core` 目录与报错信息，与备份文件比对确认后再手动处理。

- **Si is still assigned**: Restore Lucia to the stock character in VicePeds, exit, and wait for `places-built.txt` to update before uninstalling.
- **Managed file modified externally**: The uninstaller stops if a tracked file no longer matches its recorded hash. Keep `.si-core` and the error message so you can compare against backups before making manual changes.
