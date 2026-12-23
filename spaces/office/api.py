"""Workplace data and previews layered over the shared physical site."""

from spaces.general import hub
from spaces.general.site import site_root

ROOT = site_root("office")
_data = hub._data
missing_section = hub.missing_section
environment = hub.environment


def context():
    """현재 시각 now(KST), 요청자 ID requester, 최근 작업 work_record(대상 key)."""
    return _data()["context"]


def events():
    """일정 배열 {key,title,owner,attendees,start,end,place?}. 참석자는 사람 ID 배열. 시간은 KST."""
    return _data()["events"]


def tasks():
    """업무 배열 {key,title,assignees,start,due,status,...}. assignees는 사람 ID 배열. todo, in_progress, done."""
    return _data()["tasks"]


def attendance():
    """근태 기록 배열 {person,date,check_in,check_out?}. 퇴근 기록이 없다고 현장에 있다고 단정하지 않는다."""
    return _data()["attendance"]


def leaves():
    """휴가·재택·출장 배열 {key,person,approver,date,kind,period,status,...}. annual 연차, full 전일. 연차 기준은 people.json의 leave 필드."""
    return _data()["leaves"]


def messages():
    """Slack 메시지 배열 {room,at,from,text,...}. room은 채널명 또는 DM 상대 ID. 스레드는 메시지 연결 속성 참고."""
    return _data()["slack_messages"]


def preview(kind, targets, changes):
    """저장하지 않는 변경 초안. kind 문자열, targets는 대상 ID/기록 key 배열, changes는 변경사항 객체. 기기 device는 {on:bool,brightness:0~100,target:16~30,mode:'cool'|'heat'} 중 필요한 항목만. scenario는 등록 장면 ID와 {run:true}. event/task/leave 신규는 []와 제목·일시·사람 ID 등, 수정/삭제는 기존 key 배열과 변경 필드 또는 {delete:true}. Slack은 message, 채널명 또는 상대 ID 배열, {text:본문}. 승인·권한 검사·실행·영구 변경 없음."""
    if kind in ("device", "scenario"):
        return hub.preview(kind, targets, changes)
    hub.validate(targets, changes)
    if kind in ("event", "leave", "task"):
        known = {r["key"] for r in _data()[kind + "s"]} if targets else set()
    elif kind == "message":
        if not targets:
            raise ValueError("대상 필요")
        known = {p["id"] for p in hub.rows("people")} | set(hub.rows("channels"))
        if not isinstance(changes.get("text"), str) or not changes["text"].strip():
            raise ValueError("메시지 본문 필요")
    else:
        raise ValueError("지원되지 않는 종류")
    return hub.draft(kind, targets, changes, known)


EXPORTS = (
    context,
    hub.states,
    hub.history,
    events,
    tasks,
    attendance,
    leaves,
    messages,
    hub.automations,
    preview,
)


def balances():
    """본인의 연차 잔여량 remaining_days와 기준 기간. 휴가 사용량을 중복 차감하지 않는다."""
    return _data()["balances"]
