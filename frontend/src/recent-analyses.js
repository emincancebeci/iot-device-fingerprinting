const count = new Intl.NumberFormat("tr-TR");
const stamp = new Intl.DateTimeFormat("tr-TR", { dateStyle: "short", timeStyle: "short", timeZone: "UTC" });

const statusLabels = {
  queued: "Sırada",
  running: "Analiz ediliyor",
  completed: "Tamamlandı",
  failed: "Başarısız",
};

export function recentStatusLabel(status) {
  return statusLabels[status] ?? status;
}

export function recentTitle(item) {
  const name = item.capture_name?.trim();
  return name || `Kayıt ${item.id.slice(0, 8)}`;
}

export function formatRecentTime(iso) {
  if (!iso) return "";
  const parsed = Date.parse(iso);
  if (Number.isNaN(parsed)) return "";
  return `${stamp.format(parsed)} UTC`;
}

export function recentMeta(item) {
  const parts = [];
  if (item.status === "completed") {
    parts.push(`${count.format(item.device_count)} cihaz · ${count.format(item.alert_count)} uyarı`);
  } else if (item.status === "failed") {
    parts.push(item.error === "analysis_interrupted" ? "Yeniden başlatmada kesildi" : "Analiz tamamlanamadı");
  } else {
    parts.push(recentStatusLabel(item.status));
  }
  const finished = formatRecentTime(item.finished_at_utc);
  if (finished) parts.push(finished);
  return parts.join(" · ");
}
