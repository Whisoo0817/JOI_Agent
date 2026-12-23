const {scenes, presence} = require("project/examples/hub.js");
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
