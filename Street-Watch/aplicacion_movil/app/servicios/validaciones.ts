// Funciones de validación para la aplicación móvil

export interface ValidationResult {
  esValido: boolean;
  error?: string;
}

export const validarPrediccion = (datos: any): ValidationResult => {
  // Validar comuna
  if (!datos.comuna || typeof datos.comuna !== 'string') {
    return { esValido: false, error: 'La comuna es obligatoria y debe ser un texto válido' };
  }
  
  if (datos.comuna.trim().length < 2 || datos.comuna.trim().length > 100) {
    return { esValido: false, error: 'La comuna debe tener entre 2 y 100 caracteres' };
  }
  
  // Validar ruta (opcional)
  if (datos.ruta && typeof datos.ruta !== 'string') {
    return { esValido: false, error: 'La ruta debe ser un texto válido' };
  }
  
  if (datos.ruta && (datos.ruta.trim().length < 2 || datos.ruta.trim().length > 100)) {
    return { esValido: false, error: 'La ruta debe tener entre 2 y 100 caracteres' };
  }
  
  // Validar mes
  if (!datos.mes || typeof datos.mes !== 'number') {
    return { esValido: false, error: 'El mes es obligatorio y debe ser un número' };
  }
  
  if (datos.mes < 1 || datos.mes > 12) {
    return { esValido: false, error: 'El mes debe estar entre 1 y 12' };
  }
  
  // Validar ventana de días
  if (!datos.ventana_dias || typeof datos.ventana_dias !== 'number') {
    return { esValido: false, error: 'La ventana de días es obligatoria y debe ser un número' };
  }
  
  if (datos.ventana_dias < 1 || datos.ventana_dias > 365) {
    return { esValido: false, error: 'La ventana de días debe estar entre 1 y 365' };
  }
  
  return { esValido: true };
};

export const validarAsesor = (datos: any): ValidationResult => {
  // Validar puntaje de riesgo
  if (datos.puntaje_riesgo === undefined || typeof datos.puntaje_riesgo !== 'number') {
    return { esValido: false, error: 'El puntaje de riesgo es obligatorio y debe ser un número' };
  }
  
  if (datos.puntaje_riesgo < 0 || datos.puntaje_riesgo > 1) {
    return { esValido: false, error: 'El puntaje de riesgo debe estar entre 0 y 1' };
  }
  
  // Validar contexto
  if (!datos.contexto || typeof datos.contexto !== 'string') {
    return { esValido: false, error: 'El contexto es obligatorio y debe ser un texto válido' };
  }
  
  if (datos.contexto.trim().length < 10 || datos.contexto.trim().length > 1000) {
    return { esValido: false, error: 'El contexto debe tener entre 10 y 1000 caracteres' };
  }
  
  // Validar restricciones (opcional)
  if (datos.restricciones && typeof datos.restricciones !== 'object') {
    return { esValido: false, error: 'Las restricciones deben ser un objeto válido' };
  }
  
  if (datos.restricciones) {
    // Validar presupuesto máximo si existe
    if (datos.restricciones.presupuesto_maximo !== undefined) {
      if (typeof datos.restricciones.presupuesto_maximo !== 'number' || datos.restricciones.presupuesto_maximo < 0) {
        return { esValido: false, error: 'El presupuesto máximo debe ser un número positivo' };
      }
    }
    
    // Validar plazo en meses si existe
    if (datos.restricciones.plazo_meses !== undefined) {
      if (typeof datos.restricciones.plazo_meses !== 'number' || datos.restricciones.plazo_meses < 1 || datos.restricciones.plazo_meses > 60) {
        return { esValido: false, error: 'El plazo en meses debe estar entre 1 y 60' };
      }
    }
  }
  
  return { esValido: true };
};

export const sanitizarTexto = (texto: string): string => {
  if (!texto || typeof texto !== 'string') {
    return '';
  }
  
  return texto
    .trim()
    .replace(/[<>]/g, '') // Eliminar caracteres potencialmente peligrosos
    .substring(0, 1000); // Limitar longitud
};

export const validarEmail = (email: string): boolean => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
};

export const validarTelefono = (telefono: string): boolean => {
  // Validar formato de teléfono chileno (simplificado)
  const telefonoRegex = /^(\+56|56)?(\s?)(9|2)(\s?)\d{8}$/;
  return telefonoRegex.test(telefono.replace(/\s/g, ''));
};

export const formatearRut = (rut: string): string => {
  // Formatear RUT chileno (simplificado)
  const rutLimpio = rut.replace(/[^\dKk]/g, '');
  
  if (rutLimpio.length <= 1) return rutLimpio;
  
  const cuerpo = rutLimpio.slice(0, -1);
  const dv = rutLimpio.slice(-1).toUpperCase();
  
  let cuerpoFormateado = '';
  for (let i = cuerpo.length - 1, j = 0; i >= 0; i--, j++) {
    if (j === 3) {
      cuerpoFormateado = '.' + cuerpoFormateado;
      j = 0;
    }
    cuerpoFormateado = cuerpo[i] + cuerpoFormateado;
  }
  
  return cuerpoFormateado + '-' + dv;
};

export const obtenerNombreMes = (mes: number): string => {
  const meses = [
    'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
  ];
  return meses[mes - 1] || 'Desconocido';
};

export const formatearFecha = (fecha: Date): string => {
  return fecha.toLocaleDateString('es-CL', {
    day: '2-digit',
    month: 'long',
    year: 'numeric'
  });
};

export const formatearHora = (fecha: Date): string => {
  return fecha.toLocaleTimeString('es-CL', {
    hour: '2-digit',
    minute: '2-digit'
  });
};

export const calcularEdad = (fechaNacimiento: Date): number => {
  const hoy = new Date();
  const edad = hoy.getFullYear() - fechaNacimiento.getFullYear();
  const mesDiferencia = hoy.getMonth() - fechaNacimiento.getMonth();
  
  if (mesDiferencia < 0 || (mesDiferencia === 0 && hoy.getDate() < fechaNacimiento.getDate())) {
    return edad - 1;
  }
  
  return edad;
};

export const esMayorDeEdad = (fechaNacimiento: Date): boolean => {
  return calcularEdad(fechaNacimiento) >= 18;
};

export const validarPassword = (password: string): ValidationResult => {
  if (!password || typeof password !== 'string') {
    return { esValido: false, error: 'La contraseña es obligatoria' };
  }
  
  if (password.length < 8) {
    return { esValido: false, error: 'La contraseña debe tener al menos 8 caracteres' };
  }
  
  if (!/[A-Z]/.test(password)) {
    return { esValido: false, error: 'La contraseña debe tener al menos una mayúscula' };
  }
  
  if (!/[a-z]/.test(password)) {
    return { esValido: false, error: 'La contraseña debe tener al menos una minúscula' };
  }
  
  if (!/\d/.test(password)) {
    return { esValido: false, error: 'La contraseña debe tener al menos un número' };
  }
  
  return { esValido: true };
};

export const generarIdUnico = (): string => {
  return Date.now().toString(36) + Math.random().toString(36).substr(2);
};

export const compararObjetos = (obj1: any, obj2: any): boolean => {
  return JSON.stringify(obj1) === JSON.stringify(obj2);
};

export const clonarObjeto = <T>(obj: T): T => {
  return JSON.parse(JSON.stringify(obj));
};

export const debounce = <T extends (...args: any[]) => any>(
  func: T,
  wait: number
): ((...args: Parameters<T>) => void) => {
  let timeout: NodeJS.Timeout;
  
  return (...args: Parameters<T>) => {
    clearTimeout(timeout);
    timeout = setTimeout(() => func(...args), wait);
  };
};

export const throttle = <T extends (...args: any[]) => any>(
  func: T,
  limit: number
): ((...args: Parameters<T>) => void) => {
  let inThrottle: boolean;
  
  return (...args: Parameters<T>) => {
    if (!inThrottle) {
      func(...args);
      inThrottle = true;
      setTimeout(() => inThrottle = false, limit);
    }
  };
};