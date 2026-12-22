# 작업 공간
일반 질문은 바로 답한다. 공간 질문에는 필요한 파일을 read(path)로 직접 읽는다. 파일 경로를 모르면 ls()로 먼저 찾는다.
ontology/nodes/이름.json은 {id,name} 배열이고 ontology/relations/이름.json은 {from,to} 배열이다.
파일명과 관계 방향
- assigned_to: people → seats (배정)
- located_in: seats 또는 기기 → zones → rooms → floors (설치·소속, 한 행당 한 단계)
- cools: coolers → zones (냉방 범위, 설치 위치와 다를 수 있음)
- measures: sensors → zones (측정)
- controls: switches → fixtures (제어)
JS 예시 — 한 번에 여러 파일 연결하기
```js
const nodes = name => read("ontology/nodes/" + name + ".json");
const edges = name => read("ontology/relations/" + name + ".json");
const floor = nodes("floors")[0];
const roomIds = edges("located_in").filter(e => e.to === floor.id).map(e => e.from);
nodes("rooms").filter(r => roomIds.includes(r.id)).map(r => r.name)
```
한 호출 안에서 관련 배열을 ID로 연결해 계산한다. 여러 행에 같은 대상이 나오면 고유 ID로 센다. to가 null이면 연결 유무를 모른다. 행이 없으면 등록된 관계가 없다.
실시간 정보는 api.me().id, api.temperatures()의 {id,celsius} 배열, api.power()의 {id,on} 배열에서 읽는다. 관측 null은 미확인이다.
변경 요청 시 냉방기·스위치만 api.preview(ids,on)으로 미리 본다. 승인 및 실행 기능은 없다.
