@echo off
setlocal
cd /d "%~dp0.."

rem Versao do Python usada no build. Mude se necessario (ex.: -3.13).
if not defined PYVER set "PYVER=-3.15"

py %PYVER% -m pip install --quiet pyinstaller -r requirements.txt
if errorlevel 1 exit /b 1

py %PYVER% -m PyInstaller --noconfirm --noconsole --onefile --icon assets\app\overdraw.ico --add-data "assets\app\overdraw.png;assets/app" --add-data "assets\ui\png;assets/ui/png" --hidden-import pystray._win32 --name Overdraw overdraw.py
if errorlevel 1 exit /b 1

set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC (
    echo Inno Setup 6 nao encontrado. Instale de https://jrsoftware.org/isdl.php
    echo O dist\Overdraw.exe foi gerado, mas falta o instalador.
    exit /b 1
)

"%ISCC%" scripts\overdraw.iss
if errorlevel 1 exit /b 1
echo Pronto: installer\Overdraw-Setup.exe
