@echo off
chcp 65001 >nul
title 错题管理系统启动器

echo.
echo ============================================
echo          错题管理系统一键启动
echo ============================================
echo.

cd /d "%~dp0"

echo [1/3] 检查Python环境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python未安装或未添加到环境变量
    pause
    exit /b 1
)
echo ✅ Python环境正常

echo.
echo [2/3] 启动后端服务...
start "后端服务" cmd /k "python run_backend.py"

timeout /t 3 /nobreak >nul

echo.
echo [3/3] 检查前端界面依赖...
python -c "import PyQt6" >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ PyQt6已安装，启动前端界面...
    start "前端界面" cmd /k "python run_frontend.py"
) else (
    echo ⚠️ PyQt6未安装，跳过前端界面
    echo   如需图形界面，请运行: pip install PyQt6
)

echo.
echo ============================================
echo          服务启动完成！
echo ============================================
echo.
echo 后端服务地址: http://localhost:8080
echo API文档地址: http://localhost:8080/docs
echo.
echo 按任意键退出启动器...
pause >nul