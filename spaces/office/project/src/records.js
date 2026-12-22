// 일정·업무·신청의 관계를 보존한다. 입력 순서를 유지하고 빠진 기록은 null로 남긴다.
function recent(log, tables) {
  const indexes = Object.entries(tables).map(([kind, rows]) =>
    [kind, new Map(rows.map(r => [r.key, r]))]);
  const out = [];
  for (const entry of log) {
    for (const [kind, rows] of indexes) {
      const key = entry[kind];
      if (key != null) out.push({did:entry.did, kind, key, row:rows.get(key) ?? null});
    }
  }
  return out;
}

// 소유자, 참석자, 담당자, 결재자 역할은 별도로 조회한다.
function related(rows, person, fields) {
  return rows.filter(row => fields.some(k => Array.isArray(row[k])
    ? row[k].includes(person) : row[k] === person));
}

// 현지 ISO 문자열의 해당 사건 날짜만 사용. 날짜 불명은 false와 구분한다.
function inPeriod(timestamp, first, last) {
  if (typeof timestamp !== "string" || !/^\d{4}-\d\d-\d\d/.test(timestamp)) return null;
  const date = timestamp.slice(0,10);
  return first <= date && date <= last;
}
module.exports = {recent, related, inPeriod};
