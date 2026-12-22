"""Independent facility with a different API and no Office features."""


def meters():
    """구역별 현재 소비 전력(kW). key는 zones.json의 key. 미설치 구역은 행이 없다. 측정값 합계는 계측 구역만 포함한다."""
    return [{"key": "u", "kw": 2.8}, {"key": "v", "kw": 4.2}, {"key": "w", "kw": 3.1}]


EXPORTS = (meters,)
