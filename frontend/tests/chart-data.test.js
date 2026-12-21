import assert from "node:assert/strict";
import { test } from "node:test";
import { deviceGroups, timeline } from "../src/chart-data.js";

const at = (value) => ({ window_start_utc: value + ":00+00:00" });

test("a single MAC counts once in the distribution and three times in the timeline", () => {
  const alerts = [at("2020-01-02T00:00"), at("2020-01-01T23:59"), at("2020-01-01T23:57")];
  const groups = deviceGroups([{ latest: { label: null } }]);
  assert.deepEqual(groups, [["Bilinmeyen adayı", 1]]);
  const bins = timeline(alerts, alerts);
  assert.deepEqual(bins.map((b) => b.count), [1, 0, 1, 1]);
  assert.equal(new Date(bins[3].from).toISOString(), "2020-01-02T00:00:00.000Z");
});

test("unscored, known and unknown are distinct, including empty and long selections", () => {
  const devices = ["Echo", "Echo", null].map((label) => ({ latest: { label } }));
  assert.deepEqual(Object.fromEntries(deviceGroups([...devices, { latest: null }])),
    { Echo: 2, "Bilinmeyen adayı": 1, "Puanlanmadı": 1 });
  assert.deepEqual(timeline([], []), []);
  const rows = [at("2020-01-02T00:01"), at("2020-01-02T23:59")];
  assert.equal(timeline(rows, []).length, 24);
  assert.equal(timeline(rows, rows)[23].count, 1);
  const years = rows.concat(at("2024-01-02T23:59"));
  const bins = timeline(years, years);
  assert.ok(bins.length <= 24);
  assert.equal(bins.reduce((total, b) => total + b.count, 0), 3);
});
