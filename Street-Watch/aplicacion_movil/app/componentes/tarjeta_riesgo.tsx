import React from 'react';
import { View, Text, StyleSheet, ScrollView } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';

interface TarjetaRiesgoProps {
  puntaje: number;
  nivel: string;
  explicacion: string;
  factores: any[];
}

export default function TarjetaRiesgo({ puntaje, nivel, explicacion, factores }: TarjetaRiesgoProps) {
  const obtenerColorRiesgo = () => {
    if (puntaje > 0.7) return ['#DC2626', '#B91C1C'];
    if (puntaje > 0.3) return ['#F59E0B', '#D97706'];
    return ['#10B981', '#059669'];
  };

  const obtenerTextoRiesgo = () => {
    if (puntaje > 0.7) return 'ALTO RIESGO';
    if (puntaje > 0.3) return 'RIESGO MODERADO';
    return 'BAJO RIESGO';
  };

  const obtenerIconoRiesgo = () => {
    if (puntaje > 0.7) return '⚠️';
    if (puntaje > 0.3) return '⚡';
    return '✅';
  };

  return (
    <View style={styles.container}>
      <LinearGradient
        colors={obtenerColorRiesgo()}
        style={styles.header}
      >
        <View style={styles.headerContent}>
          <Text style={styles.icono}>{obtenerIconoRiesgo()}</Text>
          <View style={styles.headerText}>
            <Text style={styles.nivelRiesgo}>{obtenerTextoRiesgo()}</Text>
            <Text style={styles.puntaje}>
              {(puntaje * 100).toFixed(1)}% de riesgo
            </Text>
          </View>
        </View>
      </LinearGradient>

      <View style={styles.content}>
        <View style={styles.explicacionContainer}>
          <Text style={styles.explicacionTitle}>Análisis</Text>
          <Text style={styles.explicacionText}>{explicacion}</Text>
        </View>

        {factores && factores.length > 0 && (
          <View style={styles.factoresContainer}>
            <Text style={styles.factoresTitle}>
              Factores Contribuyentes ({factores.length})
            </Text>
            
            <ScrollView 
              horizontal 
              showsHorizontalScrollIndicator={false}
              style={styles.factoresScroll}
            >
              {factores.slice(0, 5).map((factor, index) => (
                <View key={index} style={styles.factorItem}>
                  <Text style={styles.factorCaracteristica}>
                    {factor.caracteristica}
                  </Text>
                  <Text style={styles.factorValor}>
                    {(factor.importancia * 100).toFixed(0)}%
                  </Text>
                  <Text style={styles.factorExplicacion}>
                    {factor.explicacion.length > 50 
                      ? factor.explicacion.substring(0, 50) + '...'
                      : factor.explicacion
                    }
                  </Text>
                </View>
              ))}
            </ScrollView>
          </View>
        )}

        <View style={styles.footer}>
          <Text style={styles.footerText}>
            Actualizado: {new Date().toLocaleTimeString()}
          </Text>
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    backgroundColor: '#FFFFFF',
    borderRadius: 15,
    marginBottom: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.15,
    shadowRadius: 6,
    elevation: 8,
    overflow: 'hidden',
  },
  header: {
    padding: 20,
  },
  headerContent: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  icono: {
    fontSize: 32,
    marginRight: 15,
  },
  headerText: {
    flex: 1,
  },
  nivelRiesgo: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 2,
  },
  puntaje: {
    fontSize: 14,
    color: '#FFFFFF',
    opacity: 0.9,
  },
  content: {
    padding: 20,
  },
  explicacionContainer: {
    marginBottom: 20,
  },
  explicacionTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 8,
  },
  explicacionText: {
    fontSize: 14,
    color: '#4B5563',
    lineHeight: 20,
  },
  factoresContainer: {
    marginBottom: 15,
  },
  factoresTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 10,
  },
  factoresScroll: {
    flexDirection: 'row',
  },
  factorItem: {
    backgroundColor: '#F9FAFB',
    padding: 12,
    borderRadius: 10,
    marginRight: 10,
    minWidth: 140,
    borderLeftWidth: 3,
    borderLeftColor: '#4F46E5',
  },
  factorCaracteristica: {
    fontSize: 12,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 4,
  },
  factorValor: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#4F46E5',
    marginBottom: 4,
  },
  factorExplicacion: {
    fontSize: 11,
    color: '#6B7280',
    lineHeight: 14,
  },
  footer: {
    borderTopWidth: 1,
    borderTopColor: '#F3F4F6',
    paddingTop: 10,
  },
  footerText: {
    fontSize: 12,
    color: '#9CA3AF',
    textAlign: 'center',
  },
});