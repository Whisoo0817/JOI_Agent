"""Add prior workplace record keys to the shared preview history."""

from joi_agent.continuity import compact
from spaces.general.dialogue import PreviewHistory


class OfficeHistory(PreviewHistory):
    """Expose evidence to the generator without deciding which drafts are active."""

    def __init__(self, work_record=()):
        super().__init__()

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
        return super().view()
