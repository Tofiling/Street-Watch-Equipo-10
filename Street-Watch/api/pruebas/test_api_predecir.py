"""
Pruebas del endpoint de predicción - Street Watch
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

class TestPrediccion:
    """Pruebas del endpoint de predicción"""
    
    def test_prediccion_datos_validos(self):
        """Prueba predicción con datos válidos"""
        peticion = {
            "comuna": "Santiago",
            "ruta": "Ruta Central",
            "mes": 7,
            "ventana_dias": 30
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        
        # Verificar estructura de respuesta
        assert "puntaje_riesgo" in data
        assert "periodo" in data
        assert "factores" in data
        assert "explicacion" in data
        assert "nivel_riesgo" in data
        assert "confianza" in data
        
        # Verificar tipos y rangos
        assert isinstance(data["puntaje_riesgo"], (int, float))
        assert 0.0 <= data["puntaje_riesgo"] <= 1.0
        assert isinstance(data["periodo"], str)
        assert isinstance(data["factores"], list)
        assert isinstance(data["explicacion"], str)
        assert isinstance(data["nivel_riesgo"], str)
        assert isinstance(data["confianza"], (int, float))
        assert 0.0 <= data["confianza"] <= 1.0
        
        # Verificar valores de nivel de riesgo
        assert data["nivel_riesgo"] in ["bajo", "medio", "alto"]
        
        # Verificar factores
        if data["factores"]:
            factor = data["factores"][0]
            assert "caracteristica" in factor
            assert "valor" in factor
            assert "importancia" in factor
            assert "explicacion" in factor
    
    def test_prediccion_sin_ruta(self):
        """Prueba predicción sin especificar ruta"""
        peticion = {
            "comuna": "Providencia",
            "mes": 8,
            "ventana_dias": 15
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        assert "puntaje_riesgo" in data
        assert 0.0 <= data["puntaje_riesgo"] <= 1.0
    
    def test_prediccion_comuna_normalizacion(self):
        """Prueba que la comuna se normalice correctamente"""
        peticion = {
            "comuna": "santiago",  # minúsculas
            "mes": 6,
            "ventana_dias": 7
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        assert "puntaje_riesgo" in data
    
    def test_prediccion_ruta_normalizacion(self):
        """Prueba que la ruta se normalice correctamente"""
        peticion = {
            "comuna": "Santiago",
            "ruta": "  ruta central  ",  # con espacios
            "mes": 9,
            "ventana_dias": 21
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        assert "puntaje_riesgo" in data
    
    def test_prediccion_mes_valido(self):
        """Prueba diferentes meses válidos"""
        for mes in [1, 6, 12]:
            peticion = {
                "comuna": "Santiago",
                "mes": mes,
                "ventana_dias": 30
            }
            
            response = client.post("/predecir", json=peticion)
            assert response.status_code == 200
            
            data = response.json()
            assert "puntaje_riesgo" in data
    
    def test_prediccion_ventana_dias_valida(self):
        """Prueba diferentes ventanas de días válidas"""
        for ventana in [1, 7, 30, 365]:
            peticion = {
                "comuna": "Santiago",
                "mes": 7,
                "ventana_dias": ventana
            }
            
            response = client.post("/predecir", json=peticion)
            assert response.status_code == 200
            
            data = response.json()
            assert "puntaje_riesgo" in data
    
    def test_prediccion_comuna_faltante(self):
        """Prueba error cuando falta la comuna"""
        peticion = {
            "ruta": "Ruta Central",
            "mes": 7,
            "ventana_dias": 30
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_prediccion_mes_faltante(self):
        """Prueba error cuando falta el mes"""
        peticion = {
            "comuna": "Santiago",
            "ruta": "Ruta Central",
            "ventana_dias": 30
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_prediccion_ventana_faltante(self):
        """Prueba error cuando falta la ventana de días"""
        peticion = {
            "comuna": "Santiago",
            "ruta": "Ruta Central",
            "mes": 7
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_prediccion_mes_invalido_bajo(self):
        """Prueba error con mes inválido (demasiado bajo)"""
        peticion = {
            "comuna": "Santiago",
            "mes": 0,
            "ventana_dias": 30
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_prediccion_mes_invalido_alto(self):
        """Prueba error con mes inválido (demasiado alto)"""
        peticion = {
            "comuna": "Santiago",
            "mes": 13,
            "ventana_dias": 30
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_prediccion_ventana_invalida_baja(self):
        """Prueba error con ventana de días inválida (demasiado baja)"""
        peticion = {
            "comuna": "Santiago",
            "mes": 7,
            "ventana_dias": 0
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_prediccion_ventana_invalida_alta(self):
        """Prueba error con ventana de días inválida (demasiado alta)"""
        peticion = {
            "comuna": "Santiago",
            "mes": 7,
            "ventana_dias": 366
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_prediccion_comuna_vacia(self):
        """Prueba error con comuna vacía"""
        peticion = {
            "comuna": "",
            "mes": 7,
            "ventana_dias": 30
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_prediccion_comuna_muy_larga(self):
        """Prueba error con comuna demasiado larga"""
        peticion = {
            "comuna": "a" * 101,  # Más de 100 caracteres
            "mes": 7,
            "ventana_dias": 30
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_prediccion_contexto_muy_largo(self):
        """Prueba error con contexto demasiado largo"""
        peticion = {
            "comuna": "Santiago",
            "ruta": "a" * 101,  # Más de 100 caracteres
            "mes": 7,
            "ventana_dias": 30
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_prediccion_metodo_no_permitido(self):
        """Prueba que el método GET no esté permitido"""
        response = client.get("/predecir")
        assert response.status_code == 405  # Method not allowed
    
    def test_prediccion_content_type_incorrecto(self):
        """Prueba error con content-type incorrecto"""
        peticion = "no es json"
        
        response = client.post("/predecir", data=peticion)
        assert response.status_code == 422  # Validation error
    
    def test_prediccion_varias_comunas(self):
        """Prueba predicción con diferentes comunas"""
        comunas = ["Santiago", "Providencia", "La Reina", "Las Condes", "Vitacura"]
        
        for comuna in comunas:
            peticion = {
                "comuna": comuna,
                "mes": 7,
                "ventana_dias": 30
            }
            
            response = client.post("/predecir", json=peticion)
            assert response.status_code == 200
            
            data = response.json()
            assert "puntaje_riesgo" in data
            assert 0.0 <= data["puntaje_riesgo"] <= 1.0
    
    def test_prediccion_consistencia_respuesta(self):
        """Prueba que las respuestas sean consistentes"""
        peticion = {
            "comuna": "Santiago",
            "mes": 7,
            "ventana_dias": 30
        }
        
        # Realizar múltiples peticiones iguales
        respuestas = []
        for _ in range(3):
            response = client.post("/predecir", json=peticion)
            assert response.status_code == 200
            respuestas.append(response.json())
        
        # Verificar que la estructura sea consistente
        for respuesta in respuestas:
            assert "puntaje_riesgo" in respuesta
            assert "periodo" in respuesta
            assert "factores" in respuesta
            assert "explicacion" in respuesta
            assert "nivel_riesgo" in respuesta
            assert "confianza" in respuesta
            
            # Verificar tipos
            assert isinstance(respuesta["puntaje_riesgo"], (int, float))
            assert isinstance(respuesta["confianza"], (int, float))
            assert isinstance(respuesta["factores"], list)
    
    def test_prediccion_periodo_formato(self):
        """Prueba que el período tenga el formato correcto"""
        peticion = {
            "comuna": "Santiago",
            "mes": 7,
            "ventana_dias": 30
        }
        
        response = client.post("/predecir", json=peticion)
        assert response.status_code == 200
        
        data = response.json()
        periodo = data["periodo"]
        
        # Verificar formato de fecha (YYYY-MM-DD a YYYY-MM-DD)
        assert " a " in periodo
        assert periodo.count("-") >= 4  # Al menos 4 guiones (2 por fecha)

if __name__ == "__main__":
    pytest.main([__file__, "-v"])