@echo off
REM Build "Screenshot Tool.exe" into the dist\ folder.
cd /d "%~dp0"
echo Building Screenshot Tool.exe ...
python -m PyInstaller --noconfirm --clean "screenshot_tool.spec"
if errorlevel 1 (
    echo.
    echo BUILD FAILED.
    pause
    exit /b 1
)
echo.
echo Done. The app is at: "%~dp0dist\Screenshot Tool.exe"
pause
