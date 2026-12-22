const pointsFormat = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 1 });

function mean(values) {
  return values.reduce((total, value) => total + value, 0) / values.length;
}

export function formatDelta(delta) {
  if (delta == null) return "—";
  const pp = delta * 100;
  if (Math.abs(pp) < 0.05) return "0 puan";
  return `${pp > 0 ? "+" : "−"}${pointsFormat.format(Math.abs(pp))} puan`;
}

export function deviceDrift(windows, threshold = 0.5) {
  const scored = windows
    .filter((row) => (row.status === "known" || row.status === "unknown_candidate") && row.confidence != null)
    .slice()
    .sort((a, b) => a.window_start_utc.localeCompare(b.window_start_utc));

  const points = [];
  let knownCount = 0;
  let unknownCount = 0;
  let transitionCount = 0;
  let labelSwitchCount = 0;
  const labels = new Set();

  for (const row of scored) {
    const decision = row.status === "known" ? row.label : "Bilinmeyen adayı";
    const previous = points.at(-1);
    const changed = Boolean(previous && previous.decision !== decision);
    const labelSwitch = Boolean(
      previous && previous.status === "known" && row.status === "known" && previous.label !== row.label,
    );
    if (row.status === "known") {
      knownCount++;
      if (row.label) labels.add(row.label);
    } else {
      unknownCount++;
    }
    if (changed) transitionCount++;
    if (labelSwitch) labelSwitchCount++;
    points.push({
      time: row.window_start_utc,
      confidence: row.confidence,
      percent: row.confidence * 100,
      status: row.status,
      label: row.label ?? null,
      decision,
      packets: row.packet_count ?? 0,
      changed,
      labelSwitch,
    });
  }

  const scoredCount = points.length;
  const unscoredCount = windows.length - scoredCount;
  const scores = points.map((point) => point.confidence);
  const minConfidence = scoredCount ? Math.min(...scores) : null;
  const maxConfidence = scoredCount ? Math.max(...scores) : null;
  const meanConfidence = scoredCount ? mean(scores) : null;
  const confidenceSpread = scoredCount ? maxConfidence - minConfidence : null;

  let trendDelta = null;
  if (scoredCount >= 2) {
    const half = Math.floor(scoredCount / 2);
    trendDelta = mean(scores.slice(scoredCount - half)) - mean(scores.slice(0, half));
  }

  let stability;
  if (scoredCount === 0) {
    stability = { code: "none", label: "Puanlanan dakika yok" };
  } else if (scoredCount === 1) {
    stability = { code: "single", label: "Tek puanlanan dakika" };
  } else if (transitionCount === 0 && unknownCount === 0) {
    stability = { code: "stable", label: "Kararlı (değişim yok)" };
  } else if (transitionCount === 0 && knownCount === 0) {
    stability = { code: "low_confidence", label: "Sürekli düşük güven" };
  } else {
    stability = { code: "changed", label: "Karar değişimi gözlendi" };
  }

  return {
    threshold,
    points,
    scoredCount,
    unscoredCount,
    knownCount,
    unknownCount,
    transitionCount,
    labelSwitchCount,
    distinctLabels: [...labels].sort((a, b) => a.localeCompare(b, "tr")),
    minConfidence,
    maxConfidence,
    meanConfidence,
    confidenceSpread,
    trendDelta,
    stability,
  };
}
