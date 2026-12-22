$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "Comprobando backend..." -ForegroundColor Cyan
Push-Location backend
python -m pytest -q
Pop-Location

Write-Host "Comprobando frontend..." -ForegroundColor Cyan
Push-Location frontend
npm.cmd run build
Pop-Location

Write-Host "Comprobando API..." -ForegroundColor Cyan
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health"
