@echo off
echo Installing Python 3.6.8 for Windows 7 (offline)...
echo.

REM Install Python 3.6.8 silently
python-3.6.8-amd64.exe /quiet InstallAllUsers=1 PrependPath=1 Include_test=0 /norestart

echo Python 3.6.8 installation completed.
echo.

REM Wait a moment for installation to complete
timeout /t 5 /nobreak > nul

echo Installing dependencies from local packages...
echo.

REM Install packages offline from packages folder one by one
for /f "tokens=*" %%i in (requirements.txt) do (
    echo Installing %%i...
    pip install --no-index --find-links=packages %%i
    if errorlevel 1 (
        echo Error installing %%i
    )
)

echo.
echo Installation complete!
echo.
echo To run the program:
echo python main.py
echo.
pause