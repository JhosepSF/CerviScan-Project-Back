@echo off
echo ========================================
echo   CERVI-SCAN - Servidor Local Django
echo ========================================
echo.

REM Activar entorno virtual
echo [1/3] Activando entorno virtual...
call venv\Scripts\activate.bat

REM Verificar variables de entorno
echo [2/3] Cargando variables de entorno...
if exist .env.local (
    echo Variables cargadas desde .env.local
) else (
    echo ADVERTENCIA: No existe .env.local
    echo Copia .env.local desde el ejemplo
)

REM Ejecutar servidor Django
echo [3/3] Iniciando servidor Django en http://localhost:8000
echo.
echo Presiona Ctrl+C para detener el servidor
echo ========================================
echo.

python manage.py runserver 8000

pause
