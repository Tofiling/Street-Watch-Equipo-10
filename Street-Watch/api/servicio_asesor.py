"""
Servicio de asesoramiento con RAG - Street Watch
"""

import json
import asyncio
from typing import List, Dict, Optional, Any
from datetime import datetime
import os


from api.configuracion import obtener_configuracion
from api.esquemas import (
    PeticionAsesor, RespuestaAsesor, PlanAccion, MedidaSugerida, 
    CitaKB, RestriccionesPlan
)
from api.observabilidad import logger, log_funcion, registrar_asesoramiento
from api.servicio_busqueda_conocimiento import ServicioBusquedaConocimiento
from api.servicio_embeddings import ServicioEmbeddings
from api.servicio_pdf import ServicioPDF
from openai import AsyncOpenAI


config = obtener_configuracion()

class ServicioAsesor:
    """Servicio de asesoramiento con RAG híbrido"""
    
    def __init__(self):
        self.servicio_busqueda = ServicioBusquedaConocimiento()
        self.servicio_embeddings = ServicioEmbeddings()
        self.servicio_pdf = ServicioPDF()
        self.zai_client = None
        self._inicializar_openai()
    
    def _inicializar_openai(self):
        """Inicializa cliente de OpenAI"""
        try:
            if config.tiene_openai:
                self.zai_client = AsyncOpenAI(api_key=config.CLAVE_OPENAI)
                logger.info("Cliente OpenAI inicializado correctamente")
            else:
                logger.warning("OpenAI no configurado, se usarán respuestas predefinidas")
        except Exception as e:
            logger.error(f"Error inicializando OpenAI: {str(e)}")
            self.zai_client = None
    
    @log_funcion(tiempo_umbral_ms=2000)
    async def generar_plan_accion(self, peticion: PeticionAsesor) -> RespuestaAsesor:
        """Genera plan de acción personalizado usando RAG"""
        
        try:
            # 1. Buscar conocimiento relevante
            contexto_recuperado = await self._buscar_conocimiento_relevante(peticion)
            
            # 2. Generar plan usando OpenAI o respuestas predefinidas
            if self.zai_client and config.tiene_openai:
                plan_generado = await self._generar_con_openai(peticion, contexto_recuperado)
            else:
                plan_generado = self._generar_respuesta_predefinida(peticion, contexto_recuperado)
            
            # 3. Generar PDF si es posible
            url_pdf = await self._generar_pdf_plan(plan_generado, peticion)
            
            # 4. Crear respuesta final
            respuesta = RespuestaAsesor(
                plan=plan_generado["plan"],
                medidas=plan_generado["medidas"],
                citas=plan_generado["citas"],
                recomendaciones_adicionales=plan_generado["recomendaciones_adicionales"],
                url_pdf=url_pdf,
                fecha_generacion=datetime.now()
            )
            
            # 5. Registrar asesoramiento
            registrar_asesoramiento(
                puntaje_riesgo=peticion.puntaje_riesgo,
                medidas_count=len(plan_generado["medidas"]),
                citas_count=len(plan_generado["citas"])
            )
            
            return respuesta
            
        except Exception as e:
            logger.error(f"Error generando plan de acción: {str(e)}")
            return self._crear_respuesta_error(peticion)
    
    async def _buscar_conocimiento_relevante(self, peticion: PeticionAsesor) -> List[Dict[str, Any]]:
        """Busca conocimiento relevante usando RAG híbrido"""
        
        # Construir consulta de búsqueda
        consulta = self._construir_consulta_busqueda(peticion)
        
        # Buscar documentos relevantes
        documentos = await self.servicio_busqueda.buscar_similares(
            consulta=consulta,
            limite_resultados=6,
            umbral_similitud=0.6
        )
        
        # Formatear contexto recuperado
        contexto_formateado = []
        for doc in documentos:
            contexto_formateado.append({
                "contenido": doc.documento.contenido,
                "fuente": doc.documento.fuente,
                "seccion": doc.documento.seccion,
                "score": doc.score,
                "fragmento": doc.fragmento
            })
        
        return contexto_formateado
    
    def _construir_consulta_busqueda(self, peticion: PeticionAsesor) -> str:
        """Construye consulta de búsqueda basada en la petición"""
        
        consulta = f"medidas de seguridad vial reducción accidentes "
        
        # Agregar información de riesgo
        if peticion.puntaje_riesgo > 0.7:
            consulta += "riesgo alto medidas urgentes "
        elif peticion.puntaje_riesgo > 0.3:
            consulta += "riesgo moderado medidas preventivas "
        else:
            consulta += "riesgo bajo mantenimiento "
        
        # Extraer palabras clave del contexto
        contexto_palabras = self._extraer_palabras_clave(peticion.contexto)
        consulta += contexto_palabras
        
        # Agregar restricciones si existen
        if peticion.restricciones:
            if peticion.restricciones.presupuesto_maximo:
                if peticion.restricciones.presupuesto_maximo < 1000000:
                    consulta += "bajo costo "
                elif peticion.restricciones.presupuesto_maximo < 5000000:
                    consulta += "costo medio "
                else:
                    consulta += "alto costo "
            
            if peticion.restricciones.plazo_meses:
                if peticion.restricciones.plazo_meses <= 3:
                    consulta += "corto plazo "
                elif peticion.restricciones.plazo_meses <= 6:
                    consulta += "medio plazo "
        
        return consulta.strip()
    
    def _extraer_palabras_clave(self, contexto: str) -> str:
        """Extrae palabras clave del contexto"""
        
        # Palabras clave relevantes para seguridad vial
        palabras_relevantes = [
            "velocidad", "señalización", "iluminación", "acceso", "infraestructura",
            "control", "educación", "mantenimiento", "tráfico", "peatones",
            "ciclistas", "vehículos", "intersección", "calzada", "acera"
        ]
        
        contexto_lower = contexto.lower()
        palabras_encontradas = []
        
        for palabra in palabras_relevantes:
            if palabra in contexto_lower:
                palabras_encontradas.append(palabra)
        
        return " ".join(palabras_encontradas)
    
    async def _generar_con_openai(
        self, 
        peticion: PeticionAsesor, 
        contexto: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Genera plan usando OpenAI"""
        
        try:
            # Cargar prompt del asesor
            prompt_path = os.path.join(os.path.dirname(__file__), "..", "prompts", "asesor_plan_accion.md")
            with open(prompt_path, 'r', encoding='utf-8') as f:
                prompt_base = f.read()
            
            # Construir contexto para el modelo
            contexto_formateado = self._formatear_contexto_para_openai(contexto)
            
            # Construir prompt completo
            prompt_completo = f"""
{prompt_base}

## Contexto de la Consulta
- Puntaje de riesgo: {peticion.puntaje_riesgo:.2f}
- Contexto: {peticion.contexto}
- Restricciones: {self._formatear_restricciones(peticion.restricciones)}

## Base de Conocimiento Relevante
{contexto_formateado}

## Instrucciones
Genera un plan de acción en formato JSON siguiendo exactamente la estructura especificada en el prompt.
"""
            
            # Llamar a OpenAI
            completion = await self.zai_client.chat.completions.create(
                model=config.NOMBRE_MODELO_CHAT,
                messages=[
                    {
                        "role": "system",
                        "content": "Eres un experto en seguridad vial que genera planes de acción estructurados en formato JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt_completo
                    }
                ],
                temperature=0.3,
                max_tokens=2000,
            )
            
            # Extraer y parsear respuesta
            respuesta_texto = completion.choices[0].message.content
            
            # Intentar extraer JSON de la respuesta
            plan_json = self._extraer_json_de_respuesta(respuesta_texto)
            
            if plan_json:
                return self._validar_y_formatear_plan(plan_json, contexto)
            else:
                logger.warning("No se pudo extraer JSON válido de OpenAI, usando respuesta predefinida")
                return self._generar_respuesta_predefinida(peticion, contexto)
                
        except Exception as e:
            logger.error(f"Error llamando a OpenAI: {str(e)}")
            return self._generar_respuesta_predefinida(peticion, contexto)
    
    def _formatear_contexto_para_openai(self, contexto: List[Dict[str, Any]]) -> str:
        """Formatea el contexto para OpenAI"""
        
        contexto_formateado = ""
        for i, doc in enumerate(contexto, 1):
            contexto_formateado += f"""
### Documento {i}: {doc['fuente']}
**Sección:** {doc['seccion']}
**Relevancia:** {doc['score']:.2f}
**Contenido:** {doc['fragmento']}

"""
        
        return contexto_formateado
    
    def _formatear_restricciones(self, restricciones: Optional[RestriccionesPlan]) -> str:
        """Formatea restricciones para el prompt"""
        
        if not restricciones:
            return "Sin restricciones específicas"
        
        restricciones_texto = []
        
        if restricciones.presupuesto_maximo:
            restricciones_texto.append(f"Presupuesto máximo: ${restricciones.presupuesto_maximo:,}")
        
        if restricciones.plazo_meses:
            restricciones_texto.append(f"Plazo máximo: {restricciones.plazo_meses} meses")
        
        if restricciones.tipo_medidas_permitidas:
            tipos = [tipo.value for tipo in restricciones.tipo_medidas_permitidas]
            restricciones_texto.append(f"Tipos de medidas permitidos: {', '.join(tipos)}")
        
        return "; ".join(restricciones_texto) if restricciones_texto else "Sin restricciones específicas"
    
    def _extraer_json_de_respuesta(self, respuesta: str) -> Optional[Dict[str, Any]]:
        """Extrae JSON de la respuesta de OpenAI"""
        
        try:
            # Buscar bloques de código JSON
            import re
            
            # Patrón para encontrar bloques JSON
            patron_json = r'```json\s*(.*?)\s*```'
            coincidencias = re.findall(patron_json, respuesta, re.DOTALL)
            
            if coincidencias:
                json_texto = coincidencias[0].strip()
                return json.loads(json_texto)
            
            # Si no hay bloques, buscar JSON directamente
            patron_llaves = r'\{.*\}'
            coincidencias_llaves = re.findall(patron_llaves, respuesta, re.DOTALL)
            
            for coincidencia in coincidencias_llaves:
                try:
                    return json.loads(coincidencia)
                except:
                    continue
            
            return None
            
        except Exception as e:
            logger.error(f"Error extrayendo JSON: {str(e)}")
            return None
    
    def _validar_y_formatear_plan(
        self, 
        plan_json: Dict[str, Any], 
        contexto: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Valida y formatea el plan generado"""
        
        try:
            # Validar estructura básica
            if "plan" not in plan_json:
                plan_json["plan"] = {
                    "resumen_ejecutivo": "Plan de seguridad vial",
                    "nivel_riesgo": "medio",
                    "prioridad": "normal"
                }
            
            if "medidas" not in plan_json:
                plan_json["medidas"] = []
            
            if "citas" not in plan_json:
                plan_json["citas"] = []
            
            if "recomendaciones_adicionales" not in plan_json:
                plan_json["recomendaciones_adicionales"] = []
            
            # Validar y formatear medidas
            medidas_formateadas = []
            for medida in plan_json["medidas"]:
                if isinstance(medida, dict):
                    medidas_formateadas.append(MedidaSugerida(
                        tipo=medida.get("tipo", "infraestructura"),
                        descripcion=medida.get("descripcion", "Medida de seguridad"),
                        impacto=medida.get("impacto", "medio"),
                        plazo=medida.get("plazo", "medio"),
                        costo_estimado=medida.get("costo_estimado", "medio"),
                        responsable=medida.get("responsable", "municipalidad")
                    ))
            
            # Validar y formatear citas
            citas_formateadas = []
            for cita in plan_json["citas"]:
                if isinstance(cita, dict):
                    citas_formateadas.append(CitaKB(
                        fuente=cita.get("fuente", "desconocido"),
                        seccion=cita.get("seccion", "general"),
                        texto_relevante=cita.get("texto_relevante", "Texto de referencia")
                    ))
            
            # Si no hay citas del modelo, agregar del contexto
            if not citas_formateadas and contexto:
                for doc in contexto[:2]:  # Tomar las 2 más relevantes
                    citas_formateadas.append(CitaKB(
                        fuente=doc["fuente"],
                        seccion=doc["seccion"],
                        texto_relevante=doc["fragmento"][:200] + "..."
                    ))
            
            return {
                "plan": PlanAccion(**plan_json["plan"]),
                "medidas": medidas_formateadas,
                "citas": citas_formateadas,
                "recomendaciones_adicionales": plan_json["recomendaciones_adicionales"]
            }
            
        except Exception as e:
            logger.error(f"Error validando plan: {str(e)}")
            # Retornar plan por defecto
            return self._crear_plan_por_defecto(contexto)
    
    def _generar_respuesta_predefinida(
        self, 
        peticion: PeticionAsesor, 
        contexto: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Genera respuesta predefinida cuando OpenAI no está disponible"""
        
        return self._crear_plan_por_defecto(contexto, peticion)
    
    def _crear_plan_por_defecto(
        self, 
        contexto: List[Dict[str, Any]], 
        peticion: Optional[PeticionAsesor] = None
    ) -> Dict[str, Any]:
        """Crea un plan por defecto basado en el contexto"""
        
        # Determinar nivel de riesgo
        puntaje = peticion.puntaje_riesgo if peticion else 0.5
        if puntaje > 0.7:
            nivel_riesgo = "alto"
            prioridad = "inmediata"
            resumen = "Diagnóstico: Alto riesgo de accidentes graves. Objetivo: Reducir siniestralidad en 40% en 6 meses mediante intervención integral."
        elif puntaje > 0.3:
            nivel_riesgo = "medio"
            prioridad = "media"
            resumen = "Diagnóstico: Riesgo moderado de accidentes. Objetivo: Reducir siniestralidad en 25% en 6 meses con medidas preventivas."
        else:
            nivel_riesgo = "bajo"
            prioridad = "baja"
            resumen = "Diagnóstico: Bajo riesgo de accidentes. Objetivo: Mantener niveles actuales de seguridad con medidas de mantenimiento."
        
        # Crear medidas según nivel de riesgo
        medidas = []
        
        if puntaje > 0.7:
            # Medidas para alto riesgo
            medidas.extend([
                MedidaSugerida(
                    tipo="infraestructura",
                    descripcion="Instalación de resaltos de velocidad en puntos críticos",
                    impacto="alto",
                    plazo="corto",
                    costo_estimado="medio",
                    responsable="municipalidad"
                ),
                MedidaSugerida(
                    tipo="señalización",
                    descripcion="Mejoramiento de señalización vertical e horizontal",
                    impacto="medio",
                    plazo="corto",
                    costo_estimado="bajo",
                    responsable="ministerio obras publicas"
                ),
                MedidaSugerida(
                    tipo="control",
                    description="Implementación de controles de velocidad periódicos",
                    impacto="alto",
                    plazo="corto",
                    costo_estimado="bajo",
                    responsable="carabineros"
                )
            ])
        elif puntaje > 0.3:
            # Medidas para riesgo medio
            medidas.extend([
                MedidaSugerida(
                    tipo="mantenimiento",
                    descripcion="Mantenimiento preventivo de calzadas y aceras",
                    impacto="medio",
                    plazo="medio",
                    costo_estimado="medio",
                    responsable="municipalidad"
                ),
                MedidaSugerida(
                    tipo="educación",
                    descripcion="Campañas educativas de seguridad vial",
                    impacto="medio",
                    plazo="medio",
                    costo_estimado="bajo",
                    responsable="ministerio educación"
                )
            ])
        else:
            # Medidas para bajo riesgo
            medidas.append(
                MedidaSugerida(
                    tipo="mantenimiento",
                    descripcion="Inspección y mantenimiento regular de infraestructura",
                    impacto="bajo",
                    plazo="largo",
                    costo_estimado="bajo",
                    responsable="municipalidad"
                )
            )
        
        # Crear citas del contexto
        citas = []
        for doc in contexto[:2]:
            citas.append(CitaKB(
                fuente=doc["fuente"],
                seccion=doc["seccion"],
                texto_relevante=doc["fragmento"][:200] + "..."
            ))
        
        # Si no hay contexto, crear citas genéricas
        if not citas:
            citas = [
                CitaKB(
                    fuente="medidas_moderacion_velocidad.md",
                    seccion="general",
                    texto_relevante="Las medidas de moderación de velocidad son efectivas para reducir la gravedad de accidentes."
                ),
                CitaKB(
                    fuente="iluminacion_y_senaletica.md",
                    seccion="general",
                    texto_relevante="Una adecuada iluminación y señalización mejoran la seguridad vial significativamente."
                )
            ]
        
        # Recomendaciones adicionales
        recomendaciones = [
            "Monitorear resultados trimestralmente",
            "Coordinar con comunidad local",
            "Evaluar impacto después de 3 meses"
        ]
        
        return {
            "plan": PlanAccion(
                resumen_ejecutivo=resumen,
                nivel_riesgo=nivel_riesgo,
                prioridad=prioridad
            ),
            "medidas": medidas,
            "citas": citas,
            "recomendaciones_adicionales": recomendaciones
        }
    
    async def _generar_pdf_plan(
        self, 
        plan: Dict[str, Any], 
        peticion: PeticionAsesor
    ) -> Optional[str]:
        """Genera PDF del plan de acción"""
        
        try:
            # Construir contenido del PDF
            contenido_pdf = self._construir_contenido_pdf(plan, peticion)
            
            # Generar PDF
            nombre_archivo = f"plan_accion_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            ruta_pdf = await self.servicio_pdf.generar_pdf(
                titulo=f"Plan de Acción - Seguridad Vial",
                contenido=contenido_pdf,
                nombre_archivo=nombre_archivo
            )
            
            if ruta_pdf:
                # Retornar URL relativa
                return f"/pdf/{nombre_archivo}"
            
            return None
            
        except Exception as e:
            logger.error(f"Error generando PDF: {str(e)}")
            return None
    
    def _construir_contenido_pdf(self, plan: Dict[str, Any], peticion: PeticionAsesor) -> str:
        """Construye contenido para el PDF"""
        
        contenido = f"""
# PLAN DE ACCIÓN - SEGURIDAD VIAL

## Información General
- Fecha de generación: {datetime.now().strftime('%d/%m/%Y %H:%M')}
- Puntaje de riesgo: {peticion.puntaje_riesgo:.2f}
- Contexto: {peticion.contexto}

## {plan['plan'].resumen_ejecutivo.upper()}

**Nivel de riesgo:** {plan['plan'].nivel_riesgo}
**Prioridad:** {plan['plan'].prioridad}

## MEDIDAS SUGERIDAS

"""
        
        for i, medida in enumerate(plan['medidas'], 1):
            contenido += f"""
### {i}. {medida.descripcion}

- **Tipo:** {medida.tipo}
- **Impacto:** {medida.impacto}
- **Plazo:** {medida.plazo}
- **Costo estimado:** {medida.costo_estimado}
- **Responsable:** {medida.responsable}

"""
        
        contenido += """
## REFERENCIAS

"""
        
        for i, cita in enumerate(plan['citas'], 1):
            contenido += f"""
{i}. **Fuente:** {cita.fuente} - {cita.seccion}
   {cita.texto_relevante}

"""
        
        contenido += """
## RECOMENDACIONES ADICIONALES

"""
        
        for i, rec in enumerate(plan['recomendaciones_adicionales'], 1):
            contenido += f"{i}. {rec}\n"
        
        contenido += """

---
*Documento generado por Street Watch - Sistema de Predicción de Riesgo Vial*
"""
        
        return contenido
    
    def _crear_respuesta_error(self, peticion: PeticionAsesor) -> RespuestaAsesor:
        """Crea respuesta de error"""
        
        plan_error = PlanAccion(
            resumen_ejecutivo="No se pudo generar el plan de acción debido a un error del sistema.",
            nivel_riesgo="desconocido",
            prioridad="no definida"
        )
        
        return RespuestaAsesor(
            plan=plan_error,
            medidas=[],
            citas=[],
            recomendaciones_adicionales=["Intente nuevamente más tarde o contacte al administrador"],
            url_pdf=None,
            fecha_generacion=datetime.now()
        )
    
    def verificar_estado_servicio(self) -> Dict[str, Any]:
        """Verifica el estado del servicio de asesoramiento"""
        return {
            "openai_configurado": config.tiene_openai,
            "openai_disponible": self.zai_client is not None,
            "servicio_busqueda": self.servicio_busqueda.verificar_estado(),
            "servicio_embeddings": self.servicio_embeddings.verificar_estado(),
            "servicio_pdf": self.servicio_pdf.verificar_estado()
        }

# Instancia global del servicio
servicio_asesor = ServicioAsesor()