# Windows wrapper: powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
$ErrorActionPreference = "Stop"
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { Write-Host "Node 20+ is required: https://nodejs.org  (winget install OpenJS.NodeJS.LTS)"; exit 1 }
# Python tools print and read Turkish/non-ASCII text: make UTF-8 the default for this user (issue #5).
if ($env:PYTHONUTF8 -ne "1") { [Environment]::SetEnvironmentVariable("PYTHONUTF8", "1", "User"); $env:PYTHONUTF8 = "1"; Write-Host "PYTHONUTF8=1 set for this user (UTF-8 for Python tools)" }
node "$PSScriptRoot\setup.mjs" @args
