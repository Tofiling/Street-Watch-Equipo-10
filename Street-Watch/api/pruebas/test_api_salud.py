"""
Pruebas de salud para la API Street Watch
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

class TestSalud:
    """Pruebas del endpoint de salud"""
    
    def test_salud_respuesta_ok(self):
        """Prueba que el endpoint /salud responde 200"""
        response = client.get("/salud")
        assert response.status_code == 200
    
    def test_salud_estructura_respuesta(self):
        """Prueba que la respuesta de salud tiene la estructura correcta"""
        response = client.get("/salud")
        assert response.status_code == 200
        
        data = response.json()
        
        # Verificar campos obligatorios
        assert "estado" in data
        assert "version" in data
        assert "entorno" in data
        assert "timestamp" in data
        assert "servicios" in data
        
        # Verificar valores
        assert data["estado"] == "ok"
        assert isinstance(data["servicios"], dict)
        
        # Verificar servicios conocidos
        servicios = data["servicios"]
        assert "modelo_ml" in servicios
        assert "openai" in servicios
        assert "embeddings" in servicios
        assert "base_conocimiento" in servicios
        assert "generacion_pdf" in servicios
    
    def test_salud_servicios_no_vacios(self):
        """Prueba que los servicios tengan estados válidos"""
        response = client.get("/salud")
        assert response.status_code == 200
        
        data = response.json()
        servicios = data["servicios"]
        
        # Todos los servicios deben tener un estado
        for servicio, estado in servicios.items():
            assert isinstance(estado, str)
            assert len(estado) > 0
            assert estado in ["operativo", "no operativo", "configurado", "no configurado", "vacía"]
    
    def test_salud_timestamp_valido(self):
        """Prueba que el timestamp sea válido"""
        response = client.get("/salud")
        assert response.status_code == 200
        
        data = response.json()
        timestamp = data["timestamp"]
        
        # Verificar que sea un timestamp ISO válido
        assert isinstance(timestamp, str)
        assert "T" in timestamp  # Formato ISO
    
    def test_version_endpoint(self):
        """Prueba el endpoint de versión"""
        response = client.get("/version")
        assert response.status_code == 200
        
        data = response.json()
        
        # Verificar campos obligatorios
        assert "version" in data
        assert "python_version" in data
        assert "fastapi_version" in data
        
        # Verificar valores
        assert data["version"] == "1.0.0"
        assert isinstance(data["python_version"], str)
        assert isinstance(data["fastapi_version"], str)
    
    def test_root_endpoint(self):
        """Prueba el endpoint raíz"""
        response = client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        
        # Verificar campos básicos
        assert "nombre" in data
        assert "descripcion" in data
        assert "version" in data
        assert "documentacion" in data
        assert "estado" in data
        
        # Verificar valores
        assert data["nombre"] == "Street Watch API"
        assert data["version"] == "1.0.0"
        assert data["documentacion"] == "/docs"
        assert data["estado"] == "/salud"
    
    def test_documentacion_redirect(self):
        """Prueba redirección a documentación"""
        response = client.get("/documentacion")
        assert response.status_code == 307  # Redirect temporal
        
        # Verificar que redirige a /docs
        assert response.headers["location"] == "/docs"
    
    def test_docs_disponible(self):
        """Prueba que la documentación Swagger esté disponible"""
        response = client.get("/docs")
        assert response.status_code == 200
        
        # Verificar que contenga HTML de Swagger
        assert "swagger" in response.text.lower()
    
    def test_redoc_disponible(self):
        """Prueba que la documentación ReDoc esté disponible"""
        response = client.get("/redoc")
        assert response.status_code == 200
        
        # Verificar que contenga HTML de ReDoc
        assert "redoc" in response.text.lower()

class TestEstadoServicios:
    """Pruebas de endpoints de estado de servicios"""
    
    def test_estado_modelo(self):
        """Prueba endpoint de estado del modelo"""
        response = client.get("/estado/modelo")
        assert response.status_code == 200
        
        data = response.json()
        
        # Verificar campos esperados
        assert "modelo_cargado" in data
        assert "ruta_modelo" in data
        assert "archivos_existentes" in data
        
        # Verificar tipos
        assert isinstance(data["modelo_cargado"], bool)
        assert isinstance(data["archivos_existentes"], dict)
    
    def test_estado_asesor(self):
        """Prueba endpoint de estado del asesor"""
        response = client.get("/estado/asesor")
        assert response.status_code == 200
        
        data = response.json()
        
        # Verificar campos esperados
        assert "openai_configurado" in data
        assert "openai_disponible" in data
        assert "servicio_busqueda" in data
        assert "servicio_embeddings" in data
        assert "servicio_pdf" in data
        
        # Verificar tipos
        assert isinstance(data["openai_configurado"], bool)
        assert isinstance(data["openai_disponible"], bool)
    
    def test_estado_embeddings(self):
        """Prueba endpoint de estado de embeddings"""
        response = client.get("/estado/embeddings")
        assert response.status_code == 200
        
        data = response.json()
        
        # Verificar campos esperados
        assert "openai_configurado" in data
        assert "indice_cargado" in data
        assert "documentos_indexados" in data
        assert "ruta_almacen" in data
        
        # Verificar tipos
        assert isinstance(data["documentos_indexados"], int)
        assert isinstance(data["indice_cargado"], bool)
    
    def test_estado_conocimiento(self):
        """Prueba endpoint de estado de conocimiento"""
        response = client.get("/estado/conocimiento")
        assert response.status_code == 200
        
        data = response.json()
        
        # Verificar campos esperados
        assert "documentos_cargados" in data
        assert "fuentes_disponibles" in data
        assert "secciones_disponibles" in data
        assert "ruta_conocimiento" in data
        
        # Verificar tipos
        assert isinstance(data["documentos_cargados"], int)
        assert isinstance(data["fuentes_disponibles"], int)
        assert isinstance(data["secciones_disponibles"], int)
    
    def test_estado_pdf(self):
        """Prueba endpoint de estado de PDF"""
        response = client.get("/estado/pdf")
        assert response.status_code == 200
        
        data = response.json()
        
        # Verificar campos esperados
        assert "carpeta_pdf" in data
        assert "carpeta_existe" in data
        assert "total_pdfs" in data
        
        # Verificar tipos
        assert isinstance(data["carpeta_existe"], bool)
        assert isinstance(data["total_pdfs"], int)

class TestMetricas:
    """Pruebas de endpoints de métricas"""
    
    def test_obtener_metricas(self):
        """Prueba obtener métricas de uso"""
        response = client.get("/metricas")
        assert response.status_code == 200
        
        data = response.json()
        
        # Verificar campos básicos
        assert "solicitudes_totales" in data
        assert "solicitudes_exitosas" in data
        assert "solicitudes_error" in data
        assert "tiempo_promedio_respuesta" in data
        
        # Verificar tipos
        assert isinstance(data["solicitudes_totales"], int)
        assert isinstance(data["solicitudes_exitosas"], int)
        assert isinstance(data["solicitudes_error"], int)
        assert isinstance(data["tiempo_promedio_respuesta"], float)
    
    def test_reiniciar_metricas(self):
        """Prueba reiniciar métricas"""
        response = client.post("/metricas/reiniciar")
        assert response.status_code == 200
        
        data = response.json()
        assert "mensaje" in data
        assert data["mensaje"] == "Métricas reiniciadas exitosamente"

class TestManejoErrores:
    """Pruebas de manejo de errores"""
    
    def test_endpoint_no_existente(self):
        """Prueba endpoint que no existe"""
        response = client.get("/endpoint_no_existente")
        assert response.status_code == 404
    
    def test_metodo_no_permitido(self):
        """Prueba método HTTP no permitido"""
        response = client.delete("/salud")
        assert response.status_code == 405

if __name__ == "__main__":
    pytest.main([__file__, "-v"])