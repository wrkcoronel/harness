@echo off
setlocal
cd /d "%~dp0.."
set "PYW="
for /f "delims=" %%P in ('where pythonw 2^>nul') do if not defined PYW set "PYW=%%P"
if not defined PYW (
    echo pythonw nao encontrado. Instale o Python e marque "Add Python to PATH".
    exit /b 1
)
set "PASTA=%CD%"
set "SCRIPT=%CD%\overdraw.py"
set "ATALHO=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Overdraw.lnk"
powershell -NoProfile -Command "$q=[char]34; $s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:ATALHO); $s.TargetPath=$env:PYW; $s.Arguments=$q+$env:SCRIPT+$q; $s.WorkingDirectory=$env:PASTA; $s.Save()"
if errorlevel 1 exit /b 1
start "" "%PYW%" "%SCRIPT%"
echo Overdraw instalado: abre sozinho ao entrar no Windows.
