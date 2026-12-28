@echo off
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo 파이썬이 없습니다. python.org 에서 먼저 설치해 주세요.
  pause
  exit /b 1
)
py w21_alert.py --summary
pause
