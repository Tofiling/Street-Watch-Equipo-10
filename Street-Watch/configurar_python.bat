@echo off
echo 🔧 Configurando Python para Street Watch...
echo.

REM Agregar Python al PATH del sistema actual
set PATH=%PATH%;C:\Users\Carlos\AppData\Local\Programs\Python\Python311\Scripts;C:\Users\Carlos\AppData\Local\Programs\Python\Python311

REM Verificar instalación
echo ✅ Verificando Python...
python --version
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Python no encontrado. Por favor, instala Python 3.11+
    pause
    exit /b 1
)

echo ✅ Verificando pip...
pip --version
if %ERRORLEVEL% NEQ 0 (
    echo ❌ pip no encontrado. Por favor, reinstala Python.
    pause
    exit /b 1
)

echo ✅ Verificando Node.js...
node --version
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Node.js no encontrado. Por favor, instálalo desde https://nodejs.org
    pause
    exit /b 1
)

echo ✅ Verificando npm...
npm --version
if %ERRORLEVEL% NEQ 0 (
    echo ❌ npm no encontrado. Por favor, reinstala Node.js.
    pause
    exit /b 1
)

echo.
echo 🚀 Python y Node.js configurados correctamente!
echo.
echo 📁 Para configurar permanentemente:
echo    1. Ve a "Configuración avanzada del sistema"
echo    2. "Variables de entorno"
echo    3. "Editar el PATH del sistema"
echo    4. Agrega: C:\Users\Carlos\AppData\Local\Programs\Python\Python311\Scripts
echo    5. Agrega: C:\Users\Carlos\AppData\Local\Programs\Python\Python311
echo.
echo 📋 Ahora puedes ejecutar los comandos del proyecto!
pause