"""Local reads and previews shared by both profiles. No external writes."""

import json

from .site import active_root

_missing = set()


def missing_section():
    return next(iter(_missing), None)


class Snapshot(dict):
    def __missing__(self, key):
        if key in self.get("on_demand", []):
            _missing.add(key)
        raise ValueError("정보를 조회할 수 없습니다: " + key)


def _data():
    return Snapshot(json.loads((active_root() / "snapshot.json").read_text()))


def states():
    """기기별 상태 배열 {id,on,temperature,humidity,co2,presence,brightness,...}. 없는 속성은 미관측. 기온 °C, 습도 %, CO2 ppm. age_s는 보고 경과 초."""
    return _data()["states"]


def history():
    """실내 과거 센서 관측 배열 {id,at,temperature,humidity,co2,...}. at은 한국시각 ISO 문자열. 누락 구간은 미측정."""
    return _data()["history"]


def automations():
    """허브 자동화 정의와 상태 목록. 실행 이력은 제공하지 않는다."""
    return _data()["automations"]


def environment():
    """공간별 환경 관측값. 제공되는 항목과 단위, 관측 시각을 확인한다."""
    return _data()["environment"]


def rows(name):
    return json.loads((active_root() / "raw" / (name + ".json")).read_text())


def validate(targets, changes):
    if not isinstance(targets, list) or not all(isinstance(k, str) for k in targets):
        raise ValueError("대상은 문자열 배열")
    if not isinstance(changes, dict) or not changes:
        raise ValueError("변경사항 객체 필요")


def draft(kind, targets, changes, known):
    if not set(targets) <= known:
        raise ValueError("대상 미등록 또는 연결 불가")
    return {
        "kind": kind,
        "targets": list(dict.fromkeys(targets)),
        "changes": changes,
        "executed": False,
        "saved": False,
    }


def preview(kind, targets, changes):
    """기기 device는 {on:bool,brightness:0~100,target:16~30,mode:'cool'|'heat'} 중 요청한 항목만 지정한다. 수동 장면 scenario는 shortcut이 있는 ID와 {run:true}. 대상은 ID 배열이다. saved:false, executed:false. 기기에서 현재 값이 같은 대상은 unchanged로 분리한다."""
    validate(targets, changes)
    if not targets:
        raise ValueError("대상 필요")
    if kind == "scenario":
        if changes != {"run": True}:
            raise ValueError("run:true 필요")
        known = {r["id"] for r in rows("scenarios")}
        return draft(kind, targets, changes, known)
    if kind != "device":
        raise ValueError("지원되지 않는 종류")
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
    return observe(draft(kind, targets, changes, known))


def observe(draft):
    changes = draft["changes"]
    by_id = {r["id"]: r for r in states()}
    unchanged, pending, observations = [], [], {}
    for key in draft["targets"]:
        row = by_id.get(key, {})
        actual = {prop: row.get(prop) for prop in changes}
        age = row.get("age_s")
        observations[key] = dict(actual, age_s=age)
        # Only simultaneous, complete observations can suppress a mock write.
        matches = age == 0 and all(
            value is not None
            and actual[prop] is not None
            and isinstance(actual[prop], bool) == isinstance(value, bool)
            and actual[prop] == value
            for prop, value in changes.items()
        )
        (unchanged if matches else pending).append(key)
    return dict(draft, targets=pending, unchanged=unchanged, observed=observations)
