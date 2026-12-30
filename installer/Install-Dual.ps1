[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Vodka,
    [Parameter(Mandatory=$true)][string]$AdminZip,
    [string]$Python = "python",
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$tool = Join-Path $PSScriptRoot 'dual\pair.py'
$extra = @()
if ($DryRun) { $extra += '--dry' }
& $Python -I -B $tool --admin $AdminZip --app $Vodka @extra
if ($LASTEXITCODE -eq 3) { exit 3 }  # Importer setup guidance already printed
if ($LASTEXITCODE -ne 0) { throw "Dual install failed ($LASTEXITCODE)" }
