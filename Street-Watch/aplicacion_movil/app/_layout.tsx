import { StatusBar } from 'expo-status-bar';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { GestureHandlerRootView } from 'react-native-gesture-handler';

import Inicio from './pantallas/inicio';
import MapaRiesgo from './pantallas/mapa_riesgo';
import DetalleCelda from './pantallas/detalle_celda';
import Recomendaciones from './pantallas/recomendaciones';
import BarraSuperior from './componentes/barra_superior';

const Stack = createNativeStackNavigator();

export default function App() {
  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <SafeAreaProvider>
        <NavigationContainer>
          <StatusBar style="dark" />
          <Stack.Navigator
            initialRouteName="Inicio"
            screenOptions={{
              header: (props) => <BarraSuperior {...props} />,
            }}
          >
            <Stack.Screen 
              name="Inicio" 
              component={Inicio}
              options={{ title: 'Street Watch' }}
            />
            <Stack.Screen 
              name="MapaRiesgo" 
              component={MapaRiesgo}
              options={{ title: 'Mapa de Riesgo' }}
            />
            <Stack.Screen 
              name="DetalleCelda" 
              component={DetalleCelda}
              options={{ title: 'Detalle de Ubicación' }}
            />
            <Stack.Screen 
              name="Recomendaciones" 
              component={Recomendaciones}
              options={{ title: 'Recomendaciones' }}
            />
          </Stack.Navigator>
        </NavigationContainer>
      </SafeAreaProvider>
    </GestureHandlerRootView>
  );
}