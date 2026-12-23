@echo off
setlocal
set "ravenpy="
cd /d "%~dp0"
for /d %%D in ("%LocalAppData%\Programs\Python\Python3*" "%LocalAppData%\Python\pythoncore-3*" "%ProgramFiles%\Python3*" "C:\Python3*") do if exist "%%~fD\python.exe" call :probe "%%~fD\python.exe"
for %%P in (python.exe python3.exe) do for /f "delims=" %%F in ('where %%P 2^>nul ^| findstr /i /v /c:"WindowsApps"') do call :probe "%%F"
if defined ravenpy goto run
py -3 Raven.py --install
if errorlevel 1 pause
exit /b
:probe
if defined ravenpy exit /b
"%~1" -c "import tkinter; tkinter.Tk().destroy()" >nul 2>&1
if not errorlevel 1 set "ravenpy=%~1"
exit /b
:run
"%ravenpy%" Raven.py --install
if errorlevel 1 pause
