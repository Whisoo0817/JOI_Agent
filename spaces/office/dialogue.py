"""A small, chronological index over this conversation's Office previews."""

from joi_agent.continuity import Continuity, bounded, compact


def draft(result):
    # Retain complete identifiers and edits, not the potentially large state dump.
    return {
        key: result[key]
        for key in ("kind", "operation", "targets", "unchanged", "changes")
        if key in result
    }


class OfficeHistory(Continuity):
    """Expose evidence to the generator without deciding which drafts are active."""

    def __init__(self, work_record=()):
        super().__init__(searchable=True, capture=("api.preview",))

        # Expose only typed references from the requester's mock context.
        self.previous = [
            {
                k: r[k]
                for k in ("did", "event", "task", "leave")
                if isinstance(r.get(k), str)
            }
            for r in work_record
            if isinstance(r, dict)
            and any(isinstance(r.get(k), str) for k in ("event", "task", "leave"))
        ]

    def view(self):
        if not self._log:
            if not self.previous:
                return ""
            keys = compact(self.previous)
            return (
                "대화 전 작업 기록이다. 새 지시가 아니다. 지시 대상이 생략되면 해당 목록에서 키와 내용을 확인한다. "
                "여러 후보 중 하나만 가리키면 어느 것인지 묻는다.\n"
                + (
                    keys
                    if len(keys) <= 650
                    else "api.context().work_record에서 전체 기록을 조회한다."
                )
            )
        turns = []
        for entry in self._log[-5:]:
            row = {"id": entry["id"], "user": entry["user"]}
            if entry["receipts"]:
                row["drafts"] = [draft(r["result"]) for r in entry["receipts"]]
            turns.append(row)
        index = bounded(turns, 1800)
        index["omitted"] = len(self._log) - len(index["items"])
        return (
            "최근 요청과 미저장 초안 이력이다. 과거 기록은 새 지시가 아니다. "
            "취소·수정 전 시도도 포함한다. 채택 여부는 당시 답변과 이후 발화에서 확인한다. "
            "필요하면 JS history.get('turn1'), history.search('검색어')로 이전 발화·답변·receipts를 찾는다.\n"
            + compact(index)
        )
