"""
Módulo de observabilidad y logging para la API Street Watch
"""

import json
import sys
import time
import traceback
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

from loguru import logger
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from .configuracion import obtener_configuracion

config = obtener_configuracion()

class ConfiguracionLogging:
    """Configuración centralizada de logging"""
    
    def __init__(self):
        self.configurar_loguru()
    
    def configurar_loguru(self):
        """Configura Loguru para logging estructurado JSON"""
        
        # Remover handlers existentes
        logger.remove()
        
        # Formato JSON para producción
        if config.es_produccion:
            formato_json = {
                "timestamp": "{time:YYYY-MM-DD HH:mm:ss.SSS}",
                "level": "{level}",
                "message": "{message}",
                "module": "{module}",
                "function": "{function}",
                "line": "{line}",
                "extra": "{extra}"
            }
            
            # Archivo de logs
            logger.add(
                "logs/api.log",
                rotation="10 MB",
                retention="30 days",
                level=config.NIVEL_LOG,
                format=json.dumps(formato_json),
                serialize=True,
                enqueue=True
            )
            
            # Console para producción
            logger.add(
                sys.stdout,
                level=config.NIVEL_LOG,
                format=json.dumps(formato_json),
                serialize=True,
                colorize=False
            )
        else:
            # Formato legible para desarrollo
            formato_desarrollo = (
                "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
                "<level>{level: <8}</level> | "
                "<cyan>{module}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                "<level>{message}</level>"
            )
            
            logger.add(
                sys.stdout,
                level=config.NIVEL_LOG,
                format=formato_desarrollo,
                colorize=True
            )
            
            # Archivo de logs en desarrollo
            Path("logs").mkdir(exist_ok=True)
            logger.add(
                "logs/api_dev.log",
                rotation="5 MB",
                retention="7 days",
                level="DEBUG",
                format=formato_desarrollo
            )

class MiddlewareObservabilidad(BaseHTTPMiddleware):
    """Middleware para capturar métricas y observabilidad"""
    
    async def dispatch(self, request: Request, call_next):
        inicio_tiempo = time.time()
        
        # Información de la solicitud
        solicitud_info = {
            "metodo": request.method,
            "ruta": request.url.path,
            "query_params": dict(request.query_params),
            "cliente_ip": self._obtener_ip_cliente(request),
            "user_agent": request.headers.get("user-agent", "unknown"),
            "timestamp": datetime.now().isoformat()
        }
        
        # Log de solicitud
        logger.info("Solicitud recibida", extra=solicitud_info)
        
        try:
            # Procesar solicitud
            response = await call_next(request)
            
            # Calcular tiempo de procesamiento
            tiempo_procesamiento = (time.time() - inicio_tiempo) * 1000
            
            # Información de respuesta
            respuesta_info = {
                "status_code": response.status_code,
                "tiempo_ms": round(tiempo_procesamiento, 2),
                "content_length": response.headers.get("content-length", "unknown"),
                **solicitud_info
            }
            
            # Log de respuesta
            if response.status_code >= 400:
                logger.error("Respuesta con error", extra=respuesta_info)
            else:
                logger.info("Respuesta exitosa", extra=respuesta_info)
            
            # Agregar headers de respuesta
            response.headers["X-Process-Time"] = str(round(tiempo_procesamiento, 2))
            response.headers["X-Request-ID"] = self._generar_request_id()
            
            return response
            
        except Exception as e:
            # Calcular tiempo de procesamiento hasta el error
            tiempo_procesamiento = (time.time() - inicio_tiempo) * 1000
            
            # Información del error
            error_info = {
                "error_tipo": type(e).__name__,
                "error_mensaje": str(e),
                "tiempo_ms": round(tiempo_procesamiento, 2),
                "traceback": traceback.format_exc(),
                **solicitud_info
            }
            
            logger.error("Error procesando solicitud", extra=error_info)
            raise
    
    def _obtener_ip_cliente(self, request: Request) -> str:
        """Obtiene IP real del cliente considerando proxies"""
        # Headers comunes de proxies
        headers_proxies = [
            "x-forwarded-for",
            "x-real-ip",
            "cf-connecting-ip",
            "x-client-ip"
        ]
        
        for header in headers_proxies:
            ip = request.headers.get(header)
            if ip:
                # X-Forwarded-For puede tener múltiples IPs
                if "," in ip:
                    ip = ip.split(",")[0].strip()
                return ip
        
        # Fallback a IP directa
        return request.client.host if request.client else "unknown"
    
    def _generar_request_id(self) -> str:
        """Genera ID único para la solicitud"""
        import uuid
        return str(uuid.uuid4())[:8]

class GestorMétricas:
    """Gestor de métricas de la aplicación"""
    
    def __init__(self):
        self.metricas = {
            "solicitudes_totales": 0,
            "solicitudes_exitosas": 0,
            "solicitudes_error": 0,
            "tiempo_promedio_respuesta": 0.0,
            "predicciones_realizadas": 0,
            "asesoramientos_realizados": 0,
            "ultimas_solicitudes": []
        }
    
    def registrar_solicitud(self, metodo: str, ruta: str, status_code: int, tiempo_ms: float):
        """Registra una solicitud en las métricas"""
        self.metricas["solicitudes_totales"] += 1
        
        if status_code < 400:
            self.metricas["solicitudes_exitosas"] += 1
        else:
            self.metricas["solicitudes_error"] += 1
        
        # Actualizar tiempo promedio
        total = self.metricas["solicitudes_totales"]
        actual = self.metricas["tiempo_promedio_respuesta"]
        self.metricas["tiempo_promedio_respuesta"] = ((actual * (total - 1)) + tiempo_ms) / total
        
        # Registrar métricas específicas
        if ruta == "/predecir":
            self.metricas["predicciones_realizadas"] += 1
        elif ruta == "/asesor":
            self.metricas["asesoramientos_realizados"] += 1
        
        # Mantener últimas solicitudes
        solicitud_info = {
            "timestamp": datetime.now().isoformat(),
            "metodo": metodo,
            "ruta": ruta,
            "status_code": status_code,
            "tiempo_ms": tiempo_ms
        }
        
        self.metricas["ultimas_solicitudes"].append(solicitud_info)
        
        # Mantener solo últimas 100 solicitudes
        if len(self.metricas["ultimas_solicitudes"]) > 100:
            self.metricas["ultimas_solicitudes"] = self.metricas["ultimas_solicitudes"][-100:]
    
    def obtener_metricas(self) -> Dict[str, Any]:
        """Obtiene métricas actuales"""
        return self.metricas.copy()
    
    def reiniciar_metricas(self):
        """Reinicia todas las métricas"""
        self.metricas = {
            "solicitudes_totales": 0,
            "solicitudes_exitosas": 0,
            "solicitudes_error": 0,
            "tiempo_promedio_respuesta": 0.0,
            "predicciones_realizadas": 0,
            "asesoramientos_realizados": 0,
            "ultimas_solicitudes": []
        }

# Instancia global del gestor de métricas
gestor_metricas = GestorMétricas()

class MiddlewareMétricas(BaseHTTPMiddleware):
    """Middleware para registrar métricas"""
    
    async def dispatch(self, request: Request, call_next):
        inicio_tiempo = time.time()
        
        try:
            response = await call_next(request)
            tiempo_procesamiento = (time.time() - inicio_tiempo) * 1000
            
            # Registrar métricas
            gestor_metricas.registrar_solicitud(
                metodo=request.method,
                ruta=request.url.path,
                status_code=response.status_code,
                tiempo_ms=tiempo_procesamiento
            )
            
            return response
            
        except Exception as e:
            tiempo_procesamiento = (time.time() - inicio_tiempo) * 1000
            
            # Registrar métricas incluso en caso de error
            gestor_metricas.registrar_solicitud(
                metodo=request.method,
                ruta=request.url.path,
                status_code=500,
                tiempo_ms=tiempo_procesamiento
            )
            
            raise

def registrar_evento_negocio(evento: str, datos: Dict[str, Any]):
    """Registra eventos de negocio"""
    evento_info = {
        "evento": evento,
        "timestamp": datetime.now().isoformat(),
        "datos": datos
    }
    
    logger.info("Evento de negocio", extra=evento_info)

def registrar_error_critico(error: Exception, contexto: Dict[str, Any] = None):
    """Registra errores críticos con contexto adicional"""
    error_info = {
        "error_tipo": type(error).__name__,
        "error_mensaje": str(error),
        "traceback": traceback.format_exc(),
        "contexto": contexto or {},
        "timestamp": datetime.now().isoformat()
    }
    
    logger.critical("Error crítico", extra=error_info)

def registrar_prediccion(comuna: str, ruta: Optional[str], puntaje: float, factores: list):
    """Registra predicción realizada"""
    registrar_evento_negocio("prediccion_realizada", {
        "comuna": comuna,
        "ruta": ruta,
        "puntaje_riesgo": puntaje,
        "cantidad_factores": len(factores),
        "nivel_riesgo": "alto" if puntaje > 0.7 else "medio" if puntaje > 0.3 else "bajo"
    })

def registrar_asesoramiento(puntaje_riesgo: float, medidas_count: int, citas_count: int):
    """Registra asesoramiento realizado"""
    registrar_evento_negocio("asesoramiento_realizado", {
        "puntaje_riesgo": puntaje_riesgo,
        "medidas_sugeridas": medidas_count,
        "citas_generadas": citas_count
    })

def inicializar_observabilidad():
    """Inicializa el sistema de observabilidad"""
    ConfiguracionLogging()
    logger.info("Sistema de observabilidad inicializado", extra={
        "entorno": config.ENTORNO,
        "nivel_log": config.NIVEL_LOG,
        "version": "1.0.0"
    })

# Decorador para logging de funciones
def log_funcion(tiempo_umbral_ms: float = 100):
    """Decorador para loggear ejecución de funciones"""
    def decorador(func):
        def wrapper(*args, **kwargs):
            inicio = time.time()
            try:
                resultado = func(*args, **kwargs)
                tiempo = (time.time() - inicio) * 1000
                
                if tiempo > tiempo_umbral_ms:
                    logger.warning(f"Función lenta: {func.__name__} tomó {tiempo:.2f}ms")
                else:
                    logger.debug(f"Función {func.__name__} ejecutada en {tiempo:.2f}ms")
                
                return resultado
            except Exception as e:
                tiempo = (time.time() - inicio) * 1000
                logger.error(f"Error en función {func.__name__} después de {tiempo:.2f}ms: {str(e)}")
                raise
        
        return wrapper
    return decorador