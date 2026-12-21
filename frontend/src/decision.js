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
    const reasons = [];
    if (boundaries) reasons.push(`${boundaries} sınır dakikası eksik olabileceği için atlandı.`);
    if (unscored > boundaries) reasons.push(`${unscored - boundaries} dakikada 5 paketlik alt sınıra ulaşılamadı.`);
    return [title, reasons.join(" ")];
  }
  const [title, text] = decisionReason(latest, threshold);
  const time = new Date(latest.window_start_utc).toLocaleString("tr-TR", {
    dateStyle: "short", timeStyle: "short", timeZone: "UTC",
  });
  const summary = !unknown ? "Düşük güven uyarısı yok." : !known
    ? "Puanlanan tüm dakikalarda güven düşük."
    : `${known + unknown} puanlı dakikanın ${unknown} tanesinde güven düşük.`;
  return [title, `Son puanlanan dakika ${time} UTC. ${text} ${summary}`];
}
