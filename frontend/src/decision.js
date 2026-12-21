const percent = new Intl.NumberFormat("tr-TR", { style: "percent", maximumFractionDigits: 1 });

export function confidence(score, threshold) {
  if (score == null) return "—";
  const text = percent.format(score);
  if (threshold != null && score !== threshold && text === percent.format(threshold)) {
    return `${score < threshold ? "<" : ">"} ${text}`;
  }
  return text;
}

export function decisionReason(row, threshold) {
  if (row.status === "boundary_window") {
    return ["Sınır dakikası", "Kaydın ilk veya son dakikası eksik olabileceği için puanlanmadı."];
  }
  if (row.status === "insufficient_data") {
    return [`Yalnızca ${row.packet_count} paket`, "Puanlama için aynı dakikada en az 5 paket gerekiyor."];
  }
  const limit = confidence(threshold);
  if (row.confidence < threshold) {
    return [`${limit} eşiğinin altında`,
      "Hiçbir cihaz türü kabul eşiğine ulaşmadı. Bu dakika bilinmeyen adayı olarak işaretlendi."];
  }
  const comparison = row.confidence === threshold ? "eşiğine eşit" : "eşiğini geçti";
  return [`${limit} ${comparison}`,
    `En yüksek skoru ${row.label} aldı. Skor eşiğe eşit veya daha yüksek olduğunda model bu türü kabul eder.`];
}

export function deviceReason(device, threshold) {
  const { latest, known, unknown, unscored, boundaries } = device;
  if (!latest) {
    const title = boundaries === unscored ? "Sadece sınır dakikaları"
      : boundaries === 0 ? "Yetersiz paket" : "Sınır ve yetersiz veri";
    return [title, `Seçimde ${boundaries} sınır dakikası ve 5 paketten az trafik içeren ${unscored - boundaries} iç dakika var.`];
  }
  const [title, text] = decisionReason(latest, threshold);
  const time = new Date(latest.window_start_utc).toLocaleString("tr-TR", {
    dateStyle: "short", timeStyle: "short", timeZone: "UTC",
  });
  return [title, `Son puanlanan dakika ${time} UTC. ${text} Seçimde ${known + unknown} puanlı dakikanın ${unknown} tanesi düşük güvenli.`];
}
