const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function parseError(response) {
  try {
    const data = await response.json();
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail) && data.detail.length > 0) {
      return data.detail.map((e) => e.msg || JSON.stringify(e)).join(" | ");
    }
  } catch {
    // Si no viene JSON válido, usamos el estado HTTP
  }
  return `Error HTTP ${response.status} al comunicarse con la API.`;
}

export async function fetchFincas() {
  const res = await fetch(`${API_BASE_URL}/fincas`);
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function fetchFincaDetail(id) {
  const res = await fetch(`${API_BASE_URL}/fincas/${id}`);
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function createFinca(payload) {
  const res = await fetch(`${API_BASE_URL}/fincas`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}