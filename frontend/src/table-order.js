import { decisionReason, deviceReason } from "./decision.js";

export const decisions = {
  known: "Bilinen", unknown_candidate: "Bilinmeyen adayı",
  insufficient_data: "Yetersiz veri", boundary_window: "Sınır penceresi",
};

export function decisionLabel(row) {
  return row ? row.label ?? decisions[row.status] : "Puanlanmadı";
}

export const windowCount = (row) => row.known + row.unknown + row.unscored;
export const scoreValue = (row) => row.latest?.confidence ?? row.confidence;
export const alertLabel = "Düşük güven";

export function rowReason(row, threshold) {
  return "latest" in row ? deviceReason(row, threshold) : decisionReason(row, row.threshold ?? threshold);
}

const collator = new Intl.Collator("tr-TR", { sensitivity: "base", numeric: true });
const keys = {
  mac: (row) => row.mac.replaceAll(":", "").toLowerCase(),
  lastSeen: (row) => Date.parse(row.lastUtc),
  prediction: (row) => decisionLabel(row.latest),
  confidence: scoreValue,
  windows: windowCount,
  alerts: (row) => row.unknown,
  reason: (row, threshold) => rowReason(row.latest ?? row, threshold)[0],
  time: (row) => Date.parse(row.window_start_utc),
  packets: (row) => row.packet_count,
  decision: decisionLabel,
  alert: () => alertLabel,
};

export function sortRows(rows, field, direction, threshold) {
  if (!field) return rows;
  const sign = direction === "ascending" ? 1 : -1;
  const keyed = rows.map((row) => ({ row, value: keys[field](row, threshold) }));
  keyed.sort(({ value: a }, { value: b }) => {
    if (a == null || b == null) return Number(a == null) - Number(b == null);
    if (field === "mac") return sign * (a < b ? -1 : a > b ? 1 : 0);
    return sign * (typeof a === "string" ? collator.compare(a, b) : a - b);
  });
  return keyed.map(({ row }) => row);
}
