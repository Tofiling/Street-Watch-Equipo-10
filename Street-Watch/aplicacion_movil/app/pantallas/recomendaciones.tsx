import React, { useState, useEffect } from 'react';
import { 
  View, 
  Text, 
  StyleSheet, 
  ScrollView, 
  TouchableOpacity, 
  Alert,
  ActivityIndicator 
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { RouteProp } from '@react-navigation/native';
import { clienteApi } from '../servicios/cliente_api';

type RecomendacionesRouteProp = RouteProp<
  { Recomendaciones: { puntajeRiesgo: number; ubicacion: any } },
  'Recomendaciones'
>;

export default function Recomendaciones({ route }: { route: RecomendacionesRouteProp }) {
  const { puntajeRiesgo, ubicacion } = route.params;
  
  const [planAccion, setPlanAccion] = useState<any>(null);
  const [medidas, setMedidas] = useState<any[]>([]);
  const [citas, setCitas] = useState<any[]>([]);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    obtenerRecomendaciones();
  }, []);

  const obtenerRecomendaciones = async () => {
    setCargando(true);
    setError(null);
    
    try {
      const datosAsesor = {
        puntaje_riesgo: puntajeRiesgo,
        contexto: `Análisis de riesgo vial en ${ubicacion.comuna}, ${ubicacion.ruta}. Período de análisis: últimos ${ubicacion.ventanaDias} días del mes de ${obtenerNombreMes(ubicacion.mes)}.`,
        restricciones: {
          presupuesto_maximo: 5000000,
          plazo_meses: 6,
          prioridad: 'impacto'
        }
      };

      const respuesta = await clienteApi.post('/asesor', datosAsesor);
      const datos = respuesta.data;

      setPlanAccion(datos.plan);
      setMedidas(datos.medidas || []);
      setCitas(datos.citas || []);

    } catch (error: any) {
      console.error('Error obteniendo recomendaciones:', error);
      setError('No se pudieron obtener las recomendaciones. Por favor, intente nuevamente.');
    } finally {
      setCargando(false);
    }
  };

  const obtenerNombreMes = (mes: number): string => {
    const meses = [
      'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
      'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
    ];
    return meses[mes - 1] || 'Desconocido';
  };

  const obtenerColorPrioridad = () => {
    if (puntajeRiesgo > 0.7) return ['#DC2626', '#B91C1C'];
    if (puntajeRiesgo > 0.3) return ['#F59E0B', '#D97706'];
    return ['#10B981', '#059669'];
  };

  const obtenerTextoPrioridad = () => {
    if (puntajeRiesgo > 0.7) return 'ALTA PRIORIDAD';
    if (puntajeRiesgo > 0.3) return 'PRIORIDAD MEDIA';
    return 'PRIORIDAD BAJA';
  };

  const obtenerColorImpacto = (impacto: string) => {
    switch (impacto?.toLowerCase()) {
      case 'alto': return '#DC2626';
      case 'medio': return '#F59E0B';
      case 'bajo': return '#10B981';
      default: return '#6B7280';
    }
  };

  const obtenerColorPlazo = (plazo: string) => {
    switch (plazo?.toLowerCase()) {
      case 'corto': return '#10B981';
      case 'medio': return '#F59E0B';
      case 'largo': return '#8B5CF6';
      default: return '#6B7280';
    }
  };

  const obtenerColorCosto = (costo: string) => {
    switch (costo?.toLowerCase()) {
      case 'alto': return '#DC2626';
      case 'medio': return '#F59E0B';
      case 'bajo': return '#10B981';
      default: return '#6B7280';
    }
  };

  if (cargando) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#4F46E5" />
        <Text style={styles.loadingText}>Generando recomendaciones...</Text>
      </View>
    );
  }

  if (error) {
    return (
      <View style={styles.errorContainer}>
        <Text style={styles.errorTitle}>Error</Text>
        <Text style={styles.errorText}>{error}</Text>
        <TouchableOpacity 
          style={styles.reintentarButton}
          onPress={obtenerRecomendaciones}
        >
          <Text style={styles.reintentarButtonText}>Reintentar</Text>
        </TouchableOpacity>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container}>
      <View style={styles.content}>
        
        {/* Header con información del riesgo */}
        <LinearGradient
          colors={obtenerColorPrioridad()}
          style={styles.header}
        >
          <Text style={styles.headerTitle}>Plan de Acción</Text>
          <Text style={styles.headerSubtitle}>{obtenerTextoPrioridad()}</Text>
          <Text style={styles.headerPuntaje}>
            Riesgo: {(puntajeRiesgo * 100).toFixed(1)}%
          </Text>
        </LinearGradient>

        {/* Resumen del plan */}
        {planAccion && (
          <View style={styles.planCard}>
            <Text style={styles.planTitle}>Resumen Ejecutivo</Text>
            <Text style={styles.planResumen}>{planAccion.resumen_ejecutivo}</Text>
            
            <View style={styles.planInfo}>
              <View style={styles.planInfoItem}>
                <Text style={styles.planInfoLabel}>Nivel de Riesgo:</Text>
                <Text style={[styles.planInfoValue, { color: obtenerColorPrioridad()[0] }]}>
                  {planAccion.nivel_riesgo?.toUpperCase()}
                </Text>
              </View>
              
              <View style={styles.planInfoItem}>
                <Text style={styles.planInfoLabel}>Prioridad:</Text>
                <Text style={[styles.planInfoValue, { color: obtenerColorPrioridad()[0] }]}>
                  {planAccion.prioridad?.toUpperCase()}
                </Text>
              </View>
            </View>
          </View>
        )}

        {/* Medidas sugeridas */}
        <View style={styles.medidasCard}>
          <Text style={styles.medidasTitle}>
            Medidas Sugeridas ({medidas.length})
          </Text>
          
          {medidas.length > 0 ? (
            medidas.map((medida, index) => (
              <View key={index} style={styles.medidaItem}>
                <View style={styles.medidaHeader}>
                  <Text style={styles.medidaTipo}>{medida.tipo}</Text>
                  <View style={styles.medidaBadges}>
                    <View style={[styles.badge, { backgroundColor: obtenerColorImpacto(medida.impacto) }]}>
                      <Text style={styles.badgeText}>{medida.impacto}</Text>
                    </View>
                    <View style={[styles.badge, { backgroundColor: obtenerColorPlazo(medida.plazo) }]}>
                      <Text style={styles.badgeText}>{medida.plazo}</Text>
                    </View>
                  </View>
                </View>
                
                <Text style={styles.medidaDescripcion}>{medida.descripcion}</Text>
                
                <View style={styles.medidaDetalles}>
                  <View style={styles.medidaDetalle}>
                    <Text style={styles.medidaDetalleLabel}>Costo:</Text>
                    <Text style={[styles.medidaDetalleValue, { color: obtenerColorCosto(medida.costo_estimado) }]}>
                      {medida.costo_estimado}
                    </Text>
                  </View>
                  
                  <View style={styles.medidaDetalle}>
                    <Text style={styles.medidaDetalleLabel}>Responsable:</Text>
                    <Text style={styles.medidaDetalleValue}>{medida.responsable}</Text>
                  </View>
                </View>
              </View>
            ))
          ) : (
            <Text style={styles.noMedidas}>No hay medidas disponibles</Text>
          )}
        </View>

        {/* Fuentes y referencias */}
        {citas.length > 0 && (
          <View style={styles.citasCard}>
            <Text style={styles.citasTitle}>
              Fuentes y Referencias ({citas.length})
            </Text>
            
            {citas.map((cita, index) => (
              <View key={index} style={styles.citaItem}>
                <View style={styles.citaHeader}>
                  <Text style={styles.citaFuente}>{cita.fuente}</Text>
                  <Text style={styles.citaSeccion}>{cita.seccion}</Text>
                </View>
                <Text style={styles.citaTexto}>{cita.texto_relevante}</Text>
              </View>
            ))}
          </View>
        )}

        {/* Información de contexto */}
        <View style={styles.contextoCard}>
          <Text style={styles.contextoTitle}>Contexto del Análisis</Text>
          
          <View style={styles.contextoInfo}>
            <Text style={styles.contextoItem}>
              • Ubicación: {ubicacion.comuna}, {ubicacion.ruta}
            </Text>
            <Text style={styles.contextoItem}>
              • Período: Últimos {ubicacion.ventanaDias} días
            </Text>
            <Text style={styles.contextoItem}>
              • Mes: {obtenerNombreMes(ubicacion.mes)}
            </Text>
            <Text style={styles.contextoItem}>
              • Puntaje de riesgo: {(puntajeRiesgo * 100).toFixed(1)}%
            </Text>
            <Text style={styles.contextoItem}>
              • Fecha: {new Date().toLocaleDateString()}
            </Text>
          </View>
        </View>

        {/* Botón de actualización */}
        <TouchableOpacity 
          style={styles.actualizarButton}
          onPress={obtenerRecomendaciones}
        >
          <LinearGradient
            colors={['#4F46E5', '#7C3AED']}
            style={styles.actualizarButtonGradient}
          >
            <Text style={styles.actualizarButtonText}>Actualizar Recomendaciones</Text>
          </LinearGradient>
        </TouchableOpacity>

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
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#F9FAFB',
  },
  loadingText: {
    marginTop: 20,
    fontSize: 16,
    color: '#6B7280',
  },
  errorContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#F9FAFB',
    padding: 20,
  },
  errorTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#DC2626',
    marginBottom: 10,
  },
  errorText: {
    fontSize: 16,
    color: '#6B7280',
    textAlign: 'center',
    marginBottom: 20,
  },
  reintentarButton: {
    backgroundColor: '#4F46E5',
    paddingHorizontal: 20,
    paddingVertical: 10,
    borderRadius: 8,
  },
  reintentarButtonText: {
    color: '#FFFFFF',
    fontWeight: 'bold',
  },
  header: {
    padding: 25,
    borderRadius: 15,
    alignItems: 'center',
    marginBottom: 20,
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 5,
  },
  headerSubtitle: {
    fontSize: 18,
    color: '#FFFFFF',
    marginBottom: 5,
  },
  headerPuntaje: {
    fontSize: 16,
    color: '#FFFFFF',
    opacity: 0.9,
  },
  planCard: {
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
  planTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 10,
  },
  planResumen: {
    fontSize: 16,
    color: '#4B5563',
    lineHeight: 24,
    marginBottom: 15,
  },
  planInfo: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  planInfoItem: {
    flex: 1,
    alignItems: 'center',
  },
  planInfoLabel: {
    fontSize: 14,
    color: '#6B7280',
    marginBottom: 5,
  },
  planInfoValue: {
    fontSize: 16,
    fontWeight: 'bold',
  },
  medidasCard: {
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
  medidasTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 15,
  },
  medidaItem: {
    backgroundColor: '#F9FAFB',
    padding: 15,
    borderRadius: 12,
    marginBottom: 12,
    borderLeftWidth: 4,
    borderLeftColor: '#4F46E5',
  },
  medidaHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 10,
  },
  medidaTipo: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#1F2937',
    flex: 1,
  },
  medidaBadges: {
    flexDirection: 'row',
  },
  badge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
    marginLeft: 5,
  },
  badgeText: {
    fontSize: 12,
    color: '#FFFFFF',
    fontWeight: '600',
  },
  medidaDescripcion: {
    fontSize: 14,
    color: '#4B5563',
    lineHeight: 20,
    marginBottom: 10,
  },
  medidaDetalles: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  medidaDetalle: {
    flex: 1,
  },
  medidaDetalleLabel: {
    fontSize: 12,
    color: '#6B7280',
    marginBottom: 2,
  },
  medidaDetalleValue: {
    fontSize: 14,
    fontWeight: '600',
  },
  noMedidas: {
    fontSize: 14,
    color: '#9CA3AF',
    textAlign: 'center',
    fontStyle: 'italic',
    padding: 20,
  },
  citasCard: {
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
  citasTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 15,
  },
  citaItem: {
    backgroundColor: '#F9FAFB',
    padding: 15,
    borderRadius: 10,
    marginBottom: 10,
  },
  citaHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  citaFuente: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#4F46E5',
    flex: 1,
  },
  citaSeccion: {
    fontSize: 12,
    color: '#6B7280',
    fontStyle: 'italic',
  },
  citaTexto: {
    fontSize: 14,
    color: '#4B5563',
    lineHeight: 20,
  },
  contextoCard: {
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
  contextoTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 15,
  },
  contextoInfo: {
    backgroundColor: '#F9FAFB',
    padding: 15,
    borderRadius: 10,
  },
  contextoItem: {
    fontSize: 14,
    color: '#4B5563',
    marginBottom: 5,
    lineHeight: 20,
  },
  actualizarButton: {
    borderRadius: 15,
    overflow: 'hidden',
    marginBottom: 20,
  },
  actualizarButtonGradient: {
    padding: 18,
    alignItems: 'center',
  },
  actualizarButtonText: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
});