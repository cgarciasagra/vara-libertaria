@echo off
chcp 65001 >nul
title Instalar Deno (para que YouTube deje bajar videos) - Vara Libertaria
echo.
echo ============================================================
echo   Instala Deno: lo pide YouTube para dejar bajar videos con yt-dlp.
echo   Se hace UNA sola vez. Tarda 1 a 3 minutos.
echo   Despues prueba bajando la nota de Majul en 1080p.
echo ============================================================
echo.
where winget >nul 2>nul || (echo No encuentro "winget". Avisale a Claude. & pause & exit /b 1)

echo [1/3] Instalando Deno...
winget install -e --id DenoLand.Deno --accept-package-agreements --accept-source-agreements --silent

rem el PATH nuevo no llega a esta ventana: se vuelve a leer
for /f "usebackq tokens=*" %%p in (`powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')"`) do set "PATH=%%p"
where deno >nul 2>nul || (echo Deno no quedo instalado. Cerra esta ventana, abri este archivo de nuevo y si sigue igual avisale a Claude. & pause & exit /b 1)
deno --version

set "PY="
for /f "usebackq delims=" %%i in (`py -3.12 -c "import sys;print(sys.executable)" 2^>nul`) do set "PY=%%i"
if not defined PY (echo No encuentro Python 3.12. Avisale a Claude. & pause & exit /b 1)

echo.
echo [2/3] Actualizando yt-dlp...
"%PY%" -m pip install -q -U "yt-dlp[default]"

echo.
echo [3/3] Prueba: bajando la nota de Majul en 1080p...
set "DEST=%~dp0majul_1412"
if not exist "%DEST%" mkdir "%DEST%"
"%PY%" -m yt_dlp -f "bv*[height<=1080]+ba/b" --merge-output-format mp4 -o "%DEST%\majul_1412_hd.%%(ext)s" "https://www.youtube.com/watch?v=my8QzjmeHgg"

echo.
if exist "%DEST%\majul_1412_hd.mp4" (
  echo ============================================================
  echo   LISTO: Deno instalado y la prueba bajo bien.
  echo   Avisale a Claude: "ya esta".
  echo ============================================================
) else (
  echo Deno quedo instalado pero la prueba no bajo. Copiale a Claude lo que dice arriba.
)
pause
