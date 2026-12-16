@echo off
chcp 65001 >nul
title Instalar el bajador de notas de referentes - Vara Libertaria
echo.
echo ============================================================
echo   Instala el BAJADOR DE REFERENTES: cada 15 minutos mira si
echo   hay una nota pedida, la baja y GitHub arma el video solo.
echo   Se hace UNA sola vez. Tarda 2 a 5 minutos.
echo ============================================================
echo.
set "PY="
for /f "usebackq delims=" %%i in (`py -3.12 -c "import sys;print(sys.executable)" 2^>nul`) do set "PY=%%i"
if not defined PY (echo No encuentro Python 3.12. Avisale a Claude. & pause & exit /b 1)
set "PYW=%PY:python.exe=pythonw.exe%"

echo [1/4] Instalando Deno (lo pide YouTube)...
winget install -e --id DenoLand.Deno --accept-package-agreements --accept-source-agreements --silent
for /f "usebackq tokens=*" %%p in (`powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')"`) do set "PATH=%%p"

echo [2/4] Actualizando yt-dlp...
"%PY%" -m pip install -q -U "yt-dlp[default]"

echo [3/4] Bajando el bajador desde GitHub...
powershell -NoProfile -Command "Invoke-WebRequest -UseBasicParsing 'https://raw.githubusercontent.com/cgarciasagra/vara-libertaria/formato-referentes/tools/montaje_referente/notebook/bajador_referentes.py' -OutFile '%~dp0bajador_referentes.py'"
if not exist "%~dp0bajador_referentes.py" (echo No pude bajar el bajador. Avisale a Claude. & pause & exit /b 1)

echo [4/4] Creando la tarea que corre cada 15 minutos...
powershell -NoProfile -Command "$a = New-ScheduledTaskAction -Execute '%PYW%' -Argument '\"%~dp0bajador_referentes.py\"' -WorkingDirectory '%~dp0'; $t = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 15); $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 55) -MultipleInstances IgnoreNew; Register-ScheduledTask -TaskName 'VaraReferentes' -Action $a -Trigger $t -Settings $s -Description 'Baja las notas de los referentes para Vara Libertaria' -Force | Out-Null"

echo.
echo Primera pasada ahora (si hay una nota pedida, la baja)...
"%PY%" "%~dp0bajador_referentes.py"
echo.
echo ============================================================
echo   LISTO. El registro queda en registro_referentes.txt
echo   Avisale a Claude: "ya esta".
echo ============================================================
pause
