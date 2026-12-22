import React, { useMemo, useState } from "react";
import { emptyFilters, selectAnalysis } from "./analysis.js";
import { Charts, DeviceConfidenceChart } from "./charts.jsx";
import { confidence } from "./decision.js";
import { alertLabel, decisionLabel, decisions, rowReason, scoreValue, sortRows, windowCount } from "./table-order.js";

const views = { devices: "Cihazlar", alerts: "Uyarılar", windows: "Pencereler" };
const pageSize = 25;
const number = new Intl.NumberFormat("tr-TR");
const date = new Intl.DateTimeFormat("tr-TR", { dateStyle: "short", timeStyle: "short", timeZone: "UTC" });

function Filters({ value, set, devices }) {
  const types = useMemo(() => [...new Set(devices.map((device) => device.last_known_label).filter(Boolean))].sort(), [devices]);
  function field(key) {
    return { value: value[key], onChange: (event) => set({ ...value, [key]: event.target.value }) };
  }
  return <div className="filters">
    <label>Arama<input type="search" placeholder="MAC veya sınıf" {...field("search")} /></label>
    <label>Cihaz türü<select {...field("type")}>
      <option value="">Tüm türler</option>
      {types.map((type) => <option key={type}>{type}</option>)}
      <option value="__unclassified__">Kabul edilen tür yok</option>
    </select></label>
    <label>Karar<select {...field("status")}>
      <option value="">Tüm kararlar</option>
      {Object.entries(decisions).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
    </select></label>
    <label>Başlangıç (UTC)<input type="datetime-local" {...field("from")} /></label>
    <label>Bitiş (UTC)<input type="datetime-local" {...field("to")} /></label>
    <div className="limits">
      <label>En az %<input type="number" min="0" max="100" step="any" placeholder="0" {...field("min")} /></label>
      <label>En çok %<input type="number" min="0" max="100" step="any" placeholder="100" {...field("max")} /></label>
    </div>
    <button type="button" className="secondary clear" onClick={() => set(emptyFilters)}>Temizle</button>
  </div>;
}

function Decision({ row }) {
  return <span className={`decision ${row?.status ?? "muted"}`}>{decisionLabel(row)}</span>;
}

function Reason({ row, threshold }) {
  const [title, text] = rowReason(row, threshold);
  return <details className="reason">
    <summary>{title}</summary>
    <p>{text}</p>
  </details>;
}

const alphabet = ["A–Z", "Z–A"];
const numeric = ["Azdan çoğa", "Çoktan aza"];
const chronological = ["Eskiden yeniye", "Yeniden eskiye"];
const mac = {
  field: "mac", title: "Cihaz (MAC)", directions: alphabet,
  render: (row, select) => <button type="button" className="device-link mono"
    onClick={(event) => select(row.mac, event.currentTarget)}>{row.mac}</button>,
};
const score = {
  field: "confidence", title: "Güven", directions: numeric,
  render: (row, _, threshold) => confidence(scoreValue(row), row.threshold ?? threshold),
};
const reason = {
  field: "reason", title: "Karar gerekçesi", directions: alphabet,
  render: (row, _, threshold) => <Reason row={row} threshold={threshold} />,
};
const windowTime = {
  field: "time", title: "Başlangıç (UTC)", directions: chronological,
  render: (row) => date.format(new Date(row.window_start_utc)),
};
const columnsByView = {
  devices: [
    mac,
    { field: "lastSeen", title: "Son görülme (UTC)", directions: chronological,
      render: (row) => date.format(new Date(row.lastUtc)) },
    { field: "prediction", title: "Son tahmin", directions: alphabet, render: (row) => <Decision row={row.latest} /> },
    score,
    { field: "windows", title: "Pencere", directions: numeric, render: (row) => number.format(windowCount(row)) },
    { field: "alerts", title: "Uyarı", directions: numeric,
      render: (row) => <span className={row.unknown ? "unknown_candidate" : ""}>{number.format(row.unknown)}</span> },
    reason,
  ],
  alerts: [
    mac, { ...windowTime, title: "Pencere (UTC)" },
    { field: "alert", title: "Uyarı", directions: alphabet,
      render: () => <span className="unknown_candidate">{alertLabel}</span> },
    score, reason,
  ],
  windows: [
    mac, windowTime,
    { field: "packets", title: "Paket", directions: numeric, render: (row) => number.format(row.packet_count) },
    { field: "decision", title: "Karar", directions: alphabet, render: (row) => <Decision row={row} /> },
    score, reason,
  ],
};

function Rows({ view, rows, columns, onDeviceSelect, page, setPage, field, direction, setOrder, threshold }) {
  const total = rows.length;
  const start = page * pageSize;
  if (!total) return <div className="empty-row" role="status">
    {view === "alerts" ? "Bu seçimde düşük güven uyarısı yok." : "Bu seçimde kayıt bulunamadı."}
  </div>;
  return <>
    <div className="table-scroll" role="region" aria-label={views[view]} tabIndex={0}>
      <table>
        <thead><tr>{columns.map((column) => {
          const active = column.field === field;
          const ascending = active && direction === "ascending";
          return <th key={column.field} scope="col" aria-sort={active ? direction : undefined}>
            <button type="button" className="sort-heading"
              onClick={() => setOrder(`${column.field}:${ascending ? "descending" : "ascending"}`)}>
              {column.title} <span aria-hidden="true">{active ? (ascending ? "↑" : "↓") : "↕"}</span>
            </button>
          </th>;
        })}</tr></thead>
        <tbody>{rows.slice(start, start + pageSize).map((row) =>
          <tr key={view === "devices" ? row.mac : `${row.mac}/${row.window_start_utc}`}>
            {columns.map((column) => <td key={column.field} data-label={column.title}>
              {column.render(row, onDeviceSelect, threshold)}
            </td>)}
          </tr>)}</tbody>
      </table>
    </div>
    <div className="table-footer">
      <span>{number.format(start + 1)}–{number.format(Math.min(start + pageSize, total))} / {number.format(total)}</span>
      {total > pageSize && <div className="pagination">
        <button type="button" className="secondary" disabled={!page} onClick={() => setPage(page - 1)}>Önceki</button>
        <button type="button" className="secondary" disabled={start + pageSize >= total} onClick={() => setPage(page + 1)}>Sonraki</button>
      </div>}
    </div>
  </>;
}

export function Results({ result, onDeviceSelect }) {
  const [filters, setFilters] = useState(emptyFilters);
  const [view, setView] = useState(onDeviceSelect ? "devices" : "windows");
  const [page, setPage] = useState(0);
  const [order, setOrder] = useState("");
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [showCharts, setShowCharts] = useState(true);
  const active = Object.values(filters).filter(Boolean).length;
  const selection = useMemo(() => selectAnalysis(result, filters), [result, filters]);
  const columns = onDeviceSelect ? columnsByView[view] : columnsByView.windows.slice(1);
  const [field, direction] = order.split(":");
  const rows = useMemo(() => sortRows(selection[view], field, direction, result.threshold),
    [selection, view, field, direction, result.threshold]);

  function changeView(next) {
    if (!columnsByView[next].some((column) => column.field === field)) setOrder("");
    setView(next);
    setPage(0);
  }

  function changeOrder(next) {
    setOrder(next);
    setPage(0);
  }
  const counts = selection.devices;
  return <section className="results" aria-label="Filtrelenmiş analiz">
    {onDeviceSelect && <dl className="summary" aria-label="Seçim özeti">
      <div><dt>Cihaz</dt><dd>{number.format(counts.length)}</dd></div>
      <div><dt>Bilinen pencere</dt><dd>{number.format(counts.reduce((n, d) => n + d.known, 0))}</dd></div>
      <div><dt>Uyarı</dt><dd>{number.format(selection.alerts.length)}</dd></div>
      <div><dt>Puanlanmayan</dt><dd>{number.format(counts.reduce((n, d) => n + d.unscored, 0))}</dd></div>
    </dl>}
    <div className="display-options">
      <button type="button" className="secondary" aria-expanded={filtersOpen} onClick={() => setFiltersOpen(!filtersOpen)}>
        <svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5">
          <path d="M1 5h4m3 0h7M1 11h7m3 0h4" /><circle cx="6.5" cy="5" r="1.7" /><circle cx="9.5" cy="11" r="1.7" />
        </svg>
        Filtreler{active > 0 && ` (${active})`}
      </button>
      {active > 0 && !filtersOpen && <button type="button" className="link-action"
        onClick={() => { setFilters(emptyFilters); setPage(0); }}>Temizle</button>}
      <button type="button" className="link-action" aria-expanded={showCharts}
        onClick={() => setShowCharts(!showCharts)}>
        {onDeviceSelect
          ? (showCharts ? "Grafikleri gizle" : "Grafikleri göster")
          : (showCharts ? "Grafiği gizle" : "Grafiği göster")}
      </button>
    </div>
    {filtersOpen && <div className="filter-box">
      <Filters devices={result.devices} value={filters} set={(next) => { setFilters(next); setPage(0); }} />
      <p className="filter-note">Tür, cihazın tüm analizdeki son kabul edilen sınıfıdır. Uyarı pencerelerine sınıf atanmaz.</p>
    </div>}
    {selection.error && <p className="error" role="alert">{selection.error}</p>}
    {showCharts && (onDeviceSelect
      ? <Charts selection={selection} />
      : <DeviceConfidenceChart windows={selection.windows} threshold={result.threshold} />)}
    <div className="list-tools">
      {onDeviceSelect ? <div className="views" role="group" aria-label="Sonuç görünümü">
        {Object.entries(views).map(([key, name]) => <button type="button" key={key} aria-pressed={key === view}
          onClick={() => changeView(key)}>{name} <span>{number.format(selection[key].length)}</span></button>)}
      </div> : <h2>Pencere geçmişi</h2>}
      <label className="order">Sıralama
        <select value={order} onChange={(event) => changeOrder(event.target.value)}>
          <option value="">Varsayılan</option>
          {columns.map((column) => <optgroup key={column.field} label={column.title}>
            {column.directions.map((label, index) => <option key={label}
              value={`${column.field}:${index === 0 ? "ascending" : "descending"}`}>
              {column.title} · {label}
            </option>)}
          </optgroup>)}
        </select>
      </label>
    </div>
    <p className="score-note">Güven, modelin tahmininden ne kadar emin olduğunu gösterir. Cihaz güvenliği ölçülmez.
      {view === "devices" && " Skor son puanlanan dakikaya aittir."}</p>
    <Rows view={view} rows={rows} threshold={result.threshold} onDeviceSelect={onDeviceSelect} page={page} setPage={setPage}
      columns={columns} field={field} direction={direction} setOrder={changeOrder} />
  </section>;
}
