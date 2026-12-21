"""문제 3 재현 테스트: 지금 틀리게 나오는 알려진 버그(harness/CONTRACT-3.md 「재현 테스트」). 고치기 전에는 실패가 정상이다.

맞다고 볼 값은 업무 규칙(docs/rules-3.md)이다. 지금 화면의 결과를 정답으로 옮기지 않는다.
공통 조건: 본점 08:00~20:00, 월요일 휴무, 호두 깜빠뉴(하루 한도 12개), 지금 = 2026-12-01(화) 14:00 서울 시각.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"


class PickupProblemTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", 1), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def existing(self, quantity, pickup_text):
        Reservation.objects.create(
            store=self.store, product=self.product, quantity=quantity, pickup_at=at(pickup_text), created_at=at(NOW)
        )

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_monday_is_rejected(self):
        with frozen_now(NOW):
            # Given: 본점 월요일 휴무, 12-07은 월요일 / When: 11:00, 2개 예약
            result = reserve(self.client, self.store, SLUG, 2, "2026-12-07", "11:00")
        # Then: 휴무 안내로 거절, 저장 0건
        self.assertEqual(result["message"], "선택한 날(월요일)은 본점 휴무일입니다.")
        self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-002
    def test_c1_non_closed_weekday_sunday_is_accepted(self):
        with frozen_now(NOW):
            # Given: 본점 월요일 휴무, 12-06은 일요일(휴무가 아니다) / When: 11:00, 2개 예약
            result = reserve(self.client, self.store, SLUG, 2, "2026-12-06", "11:00")
        # Then: 예약 완료, 예약 1건 · 알림 1건
        self.assertTrue(result["ok"], result["message"])
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_other_times_same_day_rejects_over(self):
        with frozen_now(NOW):
            # Given: 한도 12개, 12-02 11:00에 10개가 이미 있다
            self.existing(10, "2026-12-02 11:00")
            # When: 같은 날 12:00에 3개 예약
            result = reserve(self.client, self.store, SLUG, 3, "2026-12-02", "12:00")
        # Then: 10 + 3 = 13 > 12 이므로 남은 수량 안내로 거절, 저장은 처음 10개 예약 1건 그대로
        self.assertEqual(result["message"], "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).")
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 0})

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-002
    def test_c2_daily_limit_counts_other_times_same_day_accepts_exact_fill(self):
        with frozen_now(NOW):
            # Given: 한도 12개, 12-02 11:00에 10개가 이미 있다
            self.existing(10, "2026-12-02 11:00")
            # When: 같은 날 12:00에 2개 예약
            result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "12:00")
        # Then: 10 + 2 = 12 ≤ 12 이므로 예약 완료(알림 1건 추가)
        self.assertTrue(result["ok"], result["message"])
        self.assertEqual(saved_counts(), {"reservations": 2, "notifications": 1})
