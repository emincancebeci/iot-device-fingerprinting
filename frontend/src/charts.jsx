import React, { useEffect, useMemo, useRef } from "react";
import { ArcElement, BarController, BarElement, CategoryScale, Chart, DoughnutController, LinearScale, Tooltip } from "chart.js";
import { deviceGroups, timeline } from "./chart-data.js";

Chart.register(ArcElement, BarController, BarElement, CategoryScale, DoughnutController, LinearScale, Tooltip);
const palette = ["#087d77", "#4563ba", "#8a57a7", "#2f89ba", "#b45676", "#75a454", "#586580", "#875138"];
const format = new Intl.NumberFormat("tr-TR");
const stamp = new Intl.DateTimeFormat("tr-TR", { timeZone: "UTC", dateStyle: "short", timeStyle: "short" });

function Canvas({ config, label }) {
  const canvas = useRef(null);
  useEffect(() => {
    const chart = new Chart(canvas.current, config);
    return () => chart.destroy();
  }, [config]);
  return <canvas ref={canvas} role="img" aria-label={label} />;
}

const basic = { responsive: true, maintainAspectRatio: false, animation: false };

function Distribution({ devices }) {
  const groups = useMemo(() => deviceGroups(devices), [devices]);
  const colors = groups.map(([name], index) => name === "Bilinmeyen adayı" ? "#db8429"
    : name === "Puanlanmadı" ? "#bac7d2" : palette[index % palette.length]);
  const config = {
    type: "doughnut",
    data: { labels: groups.map(([name]) => name), datasets: [{
      data: groups.map(([, n]) => n), backgroundColor: colors, borderWidth: 2, borderColor: "#fff",
    }] },
    options: { ...basic, cutout: "72%", plugins: { tooltip: { enabled: false } } },
  };
  return <section className="chart">
    <h2>Cihaz türü dağılımı</h2>
    <p>Her MAC için seçimdeki son puanlanan karar</p>
    {devices.length ? <div className="distribution">
      <div className="ring">
        <Canvas config={config} label="Cihaz türlerinin dağılımı, sayılar yanındaki listede" />
        <strong>{format.format(devices.length)}<small>cihaz</small></strong>
      </div>
      <ul>{groups.map(([name, n], index) => <li key={name}>
        <i style={{ background: colors[index] }} /><span>{name}</span><b>{format.format(n)}</b>
      </li>)}</ul>
    </div> : <p className="no-chart">Bu seçimde cihaz yok.</p>}
  </section>;
}

function AlertTimeline({ windows, alerts }) {
  const buckets = useMemo(() => timeline(windows, alerts), [windows, alerts]);
  const step = buckets[0]?.minutes;
  const unit = step >= 1440 ? `${step / 1440} gün` : step >= 60 ? `${step / 60} saat` : `${step} dk`;
  const labels = buckets.map(({ from }) => stamp.format(from));
  const sameDay = buckets.length && new Date(buckets[0].from).toISOString().slice(0, 10)
    === new Date(buckets.at(-1).from).toISOString().slice(0, 10);
  const config = {
    type: "bar",
    data: { labels, datasets: [{
      label: "Uyarı", data: buckets.map((b) => b.count), maxBarThickness: 34,
      backgroundColor: "#dc872f", hoverBackgroundColor: "#ab5911", borderRadius: 4,
    }] },
    options: { ...basic, scales: {
      x: { grid: { display: false }, ticks: { maxRotation: 0, maxTicksLimit: sameDay ? 6 : 3,
        callback(index) { return sameDay ? labels[index].slice(-5) : labels[index]; } } },
      y: { beginAtZero: true, border: { display: false }, grid: { color: "#e9eff2" },
        ticks: { precision: 0, maxTicksLimit: 5 } },
    } },
  };
  return <section className="chart">
    <h2>Zamana göre uyarılar</h2>
    <p>{format.format(alerts.length)} düşük güvenli pencere{step ? ` · ${unit} aralık · UTC` : ""}</p>
    {alerts.length ? <div className="timeline">
      <Canvas config={config} label={buckets.map((b, i) => `${labels[i]} UTC, ${b.count} uyarı`).join(". ")} />
    </div> : <p className="no-chart">Bu seçimde uyarı yok.</p>}
  </section>;
}

export const Charts = React.memo(function Charts({ selection }) {
  return <div className="charts">
    <Distribution devices={selection.devices} />
    <AlertTimeline windows={selection.windows} alerts={selection.alerts} />
  </div>;
});
