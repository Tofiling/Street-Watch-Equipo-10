#!/usr/bin/env python3
"""
Entrenamiento del Modelo de Riesgo Vial - Street Watch

Este script entrena un modelo XGBoost para predecir el riesgo de accidentes viales
utilizando datos históricos de siniestros.
"""

import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
import h3
from datetime import datetime, timedelta
import pickle
import json
import os
import warnings
warnings.filterwarnings('ignore')

# Configuración de semillas para reproducibilidad
np.random.seed(42)

class GeneradorDatosSinteticos:
    """Generador de datos sintéticos cuando no existen datos reales"""
    
    def __init__(self):
        self.comunas = ['Santiago', 'Providencia', 'La Reina', 'Las Condes', 'Vitacura']
        self.rutas = ['Ruta Central', 'Ruta Sur', 'Ruta Norte', 'Ruta Oriente', 'Ruta Poniente']
        self.tipos_accidente = ['Colisión', 'Atropello', 'Colisión frontal', 'Vuelco', 'Choque objeto']
        self.estados_atm = ['Despejado', 'Nublado', 'Lluvia ligera', 'Lluvia fuerte', 'Niebla']
        self.estados_cal = ['Seco', 'Húmedo', 'Mojado', 'Hielo', 'Nieve']
        self.calzadas = ['Asfalto', 'Concreto', 'Tierra', 'Adoquinado']
        
    def generar_siniestros(self, n_registros=100):
        """Generar dataset sintético de siniestros"""
        print(f"Generando {n_registros} registros sintéticos de siniestros...")
        
        # Fechas distribuidas durante 2024
        fecha_inicio = datetime(2024, 1, 1)
        fecha_fin = datetime(2024, 12, 31)
        fechas = [fecha_inicio + timedelta(days=np.random.randint(0, 366)) 
                 for _ in range(n_registros)]
        
        # Coordenadas alrededor de Santiago
        lat_centro, lon_centro = -33.4489, -70.6693
        latitudes = np.random.normal(lat_centro, 0.05, n_registros)
        longitudes = np.random.normal(lon_centro, 0.05, n_registros)
        
        # Generar datos
        datos = {
            'fecha': fechas,
            'latitud': latitudes,
            'longitud': longitudes,
            'region': ['Región Metropolitana'] * n_registros,
            'comuna': np.random.choice(self.comunas, n_registros),
            'ruta': np.random.choice(self.rutas, n_registros),
            'tipo_accidente': np.random.choice(self.tipos_accidente, n_registros),
            'estado_atm': np.random.choice(self.estados_atm, n_registros, p=[0.5, 0.2, 0.15, 0.1, 0.05]),
            'estado_cal': np.random.choice(self.estados_cal, n_registros, p=[0.6, 0.2, 0.15, 0.03, 0.02]),
            'calzada': np.random.choice(self.calzadas, n_registros, p=[0.7, 0.2, 0.05, 0.05]),
        }
        
        # Generar víctimas (correlacionado con tipo de accidente y condiciones)
        for i in range(n_registros):
            # Base de víctimas según tipo
            if datos['tipo_accidente'][i] == 'Colisión frontal':
                base_lesiones = np.random.poisson(3)
            elif datos['tipo_accidente'][i] == 'Vuelco':
                base_lesiones = np.random.poisson(2)
            else:
                base_lesiones = np.random.poisson(1)
            
            # Ajustar por condiciones adversas
            if datos['estado_atm'][i] in ['Lluvia fuerte', 'Niebla']:
                base_lesiones = max(1, base_lesiones + 1)
            
            # Distribuir severidad
            if base_lesiones == 0:
                fallecidos, graves, menos_graves, leves = 0, 0, 0, 0
            else:
                prob_fallecidos = 0.05 if datos['tipo_accidente'][i] == 'Colisión frontal' else 0.02
                fallecidos = np.random.binomial(1, prob_fallecidos)
                
                if fallecidos:
                    graves = np.random.binomial(base_lesiones - 1, 0.3)
                    menos_graves = np.random.binomial(base_lesiones - 1 - graves, 0.4)
                    leves = base_lesiones - 1 - graves - menos_graves
                else:
                    graves = np.random.binomial(base_lesiones, 0.2)
                    menos_graves = np.random.binomial(base_lesiones - graves, 0.3)
                    leves = base_lesiones - graves - menos_graves
            
            datos['fallecidos'] = datos.get('fallecidos', []) + [fallecidos]
            datos['graves'] = datos.get('graves', []) + [graves]
            datos['menos_graves'] = datos.get('menos_graves', []) + [menos_graves]
            datos['leves'] = datos.get('leves', []) + [leves]
        
        return pd.DataFrame(datos)

class IngenieriaAtributos:
    """Clase para crear características para el modelo"""
    
    def __init__(self):
        self.caracteristicas_numericas = []
        self.caracteristicas_categoricas = []
        self.preprocesador = None
        self.label_encoders = {}
    
    def crear_caracteristicas_temporales(self, df):
        """Crear características temporales"""
        df = df.copy()
        df['fecha'] = pd.to_datetime(df['fecha'])
        
        # Variables temporales básicas
        df['mes'] = df['fecha'].dt.month
        df['dia_semana'] = df['fecha'].dt.dayofweek
        df['es_fin_semana'] = df['dia_semana'].isin([5, 6]).astype(int)
        df['dia_mes'] = df['fecha'].dt.day
        df['semana_anio'] = df['fecha'].dt.isocalendar().week
        
        # Variables cíclicas
        df['mes_seno'] = np.sin(2 * np.pi * df['mes'] / 12)
        df['mes_coseno'] = np.cos(2 * np.pi * df['mes'] / 12)
        df['dia_semana_seno'] = np.sin(2 * np.pi * df['dia_semana'] / 7)
        df['dia_semana_coseno'] = np.cos(2 * np.pi * df['dia_semana'] / 7)
        
        # Estacionalidad
        df['trimestre'] = df['fecha'].dt.quarter
        df['temporada_alta'] = df['mes'].isin([12, 1]).astype(int)
        df['invierno'] = df['mes'].isin([6, 7, 8]).astype(int)
        
        return df
    
    def crear_caracteristicas_geograficas(self, df):
        """Crear características geográficas"""
        df = df.copy()
        
        # Crear celdas H3
        def crear_celda_h3(lat, lon, resolucion=7):
            try:
                return h3.geo_to_h3(lat, lon, resolucion)
            except:
                return None
        
        df['celda_h3'] = df.apply(
            lambda row: crear_celda_h3(row['latitud'], row['longitud']), axis=1
        )
        
        # Coordenadas normalizadas
        lat_min, lat_max = df['latitud'].min(), df['latitud'].max()
        lon_min, lon_max = df['longitud'].min(), df['longitud'].max()
        
        df['latitud_norm'] = (df['latitud'] - lat_min) / (lat_max - lat_min)
        df['longitud_norm'] = (df['longitud'] - lon_min) / (lon_max - lon_min)
        
        return df
    
    def crear_caracteristicas_severidad(self, df):
        """Crear características basadas en severidad"""
        df = df.copy()
        
        # Total de lesionados
        df['total_lesionados'] = (
            df['fallecidos'] + df['graves'] + 
            df['menos_graves'] + df['leves']
        )
        
        # Variable objetivo
        df['objetivo_severidad'] = (
            (df['fallecidos'] > 0) | (df['graves'] > 0)
        ).astype(int)
        
        # Características de riesgo
        df['condicion_adversa'] = df['estado_atm'].isin([
            'Lluvia ligera', 'Lluvia fuerte', 'Nieve', 'Niebla'
        ]).astype(int)
        
        df['calzada_adversa'] = df['estado_cal'].isin([
            'Mojado', 'Hielo', 'Nieve'
        ]).astype(int)
        
        df['riesgo_ambiental'] = (
            df['condicion_adversa'] | df['calzada_adversa']
        ).astype(int)
        
        return df
    
    def crear_caracteristicas_frecuencia(self, df):
        """Crear características de frecuencia"""
        df = df.copy()
        
        # Frecuencias por tipo
        freq_tipo = df['tipo_accidente'].value_counts().to_dict()
        df['freq_tipo_accidente'] = df['tipo_accidente'].map(freq_tipo)
        
        # Frecuencia de graves por tipo
        freq_graves_tipo = df[df['objetivo_severidad'] == 1]['tipo_accidente'].value_counts().to_dict()
        df['freq_graves_tipo_accidente'] = df['tipo_accidente'].map(freq_graves_tipo).fillna(0)
        
        # Tasa de gravedad por tipo
        tasa_gravedad_tipo = df.groupby('tipo_accidente')['objetivo_severidad'].mean().to_dict()
        df['tasa_gravedad_tipo'] = df['tipo_accidente'].map(tasa_gravedad_tipo)
        
        # Frecuencias por ubicación
        freq_comuna = df['comuna'].value_counts().to_dict()
        df['freq_comuna'] = df['comuna'].map(freq_comuna)
        
        tasa_gravedad_comuna = df.groupby('comuna')['objetivo_severidad'].mean().to_dict()
        df['tasa_gravedad_comuna'] = df['comuna'].map(tasa_gravedad_comuna)
        
        freq_ruta = df['ruta'].value_counts().to_dict()
        df['freq_ruta'] = df['ruta'].map(freq_ruta)
        
        tasa_gravedad_ruta = df.groupby('ruta')['objetivo_severidad'].mean().to_dict()
        df['tasa_gravedad_ruta'] = df['ruta'].map(tasa_gravedad_ruta)
        
        return df
    
    def preparar_datos(self, df):
        """Preparar datos completos para entrenamiento"""
        print("Creando características...")
        
        # Aplicar todas las transformaciones
        df = self.crear_caracteristicas_temporales(df)
        df = self.crear_caracteristicas_geograficas(df)
        df = self.crear_caracteristicas_severidad(df)
        df = self.crear_caracteristicas_frecuencia(df)
        
        # Eliminar filas con valores faltantes
        df = df.dropna()
        
        # Definir características
        self.caracteristicas_numericas = [
            'mes', 'dia_semana', 'es_fin_semana', 'trimestre', 'temporada_alta', 'invierno',
            'mes_seno', 'mes_coseno', 'dia_semana_seno', 'dia_semana_coseno',
            'latitud_norm', 'longitud_norm', 'total_lesionados',
            'condicion_adversa', 'calzada_adversa', 'riesgo_ambiental',
            'freq_tipo_accidente', 'freq_graves_tipo_accidente', 'tasa_gravedad_tipo',
            'freq_comuna', 'tasa_gravedad_comuna', 'freq_ruta', 'tasa_gravedad_ruta'
        ]
        
        self.caracteristicas_categoricas = [
            'tipo_accidente', 'estado_atm', 'estado_cal', 'calzada', 'comuna', 'ruta'
        ]
        
        # Codificar variables categóricas
        for col in self.caracteristicas_categoricas:
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col].astype(str))
            self.label_encoders[col] = le
        
        # Crear preprocesador
        self.preprocesador = ColumnTransformer(
            transformers=[
                ('num', StandardScaler(), self.caracteristicas_numericas),
                ('cat', 'passthrough', self.caracteristicas_categoricas)
            ]
        )
        
        return df

class EntrenadorModelo:
    """Clase para entrenar el modelo XGBoost"""
    
    def __init__(self):
        self.modelo = None
        self.mejores_parametros = None
        self.metricas = {}
    
    def dividir_datos_temporalmente(self, df):
        """Dividir datos temporalmente"""
        df_ordenado = df.sort_values('fecha').copy()
        
        # Divisiones temporales
        train_mask = df_ordenado['fecha'] <= '2024-10-31'
        val_mask = (df_ordenado['fecha'] > '2024-10-31') & (df_ordenado['fecha'] <= '2024-11-30')
        test_mask = df_ordenado['fecha'] > '2024-11-30'
        
        train_df = df_ordenado[train_mask]
        val_df = df_ordenado[val_mask]
        test_df = df_ordenado[test_mask]
        
        return train_df, val_df, test_df
    
    def entrenar_modelo(self, X_train, y_train, X_val, y_val):
        """Entrenar modelo XGBoost"""
        print("Entrenando modelo XGBoost...")
        
        # Crear datasets de XGBoost
        dtrain = xgb.DMatrix(X_train, label=y_train)
        dval = xgb.DMatrix(X_val, label=y_val)
        
        # Parámetros del modelo
        parametros = {
            'objective': 'binary:logistic',
            'eval_metric': 'auc',
            'eta': 0.1,
            'max_depth': 6,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'random_state': 42,
            'scale_pos_weight': (len(y_train) - y_train.sum()) / y_train.sum()
        }
        
        # Entrenamiento
        num_rounds = 100
        lista_evaluacion = [(dtrain, 'train'), (dval, 'val')]
        
        self.modelo = xgb.train(
            parametros,
            dtrain,
            num_rounds,
            evals=lista_evaluacion,
            early_stopping_rounds=10,
            verbose_eval=10
        )
        
        self.mejores_parametros = parametros
        self.mejores_parametros.update({
            'best_iteration': self.modelo.best_iteration,
            'best_score': self.modelo.best_score
        })
        
        print(f"Mejor AUC validación: {self.modelo.best_score:.4f}")
        
        return self.modelo
    
    def evaluar_modelo(self, X_test, y_test):
        """Evaluar modelo en conjunto de prueba"""
        print("Evaluando modelo...")
        
        dtest = xgb.DMatrix(X_test, label=y_test)
        y_pred = self.modelo.predict(dtest)
        
        # Calcular métricas
        auc = roc_auc_score(y_test, y_pred)
        auprc = average_precision_score(y_test, y_pred)
        brier = brier_score_loss(y_test, y_pred)
        
        self.metricas = {
            'auc': auc,
            'auprc': auprc,
            'brier': brier
        }
        
        print(f"Métricas en prueba - AUC: {auc:.4f}, AUPRC: {auprc:.4f}, Brier: {brier:.4f}")
        
        return self.metricas

def main():
    """Función principal de entrenamiento"""
    print("🚀 Iniciando entrenamiento del modelo de riesgo vial - Street Watch")
    
    # Crear directorios necesarios
    os.makedirs('../datos/brutos', exist_ok=True)
    os.makedirs('../datos/procesados', exist_ok=True)
    os.makedirs('../modelo/objetos', exist_ok=True)
    
    # 1. Cargar o generar datos
    ruta_siniestros = '../datos/brutos/siniestros_2024.csv'
    
    if not os.path.exists(ruta_siniestros):
        print("📊 Generando datos sintéticos...")
        generador = GeneradorDatosSinteticos()
        df = generador.generar_siniestros(100)
        df.to_csv(ruta_siniestros, index=False)
        print(f"✅ Datos sintéticos guardados en {ruta_siniestros}")
    else:
        print("📊 Cargando datos existentes...")
        df = pd.read_csv(ruta_siniestros)
    
    print(f"📈 Dataset cargado: {df.shape}")
    
    # 2. Ingeniería de atributos
    print("🔧 Aplicando ingeniería de atributos...")
    ingenieria = IngenieriaAtributos()
    df_procesado = ingenieria.preparar_datos(df)
    
    print(f"✅ Dataset procesado: {df_procesado.shape}")
    print(f"📊 Distribución objetivo: {df_procesado['objetivo_severidad'].mean():.3f}")
    
    # 3. División temporal
    print("📅 Dividiendo datos temporalmente...")
    entrenador = EntrenadorModelo()
    train_df, val_df, test_df = entrenador.dividir_datos_temporalmente(df_procesado)
    
    print(f"Train: {train_df.shape}, Val: {val_df.shape}, Test: {test_df.shape}")
    
    # 4. Preparar datos para entrenamiento
    caracteristicas = ingenieria.caracteristicas_numericas + ingenieria.caracteristicas_categoricas
    
    X_train = train_df[caracteristicas]
    X_val = val_df[caracteristicas]
    X_test = test_df[caracteristicas]
    
    y_train = train_df['objetivo_severidad']
    y_val = val_df['objetivo_severidad']
    y_test = test_df['objetivo_severidad']
    
    # Preprocesar datos
    X_train_processed = ingenieria.preprocesador.fit_transform(X_train)
    X_val_processed = ingenieria.preprocesador.transform(X_val)
    X_test_processed = ingenieria.preprocesador.transform(X_test)
    
    # 5. Entrenar modelo
    modelo = entrenador.entrenar_modelo(X_train_processed, y_train, X_val_processed, y_val)
    
    # 6. Evaluar modelo
    metricas = entrenador.evaluar_modelo(X_test_processed, y_test)
    
    # 7. Guardar artefactos
    print("💾 Guardando artefactos del modelo...")
    
    # Guardar modelo
    modelo.save_model('../modelo/objetos/modelo_riesgo.json')
    with open('../modelo/objetos/modelo_riesgo.pkl', 'wb') as f:
        pickle.dump(modelo, f)
    
    # Guardar preprocesador
    with open('../modelo/objetos/transformador_atributos.pkl', 'wb') as f:
        pickle.dump(ingenieria.preprocesador, f)
    
    # Guardar codificadores
    with open('../modelo/objetos/label_encoders.pkl', 'wb') as f:
        pickle.dump(ingenieria.label_encoders, f)
    
    # Guardar información de características
    with open('../modelo/objetos/caracteristicas.pkl', 'wb') as f:
        pickle.dump({
            'numericas': ingenieria.caracteristicas_numericas,
            'categoricas': ingenieria.caracteristicas_categoricas,
            'objetivo': 'objetivo_severidad'
        }, f)
    
    # Guardar métricas
    with open('../modelo/objetos/metricas.json', 'w') as f:
        json.dump(metricas, f, indent=2)
    
    # Guardar información del modelo
    info_modelo = {
        'fecha_entrenamiento': datetime.now().isoformat(),
        'parametros': entrenador.mejores_parametros,
        'metricas': metricas,
        'caracteristicas': {
            'numericas': ingenieria.caracteristicas_numericas,
            'categoricas': ingenieria.caracteristicas_categoricas
        },
        'datos': {
            'total_registros': len(df_procesado),
            'train_registros': len(train_df),
            'val_registros': len(val_df),
            'test_registros': len(test_df),
            'tasa_objetivo': df_procesado['objetivo_severidad'].mean()
        }
    }
    
    with open('../modelo/objetos/info_modelo.json', 'w') as f:
        json.dump(info_modelo, f, indent=2)
    
    # Guardar datasets procesados
    train_df.to_csv('../datos/procesados/train.csv', index=False)
    val_df.to_csv('../datos/procesados/val.csv', index=False)
    test_df.to_csv('../datos/procesados/test.csv', index=False)
    
    print("✅ Entrenamiento completado exitosamente!")
    print(f"📊 Métricas finales: AUC={metricas['auc']:.4f}, AUPRC={metricas['auprc']:.4f}, Brier={metricas['brier']:.4f}")
    print(f"🔧 Artefactos guardados en ../modelo/objetos/")
    print(f"📁 Datos procesados guardados en ../datos/procesados/")
    
    # Verificar archivos guardados
    archivos_guardados = [
        '../modelo/objetos/modelo_riesgo.pkl',
        '../modelo/objetos/transformador_atributos.pkl',
        '../modelo/objetos/metricas.json',
        '../modelo/objetos/info_modelo.json'
    ]
    
    print("\n📋 Verificación de archivos guardados:")
    for archivo in archivos_guardados:
        if os.path.exists(archivo):
            print(f"✅ {archivo}")
        else:
            print(f"❌ {archivo}")

if __name__ == "__main__":
    main()