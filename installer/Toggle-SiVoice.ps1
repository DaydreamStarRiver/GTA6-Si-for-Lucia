# Optional local session only. The next shell is unaffected.
param([Parameter(Mandatory=$true)][string]$Vodka,[switch]$Off,[string]$Python='python')
$ErrorActionPreference = 'Stop'
if ($Off) {
    $env:SI_VOICE_PACK = $null
    $env:SI_VOICE_LOG = $null
    return
}
$bank = Join-Path $Vodka 'SiVoice'
& $Python -I -B (Join-Path $PSScriptRoot 'manage.py') check-installed-voice --app $Vodka
if ($LASTEXITCODE) { throw 'Missing or modified local voice bank' }
$env:SI_VOICE_PACK = Join-Path $bank 'bank.svm'
$env:LARP_OPUS = 'lib'
Write-Host 'Voice enabled for this PowerShell session only. Launch vodka-si.exe from this shell.'
