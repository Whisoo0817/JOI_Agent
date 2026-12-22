// 등록된 장면만 반환한다. 이 예제들은 실행이나 변경 요청을 보내지 않는다.
function scenes() {
  return read("ontology/scenarios.json").filter(s => s.shortcut);
}
function presence() {
  const devices = new Map(read("ontology/devices.json").map(d => [d.id, d]));
  return api.states().filter(r => "presence" in r).map(r => {
    const d = devices.get(r.id);
    return {id:r.id, name:d?.name, installedAt:d?.installedAt, spaceIds:d?.spaceIds,
      presence:d?.online && typeof r.presence === "boolean" ? r.presence : null,
      age_s:r.age_s};
  });
}
function myDay() {
  const {now,requester} = api.context();
  return api.attendance().filter(r => r.person === requester && r.date === now.slice(0,10));
}
function shiftDay(day, offset) {
  const d = new Date(day.slice(0,10) + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + offset);
  return d.toISOString().slice(0,10);
}
function cancellation(original, rows, requester) {
  if (!requester || !original || typeof original.key !== "string" || !original.key ||
      original.person !== requester || original.status !== "approved" || original.cancels) return {};
  const pending = rows.filter(r => r.cancels === original.key && r.status === "pending");
  return pending.length ? {pending} : {args:["leave", [], {person:requester, cancels:original.key}]};
}
module.exports = {scenes, presence, myDay, shiftDay, cancellation};
