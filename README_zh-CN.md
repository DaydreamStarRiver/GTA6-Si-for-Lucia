# Si for Lucia · 祀

[English](README.md) · **简体中文** · [下载 v1.0.2](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.2) · [常见问题](docs/FAQ.md) · [构建指南](BUILD.md) · [署名与许可](CREDITS.md)

> **双角色模式**　可同时用祀替换 Lucia、女管理员替换 Jason。请另取[女管理员 v1.0.0-beta.1](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/v1.0.0-beta.1)，保留 ZIP，按[双角色安装指南](docs/DUAL.md)操作。只玩祀则沿用下方单人步骤。两个入口二选一。

在《GTA VI》故事模式中，用《明日方舟：终末地》的祀替换 Lucia。自由探索和剧情过场保留游戏原声，角色会随对白改变口型。

| 实机外观与过场效果 | 实时眨眼、视线与口型动画 |
| :---: | :---: |
| ![实机角色外观](media/preview-outfit.jpg) | ![实时面部与眼部动画](media/preview-face.jpg) |

## 选择安装模式

| 玩法 | 下载 | 安装入口 |
| --- | --- | --- |
| 只替换 Lucia | [祀 Core](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.2) | 下方 `Install-SiMod.ps1` |
| 祀和女管理员同时登场 | [祀 Core](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.2) ＋ [女管理员 Core](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/v1.0.0-beta.1) | [双角色指南](docs/DUAL.md)中的 `Install-Dual.ps1` |

每份 ZIP 用对应发行页的 `SHA256SUMS.txt` 校验。[版本说明](docs/RELEASE.md)

**升级建议**　v1.0.2 增加双角色模式和安装保护。只玩祀且 v1.0.1 运行正常时可以保留旧版。切换版本前请先恢复原版角色，等待重建结束，再用旧版卸载器还原文件。

原模型由 [cy174 制作并发布于模之屋](https://www.aplaybox.com/details/model/XDSY7uSnrc9V)。经作者同意，本模组对模型进行了格式转换、骨骼重绑和材质调整，免费供非商业使用。请保留署名，勿拆出模型单独分发。角色版权归鹰角网络所有。

## 功能

- 为 Lucia 的剧情换装配置了 107 条映射规则，尚未逐场验证。
- 祀会定时眨眼，视线跟随游戏角色。说话时，下颌动作会带动展唇、收唇和张口三种口型。
- `vodka-si.exe` 与原版运行时并存。安装器会备份并修补 4 个 VicePeds Importer 脚本，保留原版启动程序、设置和存档。

## 已知限制

- 部分换装、特殊动作或近距离镜头下可能穿模，或暂时显示原版 Lucia。
- 口型根据下颌运动估算，无法精确对应每个音素。
- 单人模式保留原版 Jason。两个单人安装器会修改同一套导入脚本，禁止叠装。切换模式前必须先恢复原版角色并用旧安装器卸载。
- 双角色模式已验证开场同框和女管理员 F7 往返。关闭窗口时出现过挂起超时，存档写入未验证。请使用独立环境并备份存档。

## 兼容性

已在 RTX 3060 Laptop（6 GB）笔记本上验证安装和运行。测试没有对比原版帧率，无法据此评估模组的性能开销。

以下为离线单人模式的测试环境。安装器会检查 Importer 脚本，已修改的版本可能无法通过预检。

| 组件 | 实测 / 要求版本 | 说明 |
|---|---|---|
| 游戏数据 | Xbox `1.0.2.1` | 离线单人环境 |
| 运行时 | [VODKA](https://github.com/skuza-oss/vodka) `0.9.0` | 安装器不会覆盖原版 `vodka.exe` |
| 钩子与加载器 | [ViceHook](https://github.com/0x000NULL/vicehook)、Custom Characters、[vicerpf-modloader](https://github.com/0x000NULL/vicerpf-modloader) | 需已正常安装并可加载原版角色 |
| 角色工具 | [VicePeds](https://github.com/FrosttysBots/VicePeds) + Importer `1.0.4`（含 `Pillow`） | 仅接受原版 Importer `1.0.4` 基准脚本 |
| 系统与工具 | Windows 10/11 x64、PowerShell 5.1 / 7、Python 3.11+ | 可通过 `-Python` 指定解释器；首次重建归档需预留数 GB 磁盘空间 |

---

## 单人安装 · 只替换 Lucia

> 安装前建议使用独立的 VODKA 目录并备份当前存档，先用原版角色确认 VicePeds 切换正常。

### 1. 下载并校验压缩包

准备好 **`Si-Core-v1.0.2.zip`** 和 **`SHA256SUMS.txt`**，在下载目录运行 PowerShell 核对哈希一致后，解压到任意**空目录**。

```powershell
Get-FileHash .\Si-Core-v1.0.2.zip -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

### 2. 预检并安装

关闭游戏、启动器和角色构建工具。在解压目录中打开 PowerShell，将下方 `$app` 改为包含原版 `vodka.exe` 和 `mods` 的目录，**先运行预检并确认输出 `Dry run OK. No writes.` 后再执行正式安装**：

```powershell
$app = 'D:\Games\VODKA\App'
powershell -ExecutionPolicy Bypass -File .\installer\Install-SiMod.ps1 -Vodka $app -CoreOnly -DryRun
# 确认上方输出 "Dry run OK. No writes." 后再执行下一行：
powershell -ExecutionPolicy Bypass -File .\installer\Install-SiMod.ps1 -Vodka $app -CoreOnly
```

### 3. 切换内核并在游戏内启用

1. 在启动器中将内核路径改为同目录下的 **`vodka-si.exe`**（原版启动参数、画质、键位与存档保持不变；误选原版 `vodka.exe` 时只有角色外观而无实时面部动画）。
2. 启动游戏，打开 VicePeds 菜单为 Lucia 选择 **`Si.character`**，然后退出游戏。
3. 等待 VicePeds 自动完成角色归档构建（首次构建通常耗时数分钟，待重建窗口自动关闭且 `mods\Custom Characters\loader\places-built.txt` 中已写入 `lucia si.character` 后，重新启动游戏即可）。

> 安装器会在 `mods` 目录写入角色与表情插件、修补 VicePeds Importer 的 4 个脚本并加入 3 个辅助模块，同时在 `.si-core` 目录保存原文件备份与状态清单。请勿手动删除 `.si-core`；`mods\rpf` 下生成的归档由 VicePeds 自行管理。

---

## 卸载与升级

1. 先在 VicePeds 菜单中将 Lucia 切回原版角色并退出游戏。
2. 等待 VicePeds 完成归档还原：**确认重建控制台/进程已退出，且 `mods\Custom Characters\loader\places-built.txt` 中不再包含 `lucia si.character`**。
3. 在启动器中将内核路径切回原版 `vodka.exe`，关闭启动器。
4. 在解压目录打开 PowerShell，重新指定 `$app` 并执行预检与卸载（这里仅卸载 Core）：

```powershell
$app = 'D:\Games\VODKA\App'
powershell -ExecutionPolicy Bypass -File .\installer\Uninstall-SiMod.ps1 -CoreOnly -Vodka $app -DryRun
# 确认上方输出 "Dry run OK. No writes." 后再执行下一行：
powershell -ExecutionPolicy Bypass -File .\installer\Uninstall-SiMod.ps1 -CoreOnly -Vodka $app
```

卸载程序会先校验所有受管文件再恢复备份，若检测到文件被其他工具改动会安全中止；即使中途异常中断也可安全重试。升级版本前请先卸载旧版；VODKA 更新后需重新确认兼容性。

---

## 开发者与源码

普通玩家无需关注此节。需要审计或重新编译 `vodka-si.exe`、`SiFace.asi` 的开发者，请下载同版本 `Si-Source-v1.0.2.zip` 并参阅 [构建指南（BUILD.md）](BUILD.md)。

- 遇到问题请先查看 [常见问题（docs/FAQ.md）](docs/FAQ.md)，或提交 Issue。分享日志前请隐去用户名、本机路径和账号信息。
- 本项目为非官方免费同人开源项目，与 Rockstar Games、Take-Two Interactive、鹰角网络及各上游工具作者无隶属关系。
- 代码部分遵循 GPL-3.0（[LICENSE](LICENSE)）；第三方组件与模型素材遵循各自条款，详见 [CREDITS.md](CREDITS.md) 与 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
