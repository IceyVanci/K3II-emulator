@echo off
rem PENTAX K-3 II host-demo UI - one-click launcher (v36.0 helper, 2026-12-20).
rem Double-click to start the four-window realscreen view; extra args go to run_ui.py.
rem e.g.   this.bat --ui-theme forest
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

set "PYEXE="
if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not defined PYEXE if exist "%ProgramFiles%\Python313\python.exe" set "PYEXE=%ProgramFiles%\Python313\python.exe"
if not defined PYEXE if exist "%ProgramFiles(x86)%\Python313\python.exe" set "PYEXE=%ProgramFiles(x86)%\Python313\python.exe"
if not defined PYEXE (
  for /f "delims=" %%I in ('where python 2^>nul') do if not defined PYEXE (
    "%%I" -c "import unicorn" >nul 2>nul && set "PYEXE=%%I"
  )
)
if defined PYEXE goto :have_python
if exist "%WINDIR%\py.exe" goto :use_py
where py >nul 2>nul && goto :use_py
echo [ERROR] Python 3.13 interpreter not found. Install Python 3.13 with unicorn + Pillow, or edit this file.
pause
exit /b 2

:use_py
py -3.13 run_ui.py --realscreen --auto --float-monitor --body-window --controls-window %*
goto :after_run

:have_python
"%PYEXE%" run_ui.py --realscreen --auto --float-monitor --body-window --controls-window %*

:after_run
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" (
  echo.
  echo [ERROR] run_ui.py exited with code %RC%.
  echo If the firmware image is missing: put p0_image.bin in _analysis\ and boot.k3s in _checkpoints\.
  pause
)
endlocal & exit /b %RC%
