// 대화 기록과 실제로 저장된 레코드를 구분한다.
const {related, recent} = require("project/src/records.js");
const {requester, work_record} = api.context();
const tables = {event:api.events(), task:api.tasks(), leave:api.leaves()};
module.exports = {
  recent: recent(work_record, tables),
  assigned: related(tables.task, requester, ["assignees"]).length,
  attending: related(tables.event, requester, ["owner", "attendees"]).length,
  reviews: related(tables.leave, requester, ["approver"]).filter(x => x.status === "pending")
};
