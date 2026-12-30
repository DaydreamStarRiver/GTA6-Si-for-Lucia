[CmdletBinding()]
param([string]$Vodka, [string]$Python="python")
$ErrorActionPreference="Stop"
$scriptPath=Join-Path $PSScriptRoot 'Install-SiMod.ps1'
$payload=Join-Path (Split-Path -Parent $PSScriptRoot) 'payload\core\Si.character'
if(!(Test-Path -LiteralPath $scriptPath -PathType Leaf) -or !(Test-Path -LiteralPath $payload -PathType Leaf)){
    throw 'Extract all of Si-Core-v1.0.3.zip first. Check-Si.cmd must sit next to the installer and payload folders.'
}
Write-Host 'Si for Lucia - standalone check only. Close VODKA and the character builder first.'
if(!$Vodka){$Vodka=Read-Host 'Paste the full path of your VODKA folder or drag the runtime EXE here'}
$Vodka=$Vodka.Trim().Trim('"')
if(!$Vodka -or ![IO.Path]::IsPathRooted($Vodka)){throw 'A full local path is required.'}
$item=Get-Item -LiteralPath $Vodka
if(!$item.PSIsContainer){
    if($item.Name -notin @('vodka.exe','vodka-continued.exe')){throw 'Choose vodka.exe or vodka-continued.exe, not the launcher.'}
    $item=$item.Directory
}
$app=$item.FullName
if(!(Test-Path -LiteralPath (Join-Path $app 'mods') -PathType Container)){
    Write-Host 'Missing mods folder. Choose the runtime folder with ViceHook and VicePeds Mod 1.0.4 installed.'
    exit 3
}
& $Python -I -B -c 'import sys;sys.exit(int(sys.version_info < (3,11)))'
if($LASTEXITCODE){throw 'Python 3.11 or later is required.'}
& $scriptPath -Vodka $app -Python $Python -CoreOnly -DryRun
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host 'The check did not install anything. It cannot test runtime or shader compatibility.'
Write-Host 'Use v1.0.3 with Continued 1.1.3 and its matching shaders. For VODKA 0.9.0 keep Si v1.0.2.'
