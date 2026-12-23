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
module.exports = {scenes, presence};
