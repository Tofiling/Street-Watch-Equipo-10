"""
Servicio de generación de PDF - Street Watch
"""

import os
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime
from pathlib import Path
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from api.configuracion import obtener_configuracion
from api.observabilidad import logger

config = obtener_configuracion()

class ServicioPDF:
    """Servicio para generación de PDFs"""
    
    def __init__(self):
        self.carpeta_pdf = config.CARPETA_PDF
        self._crear_carpeta_pdf()
        self._configurar_fuentes()
    
    def _crear_carpeta_pdf(self):
        """Crea carpeta para PDFs si no existe"""
        
        try:
            Path(self.carpeta_pdf).mkdir(parents=True, exist_ok=True)
            logger.info(f"Carpeta PDF verificada: {self.carpeta_pdf}")
        except Exception as e:
            logger.error(f"Error creando carpeta PDF: {str(e)}")
    
    def _configurar_fuentes(self):
        """Configura fuentes para PDF"""
        
        try:
            # Intentar registrar fuentes que soporten español
            # Usar fuentes estándar que vienen con reportlab
            self.fuente_titulo = 'Helvetica-Bold'
            self.fuente_normal = 'Helvetica'
            self.fuente_codigo = 'Courier'
            
        except Exception as e:
            logger.error(f"Error configurando fuentes: {str(e)}")
            # Usar fuentes por defecto
            self.fuente_titulo = 'Helvetica-Bold'
            self.fuente_normal = 'Helvetica'
            self.fuente_codigo = 'Courier'
    
    async def generar_pdf(
        self, 
        titulo: str, 
        contenido: str, 
        nombre_archivo: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """Genera un PDF a partir del contenido proporcionado"""
        
        try:
            # Generar nombre de archivo si no se proporciona
            if not nombre_archivo:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                nombre_archivo = f"documento_{timestamp}.pdf"
            
            # Asegurar que tenga extensión .pdf
            if not nombre_archivo.endswith('.pdf'):
                nombre_archivo += '.pdf'
            
            ruta_completa = os.path.join(self.carpeta_pdf, nombre_archivo)
            
            # Crear documento PDF
            doc = SimpleDocTemplate(
                ruta_completa,
                pagesize=A4,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18
            )
            
            # Obtener estilos
            estilos = getSampleStyleSheet()
            estilo_titulo = ParagraphStyle(
                'CustomTitle',
                parent=estilos['Heading1'],
                fontName=self.fuente_titulo,
                fontSize=18,
                spaceAfter=30,
                alignment=1  # Centrado
            )
            
            estilo_subtitulo = ParagraphStyle(
                'CustomSubTitle',
                parent=estilos['Heading2'],
                fontName=self.fuente_titulo,
                fontSize=14,
                spaceAfter=12
            )
            
            estilo_normal = ParagraphStyle(
                'CustomNormal',
                parent=estilos['Normal'],
                fontName=self.fuente_normal,
                fontSize=10,
                spaceAfter=6,
                leading=14
            )
            
            # Construir contenido del PDF
            story = []
            
            # Título
            story.append(Paragraph(titulo, estilo_titulo))
            story.append(Spacer(1, 12))
            
            # Fecha de generación
            fecha_str = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
            story.append(Paragraph(f"<b>Fecha de generación:</b> {fecha_str}", estilo_normal))
            story.append(Spacer(1, 12))
            
            # Metadatos si se proporcionan
            if metadata:
                story.append(Paragraph("<b>Información Adicional:</b>", estilo_subtitulo))
                
                datos_tabla = []
                for clave, valor in metadata.items():
                    datos_tabla.append([f"<b>{clave}:</b>", str(valor)])
                
                if datos_tabla:
                    tabla = Table(datos_tabla, colWidths=[2*inch, 4*inch])
                    tabla.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, -1), colors.lightgrey),
                        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, -1), self.fuente_normal),
                        ('FONTSIZE', (0, 0), (-1, -1), 9),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                        ('BACKGROUND', (0, 0), (0, -1), colors.grey),
                        ('TEXTCOLOR', (0, 0), (0, -1), colors.whitesmoke),
                    ]))
                    story.append(tabla)
                    story.append(Spacer(1, 12))
            
            # Procesar contenido principal
            story.append(Paragraph("<b>Contenido:</b>", estilo_subtitulo))
            story.append(Spacer(1, 6))
            
            # Procesar contenido línea por línea
            lineas = contenido.split('\n')
            
            for linea in lineas:
                if linea.strip():
                    # Procesar markdown simple
                    linea_procesada = self._procesar_markdown_simple(linea)
                    
                    # Determinar estilo según contenido
                    if linea.startswith('# '):
                        story.append(Paragraph(linea_procesada, estilo_titulo))
                    elif linea.startswith('## '):
                        story.append(Paragraph(linea_procesada, estilo_subtitulo))
                    elif linea.startswith('### '):
                        story.append(Paragraph(linea_procesada, ParagraphStyle(
                            'Heading3',
                            parent=estilos['Heading3'],
                            fontName=self.fuente_titulo,
                            fontSize=12,
                            spaceAfter=8
                        )))
                    elif linea.startswith('- ') or linea.startswith('* '):
                        # Lista simple
                        story.append(Paragraph(f"• {linea[2:]}", estilo_normal))
                    else:
                        story.append(Paragraph(linea_procesada, estilo_normal))
                else:
                    story.append(Spacer(1, 6))
            
            # Pie de página
            story.append(Spacer(1, 20))
            pie_pagina = "---<br/>*Documento generado por Street Watch - Sistema de Predicción de Riesgo Vial*"
            story.append(Paragraph(pie_pagina, ParagraphStyle(
                'Footer',
                parent=estilos['Normal'],
                fontName=self.fuente_normal,
                fontSize=8,
                alignment=1,  # Centrado
                textColor=colors.grey
            )))
            
            # Generar PDF
            doc.build(story)
            
            logger.info(f"PDF generado exitosamente: {ruta_completa}")
            return ruta_completa
            
        except Exception as e:
            logger.error(f"Error generando PDF: {str(e)}")
            return None
    
    def _procesar_markdown_simple(self, texto: str) -> str:
        """Procesa marcado markdown simple a HTML para ReportLab"""
        
        # Negritas
        texto = texto.replace('**', '<b>').replace('**', '</b>')
        texto = texto.replace('__', '<b>').replace('__', '</b>')
        
        # Cursivas
        texto = texto.replace('*', '<i>').replace('*', '</i>')
        texto = texto.replace('_', '<i>').replace('_', '</i>')
        
        # Escapar caracteres especiales de HTML
        texto = texto.replace('&', '&amp;')
        texto = texto.replace('<', '&lt;')
        texto = texto.replace('>', '&gt;')
        
        # Restaurar etiquetas HTML válidas
        texto = texto.replace('&lt;b&gt;', '<b>')
        texto = texto.replace('&lt;/b&gt;', '</b>')
        texto = texto.replace('&lt;i&gt;', '<i>')
        texto = texto.replace('&lt;/i&gt;', '</i>')
        texto = texto.replace('&lt;br/&gt;', '<br/>')
        
        return texto
    
    async def generar_pdf_plan_accion(
        self, 
        plan_dict: Dict[str, Any], 
        peticion_dict: Dict[str, Any]
    ) -> Optional[str]:
        """Genera PDF específico para plan de acción"""
        
        # Construir contenido específico para plan de acción
        contenido = self._construir_contenido_plan_accion(plan_dict, peticion_dict)
        
        # Metadatos específicos
        metadata = {
            "Tipo": "Plan de Acción",
            "Puntaje Riesgo": f"{peticion_dict.get('puntaje_riesgo', 'N/A')}",
            "Contexto": peticion_dict.get('contexto', 'N/A')[:100] + "..." if len(peticion_dict.get('contexto', '')) > 100 else peticion_dict.get('contexto', 'N/A'),
            "Medidas": len(plan_dict.get('medidas', [])),
            "Citas": len(plan_dict.get('citas', []))
        }
        
        # Generar nombre de archivo
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        nombre_archivo = f"plan_accion_{timestamp}.pdf"
        
        return await self.generar_pdf(
            titulo="Plan de Acción - Seguridad Vial",
            contenido=contenido,
            nombre_archivo=nombre_archivo,
            metadata=metadata
        )
    
    def _construir_contenido_plan_accion(self, plan_dict: Dict[str, Any], peticion_dict: Dict[str, Any]) -> str:
        """Construye contenido específico para plan de acción"""
        
        plan = plan_dict.get('plan', {})
        medidas = plan_dict.get('medidas', [])
        citas = plan_dict.get('citas', [])
        recomendaciones = plan_dict.get('recomendaciones_adicionales', [])
        
        contenido = f"""
# PLAN DE ACCIÓN - SEGURIDAD VIAL

## Información General
- **Fecha de generación:** {datetime.now().strftime('%d/%m/%Y %H:%M')}
- **Puntaje de riesgo:** {peticion_dict.get('puntaje_riesgo', 'N/A')}
- **Contexto:** {peticion_dict.get('contexto', 'N/A')}

## {plan.get('resumen_ejecutivo', 'Resumen no disponible').upper()}

**Nivel de riesgo:** {plan.get('nivel_riesgo', 'desconocido')}
**Prioridad:** {plan.get('prioridad', 'no definida')}

## MEDIDAS SUGERIDAS

"""
        
        # Agregar medidas
        for i, medida in enumerate(medidas, 1):
            contenido += f"""
### {i}. {medida.get('descripcion', 'Medida sin descripción')}

- **Tipo:** {medida.get('tipo', 'no especificado')}
- **Impacto:** {medida.get('impacto', 'no especificado')}
- **Plazo:** {medida.get('plazo', 'no especificado')}
- **Costo estimado:** {medida.get('costo_estimado', 'no especificado')}
- **Responsable:** {medida.get('responsable', 'no especificado')}

"""
        
        # Agregar referencias
        contenido += """
## REFERENCIAS

"""
        
        for i, cita in enumerate(citas, 1):
            contenido += f"""
{i}. **Fuente:** {cita.get('fuente', 'desconocida')} - {cita.get('seccion', 'general')}
   {cita.get('texto_relevante', 'Texto no disponible')}

"""
        
        # Agregar recomendaciones adicionales
        if recomendaciones:
            contenido += """
## RECOMENDACIONES ADICIONALES

"""
            for i, rec in enumerate(recomendaciones, 1):
                contenido += f"{i}. {rec}\n"
        
        contenido += """

---
*Documento generado por Street Watch - Sistema de Predicción de Riesgo Vial*
"""
        
        return contenido
    
    async def eliminar_pdf_antiguos(self, dias_maximos: int = 7) -> int:
        """Elimina PDFs más antiguos que el número de días especificado"""
        
        try:
            import time
            
            if not os.path.exists(self.carpeta_pdf):
                return 0
            
            tiempo_actual = time.time()
            segundos_maximos = dias_maximos * 24 * 60 * 60
            archivos_eliminados = 0
            
            for archivo in Path(self.carpeta_pdf).glob("*.pdf"):
                tiempo_archivo = archivo.stat().st_mtime
                
                if tiempo_actual - tiempo_archivo > segundos_maximos:
                    archivo.unlink()
                    archivos_eliminados += 1
                    logger.info(f"PDF antiguo eliminado: {archivo.name}")
            
            logger.info(f"Se eliminaron {archivos_eliminados} PDFs antiguos")
            return archivos_eliminados
            
        except Exception as e:
            logger.error(f"Error eliminando PDFs antiguos: {str(e)}")
            return 0
    
    def listar_pdfs(self) -> List[Dict[str, Any]]:
        """Lista todos los PDFs generados"""
        
        try:
            if not os.path.exists(self.carpeta_pdf):
                return []
            
            pdfs = []
            
            for archivo in Path(self.carpeta_pdf).glob("*.pdf"):
                stat = archivo.stat()
                pdfs.append({
                    'nombre': archivo.name,
                    'ruta': str(archivo),
                    'tamano': stat.st_size,
                    'fecha_creacion': datetime.fromtimestamp(stat.st_ctime),
                    'fecha_modificacion': datetime.fromtimestamp(stat.st_mtime)
                })
            
            # Ordenar por fecha de creación (más reciente primero)
            pdfs.sort(key=lambda x: x['fecha_creacion'], reverse=True)
            
            return pdfs
            
        except Exception as e:
            logger.error(f"Error listando PDFs: {str(e)}")
            return []
    
    def verificar_estado(self) -> Dict[str, Any]:
        """Verifica el estado del servicio PDF"""
        
        try:
            pdfs = self.listar_pdfs()
            tamano_total = sum(pdf['tamano'] for pdf in pdfs)
            
            return {
                "carpeta_pdf": self.carpeta_pdf,
                "carpeta_existe": os.path.exists(self.carpeta_pdf),
                "total_pdfs": len(pdfs),
                "tamano_total_bytes": tamano_total,
                "tamano_total_mb": round(tamano_total / (1024 * 1024), 2),
                "pdf_mas_reciente": pdfs[0]['nombre'] if pdfs else None,
                "fuente_titulo": self.fuente_titulo,
                "fuente_normal": self.fuente_normal
            }
            
        except Exception as e:
            logger.error(f"Error verificando estado PDF: {str(e)}")
            return {
                "error": str(e),
                "carpeta_pdf": self.carpeta_pdf,
                "carpeta_existe": os.path.exists(self.carpeta_pdf)
            }

# Instancia global del servicio
servicio_pdf = ServicioPDF()