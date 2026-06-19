<#
错题管理系统一键启动脚本
#>

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "          错题管理系统一键启动" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

Set-Location $PSScriptRoot

Write-Host "[1/3] 检查Python环境..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Python环境正常: $pythonVersion" -ForegroundColor Green
}
catch {
    Write-Host "❌ Python未安装或未添加到环境变量" -ForegroundColor Red
    Read-Host "按任意键退出..."
    exit 1
}

Write-Host ""
Write-Host "[2/3] 启动后端服务..." -ForegroundColor Yellow
Start-Process -FilePath "cmd.exe" -ArgumentList "/k python run_backend.py" -WindowStyle Normal -WorkingDirectory $PSScriptRoot

Start-Sleep -Seconds 3

Write-Host ""
Write-Host "[3/3] 检查前端界面依赖..." -ForegroundColor Yellow
try {
    python -c "import PyQt6"
    Write-Host "✅ PyQt6已安装，启动前端界面..." -ForegroundColor Green
    Start-Process -FilePath "cmd.exe" -ArgumentList "/k python run_frontend.py" -WindowStyle Normal -WorkingDirectory $PSScriptRoot
}
catch {
    Write-Host "⚠️ PyQt6未安装，跳过前端界面" -ForegroundColor Yellow
    Write-Host "   如需图形界面，请运行: pip install PyQt6" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "          服务启动完成！" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "后端服务地址: http://localhost:8080" -ForegroundColor Green
Write-Host "API文档地址: http://localhost:8080/docs" -ForegroundColor Green
Write-Host ""
Read-Host "按任意键退出启动器..."