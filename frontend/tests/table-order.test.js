import assert from "node:assert/strict";
import { test } from "node:test";
import { sortRows } from "../src/table-order.js";

function checkOrder(rows, field, ascending, descending = [...ascending].reverse()) {
  const original = [...rows];
  for (const [direction, expected] of [["ascending", ascending], ["descending", descending]]) {
    const sorted = sortRows(rows, field, direction, 0.5);
    assert.deepEqual(sorted, expected.map((index) => original[index]), `${field} ${direction}`);
    assert.deepEqual(rows, original);
  }
  assert.deepEqual(sortRows(rows, ""), original);
}

test("MAC order uses hex digits, independent of case, and keeps equal addresses stable", () => {
  const rows = ["10", "0A", "0a", "09"].map((end) => ({ mac: `02:00:00:00:00:${end}` }));
  checkOrder(rows, "mac", [3, 1, 2, 0], [0, 1, 2, 3]);
});

test("last seen and window times are chronological across month and year boundaries", () => {
  const rows = ["2026-01-01T00:00:00Z", "2025-12-31T23:59:00Z", "2026-02-01T00:00:00Z"];
  checkOrder(rows.map((lastUtc) => ({ lastUtc })), "lastSeen", [1, 0, 2]);
  checkOrder(rows.map((window_start_utc) => ({ window_start_utc })), "time", [1, 0, 2]);
});

test("window totals include unscored rows and all counts sort numerically", () => {
  const rows = [
    { known: 1, unknown: 2, unscored: 9 },
    { known: 2, unknown: 0, unscored: 0 },
    { known: 0, unknown: 10, unscored: 0 },
  ];
  checkOrder(rows, "windows", [1, 2, 0]);
  checkOrder(rows, "alerts", [1, 0, 2]);
  checkOrder([2, 11, 0].map((packet_count) => ({ packet_count })), "packets", [2, 0, 1]);
});

test("prediction and decision follow the displayed Turkish labels including fallbacks", () => {
  const rows = [{ label: "Dropcam" }, { label: "Çalar saat" }, { status: "unknown_candidate" }];
  checkOrder(rows, "decision", [2, 1, 0]);
  checkOrder([...rows, null].map((latest) => ({ latest })), "prediction", [2, 1, 0, 3]);
});

test("reasons use the visible summary and preserve equal reasons in either direction", () => {
  const rows = [
    { status: "insufficient_data", packet_count: 3 },
    { status: "boundary_window" },
    { status: "insufficient_data", packet_count: 1 },
    { status: "boundary_window", packet_count: 6 },
  ];
  checkOrder(rows, "reason", [1, 3, 2, 0], [0, 2, 1, 3]);
  const devices = [0, 2, 1].map((boundaries) => ({ latest: null, unscored: 2, boundaries }));
  checkOrder(devices, "reason", [1, 2, 0]);
});
