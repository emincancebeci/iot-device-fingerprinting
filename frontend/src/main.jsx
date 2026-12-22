import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { deviceHistory } from "./device-history.js";
import { recentMeta, recentStatusLabel, recentTitle } from "./recent-analyses.js";
import { Results } from "./results.jsx";
import { confidence } from "./decision.js";
import "./style.css";

const number = new Intl.NumberFormat("tr-TR");
const phases = { uploading: "Yükleniyor", queued: "Sırada", running: "Analiz ediliyor",
  completed: "Tamamlandı", failed: "Başarısız" };
const uuid = /^[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}$/i;

function CapturePrompt({ file, busy, input, onFile }) {
  const [dragging, setDragging] = useState(false);
  return <div className={`capture-prompt ${dragging ? "dragging" : ""}`}
    onDragOver={(event) => { event.preventDefault(); if (!busy) setDragging(true); }}
    onDragLeave={() => setDragging(false)}
    onDrop={(event) => {
      event.preventDefault();
      setDragging(false);
      if (busy || !event.dataTransfer.files.length) return;
      const transfer = new DataTransfer();
      transfer.items.add(event.dataTransfer.files[0]);
      input.current.files = transfer.files;
      onFile(input.current.files[0]);
    }}>
    <svg aria-hidden="true" width="72" height="72" viewBox="0 0 72 72" fill="none" stroke="currentColor" strokeWidth="2">
      <rect width="72" height="72" rx="21" fill="#def3f0" stroke="none" />
      <path d="M22 33V17h20l9 9v29H22V44M41 17v11h10M16 39h11l4-9 5 16 4-7h6" strokeLinejoin="round" />
    </svg>
    <h2>{busy ? "Analiz sürüyor" : file ? file.name : "PCAP kaydını buraya bırak"}</h2>
    <p>{busy ? "Pencereler hazır olduğunda sonuçlar burada görünecek."
      : file ? "API tokenını girip analizi başlatabilirsin." : "Ethernet trafiği içeren bir PCAP veya PCAPNG dosyası seç."}</p>
    {!busy && <button type="button" className="secondary" onClick={() => input.current.click()}>
      {file ? "Dosyayı değiştir" : "Dosya seç"}
    </button>}
  </div>;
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

function DeviceDetails({ mac, result, onBack }) {
  const history = useMemo(() => deviceHistory(result.windows, mac), [result, mac]);
  const detail = useMemo(() => ({
    threshold: result.threshold,
    windows: history.rows,
    devices: result.devices.filter((row) => row.mac === mac),
    alerts: result.alerts.filter((row) => row.mac === mac),
  }), [result, mac, history]);
  const title = useRef(null);
  useEffect(() => { title.current?.focus(); }, []);
  const latest = history.latestScored;

  return <>
    <button type="button" className="secondary back-button" onClick={onBack}>Sonuçlara dön</button>
    <h1 id="device-title" className="mono device-title" tabIndex={-1} ref={title}>{mac}</h1>
    <dl className="summary" aria-label="Cihaz özeti">
      <div><dt>Bilinen</dt><dd>{number.format(history.known)}</dd></div>
      <div><dt>Bilinmeyen adayı</dt><dd>{number.format(history.unknown)}</dd></div>
      <div><dt>Puanlanmayan</dt><dd>{number.format(history.unscored)}</dd></div>
    </dl>
    <p className="device-latest">{latest
      ? <>Son puanlanan pencere · <strong>{latest.label ?? "Bilinmeyen adayı"}</strong> · {confidence(latest.confidence, result.threshold)}</>
      : "Bu cihazda puanlanan pencere yok."}</p>
    <Results result={detail} />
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
  const [showForm, setShowForm] = useState(false);
  const [recent, setRecent] = useState(null);
  const [loadingRecent, setLoadingRecent] = useState(false);
  const [recentError, setRecentError] = useState("");
  const input = useRef(null);
  const opener = useRef(null);
  const busy = Boolean(job) || phase === "uploading";
  const hasDevice = Boolean(result && selectedMac);

  async function refreshRecent(activeToken, { silent = false } = {}) {
    const secret = (activeToken ?? token).trim();
    if (!secret) {
      if (!silent) setRecentError("Son analizleri görmek için API tokenı gir.");
      return;
    }
    if (!silent) {
      setLoadingRecent(true);
      setRecentError("");
    }
    try {
      const items = await request("/analyses", secret);
      setRecent(items);
      if (!silent) setRecentError("");
    } catch (err) {
      if (!silent) setRecentError(err.message);
    } finally {
      if (!silent) setLoadingRecent(false);
    }
  }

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
          const [payload, devices, alerts] = await Promise.all(
            ["result", "devices", "alerts"].map((key) => request(`${url}/${key}`, job.token, options)),
          );
          if (controller.signal.aborted) return;
          setResult({ ...payload, devices, alerts, id: job.id, captureName: job.captureName ?? null });
          setShowForm(false);
          setJob(null);
          refreshRecent(job.token, { silent: true });
        } else if (status.status === "failed") {
          setError(status.error === "analysis_interrupted"
            ? "Analiz sunucu yeniden başlatılırken kesildi. Yeniden yükleyebilirsin."
            : "Analiz tamamlanamadı. Kaydın Ethernet PCAP/PCAPNG biçiminde ve yerel modelin hazır olduğunu kontrol et.");
          setJob(null);
          refreshRecent(job.token, { silent: true });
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
      setJob({ id: response.id, token: token.trim(), captureName: file.name });
      refreshRecent(token.trim(), { silent: true });
    } catch (err) {
      setError(err.message);
      setPhase("");
    }
  }

  function startLookup(id, captureName = null) {
    if (busy) return;
    setError("");
    if (!token.trim() || !uuid.test(id)) return setError("API tokenı ve geçerli bir analiz kimliği gir.");
    setLookup(id);
    setSelectedMac(null);
    setResult(null);
    setPhase("queued");
    setJob({ id, token: token.trim(), captureName });
  }

  function openAnalysis(event) {
    event.preventDefault();
    const id = lookup.trim();
    const known = recent?.find((item) => item.id === id);
    startLookup(id, known?.capture_name ?? null);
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
    <header className="masthead">
      <div className="brand">
        <svg aria-hidden="true" width="32" height="32" viewBox="0 0 32 32">
          <rect width="32" height="32" rx="9" fill="#336762" />
          <path d="M5 16h5l3-8 5 16 3-8h6" fill="none" stroke="#fff" strokeWidth="2.5" strokeLinejoin="round" />
        </svg>
        IoT Trafik Analizi
      </div>
      <div className="session">
        <span className="environment">Yerel oturum</span>
        {result && <button type="button" className="secondary toggle" aria-expanded={showForm}
          aria-controls="actions" onClick={() => setShowForm(!showForm)}>
          {showForm ? "İşlemleri kapat" : "Yeni kayıt / Sorgula"}
        </button>}
      </div>
    </header>
    <main className={result && !showForm ? "shell reading" : "shell"}>
      <aside id="actions" className="rail" hidden={Boolean(result && !showForm)} aria-label="Analiz işlemleri">
        <section aria-labelledby="upload-title">
          <h2 id="upload-title">Yeni kayıt</h2>
          <form onSubmit={upload}>
            <label>API tokenı<input type="password" autoComplete="off" placeholder="Yerel API tokenını gir" value={token}
              disabled={busy} onChange={(e) => setToken(e.target.value)} /></label>
            <details className="token-help">
              <summary>Token neden gerekli?</summary>
              <p>Yerel sunucu, dosya yüklemek ve kayıtlı analizleri okumak için bu anahtarı ister.
                Panel anahtarı sayfa açıkken bellekte tutar.</p>
            </details>
            <label><span>PCAP dosyası</span><input ref={input} type="file" accept=".pcap,.pcapng,.cap" disabled={busy}
              onChange={(e) => setFile(e.target.files[0] ?? null)} /></label>
            <small className="muted">PCAP / PCAPNG · En fazla 512 MiB</small>
            <button type="submit" disabled={busy}>{busy ? "Analiz sürüyor…" : "Analizi başlat"}</button>
          </form>
        </section>
        <section className="progress" aria-labelledby="status-title">
          <h2 id="status-title">Kayıtlı analiz</h2>
          <form className="lookup" onSubmit={openAnalysis}>
            <label>Analiz kimliği<input className="mono" value={lookup} disabled={busy} onChange={(e) => setLookup(e.target.value)}
              placeholder="Kimliği yapıştır" /></label>
            <button type="submit" className="secondary" disabled={busy}>Sorgula</button>
          </form>
          <div className={`status-banner ${phase}`} role="status">
            <span aria-hidden="true" />{phases[phase] ?? "Analiz seçilmedi"}
          </div>
          {error && <p className="error" role="alert">{error}</p>}
        </section>
        <section className="recent" aria-labelledby="recent-title">
          <div className="recent-header">
            <h2 id="recent-title">Son analizler</h2>
            <button type="button" className="secondary recent-refresh" disabled={busy || loadingRecent}
              onClick={() => refreshRecent()}>
              {loadingRecent ? "Yükleniyor…" : recent ? "Yenile" : "Listele"}
            </button>
          </div>
          {recentError && <p className="error" role="alert">{recentError}</p>}
          {recent === null
            ? <p className="muted recent-empty">Token girdikten sonra kayıtlı son analizleri tek tıkla açabilirsin.</p>
            : recent.length === 0
              ? <p className="muted recent-empty">Kayıtlı analiz bulunmuyor.</p>
              : <ul role="list" className="recent-list">
                {recent.map((item) => {
                  const active = result?.id === item.id;
                  return <li key={item.id}>
                    <button type="button" className="recent-item" disabled={busy}
                      aria-current={active ? "true" : undefined}
                      onClick={() => startLookup(item.id, item.capture_name)}>
                      <span className="recent-top">
                        <strong className="recent-name">{recentTitle(item)}</strong>
                        <span className={`recent-state ${item.status}`}>{recentStatusLabel(item.status)}</span>
                      </span>
                      <span className="recent-meta">{recentMeta(item)}</span>
                    </button>
                  </li>;
                })}
              </ul>}
        </section>
      </aside>
      <section className="workspace" aria-labelledby={hasDevice ? "device-title" : "table-title"}>
        <div hidden={hasDevice}>
          <div className="workspace-title">
            <h1 id="table-title">{result ? (result.captureName || "Analiz özeti") : "Cihazları tanı"}</h1>
            {result && <span className="analysis-id">Analiz kimliği <code>{result.id}</code></span>}
          </div>
          {result
            ? <Results key={result.id} result={result} onDeviceSelect={selectDevice} />
            : <>
              <p className="intro">Ağ kaydındaki cihazları, güven skorlarını ve düşük güvenli dakikaları incele.</p>
              <CapturePrompt file={file} busy={busy} input={input} onFile={setFile} />
              <p className="provisional">Her cihaz için 60 saniyelik pencereler oluşturulur. İlk ve son dakika ile beşten az paket içeren dakikalar puanlanmaz.</p>
            </>}
        </div>
        {hasDevice && <DeviceDetails mac={selectedMac} result={result} onBack={backToResults} />}
        {result && <p className="provisional">Model · <span>{result.candidate}</span> · Eşik {confidence(result.threshold)}</p>}
      </section>
    </main>
  </>;
}

createRoot(document.getElementById("root")).render(<App />);
