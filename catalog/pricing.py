"""회원 등급별 할인율과 회원가 계산. 모든 화면이 여기서만 계산한다."""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(%). 설정 MEMBER_DISCOUNT_RATES를 읽는 유일한 곳이다."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def member_price(price, tier):
    """정가와 회원 등급으로 회원가(원)를 계산한다. 할인이 있으면 10원 미만을 버린다."""
    rate = discount_rate(tier)
    if rate == 0:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10
