import { useEffect, useState } from "react";
import { api } from "./api.js";

function Drop({ label, file, onFile }) {
  const [over, setOver] = useState(false);
  return (
    <label
      className={`drop ${over ? "over" : ""} ${file ? "filled" : ""}`}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); onFile(e.dataTransfer.files[0]); }}
    >
      <span className="tag">{label}</span>
      <strong>{file ? file.name : "Solte um PDF ou DOCX aqui"}</strong>
      <small>{file ? `${(file.size / 1024).toFixed(0)} KB` : "ou clique para escolher"}</small>
      <input type="file" accept=".pdf,.docx" hidden onChange={(e) => onFile(e.target.files[0])} />
    </label>
  );
}

function Parts({ parts }) {
  return parts.map((p, i) =>
    p.type === "added" ? <ins key={i}>{p.text}</ins> : p.type === "removed" ? <del key={i}>{p.text}</del> : <span key={i}>{p.text}</span>
  );
}

function Summary({ s }) {
  const items = [
    ["Adicionados", s.added, "add"], ["Removidos", s.removed, "rem"], ["Modificados", s.modified, "mod"],
    ["Palavras", `+${s.words_added} / −${s.words_removed}`, ""], ["Células alteradas", s.table_changes, ""],
    ["Similaridade", `${s.similarity}%`, ""],
  ];
  return <div className="stats">{items.map(([k, v, c]) => <div key={k} className={`stat ${c}`}><b>{v}</b><span>{k}</span></div>)}</div>;
}

function TextDiff({ blocks, onlyChanges }) {
  const list = onlyChanges ? blocks.filter((b) => b.type !== "equal") : blocks;
  if (!list.length) return <p className="empty">Nenhuma alteração de texto encontrada.</p>;
  return (
    <div className="doc">
      {list.map((b, i) => (
        <p key={i} className={`blk ${b.type}`}>
          <span className="mark">{{ added: "+", removed: "−", modified: "~", equal: "" }[b.type]}</span>
          {b.type === "modified" ? <Parts parts={b.parts} /> : b.type === "added" ? <ins>{b.text}</ins> : b.type === "removed" ? <del>{b.text}</del> : b.text}
        </p>
      ))}
    </div>
  );
}

function Tables({ tables }) {
  if (!tables.length) return <p className="empty">Nenhuma tabela encontrada nos documentos.</p>;
  return tables.map((t) => (
    <section key={t.index} className="tbl">
      <h4>Tabela {t.index} {t.status !== "compared" && <em>({t.status === "added" ? "nova" : "removida"})</em>} · {t.changes} célula(s) alterada(s)</h4>
      <div className="scroll"><table><tbody>
        {t.rows.map((row, i) => (
          <tr key={i}>{row.map((c, j) => (
            <td key={j} className={c.status}>
              {c.status === "equal" ? c.new : <>{c.old != null && <del>{c.old}</del>} {c.new != null && <ins>{c.new}</ins>}</>}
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
  const [tab, setTab] = useState("text");
  const [only, setOnly] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const load = () => api.history().then(setHistory).catch(() => {});
  useEffect(() => { load(); }, []);

  const run = async () => {
    setBusy(true); setErr("");
    try { setRec(await api.compare(a, b, name)); setTab("text"); load(); }
    catch (e) { setErr(e.message); }
    finally { setBusy(false); }
  };

  const groups = history.reduce((acc, h) => ((acc[h.document] ||= []).push(h), acc), {});

  return (
    <div className="app">
      <header>
        <h1>Doc<span>Diff</span></h1>
        <p>Compare duas versões de um documento e veja exatamente o que mudou.</p>
      </header>
      <main>
        <div className="work">
          <section className="card">
            <div className="drops">
              <Drop label="Versão original" file={a} onFile={setA} />
              <Drop label="Versão revisada" file={b} onFile={setB} />
            </div>
            <div className="row">
              <input placeholder="Nome do documento (ex.: Contrato de locação)" value={name} onChange={(e) => setName(e.target.value)} />
              <button disabled={!a || !b || busy} onClick={run}>{busy ? "Comparando…" : "Comparar"}</button>
            </div>
            {err && <p className="err">{err}</p>}
          </section>

          {rec && (
            <section className="card">
              <div className="head">
                <div><h2>{rec.document}</h2><small>{rec.original} → {rec.revised}</small></div>
                <div className="actions">
                  <a href={api.reportUrl(rec.id, "html")}>Relatório HTML</a>
                  <a href={api.reportUrl(rec.id, "json")}>JSON</a>
                </div>
              </div>
              <Summary s={rec.summary} />
              <div className="tabs">
                <button className={tab === "text" ? "on" : ""} onClick={() => setTab("text")}>Texto</button>
                <button className={tab === "tables" ? "on" : ""} onClick={() => setTab("tables")}>Tabelas ({rec.result.tables.length})</button>
                {tab === "text" && <label className="chk"><input type="checkbox" checked={only} onChange={(e) => setOnly(e.target.checked)} /> Só alterações</label>}
              </div>
              {tab === "text" ? <TextDiff blocks={rec.result.blocks} onlyChanges={only} /> : <Tables tables={rec.result.tables} />}
            </section>
          )}
        </div>

        <aside className="card hist">
          <h3>Histórico de versões</h3>
          {!history.length && <p className="empty">As comparações aparecerão aqui.</p>}
          {Object.entries(groups).map(([doc, items]) => (
            <div key={doc} className="grp">
              <h5>{doc}</h5>
              {items.map((h) => (
                <div key={h.id} className={`hi ${rec?.id === h.id ? "on" : ""}`}>
                  <button className="link" onClick={() => api.get(h.id).then(setRec)}>
                    <span>{h.original} → {h.revised}</span>
                    <small>{new Date(h.created_at).toLocaleString("pt-BR")} · +{h.summary.added + h.summary.modified} / −{h.summary.removed}</small>
                  </button>
                  <button className="x" title="Remover" onClick={() => api.remove(h.id).then(() => { if (rec?.id === h.id) setRec(null); load(); })}>×</button>
                </div>
              ))}
            </div>
          ))}
        </aside>
      </main>
    </div>
  );
}
