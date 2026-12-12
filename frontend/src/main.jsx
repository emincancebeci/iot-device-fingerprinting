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

function ResultTable({ windows }) {
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(0);
  const selected = useMemo(() => {
    const term = query.trim().toLowerCase();
    return windows.filter((row) => (filter === "all" || row.status === filter)
      && (`${row.mac} ${row.label ?? ""}`.toLowerCase().includes(term)));
  }, [windows, filter, query]);
  const pageCount = Math.max(1, Math.ceil(selected.length / pageSize));

  return <section className="card results" aria-labelledby="table-title">
    <div className="section-head">
      <div><h2 id="table-title">Pencere sonuçları</h2><p>Cihaz adresi, sınıf tahmini ve güven skoru</p></div>
      <span className="count-label">{number.format(selected.length)} pencere</span>
    </div>
    <div className="filters">
      <label>Karar<select value={filter} onChange={(e) => { setFilter(e.target.value); setPage(0); }}>
        <option value="all">Tüm kararlar</option>
        {Object.entries(decisions).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select></label>
      <label>Cihaz veya sınıf ara<input value={query} placeholder="MAC adresi veya sınıf" onChange={(e) => {
        setQuery(e.target.value); setPage(0);
      }} /></label>
    </div>
    <div className="table-scroll">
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
            {windows.length ? "Filtreye uyan pencere yok." : "Henüz görüntülenecek pencere yok."}
          </td></tr>}
        </tbody>
      </table>
    </div>
    {pageCount > 1 && <div className="pagination">
      <button type="button" className="secondary" disabled={page === 0} onClick={() => setPage(page - 1)}>Önceki</button>
      <span>{page + 1} / {pageCount}</span>
      <button type="button" className="secondary" disabled={page + 1 >= pageCount} onClick={() => setPage(page + 1)}>Sonraki</button>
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
    <header className="masthead">
      <div className="shell masthead-inner">
        <div className="brand"><span className="brand-icon" aria-hidden="true"><i /><i /><i /></span> IoT Trafik Analizi</div>
        <span className="environment"><i /> Yerel analiz</span>
      </div>
    </header>
    <main className="shell">
      <div className="intro">
        <h1>Bir kaydı incele</h1>
        <p>PCAP kaydını yükle ve cihaz tahminlerini pencere bazında incele.</p>
      </div>
      <div className="overview">
        <section className="card capture" aria-labelledby="upload-title">
          <div className="section-head"><div><h2 id="upload-title">PCAP yükle</h2><p>PCAP veya PCAPNG · En fazla 512 MiB</p></div></div>
          <form onSubmit={upload}>
            <label>API tokenı<input type="password" autoComplete="off" placeholder="Yerel API tokenını gir" value={token}
              disabled={busy} onChange={(e) => setToken(e.target.value)} /></label>
            <label className="file-box"><span>PCAP dosyası</span><input type="file" accept=".pcap,.pcapng,.cap" disabled={busy}
              onChange={(e) => setFile(e.target.files[0] ?? null)} /></label>
            <button type="submit" disabled={busy}>{busy ? "Analiz sürüyor…" : "Analizi başlat"}</button>
          </form>
        </section>
        <section className="card progress" aria-labelledby="status-title">
          <div className="section-head"><div><h2 id="status-title">Analiz durumu</h2>
            <p>Mevcut bir analizi kimliğiyle de açabilirsin.</p></div></div>
          <div className={`status-banner ${busy ? "active" : ""}`} role="status">
            <span aria-hidden="true" />{phases[phase] ?? "Analiz seçilmedi"}
          </div>
          <form className="lookup" onSubmit={openAnalysis}>
            <label>Analiz kimliği<input className="mono" value={lookup} disabled={busy} onChange={(e) => setLookup(e.target.value)}
              placeholder="Analiz kimliğini yapıştır" /></label>
            <button type="submit" className="secondary" disabled={busy}>Sorgula</button>
          </form>
          {error && <p className="error" role="alert">{error}</p>}
          {result && <p className="provisional">Geçici model: <span>{result.candidate}</span>. Bilinmeyen adayı bir saldırı tespiti değildir.</p>}
        </section>
      </div>
      <div className="summary" aria-label="Analiz özeti">
        <div className="card metric"><span>Cihaz</span><strong>{result ? number.format(counts.devices) : "—"}</strong><small>Benzersiz MAC adresi</small></div>
        <div className="card metric known-tone"><span>Bilinen</span><strong>{result ? number.format(counts.known) : "—"}</strong><small>Bilinen sınıfa atanan pencere</small></div>
        <div className="card metric unknown-tone"><span>Bilinmeyen adayı</span><strong>{result ? number.format(counts.unknown) : "—"}</strong><small>Eşik altındaki pencere</small></div>
      </div>
      <ResultTable key={result?.id ?? "empty"} windows={windows} />
    </main>
  </>;
}

createRoot(document.getElementById("root")).render(<App />);
