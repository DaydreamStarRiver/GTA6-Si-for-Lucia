# Si for Lucia

**English** · [简体中文](README_zh-CN.md) · [Download v1.0.3](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.3) · [Troubleshooting](docs/FAQ.md) · [Build guide](BUILD.md) · [Credits](CREDITS.md)

Play as Si from *Arknights: Endfield* in Lucia’s place in *GTA VI*. Si appears in free roam and story cutscenes, with facial animation driven by the original performance. The game’s audio stays intact.

| In-Game Outfit & Cutscene | Real-Time Eyes & Mouth Animation |
| :---: | :---: |
| ![In-game character preview](media/preview-outfit.jpg) | ![Real-time facial animation preview](media/preview-face.jpg) |

## Downloads for VODKA Continued 1.1.3

[Si v1.0.3](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.3) · [Male Endministrator · AdminM beta.2](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/adminm-v1.0.0-beta.2) · [Female Endministrator · AdminF beta.2](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/v1.0.0-beta.2)

Choose one row and download the **Core** archives it lists. Extract only the first package. Use the script in its `installer` folder and leave the second ZIP intact for dual mode.

| Characters | Extract | Keep zipped | Script and option | Launch |
| --- | --- | --- | --- | --- |
| Si | [Si](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.3) | — | `Install-SiMod.ps1 -CoreOnly` | `vodka-si.exe` |
| Male Endministrator | [AdminM](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/adminm-v1.0.0-beta.2) | — | `Install-EndminMod.ps1` | `vodka-endmin.exe` |
| Female Endministrator | [AdminF](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/v1.0.0-beta.2) | — | `Install-AdminF.ps1` | `vodka-AdminF.exe` |
| Si + male | **[AdminM](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/adminm-v1.0.0-beta.2)** | [Si](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.3) | `Install-Dual.ps1 -SiZip` | `vodka-dual.exe` |
| Si + female | **[Si](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.3)** | [AdminF](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/releases/tag/v1.0.0-beta.2) | `Install-Dual.ps1 -AdminZip` | `vodka-dual.exe` |

[Dual setup and removal](docs/DUAL.md) · [Standalone Endministrator setup and screenshots](https://github.com/DaydreamStarRiver/GTA6-Endministrator-for-Jason/blob/main/README.md)

The two `Install-Dual.ps1` scripts take different arguments. Follow the guide for paths and run `-DryRun` first. Both Endministrators use Jason’s slot, so choose only one.

Verify each ZIP against `SHA256SUMS.txt` from its own release. [Release notes](docs/RELEASE.md)

**Upgrading** · Use v1.0.3 with VODKA Continued 1.1.3. For VODKA 0.9.0 keep [v1.0.2](https://github.com/DaydreamStarRiver/GTA6-Si-for-Lucia/releases/tag/v1.0.2). Restore the original characters in VicePeds, wait for the rebuild, select your previous stock runtime, close the launcher and use the old uninstaller before switching.

Original model by [cy174 on Aplaybox](https://www.aplaybox.com/details/model/XDSY7uSnrc9V). Used with permission for this free, non-commercial mod. Please keep the attribution and do not redistribute the model separately. Character © Hypergryph.

## Features

- 107 mappings for Lucia’s scripted outfit changes. Some scenes still need testing.
- Timed blinks and eye tracking. Jaw movement blends three mouth shapes during dialogue.
- A separate `vodka-si.exe` runtime. The installer backs up four VicePeds Importer scripts before patching them and leaves the original executable, settings and saves intact.

## Known limitations

- Some outfits, animations or close-ups may show clipping or briefly revert to Lucia.
- Mouth shapes follow jaw movement, so individual speech sounds may not match exactly.
- Si alone keeps Jason on his original model. All three standalone installers patch the same Importer. Restore the original characters and uninstall the previous mode before switching.
- Both pairings were tested in the opening scene. F7 transitions were tested in game with AdminF. AdminM beta.2 mesh hiding and restoration were tested offline. Window close can trigger a suspend timeout. Save writes remain unverified. Use an isolated setup and keep backups.

## Compatibility

We confirmed the mod installs and runs on a laptop with a 6 GB RTX 3060. We did not benchmark it against the unmodified game.

We tested offline story mode with the setup below. The installer checks the Importer scripts and may reject modified copies.

| Component | Tested / Required Version | Notes |
|---|---|---|
| Game Data | Xbox `1.0.2.1` | Offline single-player |
| Runtime | [VODKA Continued](https://codefloe.com/ClemEsBot1/vodka-continued/releases/tag/vodka-continued-1.1.3) `1.1.3` | Stock `vodka-continued.exe` is never overwritten |
| Hook & Loaders | [ViceHook](https://github.com/0x000NULL/vicehook), Custom Characters, [vicerpf-modloader](https://github.com/0x000NULL/vicerpf-modloader) | Must already work with stock characters |
| Character Pipeline | [VicePeds](https://github.com/FrosttysBots/VicePeds) + Importer `1.0.4` (with `Pillow`) | Requires unmodified Importer `1.0.4` baseline scripts |
| OS & Tooling | Windows 10/11 x64, PowerShell 5.1 / 7, Python 3.11+ | Use `-Python` to pick an interpreter; reserve several GB free for initial archive build |

---

## Standalone installation · Lucia only

> Use a dedicated VODKA installation for testing, back up your saves, and confirm stock character swapping works in VicePeds first.

### 1. Download & Verify

Download **`Si-Core-v1.0.3.zip`** and **`SHA256SUMS.txt`**. Verify the SHA-256 hash matches `SHA256SUMS.txt`, then extract the ZIP into an **empty folder**.

```powershell
Get-FileHash .\Si-Core-v1.0.3.zip -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

### 2. Dry Run & Install

Double-click `Check-Si.cmd` in the extracted folder and drag `vodka-continued.exe` into the window for a read-only standalone check. The commands below also work.

Close the game, launcher and character builder. In File Explorer, open the extracted folder where you can see **both** `installer` and `payload`. Click the address bar, type `powershell` and press Enter.

Check the script path first. If it prints `False`, open the next folder inside the extracted ZIP and check again. Do not run this from the ZIP preview. `SHA256SUMS.txt` is only for checking the download.

```powershell
Test-Path -LiteralPath .\installer\Install-SiMod.ps1 -PathType Leaf
```

Continue only if the result was `True`. Paste the full path to the folder containing the original game runtime and `mods` when prompted.

```powershell
$app = (Read-Host 'VODKA folder').Trim().Trim('"')
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-SiMod.ps1 -Vodka "$app" -CoreOnly -DryRun
```

Wait for `Dry run OK. No writes.` and run the install command in the same window.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-SiMod.ps1 -Vodka "$app" -CoreOnly
```

**Version note** · Keep the stock Continued 1.1.3 `shader-replace` directory. Use the default compatibility renderer. Folder detection alone cannot confirm a version match. Leave the stock EXE under its original name.

### 3. Select Runtime & Enable In-Game

1. In **Settings → Launcher → Folders → VODKA core**, choose **`vodka-si.exe`** in the same folder. The stock runtime lacks the facial animation interface.
2. Launch the game, open the VicePeds menu, assign **`Si.character`** to Lucia, and exit the game.
3. Wait for VicePeds to finish building archives (several minutes on first run; wait until the builder console closes and `mods\Custom Characters\loader\places-built.txt` records `lucia si.character`), then relaunch.

> The installer adds the character and facial plugin to `mods`, patches 4 VicePeds Importer scripts, adds 3 helper modules, and stores backups and state in `.si-core`. Do not delete `.si-core`. Generated archives under `mods\rpf` are managed by VicePeds.

---

## Uninstall & Upgrade

1. Restore Lucia to the stock character in VicePeds and exit the game.
2. Wait for VicePeds to finish rebuilding: **confirm the builder process has exited and `mods\Custom Characters\loader\places-built.txt` no longer contains `lucia si.character`**.
3. Switch the launcher runtime back to stock `vodka-continued.exe` and close the launcher.
4. Open PowerShell in the extracted folder, set `$app` again, and run a dry run followed by uninstall for the standalone Core package.

```powershell
$app = 'D:\Games\VODKA\App'
powershell -ExecutionPolicy Bypass -File .\installer\Uninstall-SiMod.ps1 -CoreOnly -Vodka $app -DryRun
# Only continue after seeing "Dry run OK. No writes." above:
powershell -ExecutionPolicy Bypass -File .\installer\Uninstall-SiMod.ps1 -CoreOnly -Vodka $app
```

The uninstaller verifies every managed file before restoring backups, stops safely if another tool edited a tracked file, and can be safely re-run if interrupted mid-cleanup. Uninstall before upgrading, and recheck compatibility after VODKA updates.

---

## Developers & Source

Players can skip this section. To audit or rebuild `vodka-si.exe` and `SiFace.asi` from source, download the matching `Si-Source-v1.0.3.zip` and follow [BUILD.md](BUILD.md).

- See [Troubleshooting](docs/FAQ.md) or open an issue with redacted logs if you hit errors, missing outfits, or clipping.
- This is an unofficial, free fan project unaffiliated with Rockstar Games, Take-Two Interactive, Hypergryph, or upstream tool authors.
- Original code is licensed under GPL-3.0 ([LICENSE](LICENSE)). Third-party components and character assets remain subject to their own terms; see [CREDITS.md](CREDITS.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
