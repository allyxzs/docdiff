import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "./api.js";
import { formatDate, formatSize, metaLine, validateFile } from "./format.js";

function Drop({ label, hint, file, onFile }) {
  const [over, setOver] = useState(false);
  const input = useRef(null);
  const pick = (f) => { if (f) onFile(f); };
  return (
    <label
      className={`drop ${over ? "over" : ""} ${file ? "filled" : ""}`}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); pick(e.dataTransfer.files[0]); }}
    >
      <span className="tag">{label}</span>
      <strong>{file ? file.name : "Solte um PDF ou DOCX aqui"}</strong>
      <small>{file ? formatSize(file.size) : hint}</small>
      <input
        ref={input}
        type="file"
        accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        className="sr-only"
        aria-label={label}
        onChange={(e) => { pick(e.target.files[0]); e.target.value = ""; }}
      />
    </label>
  );
}

function Parts({ parts }) {
  return parts.map((p, i) =>
    p.type === "added" ? <ins key={i}>{p.text}</ins>
      : p.type === "removed" ? <del key={i}>{p.text}</del>
        : <span key={i}>{p.text}</span>
  );
}

function Summary({ s }) {
  const items = [
    ["Adicionados", s.added, "add"], ["Removidos", s.removed, "rem"],
    ["Modificados", s.modified, "mod"], ["Sem alteração", s.unchanged ?? "—", ""],
    ["Palavras", `+${s.words_added} / −${s.words_removed}`, ""],
    ["Células alteradas", s.table_changes, ""],
  ];
  return (
    <div className="summary">
      <div className="stats">
        {items.map(([k, v, c]) => (
          <div key={k} className={`stat ${c}`}><b>{v}</b><span>{k}</span></div>
        ))}
      </div>
      <div className="similarity">
        <div className="sim-head">
          <span>Similaridade</span><b>{String(s.similarity).replace(".", ",")}%</b>
        </div>
        <div className="bar" role="img" aria-label={`Similaridade de ${s.similarity}%`}>
          <i style={{ width: `${Math.min(100, Math.max(0, s.similarity))}%` }} />
        </div>
        <small>Palavras iguais (texto e células) sobre o maior documento.</small>
      </div>
    </div>
  );
}

function TextDiff({ blocks, onlyChanges }) {
  const list = onlyChanges ? blocks.filter((b) => b.type !== "equal") : blocks;
  if (!list.length) {
    return <p className="empty">{onlyChanges
      ? "Nenhuma alteração de texto — os documentos são idênticos neste quesito."
      : "Nenhum parágrafo encontrado nos documentos."}</p>;
  }
  return (
    <div className="doc">
      {list.map((b, i) => (
        <p key={i} className={`blk ${b.type} ${b.kind === "heading" ? "heading" : ""} ${b.kind === "list" ? "list" : ""}`}>
          <span className="mark" aria-hidden="true">
            {{ added: "+", removed: "−", modified: "~", equal: "" }[b.type]}
          </span>
          <span className="sr-only">
            {{ added: "Adicionado: ", removed: "Removido: ", modified: "Modificado: ", equal: "" }[b.type]}
          </span>
          {b.type === "modified" ? <Parts parts={b.parts} />
            : b.type === "added" ? <ins>{b.text}</ins>
              : b.type === "removed" ? <del>{b.text}</del> : b.text}
        </p>
      ))}
    </div>
  );
}

const TABLE_STATUS = { added: "nova", removed: "removida", compared: "comparada" };

function Tables({ tables, onlyChanges }) {
  const list = onlyChanges ? tables.filter((t) => t.changes > 0) : tables;
  if (!tables.length) return <p className="empty">Nenhuma tabela encontrada nos documentos.</p>;
  if (!list.length) return <p className="empty">Nenhuma tabela foi alterada.</p>;
  return list.map((t) => (
    <section key={t.index} className="tbl">
      <h4>
        Tabela {t.index} <em>({TABLE_STATUS[t.status] || t.status})</em>
        {" · "}{t.changes} célula(s) alterada(s)
      </h4>
      <div className="scroll"><table><tbody>
        {t.rows.map((row, i) => (
          <tr key={i}>{row.map((c, j) => (
            <td key={j} className={c.status}>
              {c.status === "equal" ? c.new
                : c.status === "added" ? (c.new ? <ins>{c.new}</ins> : "")
                  : c.status === "removed" ? (c.old ? <del>{c.old}</del> : "")
                    : <>{c.old != null && <del>{c.old}</del>} {c.new != null && <ins>{c.new}</ins>}</>}
            </td>
          ))}</tr>
        ))}
      </tbody></table></div>
    </section>
  ));
}

export default function App() {
  const [a, setA] = useState(null);
  const [b, setB] = useState(null);
  const [name, setName] = useState("");
  const [rec, setRec] = useState(null);
  const [history, setHistory] = useState([]);
  const [histErr, setHistErr] = useState("");
  const [search, setSearch] = useState("");
  const [tab, setTab] = useState("text");
  const [only, setOnly] = useState(true);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const load = () => api.history()
    .then((h) => { setHistory(h); setHistErr(""); })
    .catch((e) => setHistErr(e.message));
  useEffect(() => { load(); }, []);

  const fileError = validateFile(a) || validateFile(b);

  const run = async () => {
    setBusy(true); setErr("");
    try {
      setRec(await api.compare(a, b, name));
      setTab("text");
      load();
    } catch (e) { setErr(e.message); }
    finally { setBusy(false); }
  };

  const swap = () => { setA(b); setB(a); };
  const clear = () => { setA(null); setB(null); setName(""); setErr(""); };

  const groups = useMemo(() => {
    const term = search.trim().toLowerCase();
    const filtered = term
      ? history.filter((h) => [h.document, h.original, h.revised]
          .some((v) => v?.toLowerCase().includes(term)))
      : history;
    return filtered.reduce((acc, h) => ((acc[h.document] ||= []).push(h), acc), {});
  }, [history, search]);

  const meta = rec?.result?.meta;
  const warnings = rec?.result?.warnings || [];

  return (
    <div className="app">
      <header>
        <div className="stamp" aria-hidden="true">revisado</div>
        <h1>Doc<span>Diff</span></h1>
        <p>Compare duas versões de um documento e veja exatamente o que mudou —
          palavra por palavra, célula por célula.</p>
      </header>
      <main>
        <div className="work">
          <section className="card" aria-label="Nova comparação">
            <div className="drops">
              <Drop label="Versão original" hint="ou clique para escolher" file={a} onFile={setA} />
              <button type="button" className="swap" onClick={swap} disabled={!a && !b}
                title="Trocar original e revisada" aria-label="Trocar original e revisada">⇄</button>
              <Drop label="Versão revisada" hint="PDF × DOCX também funciona" file={b} onFile={setB} />
            </div>
            <div className="row">
              <input
                placeholder="Nome do documento (ex.: Contrato de locação)"
                value={name} onChange={(e) => setName(e.target.value)}
                maxLength={200} aria-label="Nome do documento"
              />
              {(a || b) && <button type="button" className="ghost" onClick={clear}>Limpar</button>}
              <button type="button" className="primary" disabled={!a || !b || busy || !!fileError} onClick={run}>
                {busy ? "Comparando…" : "Comparar"}
              </button>
            </div>
            {(fileError || err) && <p className="err" role="alert">{fileError || err}</p>}
          </section>

          {rec && (
            <section className="card" aria-label="Resultado da comparação">
              <div className="head">
                <div>
                  <h2>{rec.document}</h2>
                  <small>{rec.original} → {rec.revised} · {formatDate(rec.created_at)}</small>
                  {meta && (
                    <small className="meta">
                      Original: {metaLine(meta.original)}<br />
                      Revisado: {metaLine(meta.revised)}
                    </small>
                  )}
                </div>
                <div className="actions">
                  <a href={api.reportUrl(rec.id, "html")}>Relatório HTML</a>
                  <a href={api.reportUrl(rec.id, "json")}>JSON</a>
                </div>
              </div>
              {warnings.map((w, i) => <p key={i} className="warn" role="note">⚠ {w}</p>)}
              <Summary s={rec.summary} />
              <div className="tabs" role="tablist">
                <button role="tab" aria-selected={tab === "text"}
                  className={tab === "text" ? "on" : ""} onClick={() => setTab("text")}>Texto</button>
                <button role="tab" aria-selected={tab === "tables"}
                  className={tab === "tables" ? "on" : ""} onClick={() => setTab("tables")}>
                  Tabelas ({rec.result.tables.length})
                </button>
                <label className="chk">
                  <input type="checkbox" checked={only} onChange={(e) => setOnly(e.target.checked)} />
                  Só alterações
                </label>
              </div>
              {tab === "text"
                ? <TextDiff blocks={rec.result.blocks} onlyChanges={only} />
                : <Tables tables={rec.result.tables} onlyChanges={only} />}
            </section>
          )}
        </div>

        <aside className="card hist" aria-label="Histórico de versões">
          <h3>Histórico de versões</h3>
          <input
            className="search" placeholder="Buscar no histórico…"
            value={search} onChange={(e) => setSearch(e.target.value)}
            aria-label="Buscar no histórico"
          />
          {histErr && <p className="err" role="alert">{histErr}</p>}
          {!history.length && !histErr && <p className="empty">As comparações aparecerão aqui.</p>}
          {history.length > 0 && !Object.keys(groups).length &&
            <p className="empty">Nada encontrado para “{search}”.</p>}
          {Object.entries(groups).map(([docName, items]) => (
            <div key={docName} className="grp">
              <h5>{docName}</h5>
              {items.map((h) => (
                <div key={h.id} className={`hi ${rec?.id === h.id ? "on" : ""}`}>
                  <button className="link" onClick={() => api.get(h.id).then(setRec).catch((e) => setErr(e.message))}>
                    <span>{h.original} → {h.revised}</span>
                    <small>
                      {formatDate(h.created_at)} · {String(h.summary.similarity).replace(".", ",")}% semelhante
                      {" · "}+{h.summary.added + h.summary.modified} / −{h.summary.removed}
                    </small>
                  </button>
                  <button className="x" title="Remover do histórico" aria-label={`Remover comparação ${h.id}`}
                    onClick={() => api.remove(h.id)
                      .then(() => { if (rec?.id === h.id) setRec(null); load(); })
                      .catch((e) => setErr(e.message))}>×</button>
                </div>
              ))}
            </div>
          ))}
        </aside>
      </main>
      <footer>
        <small>DocDiff 1.1.0 — PDF e DOCX, inclusive um contra o outro. Sem OCR:
          PDF escaneado não tem texto para comparar.</small>
      </footer>
    </div>
  );
}
