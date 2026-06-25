#
# Cursor CLI Vietnamese IME Fix — Windows installer
#

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$PythonCmd = $null

foreach ($cmd in @("python3", "python", "py")) {
    try {
        $null = & $cmd --version 2>&1
        $PythonCmd = $cmd
        break
    } catch {}
}

if (-not $PythonCmd) {
    Write-Host "[ERROR] Không tìm thấy Python. Cài tại https://python.org/downloads" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Cursor CLI Vietnamese IME Fix"
Write-Host ""

$env:PYTHONIOENCODING = "utf-8"

Set-Location $ScriptDir
& $PythonCmd patcher.py
$exitCode = $LASTEXITCODE

Write-Host ""
Write-Host "Chạy lại patch:"
Write-Host "  $PythonCmd $ScriptDir\patcher.py"
Write-Host "Khôi phục:"
Write-Host "  $PythonCmd $ScriptDir\patcher.py --restore"
Write-Host ""

exit $exitCode
