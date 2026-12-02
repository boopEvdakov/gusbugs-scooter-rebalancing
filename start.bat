@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
where python >nul 2>nul
if errorlevel 1 (
  echo Python не найден. Установите Python 3.9+ с https://www.python.org/downloads/ ^(галочка "Add to PATH"^) и запустите снова.
  pause
  exit /b 1
)
python -c "import numpy" 2>nul
if errorlevel 1 (
  echo Устанавливаю зависимости...
  python -m pip install -r requirements.txt
)
if "%PORT%"=="" set PORT=8000
echo.
echo Открываю http://127.0.0.1:%PORT%/live.html и app.html  ^(закройте это окно, чтобы остановить сервер^)
start "" "http://127.0.0.1:%PORT%/live.html"
start "" "http://127.0.0.1:%PORT%/app.html"
python server\app.py
pause
