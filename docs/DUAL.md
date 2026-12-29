# 祀与女管理员同场 / Dual characters

**[Si Core v1.0.3](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.3)**　[中文单人指南](../README_zh-CN.md) · [Si only](../README.md) · [AdminF Core](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/v1.0.0-beta.2)

**已有女管 beta.1 的玩家可以直接沿用原 ZIP。** 祀 v1.0.3 同时接受官方 AdminF beta.1 和 beta.2。双角色安装器仅提取模型，运行时与插件都来自祀包。男管 beta.1 仍需 VODKA 0.9.0、祀 v1.0.2 和男管自带的双角色安装器。

**Already have AdminF beta.1?** Use its original ZIP. Si v1.0.3 accepts both published AdminF archives. Only the character is imported. Si supplies the runtime and plugins. AdminM beta.1 still requires VODKA 0.9.0, Si v1.0.2 and the AdminM dual installer.

先按各自发行页的 `SHA256SUMS.txt` 校验两个 ZIP。 / Check each ZIP against the checksums on its own release page.

本模式同时替换 Lucia 和 Jason。使用对应的 Si Core 解压目录及未修改的 `AdminF-Core-v1.0.0-beta.2.zip`。管理员包保持压缩状态，安装器只取其中的女版角色文件。保留原声，暂不支持面罩切换。切勿运行两个单人安装器。

This mode pairs Si as Lucia with the female Endministrator as Jason. Extract Si Core only. Keep the exact AdminF Core ZIP intact. The installer reads only its character file after validating the ZIP. Original audio stays in place. No mask toggle. Do not run either standalone installer in dual mode.

## 准备 / Before you start

- 按主指南准备 VODKA Continued 1.1.3、游戏 1.0.2.1、VicePeds Importer 1.0.4 和加载器。请用独立 App、独立导入器和测试数据，预留至少 15 GiB 用于重建。关闭游戏、启动器与构建工具。
- 若已安装单人版，先在 VicePeds 恢复原版角色，退出并等待重建完成。切回 `vodka-continued.exe`，关闭启动器，使用原安装器卸载。不要删除备份目录。
- Follow the main guide for dependencies. Use a dedicated App and Importer, isolated data and at least 15 GiB of free space for rebuilding. Close the game, launcher and builder. Restore original characters in VicePeds before switching modes, exit, wait for the rebuild, switch to `vodka-continued.exe`, close the launcher and remove the previous mod with its own uninstaller.

## 安装 / Install

在解压后的 Si Core 目录打开 PowerShell，改成自己的路径。先预检，成功后在同一窗口安装。 / In the extracted Si Core folder, edit these paths and run the preflight first.

~~~powershell
$app = 'D:\Test\VODKA\App'
$admin = 'D:\Downloads\AdminF-Core-v1.0.0-beta.2.zip'
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-Dual.ps1 -Vodka $app -AdminZip $admin -DryRun
~~~

仅在预检成功后执行 / After the preflight succeeds

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-Dual.ps1 -Vodka $app -AdminZip $admin
~~~

启动 `vodka-dual.exe`，在 VicePeds 分别指定下表中的两个文件，按提示退出。等待两位角色都重建完毕后重新启动。第一人称只用 VODKA 的 F7。

Launch `vodka-dual.exe`, assign both characters in VicePeds, exit as prompted and wait for both rebuilds to finish before restarting. Use only VODKA F7 for first person.

| 槽位 / Slot | 选择 / Selection |
| --- | --- |
| Lucia | `Si.character` |
| Jason | `AdminF.character` |

## 还原 / Remove

先恢复两位主角，退出并等重建结束。切回 `vodka-continued.exe`，关闭启动器。先预检，通过后再卸载。保留 `.dual-core` 直至卸载完成。

Restore both original characters, exit and wait for completion. Select `vodka-continued.exe` and close the launcher. Keep `.dual-core` intact until removal finishes. Use the second command only if the first succeeds.

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Uninstall-Dual.ps1 -Vodka $app -DryRun
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Uninstall-Dual.ps1 -Vodka $app
~~~

## 范围 / Scope

双角色共用图集，近景清晰度可能与单人模式不同。五元音由下颌运动混合，未逐音素同步。未全面验证驾驶、战斗及所有剧情服装。早期环境关闭时有挂起超时记录，存档完整性尚未验证，请保留独立备份。

Both characters share an atlas, so close-ups may differ from standalone mode. Vowels follow jaw motion. Driving, combat and every story outfit have not been exhaustively tested. Earlier builds showed a suspend timeout on exit. Save integrity remains unverified. Keep independent backups.
