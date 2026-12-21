export const emptyFilters = {
  search: "", type: "", status: "", min: "", max: "", from: "", to: "",
};

export function sortByConfidence(rows, order) {
  if (order === "default") return rows;
  const direction = order === "ascending" ? 1 : -1;
  const score = (row) => row.latest?.confidence ?? row.confidence;
  return [...rows].sort((a, b) => {
    const left = score(a);
    const right = score(b);
    if (left == null || right == null) return Number(left == null) - Number(right == null);
    return direction * (left - right);
  });
}

export function filterError({ min, max, from, to }) {
  if ([min, max].some((value) => value !== "" && !(Number(value) >= 0 && Number(value) <= 100))) {
    return "Güven sınırları %0 ile %100 arasında olmalı.";
  }
  if (min && max && Number(min) > Number(max)) return "En düşük güven üst sınırı aşamaz.";
  if (from && to && from > to) return "Başlangıç bitişten sonra olamaz.";
  return "";
}

function summarize(windows) {
  const byMac = new Map();
  for (const row of windows) {
    if (!byMac.has(row.mac)) {
      byMac.set(row.mac, {
        mac: row.mac, known: 0, unknown: 0, unscored: 0, boundaries: 0, latest: null,
        lastUtc: row.window_start_utc,
      });
    }
    const item = byMac.get(row.mac);
    if (row.window_start_utc > item.lastUtc) item.lastUtc = row.window_start_utc;
    if (row.status === "known") item.known++;
    else if (row.status === "unknown_candidate") item.unknown++;
    else {
      item.unscored++;
      if (row.status === "boundary_window") item.boundaries++;
    }
    if (row.confidence !== null && (!item.latest || row.window_start_utc > item.latest.window_start_utc)) {
      item.latest = row;
    }
  }
  return [...byMac.values()].sort((a, b) => b.unknown - a.unknown || a.mac.localeCompare(b.mac));
}

export function selectAnalysis(result, filters) {
  const { min, max, from, to, type, status, search } = filters;
  const query = search.trim().toLowerCase();
  const error = filterError(filters);
  const devices = new Map(result.devices.map((item) => [item.mac, item]));
  const byMinute = new Set();
  const windows = error ? [] : result.windows.filter((row) => {
    if (status && row.status !== status) return false;
    const context = devices.get(row.mac).last_known_label;
    if (type && type !== (context ?? "__unclassified__")) return false;
    if (query && !row.mac.toLowerCase().includes(query) && !row.label?.toLowerCase().includes(query)) return false;
    if ((min || max) && row.confidence === null) return false;
    if ((min && row.confidence < Number(min) / 100) || (max && row.confidence > Number(max) / 100)) return false;
    const minute = row.window_start_utc.slice(0, 16);
    if ((from && minute < from) || (to && minute > to)) return false;
    if (row.status === "unknown_candidate") byMinute.add(`${row.mac}/${row.window_start_utc}`);
    return true;
  });
  const alerts = result.alerts.filter((a) => byMinute.has(`${a.mac}/${a.window_start_utc}`));
  return { windows, devices: summarize(windows), alerts, error };
}
