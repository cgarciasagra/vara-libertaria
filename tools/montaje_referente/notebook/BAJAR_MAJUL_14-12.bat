@echo off
chcp 65001 >nul
title Bajar nota de Majul y grabar la voz (14/12) - Vara Libertaria
echo.
echo ============================================================
echo   Baja SOLO el tramo de la nota de los afiches y Bianco
echo   (Majul a las 20, LN+, 14/12, minutos 14:30 a 24:00).
echo   Despues graba la voz en off (Fenrir) con tu clave de Gemini.
echo   Tarda 2 a 8 minutos. No toca nada mas.
echo ============================================================
echo.
set "PY="
for /f "usebackq delims=" %%i in (`py -3.12 -c "import sys;print(sys.executable)" 2^>nul`) do set "PY=%%i"
if not defined PY (echo No encuentro Python 3.12. Avisale a Claude. & pause & exit /b 1)

set "DEST=%~dp0majul_1412"
if exist "%DEST%\majul_1412.mp4" goto listo
if not exist "%DEST%" mkdir "%DEST%"
set "URL=https://www.youtube.com/watch?v=az0IwFa5FSc"
set "FMT=bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]/b"

echo Actualizando yt-dlp...
"%PY%" -m pip install -q -U yt-dlp

echo.
echo Intento 1: descarga normal...
"%PY%" -m yt_dlp -f "%FMT%" --merge-output-format mp4 --download-sections "*14:30-24:00" --force-keyframes-at-cuts -o "%DEST%\majul_1412.%%(ext)s" "%URL%"
if exist "%DEST%\majul_1412.mp4" goto listo

echo.
echo YouTube frenó la descarga. Intento 2: con la sesión de Chrome (cerrá Chrome antes de seguir).
pause
"%PY%" -m yt_dlp --cookies-from-browser chrome -f "%FMT%" --merge-output-format mp4 --download-sections "*14:30-24:00" --force-keyframes-at-cuts -o "%DEST%\majul_1412.%%(ext)s" "%URL%"
if exist "%DEST%\majul_1412.mp4" goto listo

echo.
echo Intento 3: con la sesión de Edge (cerrá Edge antes de seguir).
pause
"%PY%" -m yt_dlp --cookies-from-browser edge -f "%FMT%" --merge-output-format mp4 --download-sections "*14:30-24:00" --force-keyframes-at-cuts -o "%DEST%\majul_1412.%%(ext)s" "%URL%"
if exist "%DEST%\majul_1412.mp4" goto listo

echo.
echo No se pudo bajar. Contale a Claude lo que dice arriba.
pause
exit /b 1

:listo
echo.
echo Video bajado. Ahora grabo la voz en off...
"%PY%" "%~dp0voz_majul_1412.py"
if errorlevel 1 echo OJO: la voz no salio completa. Igual avisale a Claude.
echo.
echo ============================================================
echo   LISTO: %DEST%\majul_1412.mp4 y la voz en %DEST%\voz
echo   Avisale a Claude en el chat: "ya está".
echo ============================================================
pause
