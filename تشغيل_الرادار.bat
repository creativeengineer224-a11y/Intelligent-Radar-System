@echo off
chcp 65001 >nul
color 0A
cls

echo.
echo  ================================================
echo   INTELLIGENT RADAR SYSTEM
echo  ================================================
echo.

:: Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [!] Python غير مثبت على جهازك
    echo.
    echo  جاري تثبيت Python تلقائياً...
    echo.
    winget install -e --id Python.Python.3.12 --silent --accept-source-agreements --accept-package-agreements
    if %errorlevel% neq 0 (
        echo.
        echo  [!] فشل التثبيت التلقائي
        echo  [?] حمّل Python يدوياً من:
        echo      https://www.python.org/downloads/
        echo      وتأكد من تفعيل "Add Python to PATH"
        echo.
        pause
        exit
    )
    echo  [OK] تم تثبيت Python
    echo.
)

echo  [OK] Python موجود
echo.
echo  جاري تثبيت المكتبات المطلوبة...
python -m pip install pyserial matplotlib numpy -q
echo  [OK] المكتبات جاهزة
echo.
echo  جاري تشغيل نظام الرادار...
echo  ================================================
echo.

python "%~dp0RADAR_SYSTEM.py"
pause
