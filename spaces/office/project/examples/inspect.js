// 실데이터 사용 예제. 결과가 크면 필요한 후보만 출력한다.
const {inventory} = require("project/src/assets.js");
const devices = inventory(read("ontology/devices.json"), api.states());
module.exports = {
  kinds: [...new Set(devices.map(d => d.kind ?? "unknown"))],
  measurements: [...new Set(devices.flatMap(d => Object.keys(d.state || {})))],
  writableCount: devices.filter(d => d.writable.length > 0).length
};
