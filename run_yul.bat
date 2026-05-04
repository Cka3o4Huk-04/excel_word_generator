@echo off
setlocal

echo ====================================================
echo Excel Word Generator - yul.yaml
echo ====================================================

set PYTHON_EXE=C:\Python36\python.exe

if not exist "%PYTHON_EXE%" (
    set PYTHON_EXE=C:\Program Files\Python36\python.exe
)

if not exist "%PYTHON_EXE%" (
    set PYTHON_EXE=C:\Program Files (x86)\Python36\python.exe
)

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python 3.6 not found!
    echo Searched in:
    echo   C:\Python36
    echo   C:\Program Files\Python36
    echo   C:\Program Files (x86)\Python36
    echo.
    echo Please install Python 3.6.8 or update this bat file.
    pause
    exit /b 1
)

echo [INFO] Using Python: %PYTHON_EXE%
echo.

"%PYTHON_EXE%" main.py --config configs/yul.yaml --no-interactive
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if "%EXIT_CODE%"=="0" (
    echo [OK] Done.
) else (
    echo [ERROR] Exit code: %EXIT_CODE%
)
pause
endlocal
exit /b %EXIT_CODE%
