from pathlib import Path

from . import api as workplace
from .api import missing_section
from .session import profile

ONTOLOGY = workplace.ROOT / "catalog"
PROJECT = Path(__file__).parent / "project"
GUIDE = (ONTOLOGY / "GUIDE.md").read_text()
__all__ = ["EXPORTS", "GUIDE", "ONTOLOGY", "PROJECT", "missing_section", "profile"]


def attendance():
    """근태 배열 {person, isRequester, date, check_in, check_out?}. 본인 기록은 isRequester가 true인 행만. 출퇴근 기록으로 현재 재실을 판단하지 않는다."""
    requester = workplace.context()["requester"]
    return [
        dict(row, isRequester=row["person"] == requester)
        for row in workplace.attendance()
    ]


def preview(kind, targets, changes):
    # The Office create API uses kind; tolerate the synonymous field only
    # for a new leave, without guessing values or overriding contradictions.
    if (
        kind == "leave"
        and targets == []
        and isinstance(changes, dict)
        and "type" in changes
    ):
        changes = changes.copy()
        alias = changes.pop("type")
        if "kind" in changes and changes["kind"] != alias:
            raise ValueError("휴가 종류 kind와 type이 서로 다릅니다.")
        changes["kind"] = alias
    draft = workplace.preview(kind, targets, changes)
    draft["saved"] = False
    if kind in ("event", "task", "leave") and not targets:
        draft["operation"] = "create"
    if kind != "device":
        return draft
    states = {r["id"]: r for r in workplace.states()}
    unchanged, pending, observations = [], [], {}
    for key in draft["targets"]:
        row = states.get(key, {})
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


preview.__doc__ = (
    workplace.preview.__doc__
    + """
saved:false. 기기는 observed에서 요청 속성별 관측과 age_s를 반환한다. null은 미관측이다.
방금 관측한 값이 요청과 전부 같은 기기는 unchanged에 들어가며 targets에서 빠진다. device에서만 모든 기기가 unchanged라면 변경할 기기가 없다.
일정·업무·휴가 및 취소 신청의 operation:create는 신규 초안이다. 이때 targets:[]가 정상이며 대상 정보는 changes에 있다."""
)


EXPORTS = tuple(
    {workplace.attendance: attendance, workplace.preview: preview}.get(fn, fn)
    for fn in workplace.EXPORTS
)


if workplace._data().get("live"):
    EXPORTS += (workplace.environment, workplace.balances)
