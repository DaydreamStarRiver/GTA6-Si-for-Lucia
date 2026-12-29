# Si for Lucia

## 1.0.3 · VODKA Continued Support

- Dual mode accepts both original AdminF beta.1 and beta.2 ZIPs and verifies the character digest.
- Rebased the standalone and dual runtimes on VODKA Continued 1.1.3. Keep v1.0.2 on the older 0.9.0 setup.
- Both installers and the Importer recognize `vodka-continued.exe`. The stock runtime stays in place.
- Added `Check-Si.cmd` for a read-only standalone install check. See [troubleshooting](docs/FAQ.md) for missing installer files.

## 1.0.2 · DualRC02

- 增加与女管理员 v1.0.0-beta.1 搭配使用的[双角色模式](docs/DUAL.md)。保留祀单人模式。
- Adds an optional dual mode for AdminF v1.0.0-beta.1 alongside Si standalone.

- 等待 VicePeds 重建结束后方可安装，检测管理员或双角色安装记录，卸载时识别改名的祀。角色、表情及原声保持不变。
- Stop during active rebuilds or conflicting installs. Detect renamed Si files on uninstall. The model, facial animations and audio remain unchanged.

## [1.0.1](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.1)

- Adjusted the eye attachment in Lucia’s local outfit file to reduce overlapping eyes in close-ups. The fix leaves the shared eye attachment intact.
- The importer stops if the expected eye attachment is missing, duplicated or linked to an unknown parent.
- To upgrade, restore Lucia in VicePeds, wait for the rebuild, then uninstall v1.0.0 before installing v1.0.1.

## [1.0.0](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.0)

- Play as Si in free roam and story cutscenes with 107 outfit mappings for Lucia.
- Added eye tracking, timed blinks and three mouth shapes driven by jaw movement.
- Included a separate runtime and an installer that backs up the VicePeds scripts it patches.
- Included a source archive with the matching runtime snapshot and facial data.

[版本说明](docs/RELEASE.md) · [Known limitations](README.md#known-limitations)
