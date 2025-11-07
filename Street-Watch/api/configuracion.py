"""
Configuración centralizada de la API Street Watch
"""

import os
from typing import List, Optional
from pydantic import BaseSettings, validator
from functools import lru_cache


class Configuracion(BaseSettings):
    """Clase de configuración principal"""
    
    # API / Sistema
    PUERTO_API: int = 8000
    ENTORNO: str = "desarrollo"  # desarrollo|produccion
    ORIGENES_PERMITIDOS: str = "http://localhost:19006,http://localhost:8000"
    
    # Rutas
    RUTA_DATOS: str = "./datos"
    RUTA_CONOCIMIENTO: str = "./conocimiento"
    
    # OpenAI
    CLAVE_OPENAI: Optional[str] = None
    NOMBRE_MODELO_CHAT: str = "gpt-4o-mini"
    NOMBRE_MODELO_EMBEDDINGS: str = "text-embedding-3-small"
    
    # RAG
    ALMACEN_EMBEDDINGS: str = "./api/almacen_vectores.faiss"
    TAMANO_CHUNK: int = 700
    SOLAPE_CHUNK: int = 120
    
    # PDF
    CARPETA_PDF: str = "./api/pdf"
    
    # Logs
    NIVEL_LOG: str = "INFO"
    
    # Seguridad
    CORS_HABILITADO: bool = True
    TAMANO_MAX_SOLICITUD_MB: int = 10
    
    # Modelo ML
    RUTA_MODELO: str = "./modelo/objetos/modelo_riesgo.pkl"
    RUTA_TRANSFORMADOR: str = "./modelo/objetos/transformador_atributos.pkl"
    RUTA_CARACTERISTICAS: str = "./modelo/objetos/caracteristicas.pkl"
    
    class Config:
        env_file = "../.env"
        env_file_encoding = "utf-8"

    
    @validator("ORIGENES_PERMITIDOS")
    def parse_origenes_permitidos(cls, v):
        if isinstance(v, str):
            return [origen.strip() for origen in v.split(",")]
        return v
    
    @validator("ENTORNO")
    def validar_entorno(cls, v):
        if v not in ["desarrollo", "produccion"]:
            raise ValueError("ENTORNO debe ser 'desarrollo' o 'produccion'")
        return v
    
    @validator("PUERTO_API")
    def validar_puerto(cls, v):
        if not 1024 <= v <= 65535:
            raise ValueError("PUERTO_API debe estar entre 1024 y 65535")
        return v
    
    @validator("TAMANO_CHUNK")
    def validar_tamano_chunk(cls, v):
        if v < 100 or v > 2000:
            raise ValueError("TAMANO_CHUNK debe estar entre 100 y 2000")
        return v
    
    @validator("SOLAPE_CHUNK")
    def validar_solape_chunk(cls, v):
        if v < 0 or v >= 700:
            raise ValueError("SOLAPE_CHUNK debe estar entre 0 y 699")
        return v
    
    @property
    def es_produccion(self) -> bool:
        """Verifica si el entorno es producción"""
        return self.ENTORNO.lower() == "produccion"
    
    @property
    def es_desarrollo(self) -> bool:
        """Verifica si el entorno es desarrollo"""
        return self.ENTORNO.lower() == "desarrollo"
    
    @property
    def tiene_openai(self) -> bool:
        """Verifica si hay configuración de OpenAI"""
        return bool(self.CLAVE_OPENAI and self.CLAVE_OPENAI.strip())
    
    def obtener_origenes_permitidos(self) -> List[str]:
        """Obtiene lista de orígenes permitidos para CORS"""
        if isinstance(self.ORIGENES_PERMITIDOS, str):
            return [origen.strip() for origen in self.ORIGENES_PERMITIDOS.split(",")]
        return self.ORIGENES_PERMITIDOS or []

@lru_cache()
def obtener_configuracion() -> Configuracion:
    """Obtener instancia de configuración (singleton con cache)"""
    return Configuracion()

# Variables globales para acceso rápido
config = obtener_configuracion()