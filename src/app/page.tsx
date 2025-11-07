"use client";

import { useState } from "react";
import { estimarRiesgo, obtenerPlanAccion } from "@/lib/api";

export default function Home() {
  const [comuna, setComuna] = useState("");
  const [ruta, setRuta] = useState("");
  const [mes, setMes] = useState<number>(1);
  const [ventanaDias, setVentanaDias] = useState<number>(30);
  const [contexto, setContexto] = useState("");
  const [prediccion, setPrediccion] = useState<any>(null);
  const [planAccion, setPlanAccion] = useState<any>(null);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleAnalizar(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setCargando(true);
    setPrediccion(null);
    setPlanAccion(null);

    try {
      // Payload según PeticionPrediccion en la API
      const payload = {
        comuna,
        ruta: ruta || undefined,
        mes: Number(mes),
        ventana_dias: Number(ventanaDias),
      };

      // 1) Predicción de riesgo
      const resultadoPrediccion = await estimarRiesgo(payload);

      setPrediccion(resultadoPrediccion);

      // 2) Plan de acción usando /asesor (si la API está configurada)
      try {
        const contextoFinal =
          contexto.trim() ||
          `Analizar medidas de mitigación para la comuna ${comuna}${
            ruta ? `, ruta ${ruta}` : ""
          }, considerando siniestralidad histórica y condiciones locales.`;

        const resultadoPlan = await obtenerPlanAccion(
          resultadoPrediccion.puntaje_riesgo,
          contextoFinal
        );

        setPlanAccion(resultadoPlan);
      } catch (err: any) {
        console.error(err);
        // Si falla el asesor, no rompemos todo: solo mostramos la predicción
        setPlanAccion(null);
      }
    } catch (err: any) {
      console.error(err);
      setError(err.message || "Error al consultar la API");
    } finally {
      setCargando(false);
    }
  }

  return (
    <main className="min-h-screen bg-slate-950 text-slate-50 flex flex-col items-center px-4 py-10">
      <h1 className="text-3xl font-bold mb-2 text-center">
        Street Watch · Optimizador de Rutas
      </h1>
      <p className="text-slate-300 mb-6 text-center max-w-2xl">
        Analiza puntos críticos de accidentes y genera un plan de acción para mejorar la seguridad vial,
        alineado con el desafío Smart Cities DuocUC 2025.
      </p>

      <form
        onSubmit={handleAnalizar}
        className="w-full max-w-2xl bg-slate-900/70 border border-slate-800 rounded-2xl p-5 space-y-4"
      >
        <div className="grid gap-4 md:grid-cols-2">
          <label className="block text-sm font-medium">
            Comuna
            <input
              className="mt-1 w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm outline-none focus:border-emerald-400"
              value={comuna}
              onChange={(e) => setComuna(e.target.value)}
              placeholder="Ej: Valparaíso"
              required
            />
          </label>

          <label className="block text-sm font-medium">
            Ruta (opcional)
            <input
              className="mt-1 w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm outline-none focus:border-emerald-400"
              value={ruta}
              onChange={(e) => setRuta(e.target.value)}
              placeholder="Ej: Av. España"
            />
          </label>

          <label className="block text-sm font-medium">
            Mes (1-12)
            <input
              type="number"
              min={1}
              max={12}
              className="mt-1 w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm outline-none focus:border-emerald-400"
              value={mes}
              onChange={(e) => setMes(Number(e.target.value))}
              required
            />
          </label>

          <label className="block text-sm font-medium">
            Ventana de días
            <input
              type="number"
              min={1}
              max={365}
              className="mt-1 w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm outline-none focus:border-emerald-400"
              value={ventanaDias}
              onChange={(e) => setVentanaDias(Number(e.target.value))}
              required
            />
          </label>
        </div>

        <label className="block text-sm font-medium">
          Contexto adicional para el plan de acción (opcional)
          <textarea
            className="mt-1 w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm outline-none focus:border-emerald-400"
            rows={3}
            value={contexto}
            onChange={(e) => setContexto(e.target.value)}
            placeholder="Ej: horarios punta, presencia de colegios, alto flujo peatonal..."
          />
        </label>

        <button
          type="submit"
          disabled={cargando}
          className="w-full py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold transition"
        >
          {cargando ? "Analizando..." : "Calcular riesgo y plan de acción"}
        </button>
      </form>

      {error && (
        <div className="mt-4 text-red-400 text-sm">
          {error}
        </div>
      )}

      {(prediccion || planAccion) && (
        <section className="mt-6 w-full max-w-4xl space-y-4">
          {prediccion && (
            <div className="bg-slate-900/80 rounded-2xl p-4 border border-slate-800">
              <h2 className="text-lg font-semibold mb-1">Resultado de riesgo</h2>
              <p className="text-sm text-slate-300 mb-2">
                Nivel: <strong>{prediccion.nivel_riesgo}</strong>{" "}
                · Puntaje:{" "}
                {typeof prediccion.puntaje_riesgo === "number" && (
                  <strong>{(prediccion.puntaje_riesgo * 100).toFixed(1)}%</strong>
                )}{" "}
                {typeof prediccion.confianza === "number" && (
                  <>
                    · Confianza:{" "}
                    <strong>{(prediccion.confianza * 100).toFixed(1)}%</strong>
                  </>
                )}
              </p>
              {prediccion.explicacion && (
                <p className="text-sm text-slate-400 mb-3">
                  {prediccion.explicacion}
                </p>
              )}
              <pre className="text-[10px] text-slate-400 bg-slate-950/70 rounded-xl p-3 overflow-auto">
{JSON.stringify(prediccion, null, 2)}
              </pre>
            </div>
          )}

          {planAccion && (
            <div className="bg-slate-900/80 rounded-2xl p-4 border border-slate-800">
              <h2 className="text-lg font-semibold mb-1">Plan de acción sugerido</h2>
              {planAccion.plan?.resumen_ejecutivo && (
                <p className="text-sm text-slate-300 mb-3">
                  {planAccion.plan.resumen_ejecutivo}
                </p>
              )}
              <pre className="text-[10px] text-slate-400 bg-slate-950/70 rounded-xl p-3 overflow-auto">
{JSON.stringify(planAccion, null, 2)}
              </pre>
            </div>
          )}
        </section>
      )}
    </main>
  );
}
