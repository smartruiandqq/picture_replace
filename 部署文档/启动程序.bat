@echo off
chcp 65001 >nul
title 图片文字替换系统启动器

echo ========================================
echo 图片文字替换系统启动器
echo ========================================
echo.

:: 设置conda环境名称（请根据实际环境名称修改）
set CONDA_ENV_NAME=your_env_name

:: 检查conda是否安装
where conda >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到conda命令，请确保已安装Anaconda或Miniconda
    echo 请参考安装文档进行conda安装
    pause
    exit /b 1
)

echo [信息] 正在激活conda环境: %CONDA_ENV_NAME%
call conda activate %CONDA_ENV_NAME%
if %errorlevel% neq 0 (
    echo [错误] 无法激活conda环境: %CONDA_ENV_NAME%
    echo 请检查环境名称是否正确，或运行以下命令查看可用环境:
    echo conda env list
    pause
    exit /b 1
)

echo [信息] 环境激活成功
echo [信息] 当前Python版本:
python --version

echo.
echo [信息] 正在启动图片文字替换系统...
echo.

:: 切换到脚本所在目录的上级目录（项目根目录）
cd /d "%~dp0.."

:: 检查必要文件是否存在
if not exist "run.py" (
    echo [错误] 未找到run.py文件，请确保在正确的项目目录中
    pause
    exit /b 1
)

if not exist "gui.py" (
    echo [错误] 未找到gui.py文件，请确保在正确的项目目录中
    pause
    exit /b 1
)

:: 启动GUI程序
python run.py --gui

:: 如果程序异常退出，显示错误信息
if %errorlevel% neq 0 (
    echo.
    echo [错误] 程序启动失败，错误代码: %errorlevel%
    echo 可能的原因:
    echo 1. Python依赖包未安装，请运行: pip install -r requirements.txt
    echo 2. Python版本不兼容
    echo 3. 配置文件有误
    echo.
    echo 请检查上述错误信息，或联系技术支持
)

echo.
echo 程序已退出，按任意键关闭窗口...
pause >nul