@echo off
cd /d "%~dp0"
py -m pip install --quiet -r requirements.txt && py -m dqlauncher
if errorlevel 1 pause
