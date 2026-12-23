# 수동 루틴과 자동화
저장된 루틴은 scenarios.json에서 shortcut과 대상 공간을 확인한다. 장소가 다르면 이전 장소의 장면을 적용하지 않는다.

require("project/examples/hub.js").scenes()에서 등록된 수동 장면을 찾는다. 하나가 확실하면 api.preview("scenario", [scene.id], {run:true})로 제안한다. 없으면 지원 범위를 알린다.
미래 예약이나 반복 동작을 지금 수행하는 장면 또는 기기 조작으로 바꾸지 않는다.
