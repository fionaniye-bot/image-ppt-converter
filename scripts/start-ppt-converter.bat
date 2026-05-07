@echo off
chcp 65001 >nul
title 图片PPT转换器 - 启动器

echo ============================================
echo   图片PPT转换器 v2.0
echo   将NotebookLM图片PPT转换为可编辑PPTX
echo ============================================
echo.
echo  使用方式:
echo    方式1: 将PPTX文件拖拽到 convert-ppt.bat 图标上
echo    方式2: 双击 convert-ppt.bat 然后输入文件路径
echo    方式3: 在命令行中执行:
echo           convert-ppt.bat "C:\路径\文件.pptx"
echo.
echo  输出文件自动保存到 output\ 目录
echo.
echo ============================================
echo.
echo 按任意键打开转换脚本帮助...
pause >nul

start "" "%~dp0convert-ppt.bat"
