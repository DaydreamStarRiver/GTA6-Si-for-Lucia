[CmdletBinding()]
param(
    [string]$Python = "python",
    [switch]$CoreOnly,
    [switch]$VoiceOnly,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
if ($CoreOnly -and $VoiceOnly) { throw 'Choose only one component' }
$component = if ($CoreOnly) { 'core' } elseif ($VoiceOnly) { 'voice' } else { 'auto' }
$tool = Join-Path $PSScriptRoot 'manage.py'
$extra = @()
if ($DryRun) { $extra += '--dry' }
& $Python -I -B $tool verify --group $component @extra
if ($LASTEXITCODE -ne 0) { throw "Si verify failed ($LASTEXITCODE)" }
