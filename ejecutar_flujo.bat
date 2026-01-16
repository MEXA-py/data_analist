@echo off
REM Script para automatizar el flujo completo de retención Atom
REM Autor: Automatización ETL
REM Fecha: %date%

echo ================================================
echo INICIANDO PROCESO AUTOMATICO DE RETENCION ATOM
echo ================================================
echo Fecha/Hora: %date% %time%
echo.

REM Cambiar al directorio del proyecto
cd /d "C:\Users\Promass\Documents\HILARIO\proyecto_etl"

REM Verificar que el entorno virtual existe
if not exist "venv\Scripts\python.exe" (
    echo ERROR: No se encuentra el entorno virtual en venv\Scripts\python.exe
    echo Verifica la ruta del proyecto
    pause
    exit /b 1
)

echo Ejecutando el flujo principal...
echo.

REM Ejecutar el script principal de Python mejorado
"C:\Users\Promass\Documents\HILARIO\proyecto_etl\venv\Scripts\python.exe" "base_retencion_atom_flow_mejorado.py"

REM Verificar si hubo errores
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: El proceso falló con código %ERRORLEVEL%
    echo Revisa los logs en la carpeta 'logs' para más detalles
    echo.
    REM No hacer pause en modo automático para que no se cuelgue
    exit /b %ERRORLEVEL%
) else (
    echo.
    echo ================================================
    echo PROCESO COMPLETADO EXITOSAMENTE
    echo ================================================
    echo Fecha/Hora finalización: %date% %time%
    echo Logs guardados en carpeta 'logs'
)

echo.
echo Para revisar los logs ejecuta: monitor_logs.py
echo Cerrando en 5 segundos...
timeout /t 5 /nobreak > nul