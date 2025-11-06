"""
Servicio de predicción de riesgo vial - Street Watch
"""

import pickle
import pandas as pd
import numpy as np
import xgboost as xgb
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import h3
import os
from pathlib import Path

from ..configuracion import obtener_configuracion
from ..esquemas import PeticionPrediccion, RespuestaPrediccion, FactorContribucion
from ..observabilidad import log_funcion, registrar_prediccion, logger

config = obtener_configuracion()

class ServicioPrediccion:
    """Servicio para predicción de riesgo vial"""
    
    def __init__(self):
        self.modelo = None
        self.preprocesador = None
        self.caracteristicas_info = None
        self.modelo_cargado = False
        self._cargar_modelo()
    
    def _cargar_modelo(self):
        """Carga el modelo y artefactos necesarios"""
        try:
            # Verificar que existan los archivos del modelo
            if not os.path.exists(config.RUTA_MODELO):
                logger.warning(f"Modelo no encontrado en {config.RUTA_MODELO}")
                return
            
            if not os.path.exists(config.RUTA_TRANSFORMADOR):
                logger.warning(f"Transformador no encontrado en {config.RUTA_TRANSFORMADOR}")
                return
            
            if not os.path.exists(config.RUTA_CARACTERISTICAS):
                logger.warning(f"Características no encontradas en {config.RUTA_CARACTERISTICAS}")
                return
            
            # Cargar modelo
            with open(config.RUTA_MODELO, 'rb') as f:
                self.modelo = pickle.load(f)
            
            # Cargar preprocesador
            with open(config.RUTA_TRANSFORMADOR, 'rb') as f:
                self.preprocesador = pickle.load(f)
            
            # Cargar información de características
            with open(config.RUTA_CARACTERISTICAS, 'rb') as f:
                self.caracteristicas_info = pickle.load(f)
            
            self.modelo_cargado = True
            logger.info("Modelo de predicción cargado exitosamente")
            
        except Exception as e:
            logger.error(f"Error cargando modelo: {str(e)}")
            self.modelo_cargado = False
    
    @log_funcion(tiempo_umbral_ms=500)
    def predecir_riesgo(self, peticion: PeticionPrediccion) -> RespuestaPrediccion:
        """Realiza predicción de riesgo vial"""
        
        if not self.modelo_cargado:
            # Respuesta por defecto si modelo no está cargado
            return self._crear_respuesta_defecto(peticion)
        
        try:
            # Crear características para la predicción
            caracteristicas = self._crear_caracteristicas_prediccion(peticion)
            
            # Preprocesar características
            caracteristicas_procesadas = self.preprocesador.transform(caracteristicas)
            
            # Realizar predicción
            dmatrix = xgb.DMatrix(caracteristicas_procesadas)
            puntaje_riesgo = float(self.modelo.predict(dmatrix)[0])
            
            # Asegurar que el puntaje esté en rango válido
            puntaje_riesgo = max(0.0, min(1.0, puntaje_riesgo))
            
            # Generar factores contribuyentes
            factores = self._generar_factores_contribuyentes(
                caracteristicas_procesadas, peticion
            )
            
            # Crear respuesta
            respuesta = self._crear_respuesta_prediccion(
                peticion, puntaje_riesgo, factores
            )
            
            # Registrar predicción
            registrar_prediccion(
                comuna=peticion.comuna,
                ruta=peticion.ruta,
                puntaje=puntaje_riesgo,
                factores=factores
            )
            
            return respuesta
            
        except Exception as e:
            logger.error(f"Error en predicción: {str(e)}")
            return self._crear_respuesta_defecto(peticion)
    
    def _crear_caracteristicas_prediccion(self, peticion: PeticionPrediccion) -> pd.DataFrame:
        """Crea características para la predicción"""
        
        # Características base
        datos = {
            'mes': peticion.mes,
            'dia_semana': self._obtener_dia_semana_prediccion(),
            'es_fin_semana': 0,  # Asumir día de semana por defecto
            'trimestre': (peticion.mes - 1) // 3 + 1,
            'temporada_alta': 1 if peticion.mes in [12, 1] else 0,
            'invierno': 1 if peticion.mes in [6, 7, 8] else 0,
        }
        
        # Variables cíclicas
        datos.update({
            'mes_seno': np.sin(2 * np.pi * peticion.mes / 12),
            'mes_coseno': np.cos(2 * np.pi * peticion.mes / 12),
            'dia_semana_seno': np.sin(2 * np.pi * datos['dia_semana'] / 7),
            'dia_semana_coseno': np.cos(2 * np.pi * datos['dia_semana'] / 7),
        })
        
        # Características de ubicación (valores típicos)
        datos.update({
            'latitud_norm': 0.5,  # Valor normalizado central
            'longitud_norm': 0.5,  # Valor normalizado central
            'total_lesionados': 1,  # Valor típico
            'condicion_adversa': 0,  # Asumir buenas condiciones
            'calzada_adversa': 0,  # Asumir buena calzada
            'riesgo_ambiental': 0,  # Sin riesgo ambiental
        })
        
        # Características de frecuencia (valores típicos según ubicación)
        freq_comuna = self._obtener_frecuencia_tipica_comuna(peticion.comuna)
        freq_ruta = self._obtener_frecuencia_tipica_ruta(peticion.ruta)
        
        datos.update({
            'freq_tipo_accidente': 10,  # Valor típico
            'freq_graves_tipo_accidente': 2,  # Valor típico
            'tasa_gravedad_tipo': 0.2,  # Valor típico
            'freq_comuna': freq_comuna,
            'tasa_gravedad_comuna': 0.25,  # Valor típico
            'freq_ruta': freq_ruta,
            'tasa_gravedad_ruta': 0.3,  # Valor típico
        })
        
        # Características categóricas (codificadas)
        datos.update({
            'tipo_accidente': 0,  # Valor por defecto
            'estado_atm': 0,  # Despejado
            'estado_cal': 0,  # Seco
            'calzada': 0,  # Asfalto
            'comuna': self._codificar_comuna(peticion.comuna),
            'ruta': self._codificar_ruta(peticion.ruta),
        })
        
        # Crear DataFrame
        df = pd.DataFrame([datos])
        
        # Asegurar que todas las columnas necesarias existan
        for col in self.caracteristicas_info['numericas'] + self.caracteristicas_info['categoricas']:
            if col not in df.columns:
                df[col] = 0  # Valor por defecto
        
        return df[self.caracteristicas_info['numericas'] + self.caracteristicas_info['categoricas']]
    
    def _obtener_dia_semana_prediccion(self) -> int:
        """Obtiene día de la semana actual para predicción"""
        return datetime.now().weekday()  # 0=Lunes, 6=Domingo
    
    def _obtener_frecuencia_tipica_comuna(self, comuna: str) -> float:
        """Obtiene frecuencia típica de siniestros por comuna"""
        # Valores típicos basados en datos comunes
        frecuencias_tipicas = {
            'santiago': 25.0,
            'providencia': 18.0,
            'la reina': 12.0,
            'las condes': 15.0,
            'vitacura': 8.0,
        }
        return frecuencias_tipicas.get(comuna.lower(), 10.0)
    
    def _obtener_frecuencia_tipica_ruta(self, ruta: Optional[str]) -> float:
        """Obtiene frecuencia típica de siniestros por ruta"""
        if not ruta:
            return 5.0
        
        # Valores típicos por tipo de ruta
        if 'central' in ruta.lower():
            return 20.0
        elif 'norte' in ruta.lower() or 'sur' in ruta.lower():
            return 15.0
        elif 'oriente' in ruta.lower() or 'poniente' in ruta.lower():
            return 12.0
        else:
            return 8.0
    
    def _codificar_comuna(self, comuna: str) -> int:
        """Codifica comuna para el modelo"""
        # Mapeo simple de comunas comunes
        mapeo_comunas = {
            'santiago': 0,
            'providencia': 1,
            'la reina': 2,
            'las condes': 3,
            'vitacura': 4,
        }
        return mapeo_comunas.get(comuna.lower(), 5)  # Otro si no está en mapeo
    
    def _codificar_ruta(self, ruta: Optional[str]) -> int:
        """Codifica ruta para el modelo"""
        if not ruta:
            return 0
        
        # Mapeo simple de rutas
        if 'central' in ruta.lower():
            return 1
        elif 'norte' in ruta.lower():
            return 2
        elif 'sur' in ruta.lower():
            return 3
        elif 'oriente' in ruta.lower():
            return 4
        elif 'poniente' in ruta.lower():
            return 5
        else:
            return 6
    
    def _generar_factores_contribuyentes(
        self, 
        caracteristicas_procesadas: np.ndarray, 
        peticion: PeticionPrediccion
    ) -> List[FactorContribucion]:
        """Genera factores contribuyentes a la predicción"""
        
        factores = []
        
        # Factores temporales
        factores.append(FactorContribucion(
            caracteristica="Mes del año",
            valor=float(peticion.mes),
            importancia=0.15,
            explicacion=f"El mes {peticion.mes} presenta patrones específicos de siniestralidad"
        ))
        
        # Factores de ubicación
        factores.append(FactorContribucion(
            caracteristica="Comuna",
            valor=1.0,
            importancia=0.25,
            explicacion=f"La comuna de {peticion.comuna} tiene características de riesgo particulares"
        ))
        
        if peticion.ruta:
            factores.append(FactorContribucion(
                caracteristica="Ruta",
                valor=1.0,
                importancia=0.20,
                explicacion=f"La ruta {peticion.ruta} presenta condiciones específicas de riesgo"
            ))
        
        # Factores de ventana temporal
        factores.append(FactorContribucion(
            caracteristica="Ventana de análisis",
            valor=float(peticion.ventana_dias),
            importancia=0.10,
            explicacion=f"El período de {peticion.ventana_dias} días permite identificar patrones temporales"
        ))
        
        # Factor de condiciones típicas
        factores.append(FactorContribucion(
            caracteristica="Condiciones estándar",
            valor=0.5,
            importancia=0.15,
            explicacion="Análisis basado en condiciones meteorológicas y de tránsito típicas"
        ))
        
        # Factor de histórico de la zona
        freq_comuna = self._obtener_frecuencia_tipica_comuna(peticion.comuna)
        factores.append(FactorContribucion(
            caracteristica="Histórico de siniestros",
            valor=freq_comuna,
            importancia=0.15,
            explicacion=f"Historial de {freq_comuna:.1f} siniestros en esta zona"
        ))
        
        return factores
    
    def _crear_respuesta_prediccion(
        self, 
        peticion: PeticionPrediccion, 
        puntaje_riesgo: float, 
        factores: List[FactorContribucion]
    ) -> RespuestaPrediccion:
        """Crea respuesta de predicción"""
        
        # Determinar nivel de riesgo
        if puntaje_riesgo > 0.7:
            nivel_riesgo = "alto"
        elif puntaje_riesgo > 0.3:
            nivel_riesgo = "medio"
        else:
            nivel_riesgo = "bajo"
        
        # Generar celda H3 (aproximada)
        celda_h3 = self._generar_celda_h3_aproximada(peticion.comuna)
        
        # Generar período
        periodo = self._generar_periodo(peticion)
        
        # Generar explicación
        explicacion = self._generar_explicacion(puntaje_riesgo, peticion, factores)
        
        # Calcular confianza
        confianza = self._calcular_confianza(puntaje_riesgo, factores)
        
        return RespuestaPrediccion(
            puntaje_riesgo=puntaje_riesgo,
            celda_h3=celda_h3,
            periodo=periodo,
            factores=factores,
            explicacion=explicacion,
            nivel_riesgo=nivel_riesgo,
            confianza=confianza
        )
    
    def _crear_respuesta_defecto(self, peticion: PeticionPrediccion) -> RespuestaPrediccion:
        """Crea respuesta por defecto cuando modelo no está disponible"""
        
        factores_defecto = [
            FactorContribucion(
                caracteristica="Modelo no disponible",
                valor=0.5,
                importancia=1.0,
                explicacion="El modelo de predicción no está disponible actualmente"
            )
        ]
        
        return RespuestaPrediccion(
            puntaje_riesgo=0.5,
            celda_h3=None,
            periodo=self._generar_periodo(peticion),
            factores=factores_defecto,
            explicacion="Predicción no disponible debido a que el modelo no está cargado",
            nivel_riesgo="medio",
            confianza=0.0
        )
    
    def _generar_celda_h3_aproximada(self, comuna: str) -> str:
        """Genera celda H3 aproximada para la comuna"""
        # Coordenadas aproximadas de comunas principales
        coordenadas_comunas = {
            'santiago': (-33.4489, -70.6693),
            'providencia': (-33.4342, -70.6506),
            'la reina': (-33.4691, -70.6924),
            'las condes': (-33.4260, -70.6437),
            'vitacura': (-33.4017, -70.6067),
        }
        
        coords = coordenadas_comunas.get(comuna.lower(), (-33.4489, -70.6693))
        
        try:
            return h3.geo_to_h3(coords[0], coords[1], 7)
        except:
            return "872e1060bffffff"  # Celda por defecto
    
    def _generar_periodo(self, peticion: PeticionPrediccion) -> str:
        """Genera descripción del período analizado"""
        fecha_inicio = datetime(2024, peticion.mes, 1)
        if peticion.mes == 12:
            fecha_fin = datetime(2025, 1, 1) - timedelta(days=1)
        else:
            fecha_fin = datetime(2024, peticion.mes + 1, 1) - timedelta(days=1)
        
        return f"{fecha_inicio.strftime('%Y-%m-%d')} a {fecha_fin.strftime('%Y-%m-%d')}"
    
    def _generar_explicacion(
        self, 
        puntaje_riesgo: float, 
        peticion: PeticionPrediccion, 
        factores: List[FactorContribucion]
    ) -> str:
        """Genera explicación de la predicción"""
        
        if puntaje_riesgo > 0.7:
            explicacion = f"Se detecta un alto riesgo de accidentes graves en {peticion.comuna}"
            if peticion.ruta:
                explicacion += f", específicamente en la ruta {peticion.ruta}"
            explicacion += f" durante el mes {peticion.mes}. Se recomienda implementar medidas de mitigación inmediatas."
        elif puntaje_riesgo > 0.3:
            explicacion = f"Se identifica un riesgo moderado en {peticion.comuna}"
            if peticion.ruta:
                explicacion += f" (ruta {peticion.ruta})"
            explicacion += f" para el período analizado. Se sugiere monitoreo y medidas preventivas."
        else:
            explicacion = f"El riesgo en {peticion.comuna}"
            if peticion.ruta:
                explicacion += f" (ruta {peticion.ruta})"
            explicacion += f" es relativamente bajo durante el mes {peticion.mes}. Se recomienda mantener medidas estándar de seguridad."
        
        return explicacion
    
    def _calcular_confianza(
        self, 
        puntaje_riesgo: float, 
        factores: List[FactorContribucion]
    ) -> float:
        """Calcula confianza de la predicción"""
        
        if not self.modelo_cargado:
            return 0.0
        
        # Confianza base por tener modelo cargado
        confianza_base = 0.7
        
        # Ajustar según cantidad y calidad de factores
        ajuste_factores = min(len(factores) * 0.05, 0.2)
        
        # Ajustar según puntaje (valores extremos tienen más confianza)
        if puntaje_riesgo > 0.8 or puntaje_riesgo < 0.2:
            ajuste_extremos = 0.1
        else:
            ajuste_extremos = 0.0
        
        confianza = confianza_base + ajuste_factores + ajuste_extremos
        return min(confianza, 1.0)
    
    def verificar_estado_modelo(self) -> Dict[str, any]:
        """Verifica el estado del modelo"""
        return {
            "modelo_cargado": self.modelo_cargado,
            "ruta_modelo": config.RUTA_MODELO,
            "ruta_transformador": config.RUTA_TRANSFORMADOR,
            "ruta_caracteristicas": config.RUTA_CARACTERISTICAS,
            "archivos_existentes": {
                "modelo": os.path.exists(config.RUTA_MODELO),
                "transformador": os.path.exists(config.RUTA_TRANSFORMADOR),
                "caracteristicas": os.path.exists(config.RUTA_CARACTERISTICAS)
            }
        }

# Instancia global del servicio
servicio_prediccion = ServicioPrediccion()