@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Запуск Excel Word Generator с конфигурацией yul.yaml
echo ====================================================
D:\Python368\python.exe main.py --config configs/yul.yaml --no-interactive
pause
