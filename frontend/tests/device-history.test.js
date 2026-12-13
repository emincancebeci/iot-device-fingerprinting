import assert from "node:assert/strict";
import { test } from "node:test";
import { deviceHistory } from "../src/device-history.js";

const mac = "02:00:00:00:00:01";
function windowAt(minute, status, address = mac) {
  return { mac: address, window_start_utc: `2016-09-24T02:${minute}:00+00:00`, status };
}

test("device history keeps only the chosen MAC and uses newest window first", () => {
  const known = windowAt("01", "known");
  const unknown = windowAt("02", "unknown_candidate");
  const boundary = windowAt("04", "boundary_window");
  const sparse = windowAt("03", "insufficient_data");
  const other = windowAt("05", "unknown_candidate", "02:00:00:00:00:02");
  const rows = [known, other, boundary, unknown, sparse];
  assert.deepEqual(deviceHistory(rows, mac), {
    rows: [boundary, sparse, unknown, known], known: 1, unknown: 1, unscored: 2, latestScored: unknown,
  });
  assert.deepEqual(rows, [known, other, boundary, unknown, sparse]);
});

test("unscored windows do not become unknown or a scored decision", () => {
  const sparse = windowAt("01", "insufficient_data");
  assert.deepEqual(deviceHistory([sparse], mac), {
    rows: [sparse], known: 0, unknown: 0, unscored: 1, latestScored: null,
  });
  assert.deepEqual(deviceHistory([sparse], "missing").rows, []);
});
