# 휴가 신청과 결재 구분
본인의 연차 신청은 사유가 필요 없다. 날짜가 있는 연차는 기본 전일(full), 반차는 오전(am) 또는 오후(pm)다. 결재자가 타인의 신청을 거절할 때만 사유를 먼저 묻는다.

- 신청 초안은 api.preview("leave", [], {person:me, date:day, kind:"annual", period:"pm"}) 형식이다. 연차 신청과 결재를 구분한다.
- 지정된 결재자가 타인의 pending만 심사한다. 후보가 여러 건이면 선택을 묻는다. 명시적으로 전부를 요청한 경우에만 여러 키를 보낸다.
- 승인 초안은 api.preview("leave", keys, {status:"approved"})다. 취소 신청을 승인할 때는 해당 취소 신청의 키를 사용한다.
- 거절 이유를 받은 후 api.preview("leave", [row.key], {status:"rejected",reason})로 심사 초안을 만든다.

잔여일은 people.json의 leave.entitlement에서 used_before와 이번 회기의 추가 승인 연차 일수를 뺀다. api.leaves()에서 본인·회기 날짜·annual·approved를 대조한다. 전일은 1일, 오전·오후는 각 0.5일이다. 대기·거절·취소 신청 행이나 재택·출장은 연차 사용으로 세지 않는다.
