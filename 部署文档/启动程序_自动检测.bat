@echo off
chcp 65001 >nul
title 图片文字替换系统启动器

echo ========================================
echo 图片文字替换系统启动器 (自动检测版本)
echo ========================================
echo.

:: 检查conda是否安装
where conda >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到conda命令，请确保已安装Anaconda或Miniconda
    echo 请参考安装文档进行conda安装
    pause
    exit /b 1
)

:: 切换到脚本所在目录的上级目录（项目根目录）
cd /d "%~dp0.."

:: 检查必要文件是否存在
if not exist "run.py" (
    echo [错误] 未找到run.py文件，请确保在正确的项目目录中
    pause
    exit /b 1
)

:: 尝试自动检测合适的conda环境
echo [信息] 正在检测可用的conda环境...

:: 首先尝试常见的环境名称
set FOUND_ENV=
for %%e in (image_generator img_gen python39 python310 python311 base) do (
    call conda activate %%e >nul 2>&1
    if !errorlevel! equ 0 (
        :: 检查是否安装了必要的包
        python -c "import PIL, pandas, yaml" >nul 2>&1
        if !errorlevel! equ 0 (
            set FOUND_ENV=%%e
            echo [信息] 找到合适的环境: %%e
            goto :found_env
        ) else (
            echo [警告] 环境 %%e 缺少必要的Python包
        )
    )
)

:: 如果没找到，列出所有环境让用户选择
if "%FOUND_ENV%"=="" (
    echo.
    echo [信息] 未找到预配置的环境，以下是所有可用环境:
    conda env list
    echo.
    set /p FOUND_ENV="请输入要使用的环境名称: "
    if "%FOUND_ENV%"=="" (
        echo [错误] 未输入环境名称
        pause
        exit /b 1
    )
)

:found_env
echo [信息] 正在激活conda环境: %FOUND_ENV%
call conda activate %FOUND_ENV%
if %errorlevel% neq 0 (
    echo [错误] 无法激活conda环境: %FOUND_ENV%
    pause
    exit /b 1
)

echo [信息] 环境激活成功
echo [信息] 当前Python版本:
python --version

:: 检查依赖包
echo [信息] 检查依赖包...
python -c "import PIL, pandas, yaml, tkinter" >nul 2>&1
if %errorlevel% neq 0 (
    echo [警告] 部分依赖包可能缺失，正在尝试安装...
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [错误] 依赖包安装失败，请手动运行: pip install -r requirements.txt
        pause
        exit /b 1
    )
)

echo.
echo [信息] 正在启动图片文字替换系统...
echo.

:: 启动GUI程序
python run.py --gui

:: 如果程序异常退出，显示错误信息
if %errorlevel% neq 0 (
    echo.
    echo [错误] 程序启动失败，错误代码: %errorlevel%
    echo 可能的原因:
    echo 1. Python依赖包未安装完整
    echo 2. Python版本不兼容
    echo 3. 配置文件有误
    echo 4. 缺少必要的输入文件
    echo.
    echo 请检查上述错误信息，或联系技术支持
)

echo.
echo 程序已退出，按任意键关闭窗口...
pause >nul