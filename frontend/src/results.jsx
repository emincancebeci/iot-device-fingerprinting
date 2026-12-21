import React, { useMemo, useState } from "react";
import { emptyFilters, selectAnalysis, sortByConfidence } from "./analysis.js";
import { Charts } from "./charts.jsx";
import { confidence, decisionReason, deviceReason } from "./decision.js";

const decisions = {
  known: "Bilinen", unknown_candidate: "Bilinmeyen adayı",
  insufficient_data: "Yetersiz veri", boundary_window: "Sınır penceresi",
};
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
  if (!row) return <span className="muted">Puanlanmadı</span>;
  return <span className={`decision ${row.status}`}>{row.label ?? decisions[row.status]}</span>;
}

function Reason({ row, device, threshold }) {
  const [title, text] = device ? deviceReason(row, threshold) : decisionReason(row, threshold);
  return <details className="reason">
    <summary>{title}</summary>
    <p>{text}</p>
  </details>;
}

function Rows({ view, rows, onDeviceSelect, page, setPage, order, setOrder, threshold }) {
  const total = rows.length;
  const start = page * pageSize;
  const devices = view === "devices";
  const alerts = view === "alerts";
  const titles = devices ? ["Son görülme (UTC)", "Son tahmin", "Güven", "Pencere", "Uyarı"]
    : alerts ? ["Pencere (UTC)", "Uyarı", "Güven"]
    : ["Başlangıç (UTC)", "Paket", "Karar", "Güven"];
  if (!total) return <div className="empty-row" role="status">
    {alerts ? "Bu seçimde düşük güven uyarısı yok." : "Bu seçimde kayıt bulunamadı."}
  </div>;
  return <>
    <div className="table-scroll" role="region" aria-label={views[view]} tabIndex={0}>
      <table>
        <thead><tr>{onDeviceSelect && <th>Cihaz (MAC)</th>}{titles.map((title) => title === "Güven"
          ? <th key={title} aria-sort={order === "default" ? "none" : order}>
            <button type="button" className="sort-heading"
              onClick={() => setOrder(order === "ascending" ? "descending" : "ascending")}>
              Güven <span aria-hidden="true">{order === "ascending" ? "↑" : order === "descending" ? "↓" : "↕"}</span>
            </button>
          </th>
          : <th key={title}>{title}</th>)}<th>Karar gerekçesi</th></tr></thead>
        <tbody>{rows.slice(start, start + pageSize).map((row) =>
          <tr key={devices ? row.mac : `${row.mac}/${row.window_start_utc}`}>
            {onDeviceSelect && <td data-label="Cihaz"><button type="button" className="device-link mono"
              onClick={(e) => onDeviceSelect(row.mac, e.currentTarget)}>{row.mac}</button></td>}
            <td data-label={titles[0]}>{date.format(new Date(devices ? row.lastUtc : row.window_start_utc))}</td>
            {devices ? <>
              <td data-label={titles[1]}><Decision row={row.latest} /></td>
              <td data-label="Güven">{confidence(row.latest?.confidence, threshold)}</td>
              <td data-label={titles[3]}>{number.format(row.known + row.unknown + row.unscored)}</td>
              <td data-label={titles[4]} className={row.unknown ? "unknown_candidate" : ""}>{number.format(row.unknown)}</td>
            </> : alerts ? <>
              <td data-label={titles[1]} className="unknown_candidate">Düşük güven</td>
              <td data-label="Güven">{confidence(row.confidence, row.threshold)}</td>
            </> : <>
              <td data-label={titles[1]}>{number.format(row.packet_count)}</td>
              <td data-label={titles[2]}><Decision row={row} /></td>
              <td data-label="Güven">{confidence(row.confidence, threshold)}</td>
            </>}
            <td data-label="Karar gerekçesi"><Reason row={row} device={devices} threshold={row.threshold ?? threshold} /></td>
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
  const [order, setOrder] = useState("default");
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [showCharts, setShowCharts] = useState(true);
  const active = Object.values(filters).filter(Boolean).length;
  const selection = useMemo(() => selectAnalysis(result, filters), [result, filters]);
  const rows = useMemo(() => sortByConfidence(selection[view], order), [selection, view, order]);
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
      {onDeviceSelect && <button type="button" className="link-action" aria-expanded={showCharts}
        onClick={() => setShowCharts(!showCharts)}>{showCharts ? "Grafikleri gizle" : "Grafikleri göster"}</button>}
    </div>
    {filtersOpen && <div className="filter-box">
      <Filters devices={result.devices} value={filters} set={(next) => { setFilters(next); setPage(0); }} />
      <p className="filter-note">Tür, cihazın tüm analizdeki son kabul edilen sınıfıdır. Uyarı pencerelerine sınıf atanmaz.</p>
    </div>}
    {selection.error && <p className="error" role="alert">{selection.error}</p>}
    {onDeviceSelect && showCharts && <Charts selection={selection} />}
    <div className="list-tools">
      {onDeviceSelect ? <div className="views" role="group" aria-label="Sonuç görünümü">
        {Object.entries(views).map(([key, name]) => <button type="button" key={key} aria-pressed={key === view}
          onClick={() => { setView(key); setPage(0); }}>{name} <span>{number.format(selection[key].length)}</span></button>)}
      </div> : <h2>Pencere geçmişi</h2>}
      <label className="order">Sıralama
        <select value={order} onChange={(event) => changeOrder(event.target.value)}>
          <option value="default">Varsayılan</option>
          <option value="ascending">Güven · Azdan çoğa</option>
          <option value="descending">Güven · Çoktan aza</option>
        </select>
      </label>
    </div>
    <p className="score-note">Güven, modelin tahmininden ne kadar emin olduğunu gösterir. Cihaz güvenliği ölçülmez.
      {view === "devices" && " Skor son puanlanan dakikaya aittir."}</p>
    <Rows view={view} rows={rows} threshold={result.threshold} onDeviceSelect={onDeviceSelect} page={page} setPage={setPage}
      order={order} setOrder={changeOrder} />
  </section>;
}
