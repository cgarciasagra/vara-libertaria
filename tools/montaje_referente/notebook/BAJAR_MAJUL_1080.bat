@echo off
chcp 65001 >nul
title Bajar nota de Majul en 1080p (14/12) - Vara Libertaria
echo.
echo ============================================================
echo   Baja la parte de Bianco de la nota de Majul en ALTA CALIDAD (1080p).
echo   Tarda 1 a 5 minutos. No toca nada mas.
echo ============================================================
echo.
set "PY="
for /f "usebackq delims=" %%i in (`py -3.12 -c "import sys;print(sys.executable)" 2^>nul`) do set "PY=%%i"
if not defined PY (echo No encuentro Python 3.12. Avisale a Claude. & pause & exit /b 1)

set "DEST=%~dp0majul_1412"
if exist "%DEST%\majul_1412_hd.mp4" goto listo
if not exist "%DEST%" mkdir "%DEST%"
set "URL=https://www.youtube.com/watch?v=my8QzjmeHgg"
set "FMT=bv*[height<=1080]+ba/b"

echo Actualizando yt-dlp...
"%PY%" -m pip install -q -U yt-dlp

echo.
echo Intento 1: descarga normal...
"%PY%" -m yt_dlp -f "%FMT%" --merge-output-format mp4 -o "%DEST%\majul_1412_hd.%%(ext)s" "%URL%"
if exist "%DEST%\majul_1412_hd.mp4" goto listo

echo.
echo YouTube frenó la descarga. Intento 2: con la sesión de Chrome (cerrá Chrome antes de seguir).
pause
"%PY%" -m yt_dlp --cookies-from-browser chrome -f "%FMT%" --merge-output-format mp4 -o "%DEST%\majul_1412_hd.%%(ext)s" "%URL%"
if exist "%DEST%\majul_1412_hd.mp4" goto listo

echo.
echo Intento 3: con la sesión de Edge (cerrá Edge antes de seguir).
pause
"%PY%" -m yt_dlp --cookies-from-browser edge -f "%FMT%" --merge-output-format mp4 -o "%DEST%\majul_1412_hd.%%(ext)s" "%URL%"
if exist "%DEST%\majul_1412_hd.mp4" goto listo

echo.
echo No se pudo bajar. Contale a Claude lo que dice arriba.
pause
exit /b 1

:listo
echo.
echo ============================================================
echo   LISTO: %DEST%\majul_1412_hd.mp4
echo   Avisale a Claude en el chat: "ya está".
echo ============================================================
pause
