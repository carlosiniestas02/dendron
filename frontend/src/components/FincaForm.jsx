import { useState } from "react";

const EJEMPLO_PINAREJOS = {
  nombre: "Los Pinarejos",
  geometria:
    "POLYGON ((577778.48 4455865.50, 578228.48 4455865.50, 578228.48 4456065.50, 578008.48 4456065.50, 578008.48 4456265.50, 577778.48 4456265.50, 577778.48 4455865.50))",
  crs: "EPSG:23030",
};

export default function FincaForm({ onCreated, onError }) {
  const [nombre, setNombre] = useState("");
  const [geometria, setGeometria] = useState("");
  const [crs, setCrs] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function cargarEjemplo() {
    setNombre(EJEMPLO_PINAREJOS.nombre);
    setGeometria(EJEMPLO_PINAREJOS.geometria);
    setCrs(EJEMPLO_PINAREJOS.crs);
    onError("");
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    onError("");
    try {
      await onCreated({
        nombre,
        geometria,
        crs: crs.trim() === "" ? null : crs.trim(),
      });
      setNombre("");
      setGeometria("");
      setCrs("");
    } catch (err) {
      onError(err.message || "Error al crear la finca.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="card">
      <div className="card-header">
        <h2>Alta de finca</h2>
        <button type="button" onClick={cargarEjemplo} className="btn-secondary">
          Cargar Los Pinarejos
        </button>
      </div>

      <label>
        Nombre
        <input
          type="text"
          value={nombre}
          onChange={(e) => setNombre(e.target.value)}
          placeholder="Ej. Los Pinarejos"
        />
      </label>

      <label>
        CRS de entrada
        <input
          type="text"
          value={crs}
          onChange={(e) => setCrs(e.target.value)}
          placeholder="Ej. EPSG:23030 (déjalo vacío para probar rechazo)"
        />
      </label>

      <label>
        Geometría WKT
        <textarea
          rows={4}
          value={geometria}
          onChange={(e) => setGeometria(e.target.value)}
          placeholder="POLYGON ((...))"
        />
      </label>

      <button type="submit" disabled={submitting} className="btn-primary">
        {submitting ? "Calculando..." : "Guardar y analizar finca"}
      </button>
    </form>
  );
}