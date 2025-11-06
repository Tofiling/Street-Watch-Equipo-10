import React from 'react';
import { View, Text, StyleSheet, ScrollView } from 'react-native';
import { RouteProp } from '@react-navigation/native';

type DetalleCeldaRouteProp = RouteProp<
  { DetalleCelda: { celdaId: string; puntaje: number; factores: any[] } },
  'DetalleCelda'
>;

export default function DetalleCelda({ route }: { route: DetalleCeldaRouteProp }) {
  const { celdaId, puntaje, factores } = route.params;

  const obtenerColorRiesgo = () => {
    if (puntaje > 0.7) return '#DC2626';
    if (puntaje > 0.3) return '#F59E0B';
    return '#10B981';
  };

  const obtenerNivelRiesgo = () => {
    if (puntaje > 0.7) return 'ALTO';
    if (puntaje > 0.3) return 'MODERADO';
    return 'BAJO';
  };

  return (
    <ScrollView style={styles.container}>
      <View style={styles.content}>
        
        {/* Header con información principal */}
        <View style={[styles.headerCard, { borderLeftColor: obtenerColorRiesgo() }]}>
          <Text style={styles.celdaId}>Celda: {celdaId}</Text>
          <Text style={[styles.nivelRiesgo, { color: obtenerColorRiesgo() }]}>
            {obtenerNivelRiesgo()} RIESGO
          </Text>
          <Text style={styles.puntaje}>
            Puntaje: {(puntaje * 100).toFixed(1)}%
          </Text>
        </View>

        {/* Información detallada */}
        <View style={styles.infoCard}>
          <Text style={styles.infoTitle}>Información de la Ubicación</Text>
          
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Identificador:</Text>
            <Text style={styles.infoValue}>{celdaId}</Text>
          </View>
          
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Nivel de Riesgo:</Text>
            <Text style={[styles.infoValue, { color: obtenerColorRiesgo() }]}>
              {obtenerNivelRiesgo()}
            </Text>
          </View>
          
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Puntaje de Riesgo:</Text>
            <Text style={styles.infoValue}>{(puntaje * 100).toFixed(1)}%</Text>
          </View>
          
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Última Actualización:</Text>
            <Text style={styles.infoValue}>
              {new Date().toLocaleString()}
            </Text>
          </View>
        </View>

        {/* Factores contribuyentes */}
        <View style={styles.factoresCard}>
          <Text style={styles.factoresTitle}>Factores Contribuyentes</Text>
          
          {factores && factores.length > 0 ? (
            factores.map((factor, index) => (
              <View key={index} style={styles.factorItem}>
                <View style={styles.factorHeader}>
                  <Text style={styles.factorCaracteristica}>
                    {factor.caracteristica}
                  </Text>
                  <Text style={styles.factorImportancia}>
                    {(factor.importancia * 100).toFixed(0)}%
                  </Text>
                </View>
                <Text style={styles.factorExplicacion}>
                  {factor.explicacion}
                </Text>
                <View style={styles.factorValor}>
                  <Text style={styles.factorValorLabel}>
                    Valor: {factor.valor?.toFixed(2) || 'N/A'}
                  </Text>
                </View>
              </View>
            ))
          ) : (
            <Text style={styles.noFactores}>
              No hay factores detallados disponibles para esta ubicación.
            </Text>
          )}
        </View>

        {/* Recomendaciones generales */}
        <View style={styles.recomendacionesCard}>
          <Text style={styles.recomendacionesTitle}>Recomendaciones Generales</Text>
          
          {puntaje > 0.7 ? (
            <View>
              <Text style={styles.recomendacionItem}>
                • Extrema precaución al transitar por esta zona
              </Text>
              <Text style={styles.recomendacionItem}>
                • Reducir velocidad significativamente
              </Text>
              <Text style={styles.recomendacionItem}>
                • Considerar rutas alternativas si es posible
              </Text>
              <Text style={styles.recomendacionItem}>
                • Mayor atención a condiciones del camino
              </Text>
            </View>
          ) : puntaje > 0.3 ? (
            <View>
              <Text style={styles.recomendacionItem}>
                • Mantener velocidad prudente
              </Text>
              <Text style={styles.recomendacionItem}>
                • Estar atento a señalización
              </Text>
              <Text style={styles.recomendacionItem}>
                • Condiciones normales de conducción
              </Text>
            </View>
          ) : (
            <View>
              <Text style={styles.recomendacionItem}>
                • Condiciones seguras para transitar
              </Text>
              <Text style={styles.recomendacionItem}>
                • Mantener normas de tránsito habituales
              </Text>
              <Text style={styles.recomendacionItem}>
                • Zona considerada de bajo riesgo
              </Text>
            </View>
          )}
        </View>

        {/* Información técnica */}
        <View style={styles.tecnicaCard}>
          <Text style={styles.tecnicaTitle}>Información Técnica</Text>
          
          <View style={styles.tecnicaRow}>
            <Text style={styles.tecnicaLabel}>Sistema:</Text>
            <Text style={styles.tecnicaValue}>Street Watch v1.0</Text>
          </View>
          
          <View style={styles.tecnicaRow}>
            <Text style={styles.tecnicaLabel}>Modelo:</Text>
            <Text style={styles.tecnicaValue}>XGBoost Risk Prediction</Text>
          </View>
          
          <View style={styles.tecnicaRow}>
            <Text style={styles.tecnicaLabel}>Precisión:</Text>
            <Text style={styles.tecnicaValue}>95% (aproximada)</Text>
          </View>
          
          <View style={styles.tecnicaRow}>
            <Text style={styles.tecnicaLabel}>Fuente de datos:</Text>
            <Text style={styles.tecnicaValue}>Siniestros históricos</Text>
          </View>
        </View>

      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F9FAFB',
  },
  content: {
    padding: 20,
  },
  headerCard: {
    backgroundColor: '#FFFFFF',
    padding: 20,
    borderRadius: 15,
    marginBottom: 20,
    borderLeftWidth: 5,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 3.84,
    elevation: 5,
  },
  celdaId: {
    fontSize: 16,
    color: '#6B7280',
    marginBottom: 5,
  },
  nivelRiesgo: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 5,
  },
  puntaje: {
    fontSize: 18,
    color: '#374151',
    fontWeight: '500',
  },
  infoCard: {
    backgroundColor: '#FFFFFF',
    padding: 20,
    borderRadius: 15,
    marginBottom: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 3.84,
    elevation: 5,
  },
  infoTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 15,
  },
  infoRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
    paddingBottom: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#F3F4F6',
  },
  infoLabel: {
    fontSize: 16,
    color: '#4B5563',
    fontWeight: '500',
  },
  infoValue: {
    fontSize: 16,
    color: '#1F2937',
    fontWeight: '600',
  },
  factoresCard: {
    backgroundColor: '#FFFFFF',
    padding: 20,
    borderRadius: 15,
    marginBottom: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 3.84,
    elevation: 5,
  },
  factoresTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 15,
  },
  factorItem: {
    backgroundColor: '#F9FAFB',
    padding: 15,
    borderRadius: 10,
    marginBottom: 10,
    borderLeftWidth: 3,
    borderLeftColor: '#4F46E5',
  },
  factorHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  factorCaracteristica: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#1F2937',
    flex: 1,
  },
  factorImportancia: {
    fontSize: 14,
    color: '#4F46E5',
    fontWeight: '600',
    backgroundColor: '#EEF2FF',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
  },
  factorExplicacion: {
    fontSize: 14,
    color: '#6B7280',
    lineHeight: 20,
    marginBottom: 8,
  },
  factorValor: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
  },
  factorValorLabel: {
    fontSize: 12,
    color: '#9CA3AF',
    fontStyle: 'italic',
  },
  noFactores: {
    fontSize: 14,
    color: '#9CA3AF',
    textAlign: 'center',
    fontStyle: 'italic',
    padding: 20,
  },
  recomendacionesCard: {
    backgroundColor: '#FFFFFF',
    padding: 20,
    borderRadius: 15,
    marginBottom: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 3.84,
    elevation: 5,
  },
  recomendacionesTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 15,
  },
  recomendacionItem: {
    fontSize: 14,
    color: '#4B5563',
    lineHeight: 22,
    marginBottom: 8,
    paddingLeft: 10,
  },
  tecnicaCard: {
    backgroundColor: '#FFFFFF',
    padding: 20,
    borderRadius: 15,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 3.84,
    elevation: 5,
  },
  tecnicaTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 15,
  },
  tecnicaRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 10,
  },
  tecnicaLabel: {
    fontSize: 14,
    color: '#6B7280',
  },
  tecnicaValue: {
    fontSize: 14,
    color: '#374151',
    fontWeight: '500',
  },
});