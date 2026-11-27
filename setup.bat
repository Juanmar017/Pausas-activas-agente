@echo off
echo ==========================================
echo   Instalando Pausas Activas...
echo ==========================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no esta instalado o no esta en el PATH.
    echo Descarga Python desde https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Instalando dependencias de Python...
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo ERROR: Falló la instalación de dependencias.
    pause
    exit /b 1
)

echo.
echo ==========================================
echo   Instalación completada correctamente!
echo ==========================================
echo.
echo Para iniciar la aplicación: ejecuta start.bat
echo Para probar rapidamente:    python main.py --test
echo.
pause
