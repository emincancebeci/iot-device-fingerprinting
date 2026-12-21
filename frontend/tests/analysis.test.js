import assert from "node:assert/strict";
import { test } from "node:test";
import { emptyFilters, selectAnalysis } from "../src/analysis.js";
import { sortRows } from "../src/table-order.js";

const sortByConfidence = (rows, order) => sortRows(rows, "confidence", order);

const a = "02:00:00:00:00:aa";
const b = "02:00:00:00:00:bb";
const at = (minute, status, confidence = null, mac = a) => ({
  mac, window_start_utc: `2020-03-04T10:0${minute}:00+00:00`, status, confidence,
  label: status === "known" ? "Echo" : null,
});
const windows = [
  at(5, "boundary_window"), at(3, "unknown_candidate", 0.49), at(4, "insufficient_data"),
  at(1, "known", 0.5), at(2, "unknown_candidate", 0.2), at(3, "unknown_candidate", 0.25, b),
  at(0, "boundary_window", null, "02:00:00:00:00:cc"),
];
const result = {
  windows, devices: [a, b, windows[6].mac].map((mac) => ({ mac, last_known_label: mac === a ? "Echo" : null })),
  alerts: windows.filter((row) => row.status === "unknown_candidate").map((row) => ({ ...row, threshold: 0.5 })),
};
const select = (change) => selectAnalysis(result, { ...emptyFilters, ...change });

test("both confidence orders keep zero, ties and unscored rows distinct before pagination", () => {
  const rows = [null, 0.5, 0, 0.49999, 0.5, null].map((confidence, id) => ({ confidence, id }));
  const ids = (order) => sortByConfidence(rows, order).map((row) => row.id);
  assert.deepEqual(ids("ascending"), [2, 3, 1, 4, 0, 5]);
  assert.deepEqual(ids("descending"), [1, 4, 3, 2, 0, 5]);
  assert.deepEqual(sortRows(rows, "").map((row) => row.id), [0, 1, 2, 3, 4, 5]);
  const many = Array.from({ length: 51 }, (_, index) => ({ confidence: index / 100 }));
  assert.equal(sortByConfidence(many, "descending").slice(0, 25)[0].confidence, 0.5);
});

test("device order follows the latest filtered score, while alerts use their own scores", () => {
  const selection = select({});
  assert.deepEqual(sortByConfidence(selection.devices, "ascending").map((d) => d.mac), [b, a, windows[6].mac]);
  assert.deepEqual(sortByConfidence(selection.devices, "descending").map((d) => d.mac), [a, b, windows[6].mac]);
  assert.deepEqual(sortByConfidence(selection.alerts, "ascending").map((r) => r.confidence), [0.2, 0.25, 0.49]);
  assert.equal(sortByConfidence(select({ status: "known" }).devices, "ascending")[0].latest.confidence, 0.5);
});

test("device counts and last seen reflect the filtered windows including unscored minutes", () => {
  const selected = select({ from: "2020-03-04T10:03" }).devices;
  const ordered = (field) => sortRows(selected, field, "ascending").map((row) => row.mac);
  assert.deepEqual(ordered("lastSeen"), [b, a]);
  assert.deepEqual(ordered("windows"), [b, a]);
  assert.deepEqual(ordered("alerts"), [a, b]);
  assert.equal(selected[0].unknown, 1);
  assert.equal(selected[0].lastUtc, windows[0].window_start_utc);
});

test("inventory keeps a single device, its latest scored decision and all separate alerts", () => {
  const { devices, alerts } = select({});
  assert.equal(devices.length, 3);
  assert.equal(devices[0].mac, a);
  assert.equal(devices[0].latest, windows[1]);
  assert.equal(devices[0].lastUtc, windows[0].window_start_utc);
  assert.equal(devices[0].unscored, 2);
  assert.equal(devices[2].latest, null);
  assert.equal(alerts.length, 3);
  assert.equal(select({ status: "known" }).devices[0].latest.label, "Echo");
});

test("inclusive UTC minute + raw percent limits intersect across all views", () => {
  const filter = { min: "49", max: "49", from: "2020-03-04T10:03", to: "2020-03-04T10:03" };
  const selected = select(filter);
  assert.deepEqual(selected.windows, [windows[1]]);
  assert.equal(selected.devices.length, 1);
  assert.equal(selected.alerts.length, 1);
  assert.equal(selected.alerts[0].mac, a);
  assert.equal(select({ min: "0" }).windows.length, 4);
  assert.equal(select({ min: "50" }).alerts.length, 0);
  assert.equal(select({ max: "0" }).windows.length, 0);
  assert.equal(select({ to: "2020-03-03T23:59" }).devices.length, 0);
});

test("device type uses the last accepted label without assigning a type to rejected windows", () => {
  const byType = select({ type: "Echo", status: "unknown_candidate", search: "AA" });
  assert.equal(byType.alerts.length, 2);
  assert.equal(byType.devices[0].latest.label, null);
  assert.equal(select({ type: "__unclassified__" }).alerts[0].mac, b);
  assert.equal(select({ search: "ecHo" }).windows.length, 1);
  assert.equal(select({ status: "boundary_window" }).alerts.length, 0);
});

test("invalid ranges flag the error and hide all rows", () => {
  for (const change of [{ min: "-1" }, { max: "101" }, { min: "60", max: "50" },
    { from: "2020-03-05T00:00", to: "2020-03-04T00:00" }]) {
    const selected = select(change);
    assert.ok(selected.error);
    assert.equal(selected.windows.length + selected.devices.length + selected.alerts.length, 0);
  }
});
