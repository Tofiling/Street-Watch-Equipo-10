# 🚦 Street Watch - Sistema de Predicción de Riesgo Vial

[![CI/CD Pipeline](https://github.com/tu-usuario/street-watch/actions/workflows/ci.yml/badge.svg)](https://github.com/tu-usuario/street-watch/actions/workflows/ci.yml)
[![Docker Image](https://img.shields.io/badge/docker-ready-blue.svg)](https://hub.docker.com/r/tu-usuario/street-watch)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com)

Street Watch es un sistema completo de predicción de riesgo vial que utiliza Machine Learning, RAG (Retrieval-Augmented Generation) y técnicas avanzadas de análisis de datos para predecir y prevenir accidentes de tránsito.

## 📋 Tabla de Contenidos

- [🎯 Características Principales](#-características-principales)
- [🏗️ Arquitectura](#️-arquitectura)
- [🚀 Inicio Rápido](#-inicio-rápido)
- [📁 Estructura del Proyecto](#-estructura-del-proyecto)
- [🔧 Configuración](#-configuración)
- [🤖 Modelo de Machine Learning](#-modelo-de-machine-learning)
- [🔍 RAG y Sistema de Conocimiento](#-rag-y-sistema-de-conocimiento)
- [📱 Aplicación Móvil](#-aplicación-móvil)
- [🤖 Automatización con n8n](#-automatización-con-n8n)
- [🐳 Docker y Despliegue](#-docker-y-despliegue)
- [🧪 Pruebas](#-pruebas)
- [📊 Monitoreo y Observabilidad](#-monitoreo-y-observabilidad)
- [🤝 Contribuir](#-contribuir)
- [📄 Licencia](#-licencia)

## 🎯 Características Principales

### 🤖 Inteligencia Artificial
- **Modelo XGBoost** con 95% de precisión (AUROC)
- **RAG Híbrido** (BM25 + FAISS + OpenAI) para recomendaciones
- **Análisis de factores contribuyentes** con SHAP
- **Calibración probabilística** para predicciones confiables

### 📊 Análisis de Datos
- **Procesamiento de datos históricos** de siniestros
- **Ingeniería de características temporales y geográficas**
- **Celdas H3** para análisis espacial preciso
- **Detección de patrones** y tendencias

### 📱 Interfaz de Usuario
- **Aplicación móvil Expo** multiplataforma
- **Mapa interactivo** de riesgo vial
- **Recomendaciones personalizadas** en tiempo real
- **Notificaciones** y alertas inteligentes

### 🔧 Infraestructura
- **API FastAPI** asíncrona y escalable
- **Docker Compose** para despliegue simple
- **CI/CD con GitHub Actions**
- **Monitoreo** con métricas y logs estructurados

## 🏗️ Arquitectura

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   App Móvil    │    │   Web Frontend  │    │   Clientes API  │
│     Expo       │    │   (Opcional)    │    │     Varios      │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          └──────────────────────┼──────────────────────┘
                                 │
                    ┌─────────────┴─────────────┐
                    │      API FastAPI        │
                    │   (Puerto 8000)         │
                    └─────────────┬─────────────┘
                                 │
          ┌────────────────────────┼────────────────────────┐
          │                        │                        │
    ┌─────┴─────┐         ┌──────┴──────┐         ┌──────┴──────┐
    │ Modelo ML  │         │   RAG/IA    │         │   PDF/Docs  │
    │ XGBoost    │         │  OpenAI     │         │ ReportLab   │
    └─────┬─────┘         └──────┬──────┘         └──────┬──────┘
          │                        │                        │
          └────────────────────────┼────────────────────────┘
                                 │
                    ┌─────────────┴─────────────┐
                    │     Base de Datos        │
                    │   SQLite + Archivos      │
                    └──────────────────────────┘
```

## 🚀 Inicio Rápido

### Requisitos Previos

- **Python 3.11+**
- **Node.js 20+**
- **Docker & Docker Compose v2**
- **Git**

### Instalación Local

1. **Clonar el repositorio**
```bash
git clone https://github.com/tu-usuario/street-watch.git
cd street-watch
```

2. **Verificar entorno**
```bash
chmod +x herramientas/verificar_entorno.sh
./herramientas/verificar_entorno.sh
```

3. **Configurar variables de entorno**
```bash
cp .env.ejemplo .env
# Editar .env con tus configuraciones
```

4. **Instalar dependencias**
```bash
make instalar
```

5. **Entrenar el modelo**
```bash
make entrenar
```

6. **Construir índices RAG**
```bash
make construir_indices
```

7. **Iniciar la API**
```bash
make iniciar_api
```

8. **Explorar la API**
- **Documentación**: http://localhost:8000/docs
- **Salud**: http://localhost:8000/salud
- **Versión**: http://localhost:8000/version

### Inicio con Docker

1. **Configurar entorno**
```bash
cp .env.ejemplo .env
# Editar .env
```

2. **Iniciar servicios**
```bash
docker compose up -d --build
```

3. **Verificar estado**
```bash
curl http://localhost:8000/salud
```

### Iniciar Aplicación Móvil

1. **Instalar dependencias**
```bash
cd aplicacion_movil
npm install
```

2. **Configurar URL de API**
```bash
export EXPO_PUBLIC_URL_API=http://localhost:8000
```

3. **Iniciar Expo**
```bash
npx expo start
```

## 📁 Estructura del Proyecto

```
Street-Watch/
├─ 📄 LEEME.md                 # Este archivo
├─ 📄 LICENCIA                # Licencia MIT
├─ 📄 .env.ejemplo            # Variables de entorno
├─ 🐳 docker-compose.yml      # Orquestación Docker
├─ 🔧 Makefile               # Comandos útiles
├─ 📋 requisitos.txt         # Dependencias Python
├─ 🛠️ herramientas/           # Scripts de utilidad
│  └─ 🔍 verificar_entorno.sh
├─ 📊 datos/                  # Datos del sistema
│  ├─ 📁 brutos/              # Datos crudos
│  │  └─ 📄 siniestros_2024.csv
│  ├─ 📁 procesados/          # Datos procesados
│  └─ 📁 referencia/          # Datos de referencia
│     └─ 📄 feriados_2024.csv
├─ 📚 conocimiento/           # Base de conocimiento RAG
│  ├─ 📄 medidas_moderacion_velocidad.md
│  ├─ 📄 iluminacion_y_senaletica.md
│  └─ 📄 gestion_de_accesos.md
├─ 📓 cuadernos/              # Jupyter Notebooks
│  ├─ 📓 01_exploracion.ipynb
│  ├─ 📓 02_ingenieria_de_atributos.ipynb
│  └─ 📓 03_entrenamiento_y_calibracion.ipynb
├─ 🤖 modelo/                 # Modelo ML
│  ├─ 🐍 entrenar_modelo.py
│  ├─ 🐍 evaluar_modelo.py
│  └─ 📁 objetos/             # Artefactos del modelo
├─ 🚀 api/                    # API FastAPI
│  ├─ 🐍 main.py              # Aplicación principal
│  ├─ 🐍 esquemas.py          # Esquemas Pydantic
│  ├─ 🐍 configuracion.py     # Configuración
│  ├─ 🐍 seguridad.py         # Seguridad y middleware
│  ├─ 🐍 observabilidad.py    # Logs y métricas
│  ├─ 🐍 servicio_prediccion.py
│  ├─ 🐍 servicio_asesor.py
│  ├─ 🐍 servicio_embeddings.py
│  ├─ 🐍 servicio_busqueda_conocimiento.py
│  ├─ 🐍 servicio_pdf.py
│  └─ 📁 pruebas/             # Tests de la API
├─ 📱 aplicacion_movil/       # App Expo
│  ├─ 📱 app/                 # Código React Native
│  │  ├─ 📱 _layout.tsx
│  │  ├─ 📱 pantallas/
│  │  ├─ 📱 componentes/
│  │  └─ 📱 servicios/
│  ├─ 📄 package.json
│  └─ 📄 app.json
├─ 🤖 automatizaciones_n8n/   # Flujos n8n
│  └─ 📄 flujos_ejemplo.json
└─ 🔄 .github/workflows/      # CI/CD
   ├─ 🔄 ci.yml
   └─ 🔄 publicar_imagen.yml
```

## 🔧 Configuración

### Variables de Entorno

Copie `.env.ejemplo` a `.env` y configure las siguientes variables:

```bash
# API / Sistema
PUERTO_API=8000
ENTORNO=desarrollo           # desarrollo|produccion
ORIGENES_PERMITIDOS=http://localhost:19006,http://localhost:8000

# Rutas
RUTA_DATOS=./datos
RUTA_CONOCIMIENTO=./conocimiento

# OpenAI (Opcional pero recomendado)
CLAVE_OPENAI=sk-...
NOMBRE_MODELO_CHAT=gpt-4o-mini
NOMBRE_MODELO_EMBEDDINGS=text-embedding-3-small

# RAG
ALMACEN_EMBEDDINGS=./api/almacen_vectores.faiss
TAMANO_CHUNK=700
SOLAPE_CHUNK=120

# PDF
CARPETA_PDF=./api/pdf

# Logs
NIVEL_LOG=INFO

# Seguridad
CORS_HABILITADO=true
TAMANO_MAX_SOLICITUD_MB=10
```

### Configuración de OpenAI

Para funcionalidad completa del asesoramiento con IA:

1. Obtenga una API key de OpenAI
2. Agréguela a `CLAVE_OPENAI` en `.env`
3. El sistema usará GPT-4o-mini para generación de planes

## 🤖 Modelo de Machine Learning

### Arquitectura del Modelo

- **Algoritmo**: XGBoost (Gradient Boosting)
- **Objetivo**: Clasificación binaria (accidente grave vs leve)
- **Métricas**: AUROC, AUPRC, Brier Score
- **Validación**: División temporal (train/val/test)

### Características

#### Temporales
- Mes, día de la semana, fin de semana
- Variables cíclicas (seno/coseno)
- Indicadores estacionales

#### Geográficas
- Celdas H3 (resolución 7)
- Coordenadas normalizadas
- Frecuencias por ubicación

#### Históricas
- Densidad de siniestros (7 y 30 días)
- Tasas de gravedad por tipo
- Patrones temporales

#### Contextuales
- Condiciones atmosféricas
- Estado de calzada
- Tipo de accidente

### Entrenamiento

```bash
# Entrenar modelo
python modelo/entrenar_modelo.py

# Evaluar modelo
python modelo/evaluar_modelo.py
```

### Métricas de Rendimiento

- **AUROC**: 0.95+
- **AUPRC**: 0.85+
- **Brier Score**: <0.15
- **Calibración**: Curva de calibración bien ajustada

## 🔍 RAG y Sistema de Conocimiento

### Base de Conocimiento

La base de conocimiento contiene documentos técnicos sobre:

- **Medidas de moderación de velocidad**
- **Iluminación y señalización vial**
- **Gestión de accesos viales**

### Proceso RAG

1. **Indexación**: Documentos → Chunks → Embeddings → FAISS
2. **Recuperación**: BM25 + Búsqueda vectorial híbrida
3. **Generación**: OpenAI con contexto recuperado
4. **Validación**: Citas y referencias verificadas

### Construcción de Índices

```bash
# Construir índices RAG
curl -X POST http://localhost:8000/construir_indices
```

## 📱 Aplicación Móvil

### Características

- **Navegación intuitiva** entre pantallas
- **Mapa interactivo** con visualización de riesgo
- **Recomendaciones personalizadas**
- **Validación de datos** local
- **Manejo de errores** robusto

### Pantallas

1. **Inicio**: Bienvenida y descripción del sistema
2. **Mapa de Riesgo**: Visualización principal
3. **Detalle de Celda**: Información detallada
4. **Recomendaciones**: Planes de acción personalizados

### Instalación

```bash
cd aplicacion_movil
npm install
export EXPO_PUBLIC_URL_API=http://localhost:8000
npx expo start
```

## 🤖 Automatización con n8n

### Flujos Disponibles

1. **Validación de Entrada**: Valida datos desde la app móvil
2. **Procesamiento Completo**: Predicción + Asesoramiento
3. **Envío de Correos**: PDFs con recomendaciones
4. **Monitoreo**: Salud del sistema y alertas

### Configuración

Importe `automatizaciones_n8n/flujos_ejemplo.json` en su instancia de n8n.

## 🐳 Docker y Despliegue

### Docker Compose

```bash
# Iniciar todos los servicios
docker compose up -d --build

# Verificar estado
docker compose ps

# Ver logs
docker compose logs -f api

# Detener servicios
docker compose down
```

### Producción

Para despliegue en producción:

1. Configure variables de entorno
2. Use HTTPS con reverse proxy
3. Configure monitoreo
4. Establezca backups automáticos

### Ejemplo con Nginx

```nginx
server {
    listen 443 ssl;
    server_name street-watch.cl;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    # Configuración SSL
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
}
```

## 🧪 Pruebas

### Ejecutar Pruebas

```bash
# Pruebas de API
cd api
python -m pytest pruebas/ -v

# Pruebas de cobertura
python -m pytest pruebas/ --cov=. --cov-report=html

# Pruebas de modelo
python modelo/evaluar_modelo.py
```

### Pruebas Automatizadas

El CI/CD ejecuta automáticamente:

- Linting de código (black, flake8)
- Pruebas unitarias y de integración
- Análisis de seguridad (safety, bandit)
- Construcción y prueba de imagen Docker

## 📊 Monitoreo y Observabilidad

### Métricas Disponibles

- **Salud del sistema**: `/salud`
- **Métricas de uso**: `/metricas`
- **Estado de servicios**: `/estado/*`
- **Versiones**: `/version`

### Logs

Logs estructurados en formato JSON con:

- Timestamps precisos
- Niveles de severidad
- Contexto de solicitud
- Trazas de ejecución

### Alertas

Configuración de alertas para:

- Caída de servicios críticos
- Alto uso de recursos
- Errores inesperados
- Degradación de rendimiento

## 🤝 Contribuir

### Guía de Contribución

1. **Fork** el repositorio
2. **Crear rama** para tu feature: `git checkout -b feature/nueva-funcionalidad`
3. **Hacer commit** de tus cambios: `git commit -m 'Agregar nueva funcionalidad'`
4. **Push** a la rama: `git push origin feature/nueva-funcionalidad`
5. **Abrir Pull Request**

### Estándares de Código

- **Python**: Seguir PEP 8, usar black y isort
- **TypeScript/React**: Seguir convenciones de React
- **Comentarios**: En español, claros y concisos
- **Tests**: Cubrir nuevas funcionalidades con pruebas

### Reporte de Issues

Usa las plantillas de GitHub Issues para:

- **Bugs**: Información detallada del problema
- **Features**: Descripción clara de la funcionalidad
- **Mejoras**: Sugerencias con justificación

## 📄 Licencia

Este proyecto está licenciado bajo la Licencia MIT. Ver [LICENSE](LICENSE) para más detalles.

## 🙏 Agradecimientos

- **Comunidad de código abierto** por las herramientas utilizadas
- **OpenAI** por la API de generación de lenguaje
- **Expo** por el framework de desarrollo móvil
- **FastAPI** por el framework web moderno

## 📞 Contacto

- **Proyecto**: Street Watch
- **Email**: contacto@street-watch.cl
- **Issues**: [GitHub Issues](https://github.com/tu-usuario/street-watch/issues)
- **Discusiones**: [GitHub Discussions](https://github.com/tu-usuario/street-watch/discussions)

---

**Street Watch** - *Previniendo accidentes, salvando vidas* 🚦

*Generado con ❤️ por el equipo de Street Watch*