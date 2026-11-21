@echo off
rem Reconstruye la base de las sesiones de usabilidad (Semana 11).
rem Borra db_sesion.sqlite3 y la vuelve a armar con el escenario y las cuentas.
setlocal
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
  echo No se encontro el entorno virtual en venv\Scripts\python.exe
  pause
  exit /b 1
)

"%~dp0venv\Scripts\python.exe" preparar_sesion.py --reiniciar
if errorlevel 1 (
  echo.
  echo La preparacion fallo. Revise el mensaje de arriba.
)

echo.
pause
endlocal
