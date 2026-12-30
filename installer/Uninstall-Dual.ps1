[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Vodka,
    [string]$Python = "python",
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$tool = Join-Path $PSScriptRoot 'dual\manage.py'
$extra = @()
if ($DryRun) { $extra += '--dry' }
& $Python -I -B $tool uninstall --app $Vodka @extra
if ($LASTEXITCODE -eq 3) { exit 3 }  # Importer setup guidance already printed
if ($LASTEXITCODE -ne 0) { throw "Dual uninstall failed ($LASTEXITCODE)" }
