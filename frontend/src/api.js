import { errorMessage } from "./format.js";

const BASE = import.meta.env.VITE_API_BASE || "";

async function req(path, opts) {
  let res;
  try {
    res = await fetch(BASE + path, opts);
  } catch {
    throw new Error("Não foi possível falar com o servidor. O backend está rodando?");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(errorMessage(body));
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
  history: () => req("/api/history?limit=200"),
  get: (id) => req(`/api/history/${id}`),
  remove: (id) => req(`/api/history/${id}`, { method: "DELETE" }),
  reportUrl: (id, ext) => `${BASE}/api/report/${id}.${ext}`,
};
