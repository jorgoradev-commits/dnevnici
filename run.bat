@echo off
cd /d "%~dp0"
echo ====================================
echo   Dnevnici - HACCP Dnevnici
echo ====================================
echo.
python main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Greshka! Proverete dali Python e instaliran.
    pause
)
