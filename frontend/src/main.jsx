import React, { useEffect, useId, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { deviceHistory } from "./device-history.js";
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

function formatConfidence(value) {
  return value === null ? "—" : `%${number.format(Math.round(value * 1000) / 10)}`;
}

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

function ResultTable({ windows, ready, busy, onDeviceSelect }) {
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(0);
  const filterId = useId();
  const searchMac = Boolean(onDeviceSelect);
  const selected = useMemo(() => {
    const term = query.trim().toLowerCase();
    return windows.filter((row) => (filter === "all" || row.status === filter)
      && ((row.label ?? "").toLowerCase().includes(term) || (searchMac && row.mac.toLowerCase().includes(term))));
  }, [windows, filter, query, searchMac]);
  const pageCount = Math.max(1, Math.ceil(selected.length / pageSize));

  return <section className="results" aria-label="Pencere tablosu">
    <div className="filters">
      <label htmlFor={filterId}>Karar</label>
      <select id={filterId} value={filter} onChange={(e) => { setFilter(e.target.value); setPage(0); }}>
        <option value="all">Tüm kararlar</option>
        {Object.entries(decisions).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select>
      <input aria-label={onDeviceSelect ? "Cihaz veya sınıf ara" : "Sınıf ara"} type="search"
        value={query} placeholder={onDeviceSelect ? "MAC adresi veya sınıf ara" : "Sınıf ara"} onChange={(e) => {
        setQuery(e.target.value); setPage(0);
      }} />
    </div>
    <div className="table-scroll" role="region" aria-label="Kaydırılabilir sonuç tablosu" tabIndex={0}>
      <table>
        <thead><tr>{onDeviceSelect && <th>Cihaz (MAC)</th>}<th>Başlangıç (UTC)</th><th>Paket</th><th>Karar</th><th>Sınıf</th><th>Güven</th></tr></thead>
        <tbody>{selected.slice(page * pageSize, (page + 1) * pageSize).map((row) =>
          <tr key={`${row.mac}/${row.window_start_utc}`}>
            {onDeviceSelect && <td><button type="button" className="device-link mono"
              onClick={(e) => onDeviceSelect(row.mac, e.currentTarget)}>{row.mac}</button></td>}
            <td>{date.format(new Date(row.window_start_utc))}</td>
            <td>{number.format(row.packet_count)}</td>
            <td><span className={`decision ${row.status}`}>{decisions[row.status]}</span></td>
            <td>{row.label ?? "—"}</td>
            <td>{formatConfidence(row.confidence)}</td>
          </tr>)}
          {selected.length === 0 && <tr><td colSpan={onDeviceSelect ? 6 : 5} className="empty-row">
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

function DeviceDetails({ mac, history, onBack }) {
  const title = useRef(null);
  useEffect(() => { title.current?.focus(); }, []);
  const latest = history.latestScored;

  return <>
    <button type="button" className="secondary back-button" onClick={onBack}>Tüm pencerelere dön</button>
    <h1 id="device-title" className="mono device-title" tabIndex={-1} ref={title}>{mac}</h1>
    <dl className="summary" aria-label="Cihaz özeti">
      <div><dt>Bilinen</dt><dd>{number.format(history.known)}</dd></div>
      <div><dt>Bilinmeyen adayı</dt><dd>{number.format(history.unknown)}</dd></div>
      <div><dt>Puanlanmayan</dt><dd>{number.format(history.unscored)}</dd></div>
    </dl>
    <p className="device-latest">{latest
      ? <>Son puanlanan pencere: <strong>{latest.label ?? decisions[latest.status]}</strong> · {formatConfidence(latest.confidence)}</>
      : "Bu cihazda puanlanan pencere yok."}</p>
    <ResultTable windows={history.rows} ready busy={false} />
  </>;
}

function App() {
  const [token, setToken] = useState("");
  const [file, setFile] = useState(null);
  const [lookup, setLookup] = useState("");
  const [job, setJob] = useState(null);
  const [phase, setPhase] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [selectedMac, setSelectedMac] = useState(null);
  const opener = useRef(null);
  const busy = Boolean(job) || phase === "uploading";
  const windows = result?.windows ?? noWindows;
  const history = useMemo(() => selectedMac ? deviceHistory(windows, selectedMac) : null, [windows, selectedMac]);
  const hasDevice = Boolean(history?.rows.length);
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
            : "Analiz tamamlanamadı. Kaydın Ethernet PCAP/PCAPNG biçiminde ve yerel modelin hazır olduğunu kontrol et.");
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
    setSelectedMac(null);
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
    setSelectedMac(null);
    setResult(null);
    setPhase("queued");
    setJob({ id: lookup.trim(), token: token.trim() });
  }

  function selectDevice(mac, button) {
    opener.current = button;
    setSelectedMac(mac);
  }

  function backToResults() {
    setSelectedMac(null);
    requestAnimationFrame(() => opener.current?.focus());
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
      <section className="workspace" aria-labelledby={hasDevice ? "device-title" : "table-title"}>
        <div hidden={hasDevice}>
          <h1 id="table-title">Pencere sonuçları</h1>
          {result && <dl className="summary" aria-label="Analiz özeti">
            <div><dt>Cihaz</dt><dd>{number.format(counts.devices)}</dd></div>
            <div><dt>Bilinen pencere</dt><dd>{number.format(counts.known)}</dd></div>
            <div><dt>Bilinmeyen aday penceresi</dt><dd>{number.format(counts.unknown)}</dd></div>
          </dl>}
          <ResultTable key={result?.id ?? "empty"} windows={windows} ready={Boolean(result)} busy={busy} onDeviceSelect={selectDevice} />
        </div>
        {hasDevice && <DeviceDetails mac={selectedMac} history={history} onBack={backToResults} />}
        {result && <p className="provisional">Geçici model: <span>{result.candidate}</span> · Bilinmeyen adayı saldırı tespiti değildir.</p>}
      </section>
    </main>
  </>;
}

createRoot(document.getElementById("root")).render(<App />);
