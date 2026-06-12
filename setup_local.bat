@echo off
echo ========================================
echo   CERVI-SCAN - Configuracion Local
echo ========================================
echo.

REM Crear entorno virtual
echo [1/7] Creando entorno virtual Python...
if not exist venv (
    python -m venv venv
    echo Entorno virtual creado
) else (
    echo Entorno virtual ya existe
)

REM Activar entorno virtual
echo [2/7] Activando entorno virtual...
call venv\Scripts\activate.bat

REM Actualizar pip
echo [3/7] Actualizando pip...
python -m pip install --upgrade pip

REM Instalar dependencias
echo [4/7] Instalando dependencias...
pip install -r requirements.txt

REM Crear carpetas necesarias
echo [5/7] Creando directorios...
if not exist "..\data\wsi\incoming" mkdir "..\data\wsi\incoming"
if not exist "..\data\wsi\output" mkdir "..\data\wsi\output"
if not exist "..\data\wsi\cache" mkdir "..\data\wsi\cache"
if not exist "..\logs" mkdir "..\logs"

REM Copiar archivo de variables de entorno
echo [6/7] Configurando variables de entorno...
if not exist .env (
    if exist .env.local (
        copy .env.local .env
        echo Variables de entorno copiadas
    ) else (
        echo ADVERTENCIA: No existe .env.local
    )
) else (
    echo Archivo .env ya existe
)

REM Ejecutar migraciones
echo [7/7] Ejecutando migraciones de base de datos...
python manage.py migrate

echo.
echo ========================================
echo   Configuracion completada!
echo ========================================
echo.
echo Siguiente paso: Crear un superusuario
echo Ejecuta: python manage.py createsuperuser
echo.
echo Luego inicia el servidor con: .\run_local.bat
echo.

pause
