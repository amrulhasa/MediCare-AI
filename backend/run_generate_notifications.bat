@echo off
setlocal

set "BACKEND_DIR=%~dp0"
set "PROJECT_ROOT=%BACKEND_DIR%.."
set "PYTHON=%PROJECT_ROOT%\.venv\Scripts\python.exe"
set "LOG_DIR=%BACKEND_DIR%logs"

if not exist "%PYTHON%" (
    echo Python virtual environment not found: %PYTHON%
    exit /b 1
)

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

cd /d "%BACKEND_DIR%"

"%PYTHON%" manage.py generate_notifications >> "%LOG_DIR%\notification_scheduler.log" 2>&1

endlocal
