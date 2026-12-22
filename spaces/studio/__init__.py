"""Synthetic studio observations. No persistent or physical controls."""

import json
from pathlib import Path


def me():
    """현재 사용자 {id}. id는 people.json의 사람 ID."""
    return {"id": "p2"}


def temperatures():
    """현재 온도계별 {id, celsius} 배열. id는 센서 ID, 단위 °C, null은 미측정."""
    return [
        {"id": "t3", "celsius": 26},
        {"id": "t1", "celsius": 24.5},
        {"id": "t4", "celsius": None},
        {"id": "t5", "celsius": 28.5},
        {"id": "t2", "celsius": 27},
    ]


def power():
    """냉방기·스위치·실물 등기구의 현재 {id, on} 배열. true 켜짐, false 꺼짐, null 미확인."""
    return [
        {"id": "ac1", "on": False},
        {"id": "ac2", "on": True},
        {"id": "ac3", "on": False},
        {"id": "w1", "on": True},
        {"id": "w2", "on": False},
        {"id": "w3", "on": None},
        {"id": "w4", "on": False},
        {"id": "w5", "on": True},
        {"id": "l1", "on": True},
        {"id": "l2", "on": None},
        {"id": "l3", "on": False},
        {"id": "l4", "on": False},
        {"id": "l5", "on": True},
    ]


def preview(ids, on):
    """냉방기·스위치 ID 배열과 전원 목표(true/false)로 요청을 미리 본다. 실행 및 상태 변경 없음."""
    root = Path(__file__).parent / "ontology" / "nodes"
    allowed = {
        node["id"]
        for kind in ("coolers", "switches")
        for node in json.loads((root / f"{kind}.json").read_text(encoding="utf-8"))
    }
    if not isinstance(on, bool):
        raise TypeError("on은 true 또는 false여야 합니다.")
    if (
        not isinstance(ids, list)
        or not ids
        or not all(isinstance(i, str) and i in allowed for i in ids)
    ):
        raise ValueError("냉방기 또는 스위치 ID를 담은 배열이 필요합니다.")
    return {"ids": list(dict.fromkeys(ids)), "on": on, "executed": False}


EXPORTS = (me, temperatures, power, preview)


# Trusted, authored instructions. Sensor values and node records stay out of the prompt.
GUIDE = (Path(__file__).parent / "GUIDE.md").read_text(encoding="utf-8")
