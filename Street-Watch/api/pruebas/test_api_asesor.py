"""
Pruebas del endpoint de asesoramiento - Street Watch
"""

import pytest
import asyncio
from fastapi.testclient import TestClient
import sys
import os

# Agregar directorio raíz al path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.main import app

client = TestClient(app)

class TestAsesor:
    """Pruebas del endpoint de asesoramiento"""
    
    def test_asesor_datos_validos(self):
        """Prueba asesoramiento con datos válidos"""
        peticion = {
            "puntaje_riesgo": 0.75,
            "contexto": "Comuna Santiago, Ruta Central con alto tráfico vehicular y problemas de velocidad",
            "restricciones": {
                "presupuesto_maximo": 5000000,
                "plazo_meses": 6,
                "prioridad": "impacto"
            }
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        
        # Verificar estructura de respuesta
        assert "plan" in data
        assert "medidas" in data
        assert "citas" in data
        assert "recomendaciones_adicionales" in data
        assert "fecha_generacion" in data
        
        # Verificar plan
        plan = data["plan"]
        assert "resumen_ejecutivo" in plan
        assert "nivel_riesgo" in plan
        assert "prioridad" in plan
        
        # Verificar tipos
        assert isinstance(plan["resumen_ejecutivo"], str)
        assert isinstance(plan["nivel_riesgo"], str)
        assert isinstance(plan["prioridad"], str)
        
        # Verificar valores de nivel de riesgo
        assert plan["nivel_riesgo"] in ["bajo", "medio", "alto"]
        
        # Verificar medidas
        medidas = data["medidas"]
        assert isinstance(medidas, list)
        
        if medidas:  # Si hay medidas
            medida = medidas[0]
            assert "tipo" in medida
            assert "descripcion" in medida
            assert "impacto" in medida
            assert "plazo" in medida
            assert "costo_estimado" in medida
            assert "responsable" in medida
            
            # Verificar valores válidos
            assert medida["tipo"] in ["infraestructura", "señalización", "educación", "control", "mantenimiento"]
            assert medida["impacto"] in ["alto", "medio", "bajo"]
            assert medida["plazo"] in ["corto", "medio", "largo"]
            assert medida["costo_estimado"] in ["alto", "medio", "bajo"]
        
        # Verificar citas
        citas = data["citas"]
        assert isinstance(citas, list)
        
        if citas:  # Si hay citas
            cita = citas[0]
            assert "fuente" in cita
            assert "seccion" in cita
            assert "texto_relevante" in cita
            
            # Verificar tipos
            assert isinstance(cita["fuente"], str)
            assert isinstance(cita["seccion"], str)
            assert isinstance(cita["texto_relevante"], str)
        
        # Verificar recomendaciones adicionales
        recomendaciones = data["recomendaciones_adicionales"]
        assert isinstance(recomendaciones, list)
        
        # Verificar fecha de generación
        assert "fecha_generacion" in data
        assert isinstance(data["fecha_generacion"], str)
    
    def test_asesor_sin_restricciones(self):
        """Prueba asesoramiento sin restricciones"""
        peticion = {
            "puntaje_riesgo": 0.5,
            "contexto": "Zona residencial con tráfico moderado"
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        assert "plan" in data
        assert "medidas" in data
        assert "citas" in data
    
    def test_asesor_riesgo_bajo(self):
        """Prueba asesoramiento con riesgo bajo"""
        peticion = {
            "puntaje_riesgo": 0.2,
            "contexto": "Zona segura con buena infraestructura"
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        plan = data["plan"]
        
        # Para riesgo bajo, debería prioridad baja o media
        assert plan["nivel_riesgo"] == "bajo"
        assert plan["prioridad"] in ["baja", "media", "normal"]
    
    def test_asesor_riesgo_alto(self):
        """Prueba asesoramiento con riesgo alto"""
        peticion = {
            "puntaje_riesgo": 0.9,
            "contexto": "Intersección peligrosa con múltiples accidentes"
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        plan = data["plan"]
        
        # Para riesgo alto, debería ser prioridad alta
        assert plan["nivel_riesgo"] == "alto"
        assert plan["prioridad"] in ["alta", "inmediata", "urgente"]
    
    def test_asesor_restricciones_presupuesto_bajo(self):
        """Prueba asesoramiento con presupuesto bajo"""
        peticion = {
            "puntaje_riesgo": 0.6,
            "contexto": "Zona comercial con problemas de señalización",
            "restricciones": {
                "presupuesto_maximo": 500000,  # Presupuesto bajo
                "plazo_meses": 3
            }
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        medidas = data["medidas"]
        
        # Verificar que las medidas sean de bajo costo
        if medidas:
            for medida in medidas:
                # Debería priorizar medidas de bajo costo
                assert medida["costo_estimado"] in ["bajo", "medio"]
    
    def test_asesor_restricciones_plazo_corto(self):
        """Prueba asesoramiento con plazo corto"""
        peticion = {
            "puntaje_riesgo": 0.7,
            "contexto": "Zona escolar con riesgos inmediatos",
            "restricciones": {
                "plazo_meses": 2  # Plazo muy corto
            }
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        medidas = data["medidas"]
        
        # Verificar que las medidas sean de corto plazo
        if medidas:
            for medida in medidas:
                # Debería priorizar medidas de corto plazo
                assert medida["plazo"] in ["corto", "medio"]
    
    def test_asesor_contexto_minimo(self):
        """Prueba asesoramiento con contexto mínimo"""
        peticion = {
            "puntaje_riesgo": 0.5,
            "contexto": "Zona urbana"
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        assert "plan" in data
        assert "medidas" in data
    
    def test_asesor_contexto_maximo(self):
        """Prueba asesoramiento con contexto máximo"""
        peticion = {
            "puntaje_riesgo": 0.5,
            "contexto": "a" * 1000  # Máximo permitido
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        assert "plan" in data
    
    def test_asesor_puntaje_riesgo_limite_bajo(self):
        """Prueba asesoramiento con puntaje mínimo"""
        peticion = {
            "puntaje_riesgo": 0.0,
            "contexto": "Zona perfectamente segura"
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        plan = data["plan"]
        assert plan["nivel_riesgo"] == "bajo"
    
    def test_asesor_puntaje_riesgo_limite_alto(self):
        """Prueba asesoramiento con puntaje máximo"""
        peticion = {
            "puntaje_riesgo": 1.0,
            "contexto": "Zona extremadamente peligrosa"
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        plan = data["plan"]
        assert plan["nivel_riesgo"] == "alto"
    
    def test_asesor_puntaje_riesgo_faltante(self):
        """Prueba error cuando falta puntaje de riesgo"""
        peticion = {
            "contexto": "Zona de prueba"
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_asesor_contexto_faltante(self):
        """Prueba error cuando falta contexto"""
        peticion = {
            "puntaje_riesgo": 0.5
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_asesor_puntaje_riesgo_invalido_bajo(self):
        """Prueba error con puntaje de riesgo inválido (demasiado bajo)"""
        peticion = {
            "puntaje_riesgo": -0.1,
            "contexto": "Zona de prueba"
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_asesor_puntaje_riesgo_invalido_alto(self):
        """Prueba error con puntaje de riesgo inválido (demasiado alto)"""
        peticion = {
            "puntaje_riesgo": 1.1,
            "contexto": "Zona de prueba"
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_asesor_contexto_demasiado_corto(self):
        """Prueba error con contexto demasiado corto"""
        peticion = {
            "puntaje_riesgo": 0.5,
            "contexto": "abc"  # Menos de 10 caracteres
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_asesor_contexto_demasiado_largo(self):
        """Prueba error con contexto demasiado largo"""
        peticion = {
            "puntaje_riesgo": 0.5,
            "contexto": "a" * 1001  # Más de 1000 caracteres
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_asesor_restricciones_invalidas(self):
        """Prueba error con restricciones inválidas"""
        peticion = {
            "puntaje_riesgo": 0.5,
            "contexto": "Zona de prueba con contexto suficiente",
            "restricciones": {
                "presupuesto_maximo": -1000,  # Negativo
                "plazo_meses": 0  # Cero
            }
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_asesor_metodo_no_permitido(self):
        """Prueba que el método GET no esté permitido"""
        response = client.get("/asesor")
        assert response.status_code == 405  # Method not allowed
    
    def test_asesor_content_type_incorrecto(self):
        """Prueba error con content-type incorrecto"""
        peticion = "no es json"
        
        response = client.post("/asesor", data=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_asesor_varios_niveles_riesgo(self):
        """Prueba asesoramiento con diferentes niveles de riesgo"""
        casos = [
            {"puntaje": 0.1, "nivel_esperado": "bajo"},
            {"puntaje": 0.3, "nivel_esperado": "medio"},
            {"puntaje": 0.5, "nivel_esperado": "medio"},
            {"puntaje": 0.8, "nivel_esperado": "alto"},
            {"puntaje": 0.95, "nivel_esperado": "alto"}
        ]
        
        for caso in casos:
            peticion = {
                "puntaje_riesgo": caso["puntaje"],
                "contexto": "Zona de prueba para nivel de riesgo"
            }
            
            response = client.post("/asesor", json=peticion)
            assert response.status_code == 200
            
            data = response.json()
            plan = data["plan"]
            
            # Verificar que el nivel de riesgo sea el esperado
            assert plan["nivel_riesgo"] == caso["nivel_esperado"]
    
    def test_asesor_consistencia_respuesta(self):
        """Prueba que las respuestas sean consistentes"""
        peticion = {
            "puntaje_riesgo": 0.6,
            "contexto": "Zona de prueba para consistencia"
        }
        
        # Realizar múltiples peticiones iguales
        respuestas = []
        for _ in range(3):
            response = client.post("/asesor", json=peticion)
            assert response.status_code == 200
            respuestas.append(response.json())
        
        # Verificar que la estructura sea consistente
        for respuesta in respuestas:
            assert "plan" in respuesta
            assert "medidas" in respuesta
            assert "citas" in respuesta
            assert "recomendaciones_adicionales" in respuesta
            assert "fecha_generacion" in respuesta
            
            # Verificar tipos
            assert isinstance(respuesta["plan"], dict)
            assert isinstance(respuesta["medidas"], list)
            assert isinstance(respuesta["citas"], list)
            assert isinstance(respuesta["recomendaciones_adicionales"], list)
    
    def test_asesor_medidas_campos_requeridos(self):
        """Prueba que las medidas tengan todos los campos requeridos"""
        peticion = {
            "puntaje_riesgo": 0.7,
            "contexto": "Zona que requiere medidas completas"
        }
        
        response = client.post("/asesor", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        medidas = data["medidas"]
        
        if medidas:  # Si hay medidas
            for medida in medidas:
                # Verificar todos los campos requeridos
                assert "tipo" in medida
                assert "descripcion" in medida
                assert "impacto" in medida
                assert "plazo" in medida
                assert "costo_estimado" in medida
                assert "responsable" in medida
                
                # Verificar que no estén vacíos
                assert medida["tipo"] != ""
                assert medida["descripcion"] != ""
                assert medida["responsable"] != ""

if __name__ == "__main__":
    pytest.main([__file__, "-v"])