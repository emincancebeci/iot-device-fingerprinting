export function deviceGroups(devices) {
  const counts = new Map();
  for (const { latest } of devices) {
    const name = !latest ? "Puanlanmadı" : latest.label ?? "Bilinmeyen adayı";
    counts.set(name, (counts.get(name) ?? 0) + 1);
  }
  return [...counts].sort(([a, n], [b, m]) => m - n || a.localeCompare(b, "tr"));
}

const minute = (row) => Math.floor(Date.parse(row.window_start_utc) / 60000);
const steps = [1, 5, 10, 15, 30, 60, 120, 180, 360, 720, 1440, 2880, 10080];

export function timeline(windows, alerts) {
  if (!windows.length) return [];
  let first = Infinity;
  let last = -Infinity;
  for (const row of windows) {
    const time = minute(row);
    first = Math.min(first, time);
    last = Math.max(last, time);
  }
  const size = steps.find((s) => Math.floor(last / s) - Math.floor(first / s) < 24)
    ?? Math.ceil((last - first) / (23 * 1440)) * 1440;
  const start = Math.floor(first / size);
  const end = Math.floor(last / size);
  const buckets = Array.from({ length: end - start + 1 }, (_, index) => ({
    from: (start + index) * size * 60000, minutes: size, count: 0,
  }));
  for (const alert of alerts) buckets[Math.floor(minute(alert) / size) - start].count++;
  return buckets;
}
