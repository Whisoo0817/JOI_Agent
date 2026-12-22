"""A local, immutable Office snapshot. The host only exposes public definitions and mock reads."""

import json
import os
from pathlib import Path

if not os.environ.get("JOI_SITE"):
    raise ValueError(
        "Set JOI_SITE to a prepared directory or run python -m spaces.office for the demo."
    )
ROOT = Path(os.environ["JOI_SITE"])
if (
    not ROOT.is_absolute()
    or not (ROOT / "snapshot.json").is_file()
    or not (ROOT / "catalog/GUIDE.md").is_file()
):
    raise ValueError("JOI_SITE must be an absolute path to a prepared site.")
_missing = set()


def missing_section():
    return next(iter(_missing), None)


class Snapshot(dict):
    def __missing__(self, key):
        if key in self.get("on_demand", []):
            _missing.add(key)
        raise ValueError("정보를 조회할 수 없습니다: " + key)


def _data():
    return Snapshot(json.loads((ROOT / "snapshot.json").read_text()))


def context():
    """현재 시각 now(KST), 요청자 ID requester, 최근 작업 work_record(대상 key)."""
    return _data()["context"]


def states():
    """기기별 상태 배열 {id,on,temperature,humidity,co2,presence,brightness,...}. 없는 속성은 미관측. 기온 °C, 습도 %, CO2 ppm. age_s는 보고 경과 초."""
    return _data()["states"]


def history():
    """실내 과거 센서 관측 배열 {id,at,temperature,humidity,co2,...}. at은 한국시각 ISO 문자열. 누락 구간은 미측정."""
    return _data()["history"]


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


def automations():
    """허브 자동화 정의와 상태 목록. 실행 이력은 제공하지 않는다."""
    return _data()["automations"]


def preview(kind, targets, changes):
    """저장하지 않는 변경 초안. kind 문자열, targets는 대상 ID/기록 key 배열, changes는 변경사항 객체. 기기 device는 {on:bool,brightness:0~100,target:16~30,mode:'cool'|'heat'} 중 필요한 항목만. scenario는 등록 장면 ID와 {run:true}. event/task/leave 신규는 []와 제목·일시·사람 ID 등, 수정/삭제는 기존 key 배열과 변경 필드 또는 {delete:true}. Slack은 message, 채널명 또는 상대 ID 배열, {text:본문}. 승인·권한 검사·실행·영구 변경 없음."""
    if not isinstance(targets, list) or not all(isinstance(k, str) for k in targets):
        raise ValueError("대상은 문자열 배열")
    if not isinstance(changes, dict) or not changes:
        raise ValueError("변경사항 객체 필요")
    if kind in ("event", "leave", "task") and not targets:
        known = set()
    elif kind in ("event", "leave", "task"):
        known = {r["key"] for r in _data()[kind + "s"]}
    else:
        if not targets:
            raise ValueError("대상 필요")

        def rows(name):
            return json.loads((ROOT / "raw" / (name + ".json")).read_text())

        if kind == "device":
            devices = {d["id"]: d for d in rows("devices") if d["online"]}
            known = set(devices)
            for k in known.intersection(targets):
                allowed = devices[k]["controls"]
                if not changes.keys() <= set(allowed):
                    raise ValueError(f"{k} 기기 지원 속성 {allowed}")
            for prop, v in changes.items():
                if prop in ("brightness", "target"):
                    low, high = (0, 100) if prop == "brightness" else (16, 30)
                    if type(v) not in (int, float) or not low <= v <= high:
                        raise ValueError(f"{prop} 범위 {low}~{high}")
                if (prop == "on" and type(v) != bool) or (
                    prop == "mode" and v not in ("cool", "heat")
                ):
                    raise ValueError("지원하지 않는 값")
        elif kind == "scenario":
            known = {r["id"] for r in rows("scenarios")}
            if changes != {"run": True}:
                raise ValueError("run:true 필요")
        elif kind == "message":
            known = {p["id"] for p in rows("people")} | set(rows("channels"))
            if not isinstance(changes.get("text"), str) or not changes["text"].strip():
                raise ValueError("메시지 본문 필요")
        else:
            raise ValueError("지원되지 않는 종류")
    if not set(targets) <= known:
        raise ValueError("대상 미등록 또는 연결 불가")
    return {
        "kind": kind,
        "targets": list(dict.fromkeys(targets)),
        "changes": changes,
        "executed": False,
    }


EXPORTS = (
    context,
    states,
    history,
    events,
    tasks,
    attendance,
    leaves,
    messages,
    automations,
    preview,
)


def environment():
    """공간별 환경 관측값. 제공되는 항목과 단위, 관측 시각을 확인한다."""
    return _data()["environment"]


def balances():
    """본인의 연차 잔여량 remaining_days와 기준 기간. 휴가 사용량을 중복 차감하지 않는다."""
    return _data()["balances"]
