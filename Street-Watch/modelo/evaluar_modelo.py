#!/usr/bin/env python3
"""
Evaluación del Modelo de Riesgo Vial - Street Watch

Este script evalúa el rendimiento del modelo entrenado y genera reportes detallados.
"""

import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.metrics import (
    roc_auc_score, average_precision_score, brier_score_loss,
    classification_report, confusion_matrix, precision_recall_curve,
    roc_curve
)
import matplotlib.pyplot as plt
import seaborn as sns
import pickle
import json
import os
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

class EvaluadorModelo:
    """Clase para evaluar el modelo de riesgo vial"""
    
    def __init__(self):
        self.modelo = None
        self.preprocesador = None
        self.caracteristicas_info = None
        self.metricas = {}
    
    def cargar_artefactos(self):
        """Cargar modelo y artefactos necesarios"""
        print("📦 Cargando artefactos del modelo...")
        
        # Cargar modelo
        if os.path.exists('../modelo/objetos/modelo_riesgo.pkl'):
            with open('../modelo/objetos/modelo_riesgo.pkl', 'rb') as f:
                self.modelo = pickle.load(f)
        else:
            raise FileNotFoundError("No se encuentra el modelo entrenado. Ejecuta primero entrenar_modelo.py")
        
        # Cargar preprocesador
        with open('../modelo/objetos/transformador_atributos.pkl', 'rb') as f:
            self.preprocesador = pickle.load(f)
        
        # Cargar información de características
        with open('../modelo/objetos/caracteristicas.pkl', 'rb') as f:
            self.caracteristicas_info = pickle.load(f)
        
        print("✅ Artefactos cargados exitosamente")
    
    def cargar_datos_prueba(self):
        """Cargar datos de prueba"""
        print("📊 Cargando datos de prueba...")
        
        if not os.path.exists('../datos/procesados/test.csv'):
            raise FileNotFoundError("No se encuentran los datos de prueba procesados")
        
        df_test = pd.read_csv('../datos/procesados/test.csv')
        print(f"✅ Datos de prueba cargados: {df_test.shape}")
        
        return df_test
    
    def preparar_datos_evaluacion(self, df_test):
        """Preparar datos para evaluación"""
        caracteristicas = (
            self.caracteristicas_info['numericas'] + 
            self.caracteristicas_info['categoricas']
        )
        
        X_test = df_test[caracteristicas]
        y_test = df_test[self.caracteristicas_info['objetivo']]
        
        # Preprocesar datos
        X_test_processed = self.preprocesador.transform(X_test)
        
        return X_test_processed, y_test, X_test
    
    def calcular_metricas_base(self, y_true, y_pred):
        """Calcular métricas básicas"""
        metricas = {
            'auc': roc_auc_score(y_true, y_pred),
            'auprc': average_precision_score(y_true, y_pred),
            'brier': brier_score_loss(y_true, y_pred)
        }
        
        return metricas
    
    def analizar_umbrales(self, y_true, y_pred):
        """Analizar diferentes umbrales de decisión"""
        umbrales = np.arange(0.1, 0.9, 0.1)
        resultados_umbrales = []
        
        for umbral in umbrales:
            y_pred_binario = (y_pred >= umbral).astype(int)
            
            # Calcular métricas por umbral
            tp = ((y_pred_binario == 1) & (y_true == 1)).sum()
            fp = ((y_pred_binario == 1) & (y_true == 0)).sum()
            fn = ((y_pred_binario == 0) & (y_true == 1)).sum()
            tn = ((y_pred_binario == 0) & (y_true == 0)).sum()
            
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0
            f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
            specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
            
            resultados_umbrales.append({
                'umbral': umbral,
                'precision': precision,
                'recall': recall,
                'f1': f1,
                'specificity': specificity,
                'tp': tp,
                'fp': fp,
                'fn': fn,
                'tn': tn
            })
        
        return pd.DataFrame(resultados_umbrales)
    
    def graficar_curvas_rendimiento(self, y_true, y_pred):
        """Graficar curvas ROC y Precision-Recall"""
        fig, axes = plt.subplots(1, 2, figsize=(15, 6))
        
        # Curva ROC
        fpr, tpr, _ = roc_curve(y_true, y_pred)
        auc_score = roc_auc_score(y_true, y_pred)
        
        axes[0].plot(fpr, tpr, linewidth=2, label=f'Modelo (AUC = {auc_score:.3f})')
        axes[0].plot([0, 1], [0, 1], '--', color='gray', label='Clasificador aleatorio')
        axes[0].set_xlabel('Tasa de Falsos Positivos')
        axes[0].set_ylabel('Tasa de Verdaderos Positivos')
        axes[0].set_title('Curva ROC')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)
        
        # Curva Precision-Recall
        precision, recall, _ = precision_recall_curve(y_true, y_pred)
        auprc_score = average_precision_score(y_true, y_pred)
        
        axes[1].plot(recall, precision, linewidth=2, label=f'Modelo (AUPRC = {auprc_score:.3f})')
        axes[1].set_xlabel('Recall')
        axes[1].set_ylabel('Precision')
        axes[1].set_title('Curva Precision-Recall')
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('../modelo/objetos/curvas_rendimiento.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def graficar_matriz_confusion(self, y_true, y_pred, umbral=0.5):
        """Graficar matriz de confusión"""
        y_pred_binario = (y_pred >= umbral).astype(int)
        cm = confusion_matrix(y_true, y_pred_binario)
        
        plt.figure(figsize=(8, 6))
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                   xticklabels=['Leve', 'Grave'],
                   yticklabels=['Leve', 'Grave'])
        plt.title(f'Matriz de Confusión (Umbral = {umbral})')
        plt.xlabel('Predicho')
        plt.ylabel('Real')
        plt.tight_layout()
        plt.savefig('../modelo/objetos/matriz_confusion.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def graficar_distribucion_predicciones(self, y_true, y_pred):
        """Graficar distribución de predicciones"""
        plt.figure(figsize=(12, 6))
        
        # Separar predicciones por clase real
        pred_leves = y_pred[y_true == 0]
        pred_graves = y_pred[y_true == 1]
        
        plt.hist(pred_leves, bins=30, alpha=0.7, label='Leves', density=True)
        plt.hist(pred_graves, bins=30, alpha=0.7, label='Graves', density=True)
        
        plt.xlabel('Probabilidad Predicha')
        plt.ylabel('Densidad')
        plt.title('Distribución de Predicciones por Clase Real')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig('../modelo/objetos/distribucion_predicciones.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def generar_reporte_clasificacion(self, y_true, y_pred, umbral=0.5):
        """Generar reporte de clasificación detallado"""
        y_pred_binario = (y_pred >= umbral).astype(int)
        
        reporte = classification_report(y_true, y_pred_binario, 
                                      target_names=['Leve', 'Grave'],
                                      output_dict=True)
        
        return reporte
    
    def evaluar_calibracion(self, y_true, y_pred, n_bins=10):
        """Evaluar calibración del modelo"""
        from sklearn.calibration import calibration_curve
        
        fraccion_positivos, prob_predichas = calibration_curve(y_true, y_pred, n_bins=n_bins)
        
        plt.figure(figsize=(10, 6))
        plt.plot(prob_predichas, fraccion_positivos, 's-', 
                label='Modelo', linewidth=2, markersize=8)
        plt.plot([0, 1], [0, 1], '--', label='Perfectamente calibrado', color='gray')
        plt.xlabel('Probabilidad Predicha')
        plt.ylabel('Fracción de Positivos')
        plt.title('Curva de Calibración')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig('../modelo/objetos/curva_calibracion.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        # Calcular métricas de calibración
        brier_score = brier_score_loss(y_true, y_pred)
        
        return {
            'brier_score': brier_score,
            'fraccion_positivos': fraccion_positivos.tolist(),
            'prob_predichas': prob_predichas.tolist()
        }
    
    def analizar_importancia_caracteristicas(self, X_test):
        """Analizar importancia de características"""
        # Crear DMatrix para XGBoost
        dtest = xgb.DMatrix(X_test)
        
        # Obtener importancia por ganancia
        importancia = self.modelo.get_score(importance_type='gain')
        
        # Ordenar por importancia
        importancia_ordenada = sorted(importancia.items(), key=lambda x: x[1], reverse=True)
        
        # Graficar
        caracteristicas = [item[0] for item in importancia_ordenada[:15]]
        valores = [item[1] for item in importancia_ordenada[:15]]
        
        plt.figure(figsize=(12, 8))
        plt.barh(range(len(caracteristicas)), valores)
        plt.yticks(range(len(caracteristicas)), caracteristicas)
        plt.xlabel('Importancia (Gain)')
        plt.title('Top 15 Características Más Importantes')
        plt.gca().invert_yaxis()
        plt.tight_layout()
        plt.savefig('../modelo/objetos/importancia_caracteristicas.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        return importancia_ordenada
    
    def generar_reporte_completo(self, df_test, X_test_processed, y_test, y_pred):
        """Generar reporte completo de evaluación"""
        print("📋 Generando reporte completo de evaluación...")
        
        # Métricas base
        metricas_base = self.calcular_metricas_base(y_test, y_pred)
        
        # Análisis de umbrales
        df_umbrales = self.analizar_umbrales(y_test, y_pred)
        mejor_umbral = df_umbrales.loc[df_umbrales['f1'].idxmax()]
        
        # Reporte de clasificación
        reporte_clasificacion = self.generar_reporte_clasificacion(y_test, y_pred, mejor_umbral['umbral'])
        
        # Calibración
        calibracion = self.evaluar_calibracion(y_test, y_pred)
        
        # Importancia de características
        importancia = self.analizar_importancia_caracteristicas(X_test_processed)
        
        # Compilar reporte completo
        reporte_completo = {
            'fecha_evaluacion': datetime.now().isoformat(),
            'datos_prueba': {
                'total_registros': len(df_test),
                'positivos': y_test.sum(),
                'negativos': len(y_test) - y_test.sum(),
                'tasa_positivos': y_test.mean()
            },
            'metricas_principales': metricas_base,
            'mejor_umbral': {
                'valor': mejor_umbral['umbral'],
                'precision': mejor_umbral['precision'],
                'recall': mejor_umbral['recall'],
                'f1': mejor_umbral['f1'],
                'specificity': mejor_umbral['specificity']
            },
            'reporte_clasificacion': reporte_clasificacion,
            'calibracion': calibracion,
            'top_caracteristicas': importancia[:10],
            'analisis_umbrales': df_umbrales.to_dict('records')
        }
        
        # Guardar reporte
        with open('../modelo/objetos/reporte_evaluacion.json', 'w') as f:
            json.dump(reporte_completo, f, indent=2)
        
        return reporte_completo
    
    def evaluar(self):
        """Método principal de evaluación"""
        print("🚀 Iniciando evaluación del modelo de riesgo vial")
        
        # Cargar artefactos y datos
        self.cargar_artefactos()
        df_test = self.cargar_datos_prueba()
        
        # Preparar datos
        X_test_processed, y_test, X_test_original = self.preparar_datos_evaluacion(df_test)
        
        # Realizar predicciones
        print("🔮 Realizando predicciones...")
        dtest = xgb.DMatrix(X_test_processed)
        y_pred = self.modelo.predict(dtest)
        
        # Generar visualizaciones
        print("📊 Generando visualizaciones...")
        self.graficar_curvas_rendimiento(y_test, y_pred)
        self.graficar_distribucion_predicciones(y_test, y_pred)
        
        # Generar reporte completo
        reporte = self.generar_reporte_completo(df_test, X_test_processed, y_test, y_pred)
        
        # Mostrar resumen
        print("\n" + "="*60)
        print("📋 RESUMEN DE EVALUACIÓN")
        print("="*60)
        print(f"📊 Registros evaluados: {len(df_test)}")
        print(f"🎯 Tasa de positivos: {y_test.mean():.3f}")
        print(f"📈 AUC: {reporte['metricas_principales']['auc']:.4f}")
        print(f"📈 AUPRC: {reporte['metricas_principales']['auprc']:.4f}")
        print(f"📈 Brier Score: {reporte['metricas_principales']['brier']:.4f}")
        print(f"🎯 Mejor umbral: {reporte['mejor_umbral']['valor']:.2f}")
        print(f"🎯 F1 en mejor umbral: {reporte['mejor_umbral']['f1']:.3f}")
        print(f"🎯 Precision en mejor umbral: {reporte['mejor_umbral']['precision']:.3f}")
        print(f"🎯 Recall en mejor umbral: {reporte['mejor_umbral']['recall']:.3f}")
        
        print("\n🏆 Top 5 características más importantes:")
        for i, (caracteristica, importancia) in enumerate(reporte['top_caracteristicas'][:5]):
            print(f"   {i+1}. {caracteristica}: {importancia:.4f}")
        
        print(f"\n📁 Reporte completo guardado en: ../modelo/objetos/reporte_evaluacion.json")
        print(f"📁 Visualizaciones guardadas en: ../modelo/objetos/")
        
        return reporte

def main():
    """Función principal"""
    try:
        evaluador = EvaluadorModelo()
        reporte = evaluador.evaluar()
        
        print("\n✅ Evaluación completada exitosamente!")
        print("📊 Revisa los archivos generados en ../modelo/objetos/")
        
    except Exception as e:
        print(f"❌ Error durante la evaluación: {str(e)}")
        print("💡 Asegúrate de haber ejecutado primero entrenar_modelo.py")

if __name__ == "__main__":
    main()