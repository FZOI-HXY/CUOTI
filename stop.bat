@echo off
chcp 65001 >nul
title 停止错题管理系统

echo.
echo ============================================
echo          停止错题管理系统服务
echo ============================================
echo.

echo [1/2] 停止后端服务 (端口 8080)...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8080" ^| findstr "LISTENING"') do (
    taskkill /f /pid %%a
    if %errorlevel% equ 0 (
        echo ✅ 已停止PID: %%a
    ) else (
        echo ❌ 停止失败
    )
)

echo.
echo [2/2] 停止前端界面...
taskkill /f /im python.exe /fi "WINDOWTITLE eq 前端界面" >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ 前端界面已停止
) else (
    echo ℹ️ 前端界面未运行或已停止
)

echo.
echo ============================================
echo          服务已停止
echo ============================================
echo.
pause