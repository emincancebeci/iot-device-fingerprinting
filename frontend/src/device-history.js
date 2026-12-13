export function deviceHistory(windows, mac) {
  const rows = windows.filter((row) => row.mac === mac);
  // The API emits UTC timestamps with the same ISO 8601 format.
  rows.sort((a, b) => b.window_start_utc.localeCompare(a.window_start_utc));
  const known = rows.filter((row) => row.status === "known").length;
  const unknown = rows.filter((row) => row.status === "unknown_candidate").length;
  return {
    rows,
    known,
    unknown,
    unscored: rows.length - known - unknown,
    latestScored: rows.find((row) => row.status === "known" || row.status === "unknown_candidate") ?? null,
  };
}
