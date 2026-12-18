@echo off
chcp 65001 >nul
REM Camino 1: despues de pegar el datos.js copiado desde el boton Editar, genera los 21 PDF
cd /d "%~dp0"
set SITE_URL=https://david-pavonj.github.io/cancionero-posada/
python tools\generar_todo.py
echo.
echo Listo. PDF en _site\impresos
pause
