.PHONY: instalar probar entrenar iniciar_api construir_indices pdf_demo docker_iniciar docker_detener limpiar

instalar:
	pip install -r requisitos.txt
	cd aplicacion_movil && npm install

probar:
	python -m pytest api/pruebas/ -v

entrenar:
	python modelo/entrenar_modelo.py

iniciar_api:
	uvicorn api.main:app --host 0.0.0.0 --port ${PUERTO_API:-8000} --reload

construir_indices:
	curl -X POST http://localhost:${PUERTO_API:-8000}/construir_indices

pdf_demo:
	curl -X POST http://localhost:${PUERTO_API:-8000}/asesor \
		-H "Content-Type: application/json" \
		-d '{"puntaje_riesgo": 0.75, "contexto": "Comuna Santiago, Ruta Central", "restricciones": {"presupuesto_maximo": 1000000, "plazo_meses": 6}}'

docker_iniciar:
	docker compose up -d --build

docker_detener:
	docker compose down

limpiar:
	docker compose down -v
	rm -rf api/almacen_vectores.faiss
	rm -rf api/pdf/*.pdf
	rm -rf modelo/objetos/*.pkl
	rm -rf datos/procesados/*