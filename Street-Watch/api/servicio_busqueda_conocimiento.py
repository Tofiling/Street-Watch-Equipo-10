"""
Servicio de búsqueda en la base de conocimiento - Street Watch
"""

import os
import re
from typing import List, Dict, Optional, Any
from pathlib import Path
import asyncio

from api.configuracion import obtener_configuracion
from api.esquemas import DocumentoConocimiento, ResultadoBusqueda, PeticionBusqueda, RespuestaBusqueda
from api.observabilidad import logger

config = obtener_configuracion()

class ServicioBusquedaConocimiento:
    """Servicio para búsqueda en la base de conocimiento"""
    
    def __init__(self):
        self.ruta_conocimiento = config.RUTA_CONOCIMIENTO
        self.documentos_cargados = []
        self.indice_bm25 = None
        self._cargar_documentos()
    
    def _cargar_documentos(self):
        """Carga todos los documentos de la carpeta de conocimiento"""
        
        try:
            if not os.path.exists(self.ruta_conocimiento):
                logger.warning(f"Carpeta de conocimiento no encontrada: {self.ruta_conocimiento}")
                return
            
            documentos = []
            
            # Buscar archivos .md en la carpeta de conocimiento
            for archivo_path in Path(self.ruta_conocimiento).glob("*.md"):
                try:
                    documento = self._procesar_archivo_markdown(archivo_path)
                    if documento:
                        documentos.append(documento)
                except Exception as e:
                    logger.error(f"Error procesando archivo {archivo_path}: {str(e)}")
            
            self.documentos_cargados = documentos
            logger.info(f"Cargados {len(documentos)} documentos de conocimiento")
            
            # Construir índice BM25
            self._construir_indice_bm25()
            
        except Exception as e:
            logger.error(f"Error cargando documentos: {str(e)}")
    
    def _procesar_archivo_markdown(self, archivo_path: Path) -> Optional[DocumentoConocimiento]:
        """Procesa un archivo markdown y extrae secciones"""
        
        try:
            with open(archivo_path, 'r', encoding='utf-8') as f:
                contenido = f.read()
            
            # Extraer título principal
            titulo_match = re.search(r'^#\s+(.+)$', contenido, re.MULTILINE)
            titulo = titulo_match.group(1) if titulo_match else archivo_path.stem
            
            # Dividir contenido en secciones
            secciones = self._extraer_secciones(contenido)
            
            # Crear documento principal
            documento_principal = DocumentoConocimiento(
                id=f"{archivo_path.stem}_principal",
                titulo=titulo,
                contenido=contenido,
                fuente=archivo_path.name,
                seccion=None,
                metadata={
                    "ruta_completa": str(archivo_path),
                    "tipo": "documento_completo",
                    "tamano": len(contenido)
                }
            )
            
            # Crear documentos por sección
            documentos_seccion = []
            for seccion_info in secciones:
                doc_seccion = DocumentoConocimiento(
                    id=f"{archivo_path.stem}_{seccion_info['id']}",
                    titulo=seccion_info["titulo"],
                    contenido=seccion_info["contenido"],
                    fuente=archivo_path.name,
                    seccion=seccion_info["id"],
                    metadata={
                        "ruta_completa": str(archivo_path),
                        "tipo": "seccion",
                        "nivel": seccion_info["nivel"],
                        "tamano": len(seccion_info["contenido"])
                    }
                )
                documentos_seccion.append(doc_seccion)
            
            # Retornar documento principal y las secciones
            return [documento_principal] + documentos_seccion
            
        except Exception as e:
            logger.error(f"Error procesando archivo {archivo_path}: {str(e)}")
            return None
    
    def _extraer_secciones(self, contenido: str) -> List[Dict[str, Any]]:
        """Extrae secciones del contenido markdown"""
        
        secciones = []
        lineas = contenido.split('\n')
        seccion_actual = {"titulo": "", "contenido": "", "nivel": 0, "id": ""}
        en_seccion = False
        
        for linea in lineas:
            # Detectar encabezados
            header_match = re.match(r'^(#{1,6})\s+(.+)$', linea)
            
            if header_match:
                # Guardar sección anterior si existe
                if en_seccion and seccion_actual["contenido"].strip():
                    secciones.append(seccion_actual.copy())
                
                # Iniciar nueva sección
                nivel = len(header_match.group(1))
                titulo = header_match.group(2)
                seccion_id = self._generar_id_seccion(titulo)
                
                seccion_actual = {
                    "titulo": titulo,
                    "contenido": "",
                    "nivel": nivel,
                    "id": seccion_id
                }
                en_seccion = True
            else:
                # Agregar línea al contenido de la sección actual
                if en_seccion:
                    seccion_actual["contenido"] += linea + "\n"
        
        # Guardar última sección
        if en_seccion and seccion_actual["contenido"].strip():
            secciones.append(seccion_actual)
        
        return secciones
    
    def _generar_id_seccion(self, titulo: str) -> str:
        """Genera ID para sección a partir del título"""
        # Convertir a minúsculas, reemplazar espacios y caracteres especiales
        id_seccion = re.sub(r'[^\w\s-]', '', titulo.lower())
        id_seccion = re.sub(r'[-\s]+', '_', id_seccion)
        return id_seccion.strip('_')
    
    def _construir_indice_bm25(self):
        """Construye índice BM25 para búsqueda rápida"""
        
        try:
            from rank_bm25 import BM25Okapi
            
            # Preparar documentos para BM25
            documentos_tokenizados = []
            
            for doc in self.documentos_cargados:
                # Tokenizar contenido (simple, podría mejorarse)
                tokens = self._tokenizar_texto(doc.contenido)
                documentos_tokenizados.append(tokens)
            
            # Crear índice BM25
            self.indice_bm25 = BM25Okapi(documentos_tokenizados)
            logger.info("Índice BM25 construido exitosamente")
            
        except ImportError:
            logger.warning("rank-bm25 no disponible, búsqueda limitada a texto completo")
            self.indice_bm25 = None
        except Exception as e:
            logger.error(f"Error construyendo índice BM25: {str(e)}")
            self.indice_bm25 = None
    
    def _tokenizar_texto(self, texto: str) -> List[str]:
        """Tokeniza texto para BM25"""
        # Tokenización simple: separar por espacios, puntuación y convertir a minúsculas
        texto_limpio = re.sub(r'[^\w\sáéíóúñü]', ' ', texto.lower())
        tokens = [token for token in texto_limpio.split() if len(token) > 2]
        return tokens
    
    async def buscar_similares(
        self, 
        consulta: str, 
        limite_resultados: int = 5,
        umbral_similitud: float = 0.7
    ) -> List[ResultadoBusqueda]:
        """Busca documentos similares usando BM25 y texto completo"""
        
        try:
            # Tokenizar consulta
            consulta_tokens = self._tokenizar_texto(consulta)
            
            if not consulta_tokens:
                return []
            
            resultados = []
            
            # Búsqueda BM25 si está disponible
            if self.indice_bm25:
                puntuaciones_bm25 = self.indice_bm25.get_scores(consulta_tokens)
                
                # Ordenar documentos por puntuación BM25
                documentos_ordenados = sorted(
                    zip(self.documentos_cargados, puntuaciones_bm25),
                    key=lambda x: x[1],
                    reverse=True
                )
            else:
                # Búsqueda por texto completo simple
                documentos_ordenados = []
                for doc in self.documentos_cargados:
                    # Similitud simple basada en coincidencias de palabras
                    similitud = self._calcular_similitud_simple(consulta, doc.contenido)
                    documentos_ordenados.append((doc, similitud))
                
                documentos_ordenados.sort(key=lambda x: x[1], reverse=True)
            
            # Procesar resultados
            for doc, score in documentos_ordenados[:limite_resultados * 2]:  # Obtener más para filtrar
                if score >= umbral_similitud:
                    # Extraer fragmento relevante
                    fragmento = self._extraer_fragmento_relevante(consulta, doc.contenido)
                    
                    resultado = ResultadoBusqueda(
                        documento=doc,
                        score=float(score),
                        fragmento=fragmento
                    )
                    resultados.append(resultado)
            
            # Ordenar por score y limitar resultados
            resultados.sort(key=lambda x: x.score, reverse=True)
            return resultados[:limite_resultados]
            
        except Exception as e:
            logger.error(f"Error en búsqueda: {str(e)}")
            return []
    
    def _calcular_similitud_simple(self, consulta: str, documento: str) -> float:
        """Calcula similitud simple basada en palabras comunes"""
        
        consulta_tokens = set(self._tokenizar_texto(consulta))
        doc_tokens = set(self._tokenizar_texto(documento))
        
        if not consulta_tokens:
            return 0.0
        
        # Jaccard similarity
        interseccion = consulta_tokens.intersection(doc_tokens)
        union = consulta_tokens.union(doc_tokens)
        
        return len(interseccion) / len(union) if union else 0.0
    
    def _extraer_fragmento_relevante(self, consulta: str, contenido: str, max_longitud: int = 300) -> str:
        """Extrae fragmento más relevante del contenido"""
        
        # Dividir contenido en párrafos
        parrafos = [p.strip() for p in contenido.split('\n\n') if p.strip()]
        
        if not parrafos:
            return contenido[:max_longitud] + "..." if len(contenido) > max_longitud else contenido
        
        # Buscar párrafo con más coincidencias
        consulta_tokens = set(self._tokenizar_texto(consulta))
        mejor_parrafo = ""
        mejor_puntuacion = 0
        
        for parrafo in parrafos:
            parrafo_tokens = set(self._tokenizar_texto(parrafo))
            coincidencias = len(consulta_tokens.intersection(parrafo_tokens))
            
            if coincidencias > mejor_puntuacion:
                mejor_puntuacion = coincidencias
                mejor_parrafo = parrafo
        
        # Si no hay coincidencias significativas, usar el primer párrafo
        if mejor_puntuacion == 0:
            mejor_parrafo = parrafos[0]
        
        # Limitar longitud
        if len(mejor_parrafo) > max_longitud:
            mejor_parrafo = mejor_parrafo[:max_longitud] + "..."
        
        return mejor_parrafo
    
    async def buscar_por_fuente(self, fuente: str) -> List[DocumentoConocimiento]:
        """Busca todos los documentos de una fuente específica"""
        
        try:
            resultados = []
            
            for doc in self.documentos_cargados:
                if doc.fuente.lower() == fuente.lower():
                    resultados.append(doc)
            
            return resultados
            
        except Exception as e:
            logger.error(f"Error buscando por fuente {fuente}: {str(e)}")
            return []
    
    async def buscar_por_seccion(self, seccion: str) -> List[DocumentoConocimiento]:
        """Busca documentos por sección específica"""
        
        try:
            resultados = []
            
            for doc in self.documentos_cargados:
                if doc.seccion and doc.seccion.lower() == seccion.lower():
                    resultados.append(doc)
            
            return resultados
            
        except Exception as e:
            logger.error(f"Error buscando por sección {seccion}: {str(e)}")
            return []
    
    async def obtener_documento_por_id(self, documento_id: str) -> Optional[DocumentoConocimiento]:
        """Obtiene un documento por su ID"""
        
        try:
            for doc in self.documentos_cargados:
                if doc.id == documento_id:
                    return doc
            
            return None
            
        except Exception as e:
            logger.error(f"Error obteniendo documento {documento_id}: {str(e)}")
            return None
    
    async def listar_fuentes(self) -> List[str]:
        """Lista todas las fuentes disponibles"""
        
        try:
            fuentes = set()
            
            for doc in self.documentos_cargados:
                fuentes.add(doc.fuente)
            
            return sorted(list(fuentes))
            
        except Exception as e:
            logger.error(f"Error listando fuentes: {str(e)}")
            return []
    
    async def listar_secciones(self) -> List[str]:
        """Lista todas las secciones disponibles"""
        
        try:
            secciones = set()
            
            for doc in self.documentos_cargados:
                if doc.seccion:
                    secciones.add(doc.seccion)
            
            return sorted(list(secciones))
            
        except Exception as e:
            logger.error(f"Error listando secciones: {str(e)}")
            return []
    
    def recargar_documentos(self):
        """Recarga todos los documentos desde el sistema de archivos"""
        
        logger.info("Recargando documentos de conocimiento...")
        self.documentos_cargados = []
        self.indice_bm25 = None
        self._cargar_documentos()
    
    def verificar_estado(self) -> Dict[str, Any]:
        """Verifica el estado del servicio"""
        
        return {
            "documentos_cargados": len(self.documentos_cargados),
            "fuentes_disponibles": len(set(doc.fuente for doc in self.documentos_cargados)),
            "secciones_disponibles": len(set(doc.seccion for doc in self.documentos_cargados if doc.seccion)),
            "indice_bm25_disponible": self.indice_bm25 is not None,
            "ruta_conocimiento": self.ruta_conocimiento,
            "ruta_existe": os.path.exists(self.ruta_conocimiento)
        }
    
    async def buscar(self, peticion: PeticionBusqueda) -> RespuestaBusqueda:
        """Método principal de búsqueda"""
        
        import time
        inicio = time.time()
        
        try:
            # Realizar búsqueda
            resultados = await self.buscar_similares(
                consulta=peticion.consulta,
                limite_resultados=peticion.limite_resultados,
                umbral_similitud=peticion.umbral_similitud
            )
            
            tiempo_busqueda = time.time() - inicio
            
            return RespuestaBusqueda(
                consulta=peticion.consulta,
                resultados=resultados,
                total_resultados=len(resultados),
                tiempo_busqueda=tiempo_busqueda
            )
            
        except Exception as e:
            logger.error(f"Error en búsqueda principal: {str(e)}")
            tiempo_busqueda = time.time() - inicio
            
            return RespuestaBusqueda(
                consulta=peticion.consulta,
                resultados=[],
                total_resultados=0,
                tiempo_busqueda=tiempo_busqueda
            )

# Instancia global del servicio
servicio_busqueda_conocimiento = ServicioBusquedaConocimiento()