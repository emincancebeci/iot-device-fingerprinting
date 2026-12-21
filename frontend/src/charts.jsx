import React, { useEffect, useMemo, useRef } from "react";
import { BarController, BarElement, CategoryScale, Chart, LinearScale, Tooltip } from "chart.js";
import { deviceGroups, timeline } from "./chart-data.js";

Chart.register(BarController, BarElement, CategoryScale, LinearScale, Tooltip);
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
  return <section className="chart">
    <h2>Cihaz türü dağılımı</h2>
    <p>{format.format(devices.length)} cihaz · Son puanlanan karar</p>
    {devices.length ? <ul className="distribution">
      {groups.map(([name, count]) => {
        const tone = name === "Bilinmeyen adayı" ? "unknown" : name === "Puanlanmadı" ? "unscored" : "known";
        return <li key={name}>
          <span>{name}</span>
          <span className="track" aria-hidden="true">
            <i className={tone} style={{ width: `${100 * count / devices.length}%` }} />
          </span>
          <b>{format.format(count)}</b>
        </li>;
      })}
    </ul> : <p className="no-chart">Bu seçimde cihaz yok.</p>}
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
      backgroundColor: "#be8e57", hoverBackgroundColor: "#946438", borderRadius: 4,
    }] },
    options: { ...basic, scales: {
      x: { grid: { display: false }, ticks: { maxRotation: 0, maxTicksLimit: sameDay ? 6 : 3,
        callback(index) { return sameDay ? labels[index].slice(-5) : labels[index]; } } },
      y: { beginAtZero: true, border: { display: false }, grid: { color: "#ecedef" },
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
