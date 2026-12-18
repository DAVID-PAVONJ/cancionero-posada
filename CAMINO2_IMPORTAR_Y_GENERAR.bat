@echo off
chcp 65001 >nul
REM Camino 2 (respaldo): toma LETRAS_POSADA_DAMAS de Descargas, acomoda, actualiza datos.js y genera los 21 PDF
cd /d "%~dp0"
python tools\importar_letras.py LETRAS_POSADA_DAMAS --pdf
echo.
echo Listo. PDF en _site\impresos  -  Reporte en acomodo_reporte.txt
pause
