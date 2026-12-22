# 신청 취소와 철회
승인 취소는 pending 중 cancels === 원본.key인 건이 없을 때만 api.preview("leave",[],{cancels:원본.key}). 본인 대기 신청의 철회는 api.preview("leave",[대기건.key],{delete:true}). 승인 원본은 유지한다.

예로 승인 행을 original이라 하자. 신청인 본인인지 확인 후 취소 요청을 다음과 같이 찾는다.

```js
const requests = api.leaves().filter(r => r.person === api.context().requester &&
  r.status === "pending" && r.cancels === original.key)
```

- 원래 휴가를 취소해 달라면 requests가 비었을 때만 새로 요청한다. cancels에는 키 문자열 하나를 쓴다.
- 취소 요청을 거두려면 requests가 한 건일 때만 그 행을 철회한다. 비었으면 “철회할 취소 신청이 없습니다”라고 설명한다.
- 일반 대기 신청을 철회할 때는 그 신청 행만 선택한다. 대기 건이 여러 개면 범위를 먼저 묻는다.
