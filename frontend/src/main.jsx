import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { deviceHistory } from "./device-history.js";
import { confidence, Results } from "./results.jsx";
import "./style.css";

const number = new Intl.NumberFormat("tr-TR");
const phases = { uploading: "Yükleniyor", queued: "Sırada", running: "Analiz ediliyor",
  completed: "Tamamlandı", failed: "Başarısız" };
const uuid = /^[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}$/i;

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
      ? <>Son puanlanan pencere · <strong>{latest.label ?? "Bilinmeyen adayı"}</strong> · {confidence(latest.confidence)}</>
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
  const opener = useRef(null);
  const busy = Boolean(job) || phase === "uploading";
  const hasDevice = Boolean(result && selectedMac);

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
          setResult({ ...payload, devices, alerts, id: job.id });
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
          <h1 id="table-title">{result ? "Analiz özeti" : "Trafik analizi"}</h1>
          {result
            ? <Results key={result.id} result={result} onDeviceSelect={selectDevice} />
            : <p className="empty-row">{busy ? "Sonuç bekleniyor…" : "Bir PCAP yükle veya kayıtlı bir analizi kimliğiyle aç."}</p>}
        </div>
        {hasDevice && <DeviceDetails mac={selectedMac} result={result} onBack={backToResults} />}
        {result && <p className="provisional">Model · <span>{result.candidate}</span> · Eşik {confidence(result.threshold)}<br />
          Uyarılar modelin düşük güvenli pencerelerini gösterir. Saldırı tespiti yapılmaz.</p>}
      </section>
    </main>
  </>;
}

createRoot(document.getElementById("root")).render(<App />);
