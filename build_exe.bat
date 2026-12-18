@echo off
setlocal
cd /d "%~dp0"
set "PY=py -3"
%PY% -c "import sys, sqlite3, tkinter; sys.exit(sys.version_info < (3, 9))" >nul 2>nul
if not errorlevel 1 goto python_found
set "PY=python"
%PY% -c "import sys, sqlite3, tkinter; sys.exit(sys.version_info < (3, 9))" >nul 2>nul
if not errorlevel 1 goto python_found
for /d %%P in ("%LOCALAPPDATA%\Programs\Python\Python*") do (
    "%%~fP\python.exe" -c "import sys, sqlite3, tkinter; sys.exit(sys.version_info < (3, 9))" >nul 2>nul
    if not errorlevel 1 (
        set PY="%%~fP\python.exe"
        goto python_found
    )
)
echo Python 3.9+ with Tkinter and SQLite was not found.
goto fail
:python_found
%PY% -c "import PyInstaller, sys; sys.exit(PyInstaller.__version__ != '6.22.3')" >nul 2>nul
if errorlevel 1 (
    %PY% -m pip install pyinstaller==6.22.3
    if errorlevel 1 goto fail
)
set "PYINSTALLER_CONFIG_DIR=%TEMP%\Grimuar-pyinstaller"
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name Grimuar --version-file version_info.txt --add-data "schema.sql;." gui.py
if errorlevel 1 goto fail
echo Built: dist\Grimuar.exe
if /i not "%~1"=="--no-pause" pause
exit /b 0
:fail
echo Build failed. Check Python and pip.
if /i not "%~1"=="--no-pause" pause
exit /b 1
