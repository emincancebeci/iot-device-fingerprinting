import React, { useEffect, useMemo, useRef } from "react";
import {
  BarController, BarElement, CategoryScale, Chart, LinearScale, LineController, LineElement, PointElement, Tooltip,
} from "chart.js";
import { deviceGroups, timeline } from "./chart-data.js";
import { confidence } from "./decision.js";
import { deviceDrift, formatDelta } from "./device-drift.js";

Chart.register(
  BarController, BarElement, CategoryScale, LinearScale, LineController, LineElement, PointElement, Tooltip,
);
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

export const DeviceConfidenceChart = React.memo(function DeviceConfidenceChart({ windows, threshold }) {
  const drift = useMemo(() => deviceDrift(windows, threshold), [windows, threshold]);
  const labels = useMemo(
    () => drift.points.map((point) => stamp.format(Date.parse(point.time))),
    [drift],
  );
  const sameDay = drift.points.length > 0
    && drift.points[0].time.slice(0, 10) === drift.points.at(-1).time.slice(0, 10);

  const config = useMemo(() => ({
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "Güven skoru",
          data: drift.points.map((point) => point.percent),
          borderColor: "#305f5b",
          borderWidth: 2,
          tension: 0.15,
          pointBackgroundColor: drift.points.map((point) => (
            point.status === "unknown_candidate" ? "#be8e57" : "#305f5b"
          )),
          pointBorderColor: drift.points.map((point) => (
            point.changed ? "#24313b" : (point.status === "unknown_candidate" ? "#946438" : "#305f5b")
          )),
          pointBorderWidth: drift.points.map((point) => (point.changed ? 2 : 1)),
          pointRadius: drift.points.map((point) => (point.changed ? 5 : (drift.scoredCount > 80 ? 2 : 3.5))),
          pointHoverRadius: 6,
        },
        {
          label: "Kabul eşiği",
          data: drift.points.map(() => threshold * 100),
          borderColor: "#83501d",
          borderWidth: 1.5,
          borderDash: [6, 4],
          pointRadius: 0,
          pointHoverRadius: 0,
          hitRadius: 0,
        },
      ],
    },
    options: {
      ...basic,
      interaction: { mode: "index", intersect: false },
      plugins: {
        tooltip: {
          filter: (item) => item.datasetIndex === 0,
          callbacks: {
            title: (items) => (items.length ? `${labels[items[0].dataIndex]} UTC` : ""),
            label: (item) => {
              const point = drift.points[item.dataIndex];
              return `${point.decision} · Güven ${confidence(point.confidence, threshold)}`;
            },
            afterLabel: (item) => {
              const point = drift.points[item.dataIndex];
              const lines = [`Paket: ${format.format(point.packets)}`];
              if (point.changed) lines.push("Önceki puanlı dakikadan farklı karar");
              return lines;
            },
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: {
            maxRotation: 0,
            maxTicksLimit: sameDay ? 6 : 3,
            callback(index) { return sameDay ? labels[index].slice(-5) : labels[index]; },
          },
        },
        y: {
          min: 0,
          max: 100,
          border: { display: false },
          grid: { color: "#ecedef" },
          ticks: { stepSize: 25, callback: (value) => `%${value}` },
        },
      },
    },
  }), [drift, labels, sameDay, threshold]);

  const ariaSummary = drift.scoredCount
    ? `${format.format(drift.scoredCount)} puanlanan dakika. ${drift.stability.label}. `
      + `Karar geçişi ${format.format(drift.transitionCount)}. `
      + `Güven ${confidence(drift.minConfidence, threshold)} ile ${confidence(drift.maxConfidence, threshold)} arasında.`
    : "Bu seçimde puanlanan dakika yok.";

  return <section className="chart device-drift">
    <h2>Zaman içi güven ve davranış sapması</h2>
    <p>
      {format.format(drift.scoredCount)} puanlanan dakika · Kabul eşiği {confidence(threshold)} · UTC
      {drift.unscoredCount > 0 && ` · ${format.format(drift.unscoredCount)} puansız dakika hariç`}
    </p>
    {drift.scoredCount ? <>
      <dl className="drift-stats" aria-label="Cihaz sapma özeti">
        <div>
          <dt>Durum</dt>
          <dd><span className={`drift-badge ${drift.stability.code}`}>{drift.stability.label}</span></dd>
        </div>
        <div>
          <dt>Karar geçişi</dt>
          <dd>
            {format.format(drift.transitionCount)}
            {drift.labelSwitchCount > 0 && <small> ({format.format(drift.labelSwitchCount)} sınıf değişimi)</small>}
          </dd>
        </div>
        <div>
          <dt>Güven aralığı</dt>
          <dd>{confidence(drift.minConfidence, threshold)} – {confidence(drift.maxConfidence, threshold)}</dd>
        </div>
        <div>
          <dt>İlk/son yarı farkı</dt>
          <dd>{formatDelta(drift.trendDelta)}</dd>
        </div>
      </dl>
      <div className="drift-legend" aria-hidden="true">
        <span><i className="dot known" />Bilinen</span>
        <span><i className="dot unknown" />Bilinmeyen adayı</span>
        <span><i className="dot changed" />Karar geçişi</span>
        <span><i className="dash" />Kabul eşiği ({confidence(threshold)})</span>
      </div>
      <figure className="drift-figure">
        <div className="timeline drift-canvas">
          <Canvas config={config} label={ariaSummary} />
        </div>
        <figcaption className="drift-note">
          Yalnızca seçili analizdeki puanlanan dakikaları gösterir. Eşik altındaki düşüşler cihaz güvenliği veya saldırı kanıtı değildir.
        </figcaption>
      </figure>
    </> : <p className="no-chart">Bu seçimde puanlanan dakika yok.</p>}
  </section>;
});
