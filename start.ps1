# start.ps1 - Start RTRP backend + frontend (PowerShell)
# Usage: .\start.ps1

$Root = Split-Path -Parent $MyInvocation.MyCommand.Definition

Write-Host ""
Write-Host "RTRP - Starting services" -ForegroundColor Cyan
Write-Host "========================" -ForegroundColor Cyan

Write-Host ""
Write-Host "[1/2] Launching FastAPI backend (port 8000)..." -ForegroundColor Yellow

$backendArgs = @(
    "-NoExit",
    "-Command",
    ('$env:PYTHONPATH = ''' + $Root + '\backend''; Set-Location ''' + $Root + '\backend''; .\venv\Scripts\uvicorn.exe app.main:app --reload --host 0.0.0.0 --port 8000')
)
$backendProc = Start-Process powershell -ArgumentList $backendArgs -PassThru

Write-Host "[2/2] Launching React frontend (port 5173)..." -ForegroundColor Yellow

$frontendArgs = @(
    "-NoExit",
    "-Command",
    ('Set-Location ''' + $Root + '\frontend''; npm run dev')
)
$frontendProc = Start-Process powershell -ArgumentList $frontendArgs -PassThru

Start-Sleep -Seconds 3

Write-Host ""
Write-Host "========================" -ForegroundColor Green
Write-Host "Backend  ->  http://localhost:8000"
Write-Host "API docs ->  http://localhost:8000/docs"
Write-Host "Frontend ->  http://localhost:5173"
Write-Host "Admin    ->  http://localhost:5173/admin/login"
Write-Host "========================" -ForegroundColor Green
Write-Host "Admin credentials: admin / password" -ForegroundColor DarkGray
Write-Host ""
Write-Host "Close the two new terminal windows to stop services." -ForegroundColor DarkGray

