import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const decisions = {
  known: "Bilinen",
  unknown_candidate: "Bilinmeyen adayı",
  insufficient_data: "Yetersiz veri",
  boundary_window: "Sınır penceresi",
};
const phases = { uploading: "Yükleniyor", queued: "Sırada", running: "Analiz ediliyor",
  completed: "Tamamlandı", failed: "Başarısız" };
const pageSize = 25;
const number = new Intl.NumberFormat("tr-TR");
const date = new Intl.DateTimeFormat("tr-TR", { dateStyle: "short", timeStyle: "short", timeZone: "UTC" });
const uuid = /^[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}$/i;
const noWindows = [];

async function request(path, token, options = {}) {
  let response;
  try {
    response = await fetch(`/api${path}`, {
      ...options, headers: { Authorization: `Bearer ${token}`, ...options.headers },
    });
  } catch (error) {
    if (options.signal?.aborted) throw error;
    throw new Error("Yerel API’ye bağlanılamadı.");
  }
  if (response.ok) return response.json();
  const messages = {
    400: "Dosya okunamadı veya bu kayıt yüklemeye kapalı.", 401: "API tokenı geçersiz.",
    404: "Bu analiz bulunamadı veya saklama sınırını aştı.",
    413: "Dosya 512 MiB yükleme sınırını aşıyor.", 429: "Analiz sırası dolu. Biraz sonra tekrar dene.",
  };
  throw new Error(messages[response.status] || "API yanıt vermedi. Yerel hizmeti kontrol et.");
}

function ResultTable({ windows, ready, busy }) {
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(0);
  const selected = useMemo(() => {
    const term = query.trim().toLowerCase();
    return windows.filter((row) => (filter === "all" || row.status === filter)
      && (`${row.mac} ${row.label ?? ""}`.toLowerCase().includes(term)));
  }, [windows, filter, query]);
  const pageCount = Math.max(1, Math.ceil(selected.length / pageSize));

  return <section className="results" aria-label="Pencere tablosu">
    <div className="filters">
      <label htmlFor="decision-filter">Karar</label>
      <select id="decision-filter" value={filter} onChange={(e) => { setFilter(e.target.value); setPage(0); }}>
        <option value="all">Tüm kararlar</option>
        {Object.entries(decisions).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select>
      <input aria-label="Cihaz veya sınıf ara" type="search" value={query} placeholder="MAC adresi veya sınıf ara" onChange={(e) => {
        setQuery(e.target.value); setPage(0);
      }} />
    </div>
    <div className="table-scroll" role="region" aria-label="Kaydırılabilir sonuç tablosu" tabIndex={0}>
      <table>
        <thead><tr><th>Cihaz (MAC)</th><th>Başlangıç (UTC)</th><th>Paket</th><th>Karar</th><th>Sınıf</th><th>Güven</th></tr></thead>
        <tbody>{selected.slice(page * pageSize, (page + 1) * pageSize).map((row) =>
          <tr key={`${row.mac}/${row.window_start_utc}`}>
            <td className="mono">{row.mac}</td><td>{date.format(new Date(row.window_start_utc))}</td>
            <td>{number.format(row.packet_count)}</td>
            <td><span className={`decision ${row.status}`}>{decisions[row.status]}</span></td>
            <td>{row.label ?? "—"}</td>
            <td>{row.confidence === null ? "—" : `%${number.format(Math.round(row.confidence * 1000) / 10)}`}</td>
          </tr>)}
          {selected.length === 0 && <tr><td colSpan="6" className="empty-row">
            <strong>{busy ? "Sonuç bekleniyor" : ready
              ? (windows.length ? "Filtreye uyan pencere yok." : "Bu kayıtta pencere bulunamadı.")
              : "Açık analiz yok"}</strong>
            {!ready && !busy && <p>Bir PCAP yükle veya kayıtlı bir analizi kimliğiyle aç.</p>}
          </td></tr>}
        </tbody>
      </table>
    </div>
    {!!selected.length && <div className="table-footer">
      <span>{number.format(page * pageSize + 1)}–{number.format(Math.min((page + 1) * pageSize, selected.length))} / {number.format(selected.length)} pencere</span>
      {pageCount > 1 && <div className="pagination">
        <button type="button" className="secondary" disabled={page === 0} onClick={() => setPage(page - 1)}>Önceki</button>
        <button type="button" className="secondary" disabled={page + 1 >= pageCount} onClick={() => setPage(page + 1)}>Sonraki</button>
      </div>}
    </div>}
  </section>;
}

function App() {
  const [token, setToken] = useState("");
  const [file, setFile] = useState(null);
  const [lookup, setLookup] = useState("");
  const [job, setJob] = useState(null);
  const [phase, setPhase] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const busy = Boolean(job) || phase === "uploading";
  const windows = result?.windows ?? noWindows;
  const counts = useMemo(() => ({
    devices: new Set(windows.map((row) => row.mac)).size,
    known: windows.filter((row) => row.status === "known").length,
    unknown: windows.filter((row) => row.status === "unknown_candidate").length,
  }), [windows]);

  useEffect(() => {
    if (!job) return;
    const controller = new AbortController();
    let timer;
    async function poll() {
      try {
        const url = `/analyses/${job.id}`;
        const options = { signal: controller.signal };
        const status = await request(url, job.token, options);
        if (controller.signal.aborted) return;
        setPhase(status.status);
        if (status.status === "completed") {
          const payload = await request(`${url}/result`, job.token, options);
          if (controller.signal.aborted) return;
          setResult({ ...payload, id: job.id });
          setJob(null);
        } else if (status.status === "failed") {
          setError(status.error === "analysis_interrupted"
            ? "Analiz sunucu yeniden başlatılırken kesildi. Yeniden yükleyebilirsin."
            : "Analiz tamamlanamadı. PCAP dosyasını ve yerel modelin hazır olduğunu kontrol et.");
          setJob(null);
        } else {
          timer = setTimeout(poll, 1500);
        }
      } catch (err) {
        if (controller.signal.aborted) return;
        setError(err.message);
        setPhase("");
        setJob(null);
      }
    }
    poll();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [job]);

  async function upload(event) {
    event.preventDefault();
    if (busy) return;
    setError("");
    if (!token.trim() || !file) return setError("Bir PCAP dosyası ve API tokenı gir.");
    if (file.name.includes("16-09-25")) return setError("Nihai test kaydı yüklemeye kapalı.");
    if (file.size > 512 * 1024 * 1024) return setError("Dosya 512 MiB yükleme sınırını aşıyor.");
    setPhase("uploading");
    setResult(null);
    try {
      const response = await request("/analyses", token.trim(), {
        method: "POST", body: file,
        headers: { "Content-Type": "application/octet-stream", "X-Capture-Name": encodeURIComponent(file.name) },
      });
      setLookup(response.id);
      setPhase(response.status);
      setJob({ id: response.id, token: token.trim() });
    } catch (err) {
      setError(err.message);
      setPhase("");
    }
  }

  function openAnalysis(event) {
    event.preventDefault();
    if (busy) return;
    setError("");
    if (!token.trim() || !uuid.test(lookup.trim())) return setError("API tokenı ve geçerli bir analiz kimliği gir.");
    setResult(null);
    setPhase("queued");
    setJob({ id: lookup.trim(), token: token.trim() });
  }

  return <>
    <header className="masthead"><span>IoT / Trafik analizi</span><span className="environment">Yerel oturum</span></header>
    <main className="shell">
      <aside className="rail" aria-label="Analiz işlemleri">
        <section aria-labelledby="upload-title">
          <h2 id="upload-title">Yeni kayıt</h2>
          <form onSubmit={upload}>
            <label>API tokenı<input type="password" autoComplete="off" placeholder="Yerel API tokenını gir" value={token}
              disabled={busy} onChange={(e) => setToken(e.target.value)} /></label>
            <label><span>PCAP dosyası</span><input type="file" accept=".pcap,.pcapng,.cap" disabled={busy}
              onChange={(e) => setFile(e.target.files[0] ?? null)} /></label>
            <small className="muted">PCAP / PCAPNG · En fazla 512 MiB</small>
            <button type="submit" disabled={busy}>{busy ? "Analiz sürüyor…" : "Analizi başlat"}</button>
          </form>
        </section>
        <section className="progress" aria-labelledby="status-title">
          <h2 id="status-title">Kayıtlı analiz</h2>
          <form className="lookup" onSubmit={openAnalysis}>
            <label>Analiz kimliği<input className="mono" value={lookup} disabled={busy} onChange={(e) => setLookup(e.target.value)}
              placeholder="Analiz kimliğini yapıştır" /></label>
            <button type="submit" className="secondary" disabled={busy}>Sorgula</button>
          </form>
          <div className={`status-banner ${busy ? "active" : ""}`} role="status">
            <span aria-hidden="true" />{phases[phase] ?? "Analiz seçilmedi"}
          </div>
          {error && <p className="error" role="alert">{error}</p>}
        </section>
      </aside>
      <section className="workspace" aria-labelledby="table-title">
        <h1 id="table-title">Pencere sonuçları</h1>
        {result && <dl className="summary" aria-label="Analiz özeti">
          <div><dt>Cihaz</dt><dd>{number.format(counts.devices)}</dd></div>
          <div><dt>Bilinen pencere</dt><dd>{number.format(counts.known)}</dd></div>
          <div><dt>Bilinmeyen aday penceresi</dt><dd>{number.format(counts.unknown)}</dd></div>
        </dl>}
        <ResultTable key={result?.id ?? "empty"} windows={windows} ready={Boolean(result)} busy={busy} />
        {result && <p className="provisional">Geçici model: <span>{result.candidate}</span> · Bilinmeyen adayı saldırı tespiti değildir.</p>}
      </section>
    </main>
  </>;
}

createRoot(document.getElementById("root")).render(<App />);
