[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Build,
    [Parameter(Mandatory=$true)][string]$SiCharacter,
    [Parameter(Mandatory=$true)][string]$Snapshot,
    [Parameter(Mandatory=$true)][string]$OutDir,
    [string]$Python='python'
)
$ErrorActionPreference='Stop'
& $Python -B (Join-Path $PSScriptRoot 'release.py') $Build $SiCharacter $Snapshot $OutDir
if ($LASTEXITCODE) { throw 'Build failed. Do not distribute partial output.' }
