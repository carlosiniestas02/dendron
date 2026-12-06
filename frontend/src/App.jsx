import { useEffect, useState } from "react";
import FincaForm from "./components/FincaForm";
import FincaMap from "./components/FincaMap";
import { createFinca, fetchFincaDetail, fetchFincas } from "./services/api";

export default function App() {
  const [fincas, setFincas] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [detalle, setDetalle] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");
  const [loadingList, setLoadingList] = useState(true);

  async function cargarListado(seleccionarId = null) {
    setLoadingList(true);
    try {
      const lista = await fetchFincas();
      setFincas(lista);
      const targetId = seleccionarId ?? (lista.length > 0 ? lista[0].id : null);
      if (targetId !== null) {
        await seleccionarFinca(targetId);
      } else {
        setSelectedId(null);
        setDetalle(null);
      }
    } catch (err) {
      setErrorMsg(err.message || "No se pudo cargar el listado de fincas.");
    } finally {
      setLoadingList(false);
    }
  }

  async function seleccionarFinca(id) {
    setErrorMsg("");
    try {
      const info = await fetchFincaDetail(id);
      setSelectedId(id);
      setDetalle(info);
    } catch (err) {
      setErrorMsg(err.message || "No se pudo cargar el detalle de la finca.");
    }
  }

  async function handleCreate(payload) {
    const creada = await createFinca(payload);
    await cargarListado(creada.id);
  }

  useEffect(() => {
    let cancelled = false;

    fetchFincas()
      .then(async (lista) => {
        if (cancelled) return;

        setFincas(lista);
        const primeraFinca = lista[0];
        if (!primeraFinca) {
          setSelectedId(null);
          setDetalle(null);
          return;
        }

        try {
          const info = await fetchFincaDetail(primeraFinca.id);
          if (!cancelled) {
            setSelectedId(primeraFinca.id);
            setDetalle(info);
          }
        } catch (err) {
          if (!cancelled) {
            setErrorMsg(err.message || "No se pudo cargar el detalle de la finca.");
          }
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setErrorMsg(err.message || "No se pudo cargar el listado de fincas.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingList(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const capaCatastro = detalle?.capas?.find((c) => c.capa === "catastro");

  return (
    <div className="app-shell">
      <header className="top-bar">
        <h1>Dendron · Gestión Forestal y Catastro</h1>
      </header>

      {errorMsg && <div className="alert-error">{errorMsg}</div>}

      <div className="layout-grid">
        <aside className="sidebar">
          <FincaForm onCreated={handleCreate} onError={setErrorMsg} />

          <section className="card">
            <h2>Fincas guardadas</h2>
            {loadingList && <p className="muted">Cargando...</p>}
            {!loadingList && fincas.length === 0 && (
              <p className="muted">Todavía no hay fincas registradas.</p>
            )}
            <ul className="finca-list">
              {fincas.map((f) => (
                <li key={f.id}>
                  <button
                    type="button"
                    className={`finca-item ${f.id === selectedId ? "active" : ""}`}
                    onClick={() => seleccionarFinca(f.id)}
                  >
                    <span>{f.nombre}</span>
                    <strong>{f.superficie_ha} ha</strong>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        </aside>

        <main className="main-panel">
          {!detalle ? (
            <div className="card empty-state">
              Selecciona una finca del listado o crea una nueva para ver su detalle y mapa.
            </div>
          ) : (
            <>
              <section className="card">
                <div className="detail-header">
                  <div>
                    <h2>{detalle.nombre}</h2>
                    <p className="muted">Superficie total: {detalle.superficie_ha} ha</p>
                  </div>
                  {capaCatastro && (
                    <span className={`badge badge-${capaCatastro.estado}`}>
                      Catastro: {capaCatastro.estado}
                    </span>
                  )}
                </div>

                {capaCatastro?.motivo && (
                  <p className="capa-motivo">Motivo: {capaCatastro.motivo}</p>
                )}

                <FincaMap
                  fincaGeojson={detalle.finca_geojson}
                  parcelasGeojson={detalle.parcelas_geojson}
                />
              </section>

              <section className="card">
                <h3>Parcelas intersectadas ({detalle.parcelas.length})</h3>
                {detalle.parcelas.length === 0 ? (
                  <p className="muted">No hay parcelas catastrales intersectadas.</p>
                ) : (
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Ref. Catastral</th>
                          <th>Ha dentro</th>
                          <th>% Finca</th>
                          <th>% Parcela</th>
                        </tr>
                      </thead>
                      <tbody>
                        {detalle.parcelas.map((p) => (
                          <tr key={p.refcat}>
                            <td>{p.refcat}</td>
                            <td>{p.ha_dentro}</td>
                            <td>{p.pct_finca}%</td>
                            <td>{p.pct_parcela}%</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            </>
          )}
        </main>
      </div>
    </div>
  );
}