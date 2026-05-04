@echo off
setlocal

echo ============================================
echo Installer Python 3.6.8 + dependencies
echo Version: 1.0.0
echo For: Windows 7 (offline)
echo ============================================
echo.

if not exist "python-3.6.8-amd64.exe" (
    echo [ERROR] Python installer not found!
    echo Make sure python-3.6.8-amd64.exe is in this folder.
    pause
    exit /b 1
)

echo [1/4] Installing Python 3.6.8...
python-3.6.8-amd64.exe /quiet InstallAllUsers=1 PrependPath=1 Include_test=0 /norestart
if errorlevel 1 (
    echo [ERROR] Python installation failed!
    pause
    exit /b 1
)

timeout /t 5 /nobreak >nul

set PYTHON_DIR=C:\Python36
set PYTHON_EXE=%PYTHON_DIR%\python.exe

if not exist "%PYTHON_EXE%" (
    set PYTHON_DIR=C:\Program Files\Python36
    set PYTHON_EXE=%PYTHON_DIR%\python.exe
)

if not exist "%PYTHON_EXE%" (
    set PYTHON_DIR=C:\Program Files (x86)\Python36
    set PYTHON_EXE=%PYTHON_DIR%\python.exe
)

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python not installed!
    echo.
    echo Windows 7 requires reboot after Python installation.
    echo Please reboot your computer and run this installer again.
    echo.
    pause
    exit /b 1
)

if exist "%PYTHON_EXE%" (
    echo [INFO] Python 3.6 found at %PYTHON_DIR%
)
echo [OK] Python 3.6.8 installed.
echo.

:install_deps
echo [2/4] Upgrading pip...
"%PYTHON_EXE%" -m pip install --no-index --find-links=packages pip==21.3.1
if errorlevel 1 (
    echo [WARNING] Could not upgrade pip. Continuing...
)
echo.

echo [3/4] Installing dependencies from local packages...
"%PYTHON_EXE%" -m pip install --no-index --find-links=packages -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Dependency installation failed!
    pause
    exit /b 1
)
echo [OK] Dependencies installed.
echo.

echo [4/4] Verifying installation...
"%PYTHON_EXE%" -c "import openpyxl; import docx; import pandas; import yaml; import rich; print('All modules imported successfully!')"
if errorlevel 1 (
    echo [ERROR] Module import failed!
    pause
    exit /b 1
)
echo.

echo ============================================
echo Installation completed successfully!
echo Python: %PYTHON_EXE%
echo ============================================
echo.
echo To run the program:
echo   %PYTHON_EXE% main.py
echo.
pause
