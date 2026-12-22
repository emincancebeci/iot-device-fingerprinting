import assert from "node:assert/strict";
import { test } from "node:test";
import { formatRecentTime, recentMeta, recentStatusLabel, recentTitle } from "../src/recent-analyses.js";

test("recentTitle prefers saved capture name and falls back to short analysis id", () => {
  assert.equal(recentTitle({ id: "12345678-aaaa-bbbb-cccc-1234567890ab", capture_name: "demo.pcap" }), "demo.pcap");
  assert.equal(recentTitle({ id: "12345678-aaaa-bbbb-cccc-1234567890ab", capture_name: null }), "Kayıt 12345678");
  assert.equal(recentTitle({ id: "abcdef12-aaaa-bbbb-cccc-1234567890ab", capture_name: "   " }), "Kayıt abcdef12");
});

test("recentMeta summarizes completed, failed, interrupted and active analyses", () => {
  const completed = recentMeta({
    id: "1", status: "completed", device_count: 17, alert_count: 47,
    finished_at_utc: "2026-12-22T18:05:00+00:00",
  });
  assert.match(completed, /^17 cihaz · 47 uyarı · .+ UTC$/);

  const interrupted = recentMeta({
    id: "2", status: "failed", error: "analysis_interrupted",
    finished_at_utc: "2026-12-22T18:06:00+00:00",
  });
  assert.match(interrupted, /^Yeniden başlatmada kesildi · .+ UTC$/);

  const failed = recentMeta({
    id: "3", status: "failed", error: "capture_analysis_failed", finished_at_utc: null,
  });
  assert.equal(failed, "Analiz tamamlanamadı");

  assert.equal(recentMeta({ id: "4", status: "running", finished_at_utc: null }), "Analiz ediliyor");
  assert.equal(recentStatusLabel("queued"), "Sırada");
  assert.equal(formatRecentTime(null), "");
  assert.equal(formatRecentTime("not-a-date"), "");
});
