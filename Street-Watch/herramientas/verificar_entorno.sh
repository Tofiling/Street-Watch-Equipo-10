#!/bin/bash

# Script de verificación de entorno para Street Watch
# Verifica que todas las dependencias y requisitos estén instalados

set -e

echo "🔍 Verificando entorno para Street Watch..."

# Verificar Python 3.11+
python_version=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
required_version="3.11"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "❌ Se requiere Python 3.11 o superior. Versión actual: $python_version"
    exit 1
else
    echo "✅ Versión de Python: $python_version"
fi

# Verificar Node.js 20+
if command -v node &> /dev/null; then
    node_version=$(node --version | cut -d'v' -f2 | cut -d'.' -f1)
    if [ "$node_version" -ge 20 ]; then
        echo "✅ Versión de Node.js: $(node --version)"
    else
        echo "❌ Se requiere Node.js 20 o superior. Versión actual: $(node --version)"
        exit 1
    fi
else
    echo "❌ Node.js no está instalado"
    exit 1
fi

# Verificar Docker
if command -v docker &> /dev/null; then
    echo "✅ Docker está instalado: $(docker --version)"
else
    echo "❌ Docker no está instalado"
    exit 1
fi

# Verificar Docker Compose
if command -v docker-compose &> /dev/null; then
    echo "✅ Docker Compose está instalado: $(docker-compose --version)"
else
    echo "❌ Docker Compose no está instalado"
    exit 1
fi

# Verificar archivo .env
if [ ! -f ".env" ]; then
    if [ -f ".env.ejemplo" ]; then
        echo "⚠️  Archivo .env no encontrado. Copiando desde .env.ejemplo..."
        cp .env.ejemplo .env
        echo "📝 Por favor, edita el archivo .env con tus configuraciones"
    else
        echo "❌ No se encuentra .env ni .env.ejemplo"
        exit 1
    fi
else
    echo "✅ Archivo .env encontrado"
fi

# Verificar estructura de carpetas
required_dirs=("datos" "conocimiento" "modelo" "api" "aplicacion_movil")
for dir in "${required_dirs[@]}"; do
    if [ -d "$dir" ]; then
        echo "✅ Directorio $dir existe"
    else
        echo "❌ Directorio $dir no existe"
        exit 1
    fi
done

# Verificar datos de entrada
if [ ! -f "datos/brutos/siniestros_2024.csv" ]; then
    echo "⚠️  Archivo de siniestros no encontrado. Se generará datos sintéticos automáticamente."
fi

echo ""
echo "🎉 Verificación de entorno completada. El proyecto está listo para ejecutarse."
echo ""
echo "Próximos pasos:"
echo "1. Editar .env con tus configuraciones (especialmente CLAVE_OPENAI)"
echo "2. Ejecutar 'make instalar' para instalar dependencias"
echo "3. Ejecutar 'make entrenar' para entrenar el modelo"
echo "4. Ejecutar 'make construir_indices' para construir índices RAG"
echo "5. Ejecutar 'make iniciar_api' para iniciar la API"
echo ""
echo "O usar Docker: 'make docker_iniciar'"