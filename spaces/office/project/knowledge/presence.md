# 재실과 환경 측정
공간에 사람이 있는지는 api.states()에서 presence 속성이 있는 행을 찾아 기기와 연결한다. sensors.json에는 대표 환경 센서만 있을 수 있다. 감지 여부로 몇 명인지 단정하지 않는다.

`require("project/examples/office.js").presence()`로 감지와 미감지, 미확인을 구별한다. 설치 장소와 관련 구역을 함께 보고 실제로 관측한 범위만 답한다. 근태와 움직임만으로 현재 재실을 확정하지 않는다.

기온을 비교할 때는 공간별 sensors.json의 sensorIdsByPriority 순서와 reject를 따른다. 없을 때만 대체 센서임을 밝히고 실측을 사용한다. 목표 온도와 실내 온도는 다르다.
