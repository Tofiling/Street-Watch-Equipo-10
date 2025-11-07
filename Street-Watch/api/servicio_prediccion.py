"""
Servicio de predicción de riesgo vial - Street Watch
"""

import os
import pickle
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional

import h3
import numpy as np
import pandas as pd
import xgboost as xgb

from api.configuracion import obtener_configuracion
from api.esquemas import PeticionPrediccion, RespuestaPrediccion, FactorContribuyente
from api.observabilidad import logger, log_funcion, registrar_prediccion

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
                logger.warning(
                    f"Transformador no encontrado en {config.RUTA_TRANSFORMADOR}"
                )
                return

            if not os.path.exists(config.RUTA_CARACTERISTICAS):
                logger.warning(
                    f"Características no encontradas en {config.RUTA_CARACTERISTICAS}"
                )
                return

            # Cargar modelo
            with open(config.RUTA_MODELO, "rb") as f:
                self.modelo = pickle.load(f)

            # Cargar preprocesador
            with open(config.RUTA_TRANSFORMADOR, "rb") as f:
                self.preprocesador = pickle.load(f)

            # Cargar información de características
            with open(config.RUTA_CARACTERISTICAS, "rb") as f:
                self.caracteristicas_info = pickle.load(f)

            self.modelo_cargado = True
            logger.info("Modelo de predicción cargado exitosamente")

        except Exception as e:
            logger.error(f"Error cargando modelo: {str(e)}")
            self.modelo_cargado = False

    # --------------------------------------------------------------------- #
    #   API PRINCIPAL
    # --------------------------------------------------------------------- #

    @log_funcion(tiempo_umbral_ms=500)
    def predecir_riesgo(self, peticion: PeticionPrediccion) -> RespuestaPrediccion:
        """
        Realiza predicción de riesgo vial.

        - Si el modelo real está disponible -> usa modelo XGBoost.
        - Si NO hay modelo -> usa modo DEMO con reglas heurísticas.
        """

        # 1) Si no hay modelo entrenado disponible -> modo demo
        if not self.modelo_cargado:
            logger.warning(
                "Modelo ML no disponible. Usando predicción DEMO para la respuesta."
            )
            return self._prediccion_demo(peticion)

        # 2) Intentar predicción real con el modelo
        try:
            # Crear características para la predicción
            caracteristicas = self._crear_caracteristicas_prediccion(peticion)

            # Preprocesar características
            caracteristicas_procesadas = self.preprocesador.transform(
                caracteristicas
            )

            # Realizar predicción con XGBoost
            dmatrix = xgb.DMatrix(caracteristicas_procesadas)
            puntaje_riesgo = float(self.modelo.predict(dmatrix)[0])

            # Asegurar que el puntaje esté en rango válido [0,1]
            puntaje_riesgo = max(0.0, min(1.0, puntaje_riesgo))

            # Generar factores contribuyentes
            factores = self._generar_factores_contribuyentes(
                caracteristicas_procesadas, peticion
            )

            # Crear respuesta estructurada
            respuesta = self._crear_respuesta_prediccion(
                peticion, puntaje_riesgo, factores
            )

            # Registrar predicción para auditoría / observabilidad
            registrar_prediccion(
                comuna=peticion.comuna,
                ruta=peticion.ruta,
                puntaje=puntaje_riesgo,
                factores=[f.caracteristica for f in factores],
            )

            return respuesta

        except Exception as e:
            # Si algo falla con el modelo real, NO rompemos: caemos a modo demo
            logger.error(f"Error en predicción real: {str(e)}")
            logger.warning(
                "Fallo la predicción con modelo ML. Respondiendo con modo DEMO."
            )
            return self._prediccion_demo(peticion)

    # --------------------------------------------------------------------- #
    #   MODO DEMO (SIN MODELO)
    # --------------------------------------------------------------------- #

    def _prediccion_demo(self, peticion: PeticionPrediccion) -> RespuestaPrediccion:
        """
        Predicción de riesgo de demostración cuando no hay modelo ML entrenado.

        Permite que el sistema funcione para pruebas y la entrega del proyecto
        sin requerir los artefactos reales (.pkl).
        """

        # Puntaje base
        puntaje = 0.35

        # Ajuste por mes (ejemplo: meses con alta movilidad / vacaciones)
        if peticion.mes in (1, 2, 3, 7, 8, 12):
            puntaje += 0.25

        # Ventanas cortas -> más incertidumbre / criticidad
        if peticion.ventana_dias <= 7:
            puntaje += 0.1

        # Si hay ruta específica, asumimos eje relevante
        if peticion.ruta:
            puntaje += 0.1

        # Limitar rango
        puntaje = max(0.05, min(puntaje, 0.95))

        # Nivel cualitativo
        if puntaje < 0.33:
            nivel = "bajo"
        elif puntaje < 0.66:
            nivel = "medio"
        else:
            nivel = "alto"

        # Factores explicativos simples
        factores = [
            FactorContribuyente(
                caracteristica="Mes de análisis",
                valor=float(peticion.mes),
                importancia=0.3,
                explicacion="Algunos meses presentan mayor flujo y siniestralidad."
            ),
            FactorContribuyente(
                caracteristica="Ventana de días",
                valor=float(peticion.ventana_dias),
                importancia=0.2,
                explicacion="Ventanas cortas se asocian a periodos más críticos."
            ),
        ]

        if peticion.ruta:
            factores.append(
                FactorContribuyente(
                    caracteristica="Ruta específica",
                    valor=1.0,
                    importancia=0.2,
                    explicacion=f"La ruta {peticion.ruta} se considera eje relevante de tráfico."
                )
            )

        freq_comuna = self._obtener_frecuencia_tipica_comuna(peticion.comuna)
        factores.append(
            FactorContribuyente(
                caracteristica="Histórico de siniestros en la comuna",
                valor=freq_comuna,
                importancia=0.3,
                explicacion=f"Frecuencia histórica aproximada de {freq_comuna:.1f} eventos."
            )
        )

        periodo = self._generar_periodo(peticion)

        explicacion = (
            f"[MODO DEMO SIN MODELO ML] Se estima un nivel de riesgo {nivel} "
            f"para {peticion.comuna}"
            f"{f' (ruta {peticion.ruta})' if peticion.ruta else ''} "
            f"en el período {periodo}, utilizando reglas heurísticas."
        )

        confianza = 0.6  # confianza moderada en modo demo

        return RespuestaPrediccion(
            puntaje_riesgo=puntaje,
            celda_h3=self._generar_celda_h3_aproximada(peticion.comuna),
            periodo=periodo,
            factores=factores,
            explicacion=explicacion,
            nivel_riesgo=nivel,
            confianza=confianza,
        )

    # --------------------------------------------------------------------- #
    #   CREACIÓN DE FEATURES
    # --------------------------------------------------------------------- #

    def _crear_caracteristicas_prediccion(
        self, peticion: PeticionPrediccion
    ) -> pd.DataFrame:
        """Crea características para la predicción real con el modelo ML"""

        # Características base
        datos: Dict[str, Any] = {
            "mes": peticion.mes,
            "dia_semana": self._obtener_dia_semana_prediccion(),
            "es_fin_semana": 0,  # Asumir día de semana por defecto
            "trimestre": (peticion.mes - 1) // 3 + 1,
            "temporada_alta": 1 if peticion.mes in [12, 1] else 0,
            "invierno": 1 if peticion.mes in [6, 7, 8] else 0,
        }

        # Variables cíclicas
        datos.update(
            {
                "mes_seno": np.sin(2 * np.pi * peticion.mes / 12),
                "mes_coseno": np.cos(2 * np.pi * peticion.mes / 12),
                "dia_semana_seno": np.sin(
                    2 * np.pi * datos["dia_semana"] / 7
                ),
                "dia_semana_coseno": np.cos(
                    2 * np.pi * datos["dia_semana"] / 7
                ),
            }
        )

        # Características de ubicación (valores típicos)
        datos.update(
            {
                "latitud_norm": 0.5,
                "longitud_norm": 0.5,
                "total_lesionados": 1,
                "condicion_adversa": 0,
                "calzada_adversa": 0,
                "riesgo_ambiental": 0,
            }
        )

        # Frecuencia típica
        freq_comuna = self._obtener_frecuencia_tipica_comuna(peticion.comuna)
        freq_ruta = self._obtener_frecuencia_tipica_ruta(peticion.ruta)

        datos.update(
            {
                "freq_tipo_accidente": 10,
                "freq_graves_tipo_accidente": 2,
                "tasa_gravedad_tipo": 0.2,
                "freq_comuna": freq_comuna,
                "tasa_gravedad_comuna": 0.25,
                "freq_ruta": freq_ruta,
                "tasa_gravedad_ruta": 0.3,
            }
        )

        # Categóricas codificadas
        datos.update(
            {
                "tipo_accidente": 0,
                "estado_atm": 0,
                "estado_cal": 0,
                "calzada": 0,
                "comuna": self._codificar_comuna(peticion.comuna),
                "ruta": self._codificar_ruta(peticion.ruta),
            }
        )

        df = pd.DataFrame([datos])

        # Asegurar columnas esperadas por el modelo
        if self.caracteristicas_info:
            todas_cols = (
                self.caracteristicas_info.get("numericas", [])
                + self.caracteristicas_info.get("categoricas", [])
            )
            for col in todas_cols:
                if col not in df.columns:
                    df[col] = 0
            df = df[todas_cols]

        return df

    def _obtener_dia_semana_prediccion(self) -> int:
        """Obtiene día de la semana actual para predicción (0=Lunes,6=Domingo)"""
        return datetime.now().weekday()

    def _obtener_frecuencia_tipica_comuna(self, comuna: str) -> float:
        """Obtiene frecuencia típica de siniestros por comuna (heurístico)"""
        frecuencias_tipicas = {
            "santiago": 25.0,
            "providencia": 18.0,
            "la reina": 12.0,
            "las condes": 15.0,
            "vitacura": 8.0,
        }
        return frecuencias_tipicas.get(comuna.lower(), 10.0)

    def _obtener_frecuencia_tipica_ruta(self, ruta: Optional[str]) -> float:
        """Obtiene frecuencia típica de siniestros por ruta (heurístico)"""
        if not ruta:
            return 5.0

        ruta_l = ruta.lower()
        if "central" in ruta_l:
            return 20.0
        if "norte" in ruta_l or "sur" in ruta_l:
            return 15.0
        if "oriente" in ruta_l or "poniente" in ruta_l:
            return 12.0
        return 8.0

    def _codificar_comuna(self, comuna: str) -> int:
        """Codifica comuna para el modelo"""
        mapeo_comunas = {
            "santiago": 0,
            "providencia": 1,
            "la reina": 2,
            "las condes": 3,
            "vitacura": 4,
        }
        return mapeo_comunas.get(comuna.lower(), 5)

    def _codificar_ruta(self, ruta: Optional[str]) -> int:
        """Codifica ruta para el modelo"""
        if not ruta:
            return 0
        ruta_l = ruta.lower()
        if "central" in ruta_l:
            return 1
        if "norte" in ruta_l:
            return 2
        if "sur" in ruta_l:
            return 3
        if "oriente" in ruta_l:
            return 4
        if "poniente" in ruta_l:
            return 5
        return 6

    # --------------------------------------------------------------------- #
    #   FACTORES, RESPUESTA Y UTILIDADES
    # --------------------------------------------------------------------- #

    def _generar_factores_contribuyentes(
        self,
        caracteristicas_procesadas,
        peticion: PeticionPrediccion,
    ) -> List[FactorContribuyente]:
        """Genera factores contribuyentes a la predicción"""

        factores: List[FactorContribuyente] = []

        factores.append(
            FactorContribuyente(
                caracteristica="Mes del año",
                valor=float(peticion.mes),
                importancia=0.15,
                explicacion=f"El mes {peticion.mes} presenta patrones específicos de siniestralidad.",
            )
        )

        factores.append(
            FactorContribuyente(
                caracteristica="Comuna",
                valor=1.0,
                importancia=0.25,
                explicacion=f"La comuna de {peticion.comuna} tiene características de riesgo particulares.",
            )
        )

        if peticion.ruta:
            factores.append(
                FactorContribuyente(
                    caracteristica="Ruta",
                    valor=1.0,
                    importancia=0.20,
                    explicacion=f"La ruta {peticion.ruta} presenta condiciones específicas de riesgo.",
                )
            )

        factores.append(
            FactorContribuyente(
                caracteristica="Ventana de análisis",
                valor=float(peticion.ventana_dias),
                importancia=0.10,
                explicacion=f"El período de {peticion.ventana_dias} días permite identificar patrones temporales.",
            )
        )

        freq_comuna = self._obtener_frecuencia_tipica_comuna(peticion.comuna)
        factores.append(
            FactorContribuyente(
                caracteristica="Histórico de siniestros",
                valor=freq_comuna,
                importancia=0.15,
                explicacion=f"Historial aproximado de {freq_comuna:.1f} siniestros en esta zona.",
            )
        )

        factores.append(
            FactorContribuyente(
                caracteristica="Condiciones estándar",
                valor=0.5,
                importancia=0.15,
                explicacion="Análisis basado en condiciones meteorológicas y de tránsito típicas.",
            )
        )

        return factores

    def _crear_respuesta_prediccion(
        self,
        peticion: PeticionPrediccion,
        puntaje_riesgo: float,
        factores: List[FactorContribuyente],
    ) -> RespuestaPrediccion:
        """Crea respuesta de predicción usando el modelo real"""

        if puntaje_riesgo > 0.7:
            nivel_riesgo = "alto"
        elif puntaje_riesgo > 0.3:
            nivel_riesgo = "medio"
        else:
            nivel_riesgo = "bajo"

        celda_h3 = self._generar_celda_h3_aproximada(peticion.comuna)
        periodo = self._generar_periodo(peticion)
        explicacion = self._generar_explicacion(
            puntaje_riesgo, peticion, factores
        )
        confianza = self._calcular_confianza(puntaje_riesgo, factores)

        return RespuestaPrediccion(
            puntaje_riesgo=puntaje_riesgo,
            celda_h3=celda_h3,
            periodo=periodo,
            factores=factores,
            explicacion=explicacion,
            nivel_riesgo=nivel_riesgo,
            confianza=confianza,
        )

    def _crear_respuesta_defecto(
        self, peticion: PeticionPrediccion
    ) -> RespuestaPrediccion:
        """
        Versión antigua de fallback.
        Se mantiene por compatibilidad, pero en la práctica usamos _prediccion_demo.
        """

        factores_defecto = [
            FactorContribuyente(
                caracteristica="Modelo no disponible",
                valor=0.5,
                importancia=1.0,
                explicacion="El modelo de predicción no está disponible actualmente.",
            )
        ]

        return RespuestaPrediccion(
            puntaje_riesgo=0.5,
            celda_h3=None,
            periodo=self._generar_periodo(peticion),
            factores=factores_defecto,
            explicacion=(
                "Predicción no disponible debido a que el modelo no está cargado."
            ),
            nivel_riesgo="medio",
            confianza=0.0,
        )

    def _generar_celda_h3_aproximada(self, comuna: str) -> str:
        """Genera celda H3 aproximada para la comuna"""

        coordenadas_comunas = {
            "santiago": (-33.4489, -70.6693),
            "providencia": (-33.4342, -70.6506),
            "la reina": (-33.4691, -70.6924),
            "las condes": (-33.4260, -70.6437),
            "vitacura": (-33.4017, -70.6067),
        }

        coords = coordenadas_comunas.get(
            comuna.lower(), (-33.4489, -70.6693)
        )

        try:
            return h3.geo_to_h3(coords[0], coords[1], 7)
        except Exception:
            return "872e1060bffffff"  # Celda por defecto

    def _generar_periodo(self, peticion: PeticionPrediccion) -> str:
        """Genera descripción del período analizado"""

        fecha_inicio = datetime(2024, peticion.mes, 1)
        if peticion.mes == 12:
            fecha_fin = datetime(2025, 1, 1) - timedelta(days=1)
        else:
            fecha_fin = datetime(2024, peticion.mes + 1, 1) - timedelta(
                days=1
            )

        return (
            f"{fecha_inicio.strftime('%Y-%m-%d')} a "
            f"{fecha_fin.strftime('%Y-%m-%d')}"
        )

    def _generar_explicacion(
        self,
        puntaje_riesgo: float,
        peticion: PeticionPrediccion,
        factores: List[FactorContribuyente],
    ) -> str:
        """Genera explicación de la predicción"""

        if puntaje_riesgo > 0.7:
            explicacion = (
                f"Se detecta un alto riesgo de accidentes graves en "
                f"{peticion.comuna}"
            )
            if peticion.ruta:
                explicacion += f", específicamente en la ruta {peticion.ruta}"
            explicacion += (
                f" durante el mes {peticion.mes}. "
                "Se recomiendan medidas de mitigación inmediatas."
            )
        elif puntaje_riesgo > 0.3:
            explicacion = (
                f"Se identifica un riesgo moderado en {peticion.comuna}"
            )
            if peticion.ruta:
                explicacion += f" (ruta {peticion.ruta})"
            explicacion += (
                f" para el período analizado. "
                "Se sugieren acciones preventivas y monitoreo."
            )
        else:
            explicacion = (
                f"El riesgo en {peticion.comuna}"
            )
            if peticion.ruta:
                explicacion += f" (ruta {peticion.ruta})"
            explicacion += (
                f" es relativamente bajo durante el mes {peticion.mes}. "
                "Se recomienda mantener medidas estándar de seguridad."
            )

        return explicacion

    def _calcular_confianza(
        self,
        puntaje_riesgo: float,
        factores: List[FactorContribuyente],
    ) -> float:
        """Calcula confianza de la predicción"""

        if not self.modelo_cargado:
            # En modo demo la confianza se define explícitamente allí.
            return 0.0

        confianza_base = 0.7
        ajuste_factores = min(len(factores) * 0.05, 0.2)

        if puntaje_riesgo > 0.8 or puntaje_riesgo < 0.2:
            ajuste_extremos = 0.1
        else:
            ajuste_extremos = 0.0

        confianza = confianza_base + ajuste_factores + ajuste_extremos
        return min(confianza, 1.0)

    def verificar_estado_modelo(self) -> Dict[str, Any]:
        """Verifica el estado del modelo y archivos asociados"""
        return {
            "modelo_cargado": self.modelo_cargado,
            "ruta_modelo": config.RUTA_MODELO,
            "ruta_transformador": config.RUTA_TRANSFORMADOR,
            "ruta_caracteristicas": config.RUTA_CARACTERISTICAS,
            "archivos_existentes": {
                "modelo": os.path.exists(config.RUTA_MODELO),
                "transformador": os.path.exists(config.RUTA_TRANSFORMADOR),
                "caracteristicas": os.path.exists(
                    config.RUTA_CARACTERISTICAS
                ),
            },
        }


# Instancia global del servicio
servicio_prediccion = ServicioPrediccion()
