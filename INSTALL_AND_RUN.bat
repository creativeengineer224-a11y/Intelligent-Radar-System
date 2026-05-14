@echo off
color 0A
cls
echo.
echo  ================================================
echo   INTELLIGENT RADAR SYSTEM — Auto Setup
echo  ================================================
echo.
echo  Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [!] Python not found!
    echo  [?] Download from: https://www.python.org/downloads/
    echo      Make sure to check "Add Python to PATH" during install
    pause
    exit
)
echo  [OK] Python found.
echo.
echo  Installing required libraries...
echo  ------------------------------------------------
pip install pyserial matplotlib numpy
echo  ------------------------------------------------
echo.
echo  [OK] All libraries installed!
echo.
echo  ================================================
echo   HOW TO RUN
echo  ================================================
echo.
echo  1. Upload radar_arduino\radar_arduino.ino to Arduino
echo  2. Connect Arduino via USB
echo  3. Run:  python intelligent_radar_python.py
echo.
echo  When menu appears:
echo    Type 2  to see your COM port number
echo    Type 1  to start radar scan
echo    Type 0  to exit
echo.
echo  ================================================
pause
python intelligent_radar_python.py
