// src/lib/api.ts

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Llama al endpoint de predicción de riesgo.
 * Ajusta la ruta (`/predecir`) si en tu /docs aparece con otro nombre.
 */
export async function estimarRiesgo(payload: {
  comuna: string;
  ruta?: string;
  mes: number;
  ventana_dias: number;
}) {
  const res = await fetch(`${API_URL}/predecir`, {
    // ⚠️ Si en /docs sale /predict o /prediccion, cambia aquí:
    // const res = await fetch(`${API_URL}/predict`, { ... })
    // const res = await fetch(`${API_URL}/prediccion`, { ... })
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const txt = await res.text().catch(() => "");
    throw new Error(
      `Error en /predecir (${res.status}) ${txt ? "- " + txt : ""}`.trim()
    );
  }

  return res.json();
}

/**
 * Llama al endpoint del asesor para generar plan de acción.
 * Ajusta la ruta (`/asesor`) si en tu /docs aparece con otro nombre.
 */
export async function obtenerPlanAccion(
  puntaje_riesgo: number,
  contexto: string
) {
  const res = await fetch(`${API_URL}/asesor`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      puntaje_riesgo,
      contexto,
    }),
  });

  if (!res.ok) {
    const txt = await res.text().catch(() => "");
    throw new Error(
      `Error en /asesor (${res.status}) ${txt ? "- " + txt : ""}`.trim()
    );
  }

  return res.json();
}
