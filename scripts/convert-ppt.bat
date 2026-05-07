@echo off
chcp 65001 >nul
title 图片PPT转换器 - Image PPT Converter
setlocal enabledelayedexpansion

set PROJECT_DIR=%~dp0
set OUTPUT_DIR=%PROJECT_DIR%output

:: 确保输出目录存在
if not exist "%OUTPUT_DIR%" mkdir "%OUTPUT_DIR%"

:: 获取输入文件路径
if "%~1"=="" (
    echo ============================================
    echo   图片PPT转换器 v2.0
    echo   将NotebookLM图片PPT转换为可编辑PPTX
    echo ============================================
    echo.
    echo 请将PPTX文件拖拽到此窗口，然后按回车：
    set /p "INPUT_FILE="
    if "!INPUT_FILE!"=="" (
        echo 未输入文件，退出。
        pause
        exit /b 1
    )
    REM Remove quotes if present
    set "INPUT_FILE=!INPUT_FILE:"=!"
) else (
    set "INPUT_FILE=%~1"
)

:: 验证文件存在
if not exist "!INPUT_FILE!" (
    echo [错误] 文件不存在: !INPUT_FILE!
    pause
    exit /b 1
)

:: 提取文件名和路径
set "FULLPATH=!INPUT_FILE!"
for %%F in ("!FULLPATH!") do set "BASENAME=%%~nF"
for %%F in ("!FULLPATH!") do set "FILEEXT=%%~xF"

:: 检查是否为PPTX文件
if /i not "!FILEEXT!"==".pptx" (
    echo [警告] 文件不是PPTX格式: !FILEEXT!
    echo 继续尝试转换...
)

:: 生成带时间戳的输出文件名
set "TIMESTAMP=%DATE:~0,4%%DATE:~5,2%%DATE:~8,2%_%TIME:~0,2%%TIME:~3,2%%TIME:~6,2%"
set "TIMESTAMP=!TIMESTAMP: =0!"
set "OUTPUT_FILE=%OUTPUT_DIR%\%BASENAME%_%TIMESTAMP%_editable.pptx"

echo.
echo 输入: !FULLPATH!
echo 输出: !OUTPUT_FILE!
echo.
echo 正在初始化 OCR 引擎（首次加载需下载模型）...
echo.

:: 切换到项目目录
cd /d "%PROJECT_DIR%"

:: 运行转换
python -m image_ppt_converter "!FULLPATH!" "!OUTPUT_FILE!" --verbose

:: 检查结果
if %ERRORLEVEL% equ 0 (
    echo.
    echo ============================================
    echo  ✅ 转换成功！
    echo ============================================
    echo  输出文件: !OUTPUT_FILE!
    echo.
    echo  正在打开输出目录...
    start explorer /select,"!OUTPUT_FILE!"
) else (
    echo.
    echo ============================================
    echo  ❌ 转换失败，请查看上方日志了解详情
    echo ============================================
)

echo.
pause
