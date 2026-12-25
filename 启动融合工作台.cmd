@echo off
cd /d "%~dp0"
if exist "D:\jieshiqi\envs\yolo\python.exe" (
"D:\jieshiqi\envs\yolo\python.exe" launch.py
) else (
python launch.py
)
if errorlevel 1 pause
