// 고정 가상 입력으로 경계 조건을 시험한다. 실제 업무 기록과 무관하다.
const {match, descendants, inventory} = require("project/src/assets.js");
const {related, recent, inPeriod} = require("project/src/records.js");
const sample = [{id:"q", systems:{other:"wing"}},{id:"b",parent:"q"}];
const dev = inventory([{id:"a",online:true,controls:[]},{id:"b",online:false,controls:["on"]}], [{id:"a",on:false}]);
const rows = [{key:"w",who:["v"]}];
module.exports = {
  external: match(sample,"wing")[0].id === "q",
  hierarchy: descendants(sample,"q").has("b"),
  permission: dev.every(d => d.writable.length === 0),
  missing: dev[0].state.on === false && dev[1].state === null,
  unknownDate: inPeriod(undefined,"2030-01-01","2030-01-31") === null,
  roles: related(rows,"v",["who"]).length === 1,
  key: recent([{task:"w"}],{task:rows})[0].row === rows[0]
};
