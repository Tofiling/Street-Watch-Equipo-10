@echo off
title Street Watch - Sistema de Predicción de Riesgo Vial
color 0A
echo ╔════════════════════════════════════════════════════════════════╗
echo ║     🚀 STREET WATCH - SISTEMA DE PREDICCIÓN DE RIESGO VIAL      ║
echo ║     🚦 Previniendo accidentes, salvando vidas                   ║
echo ╚═════════════════════════════════════════════════════════════════╝
echo.

echo 📋 Estructura del proyecto:
echo    📁 api/                 - API FastAPI con RAG y ML
echo    📱 aplicacion_movil/     - App móvil Expo
echo    🤖 modelo/              - Modelo XGBoost
echo    📊 datos/               - Datos de siniestros
echo    📚 conocimiento/         - Base de conocimiento RAG
echo    🤖 automatizaciones_n8n/ - Flujos de automatización
echo    🔄 .github/workflows/    - CI/CD completo
echo.
echo.

echo 🎯 MENÚ PRINCIPAL
echo 1. 🔧 Configurar entorno
echo 2. 📦 Instalar dependencias Python
echo 3. 📱 Instalar dependencias móviles
echo 4. 🤖 Entrenar modelo ML
echo 5. 🚀 Iniciar API FastAPI
echo 6. 📱 Iniciar aplicación móvil
echo 7. 🐳 Iniciar con Docker
echo 8. 📊 Verificar salud del sistema
echo 9. 🧪 Ejecutar pruebas
echo 0. 🚪 Salir
echo.

set /p opcion=
echo Seleccione una opción (1-9, 0 para salir):
set /p opcion=

:menu
if "%opcion%"=="" set /p opcion=
echo.
echo %opcion% | findstr /v "1234567890" > nul && goto menu
if "%opcion%"=="1" goto configurar_entorno
if "%opcion%"=="2" goto instalar_python
if "%opcion%"=="3" goto instalar_movil
if "%opcion%"=="4" goto entrenar_modelo
if "%opcion%"=="5" goto iniciar_api
if "%opcion%"=="6" goto iniciar_movil
if "%opcion%"=="7" goto iniciar_docker
if "%opcion%"=="8" goto verificar_salud
if "%opcion%"=="9" goto ejecutar_pruebas
if "%opcion%"=="0" goto salir

:configurar_entorno
echo.
echo 🔧 CONFIGURACIÓN DEL ENTORNO
echo.
echo 📁 Creando archivo .env desde .env.ejemplo...
if not exist ".env" (
    copy .env.ejemplo .env
    echo ✅ Archivo .env creado desde .env.ejemplo
    echo 📝 Por favor, edita el archivo .env con tus configuraciones
    echo 📝 Especialmente CLAVE_OPENAI para funcionalidad completa
    echo 📝 Abre el archivo con: notepad .env
) else (
    echo ✅ Archivo .env ya existe
)
echo.
echo 📝 Para editar el archivo .env:
echo    notepad .env
echo.
pause
goto menu

:instalar_python
echo.
echo 📦 INSTALAR DEPENDENCIAS PYTHON
echo.
echo Instalando paquetes requeridos...
pip install -r requisitos.txt
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Error al instalar dependencias Python.
    pause
) else (
    echo ✅ Dependencias Python instaladas correctamente.
)
echo.
pause
goto menu

:instalar_movil
echo.
echo 📱 INSTALAR DEPENDENCIAS MÓVILES
echo.
echo Cambiando al directorio de la aplicación móvil...
cd aplicacion_movil
echo.
echo Instalando dependencias de Expo...
npm install
if %ERRORLEVEL% %NEQ 0 (
    echo ❌ Error al instalar dependencias móviles.
    cd ..
    pause
) else (
    echo ✅ Dependencias móviles instaladas correctamente.
)
echo.
echo Volviendo al directorio principal...
cd ..
pause
goto menu

:entrenar_modelo
echo.
echo 🤖 ENTRENAR MODELO DE MACHINE LEARNING
echo.
echo Iniciando entrenamiento del modelo XGBoost...
python modelo/entrenar_modelo.py
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Error durante el entrenamiento del modelo.
    pause
) else (
    echo ✅ Modelo entrenado correctamente.
)
echo.
pause
goto menu

:iniciar_api
echo.
echo 🚀 INICIAR API FASTAPI
echo.
echo Iniciando servidor FastAPI en puerto 8000...
start /b uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
echo.
echo ✅ API iniciada en http://localhost:8000
echo 📄 Documentación disponible en: http://localhost:8000/docs
echo 🚀 Presiona Ctrl+C para detener
echo.
pause
goto menu

:iniciar_movil
echo.
echo 📱 INICIAR APLICACIÓN MÓVIL
echo.
echo Configurando variable de entorno para la API...
cd aplicacion_movil
set EXPO_PUBLIC_URL_API=http://localhost:8000
echo.
echo Iniciando servidor de desarrollo de Expo...
npx expo start
echo.
echo ✅ Aplicación móvil iniciada
echo 📱 Escanea el código QR con tu teléfono
echo 🚀 Presiona Ctrl+C para detener
echo.
echo.
cd ..
pause
goto menu

:iniciar_docker
echo.
echo 🐳 INICIAR CON DOCKER (RECOMENDADO PARA PRODUCCIÓN)
echo.
echo Iniciando todos los servicios con Docker Compose...
docker compose up -d --build
echo.
echo ✅ Sistema iniciado con Docker
echo 🚀 API: http://localhost:8000/docs
echo 📊 Salud: http://localhost:8000/salud
echo 🚀 Presiona Ctrl+C para detener todos los servicios
echo.
echo.
pause
goto menu

:verificar_salud
echo.
echo 📊 VERIFICAR SALUD DEL SISTEMA
echo.
echo Verificando API...
curl -s http://localhost:8000/salud
if %ERRORLEVEL% NEQ 0 (
    echo ❌ La API no está respondiendo. Por favor, inicia la API primero.
    pause
) else (
    echo ✅ API funcionando correctamente.
)
echo.
echo Verificando versión...
curl -s http://localhost:8000/version
echo.
echo Verificando métricas...
curl -s http://localhost:8000/metricas
echo.
echo.
pause
goto menu

:ejecutar_pruebas
echo.
echo 🧪 EJECUTAR PRUEBAS
echo.
echo Ejecutando pruebas de la API...
cd api
python -m pytest pruebas/ -v
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Algunas pruebas fallaron.
    pause
) else (
    echo ✅ Todas las pruebas pasaron correctamente.
)
echo.
cd ..
pause
goto menu

:salir
echo.
echo 🚪 SALIENDO DE STREET WATCH
echo.
echo 👋 ¡Gracias por usar Street Watch!
echo 🌐 Visita: https://github.com/Tofiling/Street-Watch-Equipo-10
echo 📧 Contacto: contacto@street-watch.cl
echo.
echo.
echo 💚 ¡Previniendo accidentes, salvando vidas!
echo.
exit /b 0