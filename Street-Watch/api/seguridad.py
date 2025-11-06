"""
Módulo de seguridad para la API Street Watch
"""

import hashlib
import secrets
from typing import Optional, List
from fastapi import HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
import re
import logging

from .configuracion import obtener_configuracion

config = obtener_configuracion()
logger = logging.getLogger(__name__)

class MiddlewareLimites(BaseHTTPMiddleware):
    """Middleware para limitar tamaño de solicitudes"""
    
    async def dispatch(self, request, call_next):
        content_length = request.headers.get("content-length")
        if content_length:
            max_size = config.TAMANO_MAX_SOLICITUD_MB * 1024 * 1024
            if int(content_length) > max_size:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"El tamaño de la solicitud excede el límite de {config.TAMANO_MAX_SOLICITUD_MB}MB"
                )
        
        response = await call_next(request)
        return response

class MiddlewareSeguridad(BaseHTTPMiddleware):
    """Middleware de seguridad general"""
    
    async def dispatch(self, request, call_next):
        # Agregar headers de seguridad
        response = await call_next(request)
        
        # Headers de seguridad
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        if config.es_produccion:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        return response

class MiddlewareLogging(BaseHTTPMiddleware):
    """Middleware para logging de solicitudes"""
    
    async def dispatch(self, request, call_next):
        # Log de solicitud
        logger.info(
            f"Solicitud: {request.method} {request.url.path} - "
            f"Cliente: {request.client.host if request.client else 'unknown'}"
        )
        
        response = await call_next(request)
        
        # Log de respuesta
        logger.info(
            f"Respuesta: {response.status_code} - "
            f"Duración: {response.headers.get('x-process-time', 'unknown')}ms"
        )
        
        return response

class MiddlewareTiempoProcesamiento(BaseHTTPMiddleware):
    """Middleware para medir tiempo de procesamiento"""
    
    async def dispatch(self, request, call_next):
        import time
        start_time = time.time()
        
        response = await call_next(request)
        
        process_time = (time.time() - start_time) * 1000
        response.headers["X-Process-Time"] = str(round(process_time, 2))
        
        return response

def sanitizar_entrada(texto: str) -> str:
    """Sanitiza texto de entrada para prevenir inyección"""
    if not texto:
        return ""
    
    # Eliminar caracteres potencialmente peligrosos
    texto = re.sub(r'[<>"\']', '', texto)
    
    # Limitar longitud
    texto = texto[:1000]
    
    return texto.strip()

def validar_comuna(comuna: str) -> bool:
    """Valida nombre de comuna"""
    if not comuna:
        return False
    
    # Permitir solo letras, espacios y algunos caracteres especiales
    patron = r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s\-\.]+$'
    return bool(re.match(patron, comuna)) and len(comuna) <= 100

def validar_ruta(ruta: Optional[str]) -> bool:
    """Valida nombre de ruta"""
    if not ruta:
        return True  # Ruta es opcional
    
    # Permitir letras, números, espacios y algunos caracteres especiales
    patron = r'^[a-zA-Z0-9áéíóúÁÉÍÓÚñÑ\s\-\.#]+$'
    return bool(re.match(patron, ruta)) and len(ruta) <= 100

def validar_mes(mes: int) -> bool:
    """Valida mes del año"""
    return 1 <= mes <= 12

def validar_ventana_dias(ventana: int) -> bool:
    """Valida ventana de días"""
    return 1 <= ventana <= 365

def validar_puntaje_riesgo(puntaje: float) -> bool:
    """Valida puntaje de riesgo"""
    return 0.0 <= puntaje <= 1.0

def generar_hash_seguro(datos: str) -> str:
    """Genera hash seguro de datos"""
    if not datos:
        return ""
    
    # Agregar salt para mayor seguridad
    salt = secrets.token_hex(16)
    datos_con_salt = f"{datos}{salt}"
    
    return hashlib.sha256(datos_con_salt.encode()).hexdigest()

def verificar_api_key(api_key: str, api_key_hash: str) -> bool:
    """Verifica API key contra hash almacenado"""
    if not api_key or not api_key_hash:
        return False
    
    # En implementación real, esto verificaría contra base de datos
    # Por ahora, solo verifica formato
    return len(api_key) >= 32 and len(api_key_hash) == 64

class ValidadorEntrada:
    """Clase para validación de entradas"""
    
    @staticmethod
    def validar_prediccion(data: dict) -> tuple[bool, Optional[str]]:
        """Valida datos de predicción"""
        errores = []
        
        # Validar comuna
        if 'comuna' not in data or not data['comuna']:
            errores.append("La comuna es obligatoria")
        elif not validar_comuna(data['comuna']):
            errores.append("Formato de comuna inválido")
        
        # Validar ruta (opcional)
        if 'ruta' in data and data['ruta'] and not validar_ruta(data['ruta']):
            errores.append("Formato de ruta inválido")
        
        # Validar mes
        if 'mes' not in data:
            errores.append("El mes es obligatorio")
        elif not validar_mes(data['mes']):
            errores.append("El mes debe estar entre 1 y 12")
        
        # Validar ventana de días
        if 'ventana_dias' not in data:
            errores.append("La ventana de días es obligatoria")
        elif not validar_ventana_dias(data['ventana_dias']):
            errores.append("La ventana de días debe estar entre 1 y 365")
        
        if errores:
            return False, "; ".join(errores)
        
        return True, None
    
    @staticmethod
    def validar_asesor(data: dict) -> tuple[bool, Optional[str]]:
        """Valida datos de asesoramiento"""
        errores = []
        
        # Validar puntaje de riesgo
        if 'puntaje_riesgo' not in data:
            errores.append("El puntaje de riesgo es obligatorio")
        elif not validar_puntaje_riesgo(data['puntaje_riesgo']):
            errores.append("El puntaje de riesgo debe estar entre 0.0 y 1.0")
        
        # Validar contexto
        if 'contexto' not in data or not data['contexto']:
            errores.append("El contexto es obligatorio")
        elif len(data['contexto']) < 10:
            errores.append("El contexto debe tener al menos 10 caracteres")
        elif len(data['contexto']) > 1000:
            errores.append("El contexto no puede exceder 1000 caracteres")
        
        # Validar restricciones si existen
        if 'restricciones' in data and data['restricciones']:
            restricciones = data['restricciones']
            
            if 'presupuesto_maximo' in restricciones and restricciones['presupuesto_maximo']:
                if not isinstance(restricciones['presupuesto_maximo'], (int, float)) or restricciones['presupuesto_maximo'] < 0:
                    errores.append("El presupuesto máximo debe ser un número positivo")
            
            if 'plazo_meses' in restricciones and restricciones['plazo_meses']:
                if not isinstance(restricciones['plazo_meses'], int) or not (1 <= restricciones['plazo_meses'] <= 60):
                    errores.append("El plazo en meses debe estar entre 1 y 60")
        
        if errores:
            return False, "; ".join(errores)
        
        return True, None

def configurar_cors(app):
    """Configura CORS para la aplicación"""
    if not config.CORS_HABILITADO:
        return
    
    origenes = config.obtener_origenes_permitidos()
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origenes,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["*"],
        expose_headers=["X-Process-Time"]
    )

def configurar_middlewares_seguridad(app):
    """Configura middlewares de seguridad"""
    
    # Middleware de límites
    app.add_middleware(MiddlewareLimites)
    
    # Middleware de tiempo de procesamiento
    app.add_middleware(MiddlewareTiempoProcesamiento)
    
    # Middleware de logging
    if config.NIVEL_LOG.upper() in ["DEBUG", "INFO"]:
        app.add_middleware(MiddlewareLogging)
    
    # Middleware de seguridad
    app.add_middleware(MiddlewareSeguridad)
    
    # HTTPS en producción
    if config.es_produccion:
        app.add_middleware(HTTPSRedirectMiddleware)

def crear_respuesta_error(mensaje: str, tipo_error: str = "ValidationError", detalles: dict = None):
    """Crea respuesta de error estandarizada"""
    from datetime import datetime
    
    error_data = {
        "error": tipo_error,
        "mensaje": mensaje,
        "timestamp": datetime.now().isoformat()
    }
    
    if detalles:
        error_data["detalles"] = detalles
    
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=error_data
    )