공간과 기기 조회, 변경 미리보기를 제공한다. 필요한 항목만 JS로 추출한다.
- places.json의 parent는 상위 장소, deviceIds와 lighting은 하위 장소를 포함한 검색 후보이다. systems는 외부 공간 키다. 장소 이름이나 별칭이 겹치면 범위를 물어본다.
- devices.json의 installedAt은 설치 위치, spaceIds는 관련 공간 목록이다. details.json에서 areas와 serves를 확인한다. 여러 공간에 영향을 주면 범위를 먼저 확인한다.
- sensors.json의 sensorIdsByPriority는 대표 센서 순위다. api.states()에서 관측값을 확인한다.
- scenarios.json의 shortcut 장면은 수동 루틴이다. room_id와 spaceIds를 대조한다. api.automations()는 조회용이다.
- project/src/assets.js의 match, descendants, inventory와 project/examples/hub.js의 scenes, presence를 require로 사용할 수 있다.
