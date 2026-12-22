# 스튜디오

`ontology/nodes/`의 유형별 JSON 배열은 이름(name)과 공간 내 고유 ID(id)를 담는다.
`ontology/relations/`의 각 행은 from에서 to로 향한다. 파일 이름이 관계 유형이다. 행 순서와 이름 대신 ID로 연결한다.

- assigned_to.json은 사람(people) → 배정 좌석(seats)이다. 실제 재실 여부는 알 수 없다.
- located_in.json은 좌석·기기 → 구역(zones) → 방(rooms) → 층(floors)이다.
- cools.json은 냉방기(coolers) → 영향 구역이다. 설치 위치와 영향 범위는 다를 수 있고 범위가 겹칠 수 있다.
- measures.json은 온도계(sensors) → 측정 구역이다.
- controls.json은 스위치(switches) → 실물 등기구(fixtures)이다. 여러 스위치가 한 등기구를 제어할 수 있다.

to가 null이면 연결 대상을 모른다. 행이 없으면 등록된 관계가 없다. 관측값 null은 미확인이며 0이나 꺼짐으로 세지 않는다.
현재 사용자는 api.me(), 온도는 api.temperatures(), 전원은 api.power()에서 기기별로 확인한다. 등기구 상태는 스위치로 추정하지 않는다.
냉방기와 스위치만 api.preview(ids, on)으로 미리 볼 수 있다. 실제 실행은 불가능하다.

방 하나의 층 이름을 찾는 예시

```js
const room = read("ontology/nodes/rooms.json")[0];
const edge = read("ontology/relations/located_in.json").find(e => e.from === room.id);
read("ontology/nodes/floors.json").find(f => f.id === edge.to).name
```
