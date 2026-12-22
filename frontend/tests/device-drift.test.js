import assert from "node:assert/strict";
import { test } from "node:test";
import { deviceDrift, formatDelta } from "../src/device-drift.js";

function row(minute, status, confidence = null, label = null, packets = 12) {
  return {
    mac: "02:00:00:00:00:01",
    window_start_utc: `2016-09-24T02:${minute}:00+00:00`,
    status,
    confidence,
    label,
    packet_count: packets,
  };
}

test("deviceDrift orders scored minutes chronologically and computes exact transitions and half-split delta", () => {
  const rows = [
    row("05", "boundary_window"),
    row("04", "unknown_candidate", 0.35, null, 1200),
    row("01", "known", 0.90, "Amazon Echo", 22),
    row("03", "known", 0.55, "Belkin Wemo switch", 18),
    row("02", "known", 0.80, "Amazon Echo", 20),
    row("00", "insufficient_data", null, null, 3),
  ];
  const drift = deviceDrift(rows, 0.5);
  assert.equal(drift.scoredCount, 4);
  assert.equal(drift.unscoredCount, 2);
  assert.equal(drift.knownCount, 3);
  assert.equal(drift.unknownCount, 1);
  assert.deepEqual(drift.points.map((p) => p.time.slice(14, 16)), ["01", "02", "03", "04"]);
  assert.deepEqual(drift.points.map((p) => p.changed), [false, false, true, true]);
  assert.deepEqual(drift.points.map((p) => p.labelSwitch), [false, false, true, false]);
  assert.equal(drift.transitionCount, 2);
  assert.equal(drift.labelSwitchCount, 1);
  assert.deepEqual(drift.distinctLabels, ["Amazon Echo", "Belkin Wemo switch"]);
  assert.equal(drift.minConfidence, 0.35);
  assert.equal(drift.maxConfidence, 0.90);
  assert.ok(Math.abs(drift.meanConfidence - 0.65) < 1e-12);
  assert.ok(Math.abs(drift.confidenceSpread - 0.55) < 1e-12);
  // First half: (0.90 + 0.80) / 2 = 0.85; second half: (0.55 + 0.35) / 2 = 0.45; delta = -0.40
  assert.ok(Math.abs(drift.trendDelta - (-0.40)) < 1e-12);
  assert.equal(drift.stability.code, "changed");
  assert.equal(formatDelta(drift.trendDelta), "−40 puan");
});

test("deviceDrift distinguishes stable, low-confidence, single and empty series", () => {
  const stable = deviceDrift([
    row("01", "known", 0.92, "Dropcam"),
    row("02", "known", 0.95, "Dropcam"),
    row("03", "known", 0.98, "Dropcam"),
  ]);
  assert.equal(stable.stability.code, "stable");
  assert.equal(stable.transitionCount, 0);
  assert.ok(Math.abs(stable.trendDelta - 0.06) < 1e-12);
  assert.equal(formatDelta(stable.trendDelta), "+6 puan");

  const low = deviceDrift([
    row("01", "unknown_candidate", 0.40),
    row("02", "unknown_candidate", 0.40),
  ]);
  assert.equal(low.stability.code, "low_confidence");
  assert.equal(low.transitionCount, 0);
  assert.equal(formatDelta(low.trendDelta), "0 puan");

  const single = deviceDrift([row("01", "known", 0.72, "Smart Things")]);
  assert.equal(single.stability.code, "single");
  assert.equal(single.trendDelta, null);
  assert.equal(formatDelta(single.trendDelta), "—");

  const empty = deviceDrift([row("01", "boundary_window"), row("02", "insufficient_data", null, null, 2)]);
  assert.equal(empty.stability.code, "none");
  assert.equal(empty.scoredCount, 0);
  assert.equal(empty.unscoredCount, 2);
  assert.equal(empty.minConfidence, null);
});
