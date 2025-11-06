import React, { useState, useEffect } from 'react';
import { 
  View, 
  Text, 
  StyleSheet, 
  TouchableOpacity, 
  Alert, 
  ActivityIndicator,
  ScrollView 
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import TarjetaRiesgo from '../componentes/tarjeta_riesgo';
import { clienteApi } from '../servicios/cliente_api';
import { validarPrediccion } from '../servicios/validaciones';

export default function MapaRiesgo({ navigation }: any) {
  const [puntajeRiesgo, setPuntajeRiesgo] = useState<number | null>(null);
  const [factores, setFactores] = useState<any[]>([]);
  const [explicacion, setExplicacion] = useState('');
  const [nivelRiesgo, setNivelRiesgo] = useState('');
  const [cargando, setCargando] = useState(false);
  const [ubicacionSeleccionada, setUbicacionSeleccionada] = useState({
    comuna: 'Santiago',
    ruta: 'Ruta Central',
    mes: new Date().getMonth() + 1,
    ventanaDias: 30
  });

  useEffect(() => {
    obtenerPrediccionRiesgo();
  }, []);

  const obtenerPrediccionRiesgo = async () => {
    setCargando(true);
    
    try {
      const datosPrediccion = {
        comuna: ubicacionSeleccionada.comuna,
        ruta: ubicacionSeleccionada.ruta,
        mes: ubicacionSeleccionada.mes,
        ventana_dias: ubicacionSeleccionada.ventanaDias
      };

      // Validar datos
      const validacion = validarPrediccion(datosPrediccion);
      if (!validacion.esValido) {
        Alert.alert('Error de Validación', validacion.error);
        return;
      }

      const respuesta = await clienteApi.post('/predecir', datosPrediccion);
      const datos = respuesta.data;

      setPuntajeRiesgo(datos.puntaje_riesgo);
      setFactores(datos.factores || []);
      setExplicacion(datos.explicacion);
      setNivelRiesgo(datos.nivel_riesgo);

    } catch (error: any) {
      console.error('Error obteniendo predicción:', error);
      Alert.alert(
        'Error',
        'No se pudo obtener la predicción de riesgo. Por favor, intente nuevamente.'
      );
    } finally {
      setCargando(false);
    }
  };

  const actualizarUbicacion = (campo: string, valor: string | number) => {
    setUbicacionSeleccionada(prev => ({
      ...prev,
      [campo]: valor
    }));
  };

  const obtenerColorRiesgo = () => {
    if (!puntajeRiesgo) return '#9CA3AF';
    
    if (puntajeRiesgo > 0.7) return '#DC2626';  // Rojo para alto riesgo
    if (puntajeRiesgo > 0.3) return '#F59E0B';  // Amarillo para medio riesgo
    return '#10B981';  // Verde para bajo riesgo
  };

  const obtenerTextoRiesgo = () => {
    if (!puntajeRiesgo) return 'Sin datos';
    
    if (puntajeRiesgo > 0.7) return 'ALTO RIESGO';
    if (puntajeRiesgo > 0.3) return 'RIESGO MODERADO';
    return 'BAJO RIESGO';
  };

  const renderizarMapaSimulado = () => {
    // Mapa simulado con cuadrícula de riesgo
    const cuadriculas = [];
    const colores = ['#10B981', '#F59E0B', '#DC2626']; // Verde, Amarillo, Rojo
    
    for (i = 0; i < 5; i++) {
      for (j = 0; j < 5; j++) {
        const color = colores[Math.floor(Math.random() * colores.length)];
        cuadriculas.push(
          <View
            key={`${i}-${j}`}
            style={[
              styles.cuadricula,
              { backgroundColor: color }
            ]}
          />
        );
      }
    }
    
    return (
      <View style={styles.mapaContainer}>
        <View style={styles.mapaGrid}>
          {cuadriculas}
        </View>
        <View style={styles.mapaLeyenda}>
          <Text style={styles.leyendaTitulo}>Leyenda de Riesgo</Text>
          <View style={styles.leyendaItem}>
            <View style={[styles.leyendaColor, { backgroundColor: '#10B981' }]} />
            <Text style={styles.leyendaTexto}>Bajo Riesgo</Text>
          </View>
          <View style={styles.leyendaItem}>
            <View style={[styles.leyendaColor, { backgroundColor: '#F59E0B' }]} />
            <Text style={styles.leyendaTexto}>Riesgo Moderado</Text>
          </View>
          <View style={styles.leyendaItem}>
            <View style={[styles.leyendaColor, { backgroundColor: '#DC2626' }]} />
            <Text style={styles.leyendaTexto}>Alto Riesgo</Text>
          </View>
        </View>
      </View>
    );
  };

  return (
    <ScrollView style={styles.container}>
      <View style={styles.content}>
        
        {/* Controles de Ubicación */}
        <View style={styles.controlesContainer}>
          <Text style={styles.controlesTitulo}>Configurar Ubicación</Text>
          
          <View style={styles.controlRow}>
            <Text style={styles.controlLabel}>Comuna:</Text>
            <TouchableOpacity 
              style={styles.controlButton}
              onPress={() => {
                Alert.alert(
                  'Seleccionar Comuna',
                  'Elija una comuna:',
                  [
                    { text: 'Santiago', onPress: () => actualizarUbicacion('comuna', 'Santiago') },
                    { text: 'Providencia', onPress: () => actualizarUbicacion('comuna', 'Providencia') },
                    { text: 'La Reina', onPress: () => actualizarUbicacion('comuna', 'La Reina') },
                    { text: 'Cancelar', style: 'cancel' }
                  ]
                );
              }}
            >
              <Text style={styles.controlButtonText}>{ubicacionSeleccionada.comuna}</Text>
            </TouchableOpacity>
          </View>

          <View style={styles.controlRow}>
            <Text style={styles.controlLabel}>Ruta:</Text>
            <TouchableOpacity 
              style={styles.controlButton}
              onPress={() => {
                Alert.alert(
                  'Seleccionar Ruta',
                  'Elija una ruta:',
                  [
                    { text: 'Ruta Central', onPress: () => actualizarUbicacion('ruta', 'Ruta Central') },
                    { text: 'Ruta Sur', onPress: () => actualizarUbicacion('ruta', 'Ruta Sur') },
                    { text: 'Ruta Norte', onPress: () => actualizarUbicacion('ruta', 'Ruta Norte') },
                    { text: 'Cancelar', style: 'cancel' }
                  ]
                );
              }}
            >
              <Text style={styles.controlButtonText}>{ubicacionSeleccionada.ruta}</Text>
            </TouchableOpacity>
          </View>

          <TouchableOpacity 
            style={styles.actualizarButton}
            onPress={obtenerPrediccionRiesgo}
            disabled={cargando}
          >
            <LinearGradient
              colors={['#4F46E5', '#7C3AED']}
              style={styles.actualizarButtonGradient}
            >
              {cargando ? (
                <ActivityIndicator color="#FFFFFF" />
              ) : (
                <Text style={styles.actualizarButtonText}>Actualizar Predicción</Text>
              )}
            </LinearGradient>
          </TouchableOpacity>
        </View>

        {/* Mapa de Riesgo */}
        <View style={styles.mapaSection}>
          <Text style={styles.sectionTitle}>Mapa de Riesgo Vial</Text>
          {renderizarMapaSimulado()}
        </View>

        {/* Tarjeta de Riesgo */}
        {puntajeRiesgo !== null && (
          <TarjetaRiesgo
            puntaje={puntajeRiesgo}
            nivel={nivelRiesgo}
            explicacion={explicacion}
            factores={factores}
          />
        )}

        {/* Botón de Recomendaciones */}
        {puntajeRiesgo !== null && (
          <TouchableOpacity 
            style={styles.recomendacionesButton}
            onPress={() => navigation.navigate('Recomendaciones', {
              puntajeRiesgo,
              ubicacion: ubicacionSeleccionada
            })}
          >
            <LinearGradient
              colors={['#10B981', '#059669']}
              style={styles.recomendacionesButtonGradient}
            >
              <Text style={styles.recomendacionesButtonText}>Ver Recomendaciones</Text>
            </LinearGradient>
          </TouchableOpacity>
        )}

        {/* Información Adicional */}
        <View style={styles.infoContainer}>
          <Text style={styles.infoTitle}>Información del Análisis</Text>
          <Text style={styles.infoText}>
            • Período: Últimos {ubicacionSeleccionada.ventanaDias} días
          </Text>
          <Text style={styles.infoText}>
            • Mes: {obtenerNombreMes(ubicacionSeleccionada.mes)}
          </Text>
          <Text style={styles.infoText}>
            • Ubicación: {ubicacionSeleccionada.comuna}, {ubicacionSeleccionada.ruta}
          </Text>
          <Text style={styles.infoText}>
            • Actualización: {new Date().toLocaleString()}
          </Text>
        </View>

      </View>
    </ScrollView>
  );
}

const obtenerNombreMes = (mes: number): string => {
  const meses = [
    'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
  ];
  return meses[mes - 1] || 'Desconocido';
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F9FAFB',
  },
  content: {
    padding: 20,
  },
  controlesContainer: {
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
  controlesTitulo: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 15,
  },
  controlRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 15,
  },
  controlLabel: {
    fontSize: 16,
    color: '#4B5563',
    fontWeight: '500',
  },
  controlButton: {
    backgroundColor: '#F3F4F6',
    paddingHorizontal: 15,
    paddingVertical: 8,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#D1D5DB',
  },
  controlButtonText: {
    fontSize: 14,
    color: '#374151',
    fontWeight: '500',
  },
  actualizarButton: {
    borderRadius: 10,
    overflow: 'hidden',
    marginTop: 10,
  },
  actualizarButtonGradient: {
    padding: 12,
    alignItems: 'center',
  },
  actualizarButtonText: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  mapaSection: {
    marginBottom: 20,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 15,
  },
  mapaContainer: {
    backgroundColor: '#FFFFFF',
    padding: 20,
    borderRadius: 15,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 3.84,
    elevation: 5,
  },
  mapaGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    marginBottom: 15,
  },
  cuadricula: {
    width: 60,
    height: 60,
    borderRadius: 8,
    marginBottom: 5,
  },
  mapaLeyenda: {
    borderTopWidth: 1,
    borderTopColor: '#E5E7EB',
    paddingTop: 15,
  },
  leyendaTitulo: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 10,
  },
  leyendaItem: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 5,
  },
  leyendaColor: {
    width: 16,
    height: 16,
    borderRadius: 4,
    marginRight: 8,
  },
  leyendaTexto: {
    fontSize: 12,
    color: '#4B5563',
  },
  recomendacionesButton: {
    borderRadius: 15,
    overflow: 'hidden',
    marginBottom: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 4.65,
    elevation: 8,
  },
  recomendacionesButtonGradient: {
    padding: 18,
    alignItems: 'center',
  },
  recomendacionesButtonText: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  infoContainer: {
    backgroundColor: '#FFFFFF',
    padding: 20,
    borderRadius: 15,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 3.84,
    elevation: 5,
  },
  infoTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 10,
  },
  infoText: {
    fontSize: 14,
    color: '#6B7280',
    marginBottom: 5,
  },
});