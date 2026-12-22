# 출퇴근과 현장 상태
출퇴근은 api.attendance()의 person, date, check_in, check_out으로 확인한다. 비어 있으면 해당 기록이 없는 것이다. 현장에 없다고 단정하지 않는다. 신청은 api.leaves(), 현재 위치 감지는 api.states()를 본다.

“오늘 출근 찍혔나”라면 `require("project/examples/office.js").myDay()`를 쓴다. 다른 사람의 기록이나 재택 신청으로 대신 답하지 않는다. 출퇴근 기록 수정은 지원하지 않는다. 퇴근 모드 실행 요청은 근태와 분리해 장면을 본다.
