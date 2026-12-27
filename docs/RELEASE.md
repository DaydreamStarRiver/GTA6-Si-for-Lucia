# 祀 v1.0.2 · 可选双角色模式

在离线故事模式中，可以让祀与女管理员同场，也可以继续单独使用祀。两种模式均保留游戏原声。

| 模式 | 所需文件 | 使用方式 |
| --- | --- | --- |
| 祀替换 Lucia | `Si-Core-v1.0.2.zip` | [单人安装](../README_zh-CN.md)，保留原版 Jason |
| 祀与女管理员同场 | 祀 Core ＋ [女版 Core v1.0.0-beta.1](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/v1.0.0-beta.1) | [双角色安装](DUAL.md)，只解压祀，用 `Install-Dual.ps1` 读取女版 ZIP |

请按各自发行页的 `SHA256SUMS.txt` 校验文件。**不要叠装两个单人版。** 切换时请先在 VicePeds 恢复原版角色，退出并等待重建完成，切回 `vodka.exe`，关闭启动器，用旧版附带的卸载脚本还原。安装器会检查重建占用、冲突记录及改名的角色文件。

已在独立环境验证开场同框、两人面部动画和女管理员的 F7 切换。关闭窗口时出现过挂起超时，尚未验证存档写入。请保留独立备份。

---

## Si v1.0.2 · Optional dual mode

Play as Si alone or pair her with the female Endministrator in offline story mode. Both modes keep the original audio.

| Mode | Files | Setup |
| --- | --- | --- |
| Si as Lucia | `Si-Core-v1.0.2.zip` | [Standalone guide](../README.md). Keep the original Jason. |
| Si and the Endministrator | Si Core + [AdminF Core v1.0.0-beta.1](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/v1.0.0-beta.1) | [Dual guide](DUAL.md). Extract only Si and pass the intact AdminF ZIP to `Install-Dual.ps1`. |

Verify each ZIP with `SHA256SUMS.txt` from its own release. **Do not stack the standalone installers.** Restore the original characters, exit and wait for the rebuild. Switch back to `vodka.exe`, close the launcher and use the previous uninstaller before switching. The installer checks for active rebuilds, conflicting records and renamed characters.

The opening scene, both facial drivers and F7 transitions with the Endministrator were tested in isolation. Window close can trigger a suspend timeout. Save writes remain unverified. Keep independent backups.

[开发者构建指南 / Build guide](../BUILD.md) · `Si-Source-v1.0.2.zip` · [模型署名 / Model credits](../CREDITS.md)

[祀 / Si](https://www.aplaybox.com/details/model/XDSY7uSnrc9V) · [女管理员 / Female Endministrator](https://www.aplaybox.com/details/model/jEku8mg1zrSn) · cy174 · *Arknights: Endfield* © Hypergryph
