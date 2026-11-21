@echo off
rem Arranca el servidor de las sesiones de usabilidad (Semana 11) y abre el
rem navegador. El servidor queda en una ventana aparte: cerrarla lo detiene.
setlocal
cd /d "%~dp0"

if not exist "sistema_iglesia\db_sesion.sqlite3" (
  echo Falta la base de las sesiones.
  echo Ejecute primero preparar_sesion.bat
  pause
  exit /b 1
)

if not exist "venv\Scripts\python.exe" (
  echo No se encontro el entorno virtual en venv\Scripts\python.exe
  pause
  exit /b 1
)

start "Sesiones Semana 11" /D "%~dp0sistema_iglesia" "%~dp0venv\Scripts\python.exe" manage.py runserver --settings=config.settings_sesion 127.0.0.1:8000
rem Espera sin depender de la entrada estandar (timeout falla si se redirige).
ping -n 5 127.0.0.1 >nul
start "" http://127.0.0.1:8000/cuentas/login/

endlocal
