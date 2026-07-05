@echo off
REM Launch the tool from source with no console window (runs in the tray).
cd /d "%~dp0"
start "" pythonw.exe "%~dp0run.py"
