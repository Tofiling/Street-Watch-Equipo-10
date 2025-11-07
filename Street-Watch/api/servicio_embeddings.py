"""
Servicio de embeddings y búsqueda vectorial - Street Watch
"""

import os
import pickle
import asyncio
from typing import Optional, List, Any, Dict
from pathlib import Path

import numpy as np

from api.configuracion import obtener_configuracion
from api.observabilidad import logger
from openai import AsyncOpenAI

config = obtener_configuracion()



class ServicioEmbeddings:
    """Servicio para manejo de embeddings y búsqueda vectorial."""

    def __init__(self):
        self.ruta_almacen = config.ALMACEN_EMBEDDINGS
        self.tamano_chunk = config.TAMANO_CHUNK
        self.solape_chunk = config.SOLAPE_CHUNK

        self.indice_faiss: Optional[object] = None
        self.documentos_indexados: List[dict] = []
        self.zai_client: Optional[AsyncOpenAI] = None

        self._inicializar_openai()
        self._cargar_indice_existente()

    def _inicializar_openai(self):
        """
        Inicializa cliente de OpenAI para embeddings.
        Si no hay CLAVE_OPENAI configurada, funciona en modo demo sin romper.
        """
        try:
            if getattr(config, "CLAVE_OPENAI", None):
                self.zai_client = AsyncOpenAI(api_key=config.CLAVE_OPENAI)
                logger.info("Cliente OpenAI para embeddings inicializado")
            else:
                logger.warning("CLAVE_OPENAI no configurada; embeddings avanzados deshabilitados (modo demo).")
                self.zai_client = None
        except Exception as e:
            logger.error(f"Error inicializando OpenAI embeddings: {e}")
            self.zai_client = None

    def _cargar_indice_existente(self):
        """Carga índice FAISS existente si está disponible."""
        try:
            if os.path.exists(self.ruta_almacen):
                import faiss

                self.indice_faiss = faiss.read_index(self.ruta_almacen)

                ruta_metadatos = self.ruta_almacen.replace(".faiss", "_metadatos.pkl")
                if os.path.exists(ruta_metadatos):
                    with open(ruta_metadatos, "rb") as f:
                        metadatos = pickle.load(f)
                        self.documentos_indexados = metadatos.get("documentos", [])

                logger.info(f"Índice cargado: {len(self.documentos_indexados)} documentos indexados")
            else:
                logger.info("No existe índice FAISS; se creará cuando se construya por primera vez.")
        except Exception as e:
            logger.error(f"Error cargando índice existente de embeddings: {e}")
            self.indice_faiss = None
            self.documentos_indexados = []

    
    async def construir_indice(self, documentos: List[Any]) -> bool:
        """Construye índice FAISS a partir de documentos"""
        
        try:
            if not self.zai_client:
                logger.warning("OpenAI no disponible, no se puede construir índice")
                return False
            
            logger.info(f"Construyendo índice con {len(documentos)} documentos...")
            
            # Extraer y procesar contenido de documentos
            chunks = []
            metadatos_chunks = []
            
            for doc in documentos:
                doc_chunks = self._crear_chunks(doc)
                chunks.extend(doc_chunks)
                
                # Crear metadatos para cada chunk
                for chunk in doc_chunks:
                    metadatos_chunks.append({
                        'documento_id': doc.id,
                        'fuente': doc.fuente,
                        'seccion': doc.seccion,
                        'titulo': doc.titulo,
                        'chunk_id': chunk['id'],
                        'chunk_texto': chunk['texto']
                    })
            
            if not chunks:
                logger.warning("No hay chunks para procesar")
                return False
            
            # Generar embeddings
            embeddings = await self._generar_embeddings_batch([chunk['texto'] for chunk in chunks])
            
            if not embeddings:
                logger.error("No se pudieron generar embeddings")
                return False
            
            # Crear índice FAISS
            import faiss
            
            dimension = len(embeddings[0])
            self.indice_faiss = faiss.IndexFlatIP(dimension)  # Inner Product para similitud coseno
            
            # Normalizar embeddings para similitud coseno
            embeddings_norm = np.array(embeddings)
            embeddings_norm = embeddings_norm / np.linalg.norm(embeddings_norm, axis=1, keepdims=True)
            
            # Agregar al índice
            self.indice_faiss.add(embeddings_norm)
            
            # Guardar documentos indexados
            self.documentos_indexados = metadatos_chunks
            
            # Guardar índice y metadatos
            self._guardar_indice()
            
            logger.info(f"Índice construido exitosamente: {len(chunks)} chunks indexados")
            return True
            
        except Exception as e:
            logger.error(f"Error construyendo índice: {str(e)}")
            return False
    
    def _crear_chunks(self, documento) -> List[Dict[str, str]]:
        """Crea chunks a partir del contenido del documento"""
        
        contenido = documento.contenido
        chunks = []
        
        # Dividir contenido en chunks con solape
        inicio = 0
        chunk_id = 0
        
        while inicio < len(contenido):
            fin = inicio + self.tamano_chunk
            
            # Ajustar fin para no cortar palabras
            if fin < len(contenido):
                # Buscar el último espacio completo antes de fin
                ultimo_espacio = contenido.rfind(' ', inicio, fin)
                if ultimo_espacio > inicio:
                    fin = ultimo_espacio
            
            chunk_texto = contenido[inicio:fin].strip()
            
            if chunk_texto:
                chunks.append({
                    'id': f"{documento.id}_chunk_{chunk_id}",
                    'texto': chunk_texto
                })
                chunk_id += 1
            
            # Mover inicio con solape
            inicio = fin - self.solape_chunk
            if inicio < 0:
                inicio = 0
        
        return chunks
    
    async def _generar_embeddings_batch(self, textos: List[str], batch_size: int = 100) -> Optional[List[List[float]]]:
        """Genera embeddings para una lista de textos"""
        
        try:
            all_embeddings = []
            
            # Procesar en batches para evitar límites de API
            for i in range(0, len(textos), batch_size):
                batch = textos[i:i + batch_size]
                
                # Llamar a OpenAI para embeddings
                batch_embeddings = await self.zai_client.embeddings.create(
                    model=config.NOMBRE_MODELO_EMBEDDINGS,
                    input=batch,
                )
                
                # Extraer embeddings
                for embedding in batch_embeddings.data:
                    all_embeddings.append(embedding.embedding)
                
                # Pequeña pausa entre batches para evitar rate limiting
                if i + batch_size < len(textos):
                    await asyncio.sleep(0.1)
            
            return all_embeddings
            
        except Exception as e:
            logger.error(f"Error generando embeddings batch: {str(e)}")
            return None
    
    async def buscar_similares(
        self, 
        consulta: str, 
        limite_resultados: int = 5,
        umbral_similitud: float = 0.7
    ) -> List[Dict[str, Any]]:
        """Busca documentos similares usando embeddings"""
        
        try:
            if not self.indice_faiss or not self.zai_client:
                logger.warning("Índice no disponible o OpenAI no configurado")
                return []
            
            # Generar embedding para la consulta
            embedding_consulta = await self._generar_embeddings_batch([consulta])
            
            if not embedding_consulta:
                return []
            
            # Normalizar embedding de consulta
            consulta_norm = np.array(embedding_consulta[0]).reshape(1, -1)
            consulta_norm = consulta_norm / np.linalg.norm(consulta_norm, axis=1, keepdims=True)
            
            # Buscar en índice
            import faiss
            
            similitudes, indices = self.indice_faiss.search(consulta_norm, limite_resultados * 2)
            
            # Procesar resultados
            resultados = []
            
            for similitud, idx in zip(similitudes[0], indices[0]):
                if similitud >= umbral_similitud and idx < len(self.documentos_indexados):
                    metadata = self.documentos_indexados[idx]
                    
                    resultado = {
                        'documento_id': metadata['documento_id'],
                        'fuente': metadata['fuente'],
                        'seccion': metadata['seccion'],
                        'titulo': metadata['titulo'],
                        'chunk_id': metadata['chunk_id'],
                        'texto': metadata['chunk_texto'],
                        'similitud': float(similitud)
                    }
                    resultados.append(resultado)
            
            # Ordenar por similitud y limitar resultados
            resultados.sort(key=lambda x: x['similitud'], reverse=True)
            return resultados[:limite_resultados]
            
        except Exception as e:
            logger.error(f"Error en búsqueda vectorial: {str(e)}")
            return []
    
    def _guardar_indice(self):
        """Guarda índice FAISS y metadatos"""
        
        try:
            import faiss
            
            # Crear directorio si no existe
            os.makedirs(os.path.dirname(self.ruta_almacen), exist_ok=True)
            
            # Guardar índice FAISS
            faiss.write_index(self.indice_faiss, self.ruta_almacen)
            
            # Guardar metadatos
            ruta_metadatos = self.ruta_almacen.replace('.faiss', '_metadatos.pkl')
            metadatos = {
                'documentos': self.documentos_indexados,
                'tamano_chunk': self.tamano_chunk,
                'solape_chunk': self.solape_chunk,
                'fecha_creacion': str(Path().resolve())
            }
            
            with open(ruta_metadatos, 'wb') as f:
                pickle.dump(metadatos, f)
            
            logger.info(f"Índice guardado en {self.ruta_almacen}")
            
        except Exception as e:
            logger.error(f"Error guardando índice: {str(e)}")
    
    async def reconstruir_indice(self):
        """Reconstruye completamente el índice"""
        
        try:
            logger.info("Reconstruyendo índice de embeddings...")
            
            # Eliminar índice existente
            if os.path.exists(self.ruta_almacen):
                os.remove(self.ruta_almacen)
            
            ruta_metadatos = self.ruta_almacen.replace('.faiss', '_metadatos.pkl')
            if os.path.exists(ruta_metadatos):
                os.remove(ruta_metadatos)
            
            # Resetear estado
            self.indice_faiss = None
            self.documentos_indexados = []
            
            # Cargar documentos y reconstruir
            from .servicio_busqueda_conocimiento import ServicioBusquedaConocimiento
            servicio_busqueda = ServicioBusquedaConocimiento()
            
            exito = await self.construir_indice(servicio_busqueda.documentos_cargados)
            
            if exito:
                logger.info("Índice reconstruido exitosamente")
            else:
                logger.error("Falló reconstrucción del índice")
            
            return exito
            
        except Exception as e:
            logger.error(f"Error reconstruyendo índice: {str(e)}")
            return False
    
    def verificar_estado(self) -> Dict[str, Any]:
        """Verifica el estado del servicio de embeddings"""
        
        return {
            "openai_configurado": config.tiene_openai,
            "openai_disponible": self.zai_client is not None,
            "indice_cargado": self.indice_faiss is not None,
            "documentos_indexados": len(self.documentos_indexados),
            "ruta_almacen": self.ruta_almacen,
            "tamano_chunk": self.tamano_chunk,
            "solape_chunk": self.solape_chunk,
            "indice_existe": os.path.exists(self.ruta_almacen)
        }
    
    async def obtener_estadisticas_indice(self) -> Dict[str, Any]:
        """Obtiene estadísticas del índice"""
        
        try:
            if not self.indice_faiss:
                return {"error": "Índice no disponible"}
            
            import faiss
            
            # Estadísticas básicas
            stats = {
                "total_chunks": len(self.documentos_indexados),
                "dimension_indice": self.indice_faiss.d if hasattr(self.indice_faiss, 'd') else "desconocida",
                "total_documentos": len(set(doc['documento_id'] for doc in self.documentos_indexados)),
                "fuentes_unicas": len(set(doc['fuente'] for doc in self.documentos_indexados)),
                "secciones_unicas": len(set(doc['seccion'] for doc in self.documentos_indexados if doc['seccion']))
            }
            
            # Estadísticas de contenido
            if self.documentos_indexados:
                longitudes = [len(doc['chunk_texto']) for doc in self.documentos_indexados]
                stats.update({
                    "longitud_promedio_chunk": np.mean(longitudes),
                    "longitud_min_chunk": np.min(longitudes),
                    "longitud_max_chunk": np.max(longitudes)
                })
            
            return stats
            
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas: {str(e)}")
            return {"error": str(e)}

# Instancia global del servicio
servicio_embeddings = ServicioEmbeddings()