# 祀与管理员同场 / Si with either Endministrator

[祀 / Si v1.0.3](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.3) · [男管理员 / AdminM beta.2](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/adminm-v1.0.0-beta.2) · [女管理员 / AdminF beta.2](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/v1.0.0-beta.2) · [中文首页](../README_zh-CN.md) · [English](../README.md)

**VODKA Continued 1.1.3** · 选一行，下载对应的两个 Core 包。两个安装器同名，解压的包决定你用哪一个。

Choose one row and download both Core archives. The two installers share a filename. Run the one in the package you extract.

| 组合 / Pair | 只解压 / Extract only | 保留原包 / Keep intact | 参数 / Option | Jason |
| --- | --- | --- | --- | --- |
| 祀 + 男版 / Male | `AdminM-Core-v1.0.0-beta.2.zip` | `Si-Core-v1.0.3.zip` | `-SiZip` | `Endmin.character` |
| 祀 + 女版 / Female | `Si-Core-v1.0.3.zip` | `AdminF-Core-v1.0.0-beta.2.zip` | `-AdminZip` | `AdminF.character` |

已有旧包也可复用。男版 beta.2 可读取祀 v1.0.2 的原 ZIP，祀 v1.0.3 可读取女版 beta.1 的原 ZIP。安装器只从第二份 ZIP 取角色文件。请勿重压、混用内核或叠装两份单人包。

AdminM beta.2 also accepts the original Si v1.0.2 ZIP. Si v1.0.3 also accepts the original AdminF beta.1 ZIP. The installer reads only the character from the second archive. Keep that ZIP intact, use the bundled runtime and avoid stacking standalone installations.

## 准备 / Before you start

**中文**

1. 按[首页](../README_zh-CN.md)准备游戏数据 1.0.2.1、VicePeds Importer 1.0.4 及依赖。保留 Continued 1.1.3 配套的 `shader-replace`，使用独立 App、导入器和测试存档，预留至少 15 GiB。按各自发行页的 `SHA256SUMS.txt` 分别校验两个 ZIP。
2. 切换模式前，在 VicePeds 还原所有主角，退出并等重建结束。切回原版内核，关闭启动器，用上次安装时的包卸载。安装前关闭游戏、启动器与角色构建工具。

**English**

1. Check the [requirements](../README.md) for game data 1.0.2.1, VicePeds Importer 1.0.4 and dependencies. Keep the matching `shader-replace` folder. Use a dedicated App, Importer and test saves with at least 15 GiB free. Verify each ZIP against its own release’s `SHA256SUMS.txt`.
2. Before switching modes, restore all original characters in VicePeds, exit and wait for the rebuild. Select the stock runtime, close the launcher and uninstall with the previous package. Close the game, launcher and builder before installing.

## 安装 / Install

只运行对应组合的命令。在解压后能看到 `installer` 和 `payload` 的目录打开 PowerShell，替换示例路径。复用旧 ZIP 时，请把示例文件名也换成实际版本。`$app` 指向包含 `vodka-continued.exe` 与 `mods` 的目录。

Run only the section for your pairing. Open PowerShell in the extracted folder containing `installer` and `payload`. Replace the example paths, including the ZIP filename if you are reusing an older archive. Point `$app` to the folder containing `vodka-continued.exe` and `mods`.

### 男版 / AdminM

在男版目录预检，`-SiZip` 指向祀的压缩包。 / In the AdminM folder, pass the Si ZIP to `-SiZip`.

~~~powershell
$app = 'D:\Test\VODKA\App'
$si = 'D:\Downloads\Si-Core-v1.0.3.zip'
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-Dual.ps1 -Vodka $app -SiZip $si -DryRun
~~~

看到 `Dry run OK. No writes.` 后，在同一窗口安装。 / Continue in the same window only after that message.

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-Dual.ps1 -Vodka $app -SiZip $si
~~~

### 女版 / AdminF

在祀的目录预检，`-AdminZip` 指向女版压缩包。 / In the Si folder, pass the AdminF ZIP to `-AdminZip`.

~~~powershell
$app = 'D:\Test\VODKA\App'
$admin = 'D:\Downloads\AdminF-Core-v1.0.0-beta.2.zip'
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-Dual.ps1 -Vodka $app -AdminZip $admin -DryRun
~~~

看到 `Dry run OK. No writes.` 后，在同一窗口安装。 / Continue in the same window only after that message.

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-Dual.ps1 -Vodka $app -AdminZip $admin
~~~

## 启用与排查 / Activate and troubleshoot

**中文**

1. 启动器选择 `vodka-dual.exe`。在 VicePeds 中将 Lucia 设为 `Si.character`，Jason 按上表选择。按提示退出，等待两人重建完毕再启动。仅男版支持用 `\` 摘戴面罩。
2. 如果只有外观、脸不动，检查当前内核和 `mods` 下的 `SiFace.asi`、`Endmin.asi`、`HeadCam.asi`。第一人称只使用 VODKA 的 F7。

**English**

1. Select `vodka-dual.exe` in the launcher. In VicePeds assign `Si.character` to Lucia and the file listed under Jason to his slot. Exit when prompted and wait for both characters to rebuild before restarting. Press `\` to toggle the mask on AdminM only.
2. For a static face, check the selected runtime and look for `SiFace.asi`, `Endmin.asi` and `HeadCam.asi` in `mods`. Use only VODKA F7 for first person.

## 卸载 / Remove

先按准备步骤还原两位主角并完成重建。切回 `vodka-continued.exe` 并关闭启动器。**男版从 AdminM 目录卸载，女版从祀目录卸载。** 保留 `.dual-core` 直至卸载完成。

Restore both original characters and wait for the rebuild. Select `vodka-continued.exe` and close the launcher. **Use the AdminM folder for the male pairing and the Si folder for the female pairing.** Keep `.dual-core` until removal finishes.

~~~powershell
$app = 'D:\Test\VODKA\App'
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Uninstall-Dual.ps1 -Vodka $app -DryRun
~~~

预检成功后再卸载。 / Run only after a successful preflight.

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Uninstall-Dual.ps1 -Vodka $app
~~~

## 已知限制 / Limitations

双角色共用图集，近景清晰度可能与单人模式不同。口型根据下颌运动估算。驾驶、战斗和剧情换装未全面验证。关窗时出现过挂起超时，存档完整性未经验证，请保留独立备份。

The shared atlas can reduce detail in close-ups. Mouth shapes follow jaw movement. Driving, combat and story outfits have limited test coverage. Closing the window has triggered suspend timeouts. Save integrity is unverified. Keep separate backups.
