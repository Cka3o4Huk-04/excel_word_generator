@echo off
setlocal

cd /d "%~dp0"

echo ====================================================
echo Excel Word Generator - Interactive Mode
echo Mode: Windows 7
echo ====================================================
echo.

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
    echo Please install Python 3.6.8 using install_win7.bat
    pause
    exit /b 1
)

echo [INFO] Using Python: %PYTHON_EXE%
echo.

if not exist "main.py" (
    echo [ERROR] main.py not found in current folder.
    pause
    exit /b 1
)

echo Starting interactive mode...
"%PYTHON_EXE%" main.py --interactive
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if "%EXIT_CODE%"=="0" (
    echo [OK] Interactive session completed successfully.
) else (
    echo [ERROR] Exit code: %EXIT_CODE%
)
pause
endlocal
exit /b %EXIT_CODE%
