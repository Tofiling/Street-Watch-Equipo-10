"""
Esquemas Pydantic para la API Street Watch
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum

# Enumeraciones
class TipoAccidenteEnum(str, Enum):
    COLISION = "Colisión"
    ATROPELLO = "Atropello"
    COLISION_FRONTAL = "Colisión frontal"
    VUELCO = "Vuelco"
    CHOQUE_OBJETO = "Choque objeto"

class EstadoAtmEnum(str, Enum):
    DESPEJADO = "Despejado"
    NUBLADO = "Nublado"
    LLUVIA_LIGERA = "Lluvia ligera"
    LLUVIA_FUERTE = "Lluvia fuerte"
    NIEBLA = "Niebla"

class EstadoCalEnum(str, Enum):
    SECO = "Seco"
    HUMEDO = "Húmedo"
    MOJADO = "Mojado"
    HIELO = "Hielo"
    NIEVE = "Nieve"

class TipoMedidaEnum(str, Enum):
    INFRAESTRUCTURA = "infraestructura"
    SENALIZACION = "señalización"
    EDUCACION = "educación"
    CONTROL = "control"
    MANTENIMIENTO = "mantenimiento"

class ImpactoEnum(str, Enum):
    ALTO = "alto"
    MEDIO = "medio"
    BAJO = "bajo"

class PlazoEnum(str, Enum):
    CORTO = "corto"
    MEDIO = "medio"
    LARGO = "largo"

class CostoEnum(str, Enum):
    BAJO = "bajo"
    MEDIO = "medio"
    ALTO = "alto"

# Esquemas para Predicción
class PeticionPrediccion(BaseModel):
    """Esquema para solicitud de predicción de riesgo"""
    comuna: str = Field(..., description="Nombre de la comuna", min_length=1, max_length=100)
    ruta: Optional[str] = Field(None, description="Nombre de la ruta", max_length=100)
    mes: int = Field(..., description="Mes del año (1-12)", ge=1, le=12)
    ventana_dias: int = Field(..., description="Ventana de días para análisis", ge=1, le=365)
    
    @validator('comuna')
    def normalizar_comuna(cls, v):
        return v.strip().title()
    
    @validator('ruta')
    def normalizar_ruta(cls, v):
        if v:
            return v.strip().title()
        return v

class FactorContribucion(BaseModel):
    """Factor que contribuye al riesgo"""
    caracteristica: str = Field(..., description="Nombre de la característica")
    valor: float = Field(..., description="Valor del factor")
    importancia: float = Field(..., description="Importancia relativa (0-1)")
    explicacion: str = Field(..., description="Explicación del factor")

class RespuestaPrediccion(BaseModel):
    """Respuesta de predicción de riesgo"""
    puntaje_riesgo: float = Field(..., description="Puntaje de riesgo (0-1)", ge=0, le=1)
    celda_h3: Optional[str] = Field(None, description="Celda H3 de ubicación")
    periodo: str = Field(..., description="Período analizado")
    factores: List[FactorContribucion] = Field(..., description="Factores contribuyentes")
    explicacion: str = Field(..., description="Explicación general del riesgo")
    nivel_riesgo: str = Field(..., description="Nivel de riesgo (bajo/medio/alto)")
    confianza: float = Field(..., description="Confianza de la predicción (0-1)", ge=0, le=1)
    
    class Config:
        schema_extra = {
            "example": {
                "puntaje_riesgo": 0.75,
                "celda_h3": "872e1060bffffff",
                "periodo": "2024-07-01 a 2024-07-31",
                "factores": [
                    {
                        "caracteristica": "densidad_7dias",
                        "valor": 3.2,
                        "importancia": 0.25,
                        "explicacion": "Alta densidad de siniestros recientes en la zona"
                    }
                ],
                "explicacion": "Alto riesgo debido a factores temporales y de ubicación",
                "nivel_riesgo": "alto",
                "confianza": 0.82
            }
        }

# Esquemas para Asesor
class RestriccionesPlan(BaseModel):
    """Restricciones para el plan de acción"""
    presupuesto_maximo: Optional[int] = Field(None, description="Presupuesto máximo en pesos", ge=0)
    plazo_meses: Optional[int] = Field(None, description="Plazo máximo en meses", ge=1, le=60)
    tipo_medidas_permitidas: Optional[List[TipoMedidaEnum]] = Field(None, description="Tipos de medidas permitidas")
    prioridad: Optional[str] = Field("impacto", description="Criterio de priorización")

class MedidaSugerida(BaseModel):
    """Medida sugerida en el plan de acción"""
    tipo: TipoMedidaEnum = Field(..., description="Tipo de medida")
    descripcion: str = Field(..., description="Descripción de la medida", min_length=10, max_length=500)
    impacto: ImpactoEnum = Field(..., description="Nivel de impacto")
    plazo: PlazoEnum = Field(..., description="Plazo de implementación")
    costo_estimado: CostoEnum = Field(..., description="Nivel de costo estimado")
    responsable: str = Field(..., description="Entidad responsable", min_length=1, max_length=100)

class CitaKB(BaseModel):
    """Cita de la base de conocimiento"""
    fuente: str = Field(..., description="Documento fuente")
    seccion: str = Field(..., description="Sección específica")
    texto_relevante: str = Field(..., description="Texto relevante citado", min_length=10, max_length=1000)

class PeticionAsesor(BaseModel):
    """Esquema para solicitud de asesoramiento"""
    puntaje_riesgo: float = Field(..., description="Puntaje de riesgo (0-1)", ge=0, le=1)
    contexto: str = Field(..., description="Contexto adicional", min_length=10, max_length=1000)
    restricciones: Optional[RestriccionesPlan] = Field(None, description="Restricciones del plan")
    
    @validator('contexto')
    def normalizar_contexto(cls, v):
        return v.strip()

class PlanAccion(BaseModel):
    """Plan de acción generado"""
    resumen_ejecutivo: str = Field(..., description="Resumen ejecutivo del plan", min_length=50, max_length=1000)
    nivel_riesgo: str = Field(..., description="Nivel de riesgo evaluado")
    prioridad: str = Field(..., description="Prioridad de implementación")

class RespuestaAsesor(BaseModel):
    """Respuesta del asesor de plan de acción"""
    plan: PlanAccion = Field(..., description="Plan de acción principal")
    medidas: List[MedidaSugerida] = Field(..., description="Lista de medidas sugeridas")
    citas: List[CitaKB] = Field(..., description="Citas de la base de conocimiento")
    recomendaciones_adicionales: List[str] = Field(..., description="Recomendaciones adicionales")
    url_pdf: Optional[str] = Field(None, description="URL del PDF generado")
    fecha_generacion: datetime = Field(default_factory=datetime.now, description="Fecha de generación")
    
    class Config:
        schema_extra = {
            "example": {
                "plan": {
                    "resumen_ejecutivo": "Diagnóstico: Alto riesgo de accidentes graves. Objetivo: Reducir siniestralidad en 40% en 6 meses.",
                    "nivel_riesgo": "alto",
                    "prioridad": "inmediata"
                },
                "medidas": [
                    {
                        "tipo": "infraestructura",
                        "descripcion": "Instalación de resaltos tipo L en puntos críticos",
                        "impacto": "alto",
                        "plazo": "corto",
                        "costo_estimado": "medio",
                        "responsable": "municipalidad"
                    }
                ],
                "citas": [
                    {
                        "fuente": "medidas_moderacion_velocidad.md",
                        "seccion": "reductores_velocidad",
                        "texto_relevante": "Resaltos tipo L: Altura máxima de 10 cm, longitud mínima de 3.0 m."
                    }
                ],
                "recomendaciones_adicionales": [
                    "Monitorear resultados trimestralmente",
                    "Coordinar con comunidad local"
                ],
                "url_pdf": None,
                "fecha_generacion": "2024-07-15T10:30:00"
            }
        }

# Esquemas para Respuestas Generales
class RespuestaSalud(BaseModel):
    """Respuesta del endpoint de salud"""
    estado: str = Field(..., description="Estado del servicio")
    version: str = Field(..., description="Versión del servicio")
    entorno: str = Field(..., description="Entorno de ejecución")
    timestamp: datetime = Field(default_factory=datetime.now, description="Timestamp de la respuesta")
    servicios: Dict[str, str] = Field(..., description="Estado de los servicios dependientes")

class RespuestaVersion(BaseModel):
    """Respuesta del endpoint de versión"""
    version: str = Field(..., description="Versión del servicio")
    commit_hash: Optional[str] = Field(None, description="Hash del commit")
    fecha_compilacion: Optional[str] = Field(None, description="Fecha de compilación")
    python_version: str = Field(..., description="Versión de Python")
    fastapi_version: str = Field(..., description="Versión de FastAPI")

class RespuestaIndices(BaseModel):
    """Respuesta de construcción de índices"""
    mensaje: str = Field(..., description="Mensaje de estado")
    documentos_procesados: int = Field(..., description="Número de documentos procesados")
    embeddings_generados: int = Field(..., description="Número de embeddings generados")
    tiempo_procesamiento: float = Field(..., description="Tiempo de procesamiento en segundos")
    exito: bool = Field(..., description="Indicador de éxito")

# Esquemas para Errores
class ErrorRespuesta(BaseModel):
    """Esquema estándar para respuestas de error"""
    error: str = Field(..., description="Tipo de error")
    mensaje: str = Field(..., description="Mensaje descriptivo del error")
    detalles: Optional[Dict[str, Any]] = Field(None, description="Detalles adicionales del error")
    timestamp: datetime = Field(default_factory=datetime.now, description="Timestamp del error")

# Esquemas para Búsqueda de Conocimiento
class DocumentoConocimiento(BaseModel):
    """Documento de la base de conocimiento"""
    id: str = Field(..., description="ID único del documento")
    titulo: str = Field(..., description="Título del documento")
    contenido: str = Field(..., description="Contenido del documento")
    fuente: str = Field(..., description="Fuente del documento")
    seccion: Optional[str] = Field(None, description="Sección del documento")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Metadatos adicionales")

class ResultadoBusqueda(BaseModel):
    """Resultado de búsqueda en la base de conocimiento"""
    documento: DocumentoConocimiento = Field(..., description="Documento encontrado")
    score: float = Field(..., description="Puntaje de relevancia")
    fragmento: str = Field(..., description="Fragmento relevante")

class PeticionBusqueda(BaseModel):
    """Solicitud de búsqueda en conocimiento"""
    consulta: str = Field(..., description="Consulta de búsqueda", min_length=3, max_length=500)
    limite_resultados: int = Field(5, description="Número máximo de resultados", ge=1, le=20)
    umbral_similitud: float = Field(0.7, description="Umbral de similitud", ge=0, le=1)

class RespuestaBusqueda(BaseModel):
    """Respuesta de búsqueda en conocimiento"""
    consulta: str = Field(..., description="Consulta original")
    resultados: List[ResultadoBusqueda] = Field(..., description="Resultados encontrados")
    total_resultados: int = Field(..., description="Total de resultados encontrados")
    tiempo_busqueda: float = Field(..., description="Tiempo de búsqueda en segundos")

class FactorContribuyente(BaseModel):
    """Describe un factor que influye en el nivel de riesgo."""
    nombre: str                    # Ej: "Alta velocidad", "Iluminación deficiente"
    importancia: float             # Peso relativo o score de impacto (0 a 1)
    descripcion: Optional[str] = None  # Explicación legible del factor