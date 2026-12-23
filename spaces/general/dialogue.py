"""A small, chronological index over this conversation's previews."""

from joi_agent.continuity import Continuity, bounded, compact


def draft(result):
    # Retain complete identifiers and edits, not the potentially large state dump.
    return {
        key: result[key]
        for key in ("kind", "operation", "targets", "unchanged", "changes")
        if key in result
    }


class PreviewHistory(Continuity):
    def __init__(self):
        super().__init__(searchable=True, capture=("api.preview",))

    def view(self):
        if not self._log:
            return ""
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
