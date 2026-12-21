import assert from "node:assert/strict";
import { test } from "node:test";
import { confidence, decisionReason, deviceReason } from "../src/decision.js";

test("reasons and display preserve threshold equality and near-threshold differences", () => {
  const known = { label: "Dropcam", status: "known", confidence: 0.5 };
  assert.deepEqual(decisionReason(known, 0.5)[0], "%50 eşiğine eşit");
  assert.match(decisionReason(known, 0.4)[1], /Dropcam/);
  assert.equal(decisionReason(known, 0.4)[0], "%40 eşiğini geçti");
  assert.equal(decisionReason({ confidence: 0.499999 }, 0.5)[0], "%50 eşiğinin altında");
  assert.equal(confidence(0.499999, 0.5), "< %50");
  assert.equal(confidence(0.500001, 0.5), "> %50");
  assert.equal(confidence(0.5, 0.5), "%50");
  assert.equal(confidence(null, 0.5), "—");
});

test("unscored minutes have specific reasons, with no confidence claims", () => {
  assert.match(decisionReason({ status: "boundary_window" }, 0.5)[1], /ilk veya son/);
  assert.match(decisionReason({ status: "insufficient_data", packet_count: 3 }, 0.5)[0], /3 paket/);
  assert.equal(deviceReason({ unscored: 1, boundaries: 0 }, 0.5)[0], "Yetersiz paket");
  assert.equal(deviceReason({ unscored: 2, boundaries: 2 }, 0.5)[0], "Sadece sınır dakikaları");
  assert.match(deviceReason({ unscored: 2, boundaries: 1 }, 0.5)[0], /Sınır ve/);
});

test("the displayed device reason refers to the last scored UTC minute within the selection", () => {
  const device = { lastUtc: "2020-03-04T10:14:00+00:00", known: 2, unknown: 1, unscored: 2,
    latest: { confidence: 0.22, window_start_utc: "2020-03-04T10:13:00+00:00" } };
  const [title, body] = deviceReason(device, 0.5);
  assert.match(title, /altında/);
  assert.match(body, /10:13 UTC/);
  assert.match(body, /3 puanlı/);
  assert.doesNotMatch(body, /10:14/);
});
