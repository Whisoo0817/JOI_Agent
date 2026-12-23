// 장소·기기·장면. ID를 파싱하지 않는다. 이름 중복은 후보 전부 반환.
function match(rows, ref) {
  const norm = s => String(s).trim().toLowerCase();
  if (ref == null || !norm(ref)) return [];
  return rows.filter(r =>
    [r.id, r.name, r.shortcut, ...(r.aliases || []), ...Object.values(r.systems || {})]
      .some(v => v != null && norm(v) === norm(ref)));
}

// 구역 하위 노드까지. 관계에 순환이 있어도 종료한다.
function descendants(places, root) {
  const children = new Map();
  for (const p of places) {
    if (!children.has(p.parent)) children.set(p.parent, []);
    children.get(p.parent).push(p.id);
  }
  const seen = new Set(), pending = [root];
  while (pending.length) {
    const id = pending.pop();
    if (seen.has(id)) continue;
    seen.add(id);
    for (const child of children.get(id) || []) pending.push(child);
  }
  return seen;
}

// 장비 기술과 제어 권한을 구별한다. 현재 상태는 원본 전체를 보존한다.
function inventory(devices, states) {
  const byId = new Map(states.map(s => [s.id, s]));
  return devices.map(d => ({
    ...d, state: byId.get(d.id) ?? null,
    writable: d.online === true ? (d.controls || []) : []
  }));
}
module.exports = {match, descendants, inventory};
