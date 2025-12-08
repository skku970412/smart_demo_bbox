param(
    [int]$Port = 5173
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location "$root/frontend"

Write-Host "VITE_DEMO=true 상태로 프론트 개발 서버를 실행합니다." -ForegroundColor Cyan
$env:VITE_DEMO = "true"

npm run dev -- --host --port $Port
