# 공간에서 기기 찾기
장소의 deviceIds와 기기의 spaceIds는 같은 관계다. 둘 다 하위 구역을 반영한다. installedAt만 보면 담당 구역을 놓친다.
일반 조명은 장소의 lighting.primary에 있는 ID를 확인한다. 명시한 기기나 역할은 별도로 찾는다.
