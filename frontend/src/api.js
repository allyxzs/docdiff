const BASE = import.meta.env.VITE_API_BASE || "";

async function req(path, opts) {
  const res = await fetch(BASE + path, opts);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || "Falha na comunicação com o servidor.");
  }
  return res.json();
}

export const api = {
  compare: (original, revised, document) => {
    const fd = new FormData();
    fd.append("original", original);
    fd.append("revised", revised);
    fd.append("document", document);
    return req("/api/compare", { method: "POST", body: fd });
  },
  history: () => req("/api/history"),
  get: (id) => req(`/api/history/${id}`),
  remove: (id) => req(`/api/history/${id}`, { method: "DELETE" }),
  reportUrl: (id, ext) => `${BASE}/api/report/${id}.${ext}`,
};
