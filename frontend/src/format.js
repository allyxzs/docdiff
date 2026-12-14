// Helpers puros (testados em test/format.test.mjs).

export const MAX_BYTES = 25 * 1024 * 1024;

export function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1).replace(".", ",")} MB`;
}

export function validateFile(file) {
  if (!file) return "";
  if (!/\.(pdf|docx)$/i.test(file.name)) {
    return `"${file.name}" não é PDF nem DOCX.`;
  }
  if (file.size === 0) return `"${file.name}" está vazio.`;
  if (file.size > MAX_BYTES) {
    return `"${file.name}" tem ${formatSize(file.size)}; o limite é 25 MB.`;
  }
  return "";
}

// A API devolve detail como string (erros nossos) ou lista (validação do
// FastAPI). Sem tratar a lista, a tela mostrava "[object Object]".
export function errorMessage(body, fallback = "Falha na comunicação com o servidor.") {
  const detail = body?.detail;
  if (typeof detail === "string" && detail) return detail;
  if (Array.isArray(detail) && detail.length) {
    return detail.map((d) => d?.msg || JSON.stringify(d)).join("; ");
  }
  return fallback;
}

export function formatDate(iso) {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleString("pt-BR");
}

export function metaLine(meta) {
  if (!meta) return "";
  const parts = [String(meta.format || "").toUpperCase()];
  if (meta.pages) parts.push(`${meta.pages} pág.`);
  const plural = (n, um, muitos) => `${n} ${n === 1 ? um : muitos}`;
  parts.push(plural(meta.paragraphs, "parágrafo", "parágrafos"),
    plural(meta.tables, "tabela", "tabelas"), plural(meta.words, "palavra", "palavras"));
  return parts.filter(Boolean).join(" · ");
}
