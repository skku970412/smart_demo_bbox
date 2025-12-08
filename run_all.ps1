param(
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 5173
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

if (-not (Test-Path ".\\venv\\Scripts\\python.exe")) {
    Write-Error "venv가 없습니다. 먼저 가상환경을 만들어 주세요."
}

$env:PYTHONUNBUFFERED = "1"
$maxDim = $env:VIDEO_MAX_DIM
if ([string]::IsNullOrEmpty($maxDim)) {
    $maxDim = 640
}

Write-Host "비디오 해상도(<= $maxDim px) 정규화 중..." -ForegroundColor Cyan
try {
    .\venv\Scripts\python.exe -m backend.scripts.downscale_videos --max-dim $maxDim
}
catch {
    Write-Warning "영상 리사이즈 실패 - 기존 해상도로 진행합니다."
}

Write-Host "비디오 메타데이터/사전 추론 캐시 준비 중..." -ForegroundColor Cyan
try {
    .\venv\Scripts\python.exe -m backend.scripts.prepare_videos
}
catch {
    Write-Warning "영상 준비 스크립트 실행 실패 - 백엔드에서 실시간으로 처리합니다."
}

# 백엔드 Job
$backendJob = Start-Job -Name "backend" -ScriptBlock {
    param($rootPath, $port)
    Set-Location $rootPath
    $env:PYTHONUNBUFFERED = "1"
    .\venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port $port
} -ArgumentList $root, $BackendPort

# 프론트 Job
$frontendJob = Start-Job -Name "frontend" -ScriptBlock {
    param($rootPath, $port, $backendPort)
    Set-Location "$rootPath\frontend"
    $env:VITE_API_BASE = "http://localhost:$backendPort"
    $env:VITE_WS_BASE = "ws://localhost:$backendPort"
    $env:VITE_DEMO = "false"
    npm run dev -- --host --port $port
} -ArgumentList $root, $FrontendPort, $BackendPort

Write-Host "백엔드 -> http://localhost:$BackendPort (JobId $($backendJob.Id))" -ForegroundColor Green
Write-Host "프론트 -> http://localhost:$FrontendPort (JobId $($frontendJob.Id))" -ForegroundColor Green
Write-Host "로그 보기: Receive-Job -Id <JobId> -Keep" -ForegroundColor Yellow
Write-Host "중지: Stop-Job -Id <JobId>" -ForegroundColor Yellow
