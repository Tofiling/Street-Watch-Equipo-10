"""
API Principal - Street Watch
Sistema de Predicción de Riesgo Vial
"""

import os
import sys
import asyncio
from contextlib import asynccontextmanager
from typing import Dict, Any
from datetime import datetime
import subprocess
import json

from fastapi import FastAPI, HTTPException, Request, Response, Depends
from fastapi.responses import RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

# Agregar directorio raíz al path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.configuracion import obtener_configuracion
from api.esquemas import (
    PeticionPrediccion, RespuestaPrediccion,
    PeticionAsesor, RespuestaAsesor,
    RespuestaSalud, RespuestaVersion, RespuestaIndices,
    ErrorRespuesta
)
from api.seguridad import (
    configurar_cors, configurar_middlewares_seguridad,
    ValidadorEntrada, crear_respuesta_error
)
from api.observabilidad import (
    inicializar_observabilidad, gestor_metricas,
    MiddlewareMétricas, logger
)
from api.servicio_prediccion import servicio_prediccion
from api.servicio_asesor import servicio_asesor
from api.servicio_embeddings import servicio_embeddings
from api.servicio_busqueda_conocimiento import servicio_busqueda_conocimiento

config = obtener_configuracion()

# Configuración de ciclo de vida
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Maneja el ciclo de vida de la aplicación"""
    
    # Inicialización
    logger.info("🚀 Iniciando API Street Watch...")
    
    # Inicializar observabilidad
    inicializar_observabilidad()
    
    # Verificar estado de servicios
    estado_modelo = servicio_prediccion.verificar_estado_modelo()
    logger.info(f"Estado modelo: {estado_modelo}")
    
    estado_asesor = servicio_asesor.verificar_estado_servicio()
    logger.info(f"Estado asesor: {estado_asesor}")
    
    logger.info("✅ API Street Watch iniciada exitosamente")
    
    yield
    
    # Limpieza
    logger.info("🔄 Apagando API Street Watch...")

# Crear aplicación FastAPI
app = FastAPI(
    title="Street Watch API",
    description="Sistema de Predicción de Riesgo Vial",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Configurar middlewares
configurar_cors(app)
configurar_middlewares_seguridad(app)
app.add_middleware(MiddlewareMétricas)

# Montar archivos estáticos (PDFs)
if os.path.exists(config.CARPETA_PDF):
    app.mount("/pdf", StaticFiles(directory=config.CARPETA_PDF), name="pdf")

# Endpoints principales
@app.get("/", response_model=Dict[str, str])
async def root():
    """Endpoint raíz con información básica"""
    return {
        "nombre": "Street Watch API",
        "descripcion": "Sistema de Predicción de Riesgo Vial",
        "version": "1.0.0",
        "documentacion": "/docs",
        "estado": "/salud"
    }

@app.get("/salud", response_model=RespuestaSalud)
async def salud():
    """Endpoint de verificación de salud"""
    
    try:
        # Verificar estado de servicios dependientes
        servicios = {}
        
        # Modelo ML
        estado_modelo = servicio_prediccion.verificar_estado_modelo()
        servicios["modelo_ml"] = "operativo" if estado_modelo["modelo_cargado"] else "no operativo"
        
        # OpenAI
        servicios["openai"] = "configurado" if config.tiene_openai else "no configurado"
        
        # Embeddings
        estado_embeddings = servicio_embeddings.verificar_estado()
        servicios["embeddings"] = "operativo" if estado_embeddings["indice_cargado"] else "no operativo"
        
        # Base de conocimiento
        estado_conocimiento = servicio_busqueda_conocimiento.verificar_estado()
        servicios["base_conocimiento"] = "operativa" if estado_conocimiento["documentos_cargados"] > 0 else "vacía"
        
        # PDF
        estado_pdf = servicio_pdf.verificar_estado()
        servicios["generacion_pdf"] = "operativa" if estado_pdf["carpeta_existe"] else "no operativa"
        
        return RespuestaSalud(
            estado="ok",
            version="1.0.0",
            entorno=config.ENTORNO,
            timestamp=datetime.now(),
            servicios=servicios
        )
        
    except Exception as e:
        logger.error(f"Error en endpoint salud: {str(e)}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/version", response_model=RespuestaVersion)
async def version():
    """Endpoint de información de versión"""
    
    try:
        # Obtener hash de git si está disponible
        commit_hash = None
        try:
            resultado = subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if resultado.returncode == 0:
                commit_hash = resultado.stdout.strip()
        except:
            pass
        
        return RespuestaVersion(
            version="1.0.0",
            commit_hash=commit_hash or "desconocido",
            fecha_compilacion=None,
            python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            fastapi_version="0.104.1"
        )
        
    except Exception as e:
        logger.error(f"Error en endpoint version: {str(e)}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.post("/predecir", response_model=RespuestaPrediccion)
async def predecir_riesgo(peticion: PeticionPrediccion):
    """Predice riesgo vial para ubicación y período específicos"""
    
    try:
        # Validar entrada
        validador = ValidadorEntrada()
        es_valido, error_msg = validador.validar_prediccion(peticion.dict())
        
        if not es_valido:
            crear_respuesta_error(f"Validación fallida: {error_msg}", "ValidationError")
        
        # Realizar predicción
        resultado = await servicio_prediccion.predecir_riesgo(peticion)
        
        return resultado
        
    except Exception as e:
        logger.error(f"Error en predicción: {str(e)}")
        raise HTTPException(status_code=500, detail="Error realizando predicción")

@app.post("/asesor", response_model=RespuestaAsesor)
async def obtener_plan_accion(peticion: PeticionAsesor):
    """Genera plan de acción personalizado usando RAG"""
    
    try:
        # Validar entrada
        validador = ValidadorEntrada()
        es_valido, error_msg = validador.validar_asesor(peticion.dict())
        
        if not es_valido:
            crear_respuesta_error(f"Validación fallida: {error_msg}", "ValidationError")
        
        # Generar plan de acción
        resultado = await servicio_asesor.generar_plan_accion(peticion)
        
        return resultado
        
    except Exception as e:
        logger.error(f"Error en asesoramiento: {str(e)}")
        raise HTTPException(status_code=500, detail="Error generando plan de acción")

@app.post("/construir_indices", response_model=RespuestaIndices)
async def construir_indices():
    """Construye índices de embeddings para la base de conocimiento"""
    
    try:
        inicio = datetime.now()
        
        # Cargar documentos
        documentos = servicio_busqueda_conocimiento.documentos_cargados
        
        if not documentos:
            raise HTTPException(
                status_code=400, 
                detail="No hay documentos para indexar. Verifica la carpeta de conocimiento."
            )
        
        # Construir índices
        exito = await servicio_embeddings.construir_indice(documentos)
        
        tiempo_procesamiento = (datetime.now() - inicio).total_seconds()
        
        if exito:
            return RespuestaIndices(
                mensaje="Índices construidos exitosamente",
                documentos_procesados=len(documentos),
                embeddings_generados=len(servicio_embeddings.documentos_indexados),
                tiempo_procesamiento=tiempo_procesamiento,
                exito=True
            )
        else:
            return RespuestaIndices(
                mensaje="Error construyendo índices",
                documentos_procesados=0,
                embeddings_generados=0,
                tiempo_procesamiento=tiempo_procesamiento,
                exito=False
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error construyendo índices: {str(e)}")
        raise HTTPException(status_code=500, detail="Error construyendo índices")

@app.get("/documentacion")
async def documentacion():
    """Redirige a la documentación Swagger"""
    return RedirectResponse(url="/docs")

@app.get("/metricas")
async def obtener_metricas():
    """Obtiene métricas de uso de la API"""
    
    try:
        return gestor_metricas.obtener_metricas()
    except Exception as e:
        logger.error(f"Error obteniendo métricas: {str(e)}")
        raise HTTPException(status_code=500, detail="Error obteniendo métricas")

@app.post("/metricas/reiniciar")
async def reiniciar_metricas():
    """Reinicia las métricas de uso"""
    
    try:
        gestor_metricas.reiniciar_metricas()
        return {"mensaje": "Métricas reiniciadas exitosamente"}
    except Exception as e:
        logger.error(f"Error reiniciando métricas: {str(e)}")
        raise HTTPException(status_code=500, detail="Error reiniciando métricas")

# Endpoints de estado de servicios
@app.get("/estado/modelo")
async def estado_modelo():
    """Estado del modelo de predicción"""
    return servicio_prediccion.verificar_estado_modelo()

@app.get("/estado/asesor")
async def estado_asesor():
    """Estado del servicio de asesoramiento"""
    return servicio_asesor.verificar_estado_servicio()

@app.get("/estado/embeddings")
async def estado_embeddings():
    """Estado del servicio de embeddings"""
    return servicio_embeddings.verificar_estado()

@app.get("/estado/conocimiento")
async def estado_conocimiento():
    """Estado de la base de conocimiento"""
    return servicio_busqueda_conocimiento.verificar_estado()

@app.get("/estado/pdf")
async def estado_pdf():
    """Estado del servicio de PDF"""
    return servicio_pdf.verificar_estado()

# Endpoints de administración
@app.post("/admin/recargar_conocimiento")
async def recargar_conocimiento():
    """Recarga la base de conocimiento"""
    
    try:
        servicio_busqueda_conocimiento.recargar_documentos()
        return {"mensaje": "Base de conocimiento recargada exitosamente"}
    except Exception as e:
        logger.error(f"Error recargando conocimiento: {str(e)}")
        raise HTTPException(status_code=500, detail="Error recargando conocimiento")

@app.post("/admin/reconstruir_embeddings")
async def reconstruir_embeddings():
    """Reconstruye índices de embeddings"""
    
    try:
        exito = await servicio_embeddings.reconstruir_indice()
        
        if exito:
            return {"mensaje": "Índices de embeddings reconstruidos exitosamente"}
        else:
            raise HTTPException(
                status_code=500, 
                detail="Error reconstruyendo índices de embeddings"
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reconstruyendo embeddings: {str(e)}")
        raise HTTPException(status_code=500, detail="Error reconstruyendo embeddings")

@app.post("/admin/limpiar_pdfs")
async def limpiar_pdfs_antiguos(dias_maximos: int = 7):
    """Elimina PDFs antiguos"""
    
    try:
        eliminados = await servicio_pdf.eliminar_pdf_antiguos(dias_maximos)
        return {
            "mensaje": f"Se eliminaron {eliminados} PDFs antiguos",
            "dias_maximos": dias_maximos
        }
    except Exception as e:
        logger.error(f"Error limpiando PDFs: {str(e)}")
        raise HTTPException(status_code=500, detail="Error limpiando PDFs")

# Manejador de excepciones global
@app.exception_handler(Exception)
async def manejador_excepciones_global(request: Request, exc: Exception):
    """Manejador global de excepciones"""
    
    logger.error(f"Excepción no manejada: {str(exc)}", extra={
        "ruta": request.url.path,
        "metodo": request.method,
        "cliente": request.client.host if request.client else "unknown"
    })
    
    return crear_respuesta_error(
        "Error interno del servidor",
        "InternalServerError",
        {"detalle": str(exc)}
    )

# Importar servicio PDF (necesario para endpoint de estado)
from api.servicio_pdf import servicio_pdf

if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"🚀 Iniciando servidor en puerto {config.PUERTO_API}")
    logger.info(f"📚 Documentación disponible en http://localhost:{config.PUERTO_API}/docs")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=config.PUERTO_API,
        reload=config.es_desarrollo,
        log_level=config.NIVEL_LOG.lower()
    )