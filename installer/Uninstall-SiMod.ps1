[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Vodka,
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
& $Python -I -B $tool uninstall --app $Vodka --group $component @extra
if ($LASTEXITCODE -eq 3) { exit 3 }  # Importer setup guidance already printed
if ($LASTEXITCODE -ne 0) { throw "Si uninstall failed ($LASTEXITCODE)" }
