import axios from 'axios';

// Configuración base del cliente API
const API_BASE_URL = process.env.EXPO_PUBLIC_URL_API || 'http://localhost:8000';

const clienteApi = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000, // 30 segundos
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor para manejar errores
clienteApi.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('Error en API:', error.response?.data || error.message);
    
    // Propagar el error para manejo específico en componentes
    if (error.response?.status === 422) {
      // Error de validación
      const mensajeError = error.response.data?.detail || 'Error de validación';
      throw new Error(mensajeError);
    } else if (error.response?.status === 500) {
      // Error del servidor
      throw new Error('Error del servidor. Por favor, intente más tarde.');
    } else if (error.code === 'ECONNABORTED') {
      // Timeout
      throw new Error('Tiempo de espera agotado. Verifique su conexión.');
    } else if (error.code === 'NETWORK_ERROR') {
      // Error de red
      throw new Error('Error de conexión. Verifique su internet.');
    } else {
      // Otros errores
      throw new Error(error.message || 'Error desconocido');
    }
  }
);

// Interceptor para logging de solicitudes
clienteApi.interceptors.request.use(
  (config) => {
    console.log(`API Request: ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    console.error('Request interceptor error:', error);
    return Promise.reject(error);
  }
);

export { clienteApi };