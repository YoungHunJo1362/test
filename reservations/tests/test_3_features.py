"""문제 3 회귀 테스트: 고치기 전후 모두 통과해야 하는 픽업 예약의 기능(harness/CONTRACT-3.md 「지킬 기능」).

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 화면의 결과 문구와 저장된 수만 확인한다.
공통 조건: 본점 08:00~20:00, 월요일 휴무, 호두 깜빠뉴(하루 한도 12개), 지금 = 2026-12-01(화) 14:00 서울 시각.
픽업 날짜는 화~토로 잡는다(월 · 일은 재현 테스트 C1이 맡는다).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
DONE = "예약 완료: 확인 번호 P"
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_RANGE = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_LIMIT = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupFeatureTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", 1), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def put(self, quantity, date, time):
        """화면(제공 도구)으로 예약을 넣고 (결과, 저장 건수 변화)를 돌려준다."""
        before = saved_counts()
        result = reserve(self.client, self.store, SLUG, quantity, date, time)
        after = saved_counts()
        return result, {key: after[key] - before[key] for key in after}

    def existing(self, quantity, pickup_text):
        """그날 이미 있는 예약(정답 데이터셋의 「이미 있는 예약」)을 저장해 둔다."""
        Reservation.objects.create(
            store=self.store, product=self.product, quantity=quantity, pickup_at=at(pickup_text), created_at=at(NOW)
        )

    def rows(self):
        """「예약 현황」 표의 행을 화면 글자로 읽는다: [날짜, 매장, 상품, 합계, 한도, 상태]."""
        html = self.client.get("/reservations/new/").content.decode("utf-8")
        cells = [" ".join(re.sub(r"<[^>]+>", "", c).split()) for c in re.findall(r'data-col="\w+"[^>]*>(.*?)</td>', html, flags=re.S)]
        return [cells[i:i + 6] for i in range(0, len(cells), 6)]

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saves_one_reservation_and_one_notification(self):
        with frozen_now(NOW):
            # Given: 정답 데이터셋 — 수요일 11:00, 2개
            # When: 예약하기
            result, _ = self.put(2, "2026-12-02", "11:00")
        # Then: 예약 완료, 예약 1건 · 알림 1건
        self.assertTrue(result["ok"], f"규칙을 지킨 예약이 거절됨: {result['message']}")
        self.assertTrue(result["message"].startswith(DONE), result["message"])
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_business_hours_until_30min_before_close(self):
        rows = [  # Given: 정답 데이터셋 한 줄 = 한 행 (시각, 받나)
            ("19:30", True), ("19:31", False), ("08:00", True), ("07:59", False),
        ]
        with frozen_now(NOW):
            for time, accepted in rows:
                with self.subTest(time=time):
                    result, delta = self.put(1, "2026-12-02", time)  # When
                    if accepted:  # Then
                        self.assertTrue(result["ok"], result["message"])
                        self.assertEqual(delta, {"reservations": 1, "notifications": 1})
                    else:
                        self.assertEqual(result["message"], MSG_HOURS)
                        self.assertEqual(delta, {"reservations": 0, "notifications": 0})

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_at_least_two_hours_from_now(self):
        rows = [  # Given: 지금 14:00, 오늘(12-01) 픽업 시각
            ("16:00", True), ("15:59", False),
        ]
        with frozen_now(NOW):
            for time, accepted in rows:
                with self.subTest(time=time):
                    result, delta = self.put(1, "2026-12-01", time)  # When
                    if accepted:  # Then
                        self.assertTrue(result["ok"], result["message"])
                        self.assertEqual(delta, {"reservations": 1, "notifications": 1})
                    else:
                        self.assertEqual(result["message"], MSG_LEAD)
                        self.assertEqual(delta, {"reservations": 0, "notifications": 0})

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        rows = [  # Given: 오늘 12-01 → 7일째 12-08(화), 8일째 12-09(수)
            ("2026-12-08", True), ("2026-12-09", False),
        ]
        with frozen_now(NOW):
            for date, accepted in rows:
                with self.subTest(date=date):
                    result, delta = self.put(1, date, "11:00")  # When
                    if accepted:  # Then
                        self.assertTrue(result["ok"], result["message"])
                        self.assertEqual(delta, {"reservations": 1, "notifications": 1})
                    else:
                        self.assertEqual(result["message"], MSG_RANGE)
                        self.assertEqual(delta, {"reservations": 0, "notifications": 0})

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten_only(self):
        rows = [  # Given: (수량, 픽업 날짜, 받나) — 받는 행은 날짜를 달리해 하루 한도 12개에 걸리지 않게 한다
            (1, "2026-12-02", True), (10, "2026-12-03", True), (0, "2026-12-04", False), (11, "2026-12-04", False),
        ]
        with frozen_now(NOW):
            for quantity, date, accepted in rows:
                with self.subTest(quantity=quantity):
                    result, delta = self.put(quantity, date, "11:00")  # When
                    if accepted:  # Then
                        self.assertTrue(result["ok"], result["message"])
                        self.assertEqual(delta, {"reservations": 1, "notifications": 1})
                    else:
                        self.assertEqual(result["message"], MSG_QUANTITY)
                        self.assertEqual(delta, {"reservations": 0, "notifications": 0})

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_daily_limit_shows_remaining_and_rejects(self):
        rows = [  # Given: (이미 있는 예약 시각, 이번 날짜, 이번 수량, 받나) — 한도 12, 이미 있는 예약 10개
            ("2026-12-02 11:00", "2026-12-02", 2, True),  # 10 + 2 = 12
            ("2026-12-02 11:00", "2026-12-02", 3, False),  # 10 + 3 = 13
            ("2026-12-03 11:00", "2026-12-02", 3, True),  # 다른 날 예약은 세지 않는다
        ]
        with frozen_now(NOW):
            for existing_at, date, quantity, accepted in rows:
                with self.subTest(existing=existing_at, quantity=quantity):
                    Reservation.objects.all().delete()
                    self.existing(10, existing_at)
                    result, delta = self.put(quantity, date, "11:00")  # When
                    if accepted:  # Then
                        self.assertTrue(result["ok"], result["message"])
                        self.assertEqual(delta, {"reservations": 1, "notifications": 1})
                    else:
                        self.assertEqual(result["message"], MSG_LIMIT)
                        self.assertEqual(delta, {"reservations": 0, "notifications": 0})

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_highest_priority_message_is_shown(self):
        rows = [  # Given: (수량, 픽업 날짜, 시각, 보여야 할 안내) — 제약 1 순서: 수량 → 날짜 → 휴무 → 영업시간 → 2시간 → 한도
            (11, "2026-12-09", "07:59", MSG_QUANTITY),  # 정답 데이터셋: 수량 11 + 8일째 + 07:59 → 수량 안내 하나만
            (2, "2026-12-09", "07:59", MSG_RANGE),  # 규칙으로 계산한 보강 행: 날짜가 영업시간보다 먼저
            (2, "2026-12-01", "07:59", MSG_HOURS),  # 보강 행: 영업시간이 2시간 규칙(지난 시각)보다 먼저
        ]
        with frozen_now(NOW):
            for quantity, date, time, message in rows:
                with self.subTest(quantity=quantity, date=date, time=time):
                    result, delta = self.put(quantity, date, time)  # When
                    self.assertEqual(result["message"], message)  # Then: 안내 하나만, 저장 0건
                    self.assertEqual(delta, {"reservations": 0, "notifications": 0})

    # 기능: 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 한도를 규칙대로 보여 준다 (STATUS) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_status_table_shows_daily_totals_and_limit_per_date_store_product(self):
        store_label = "본점 (08:00~20:00, 월요일 휴무)"
        rows = [  # Given: (예약 [(날짜, 시각, 수량)], 표에 나와야 할 행)
            ([("2026-12-02", "11:00", 10), ("2026-12-02", "12:00", 2)],
             [["12-02(수)", store_label, "호두 깜빠뉴", "12개", "12개", "정상"]]),
            ([("2026-12-02", "11:00", 2), ("2026-12-03", "11:00", 3)],
             [["12-02(수)", store_label, "호두 깜빠뉴", "2개", "12개", "정상"],
              ["12-03(목)", store_label, "호두 깜빠뉴", "3개", "12개", "정상"]]),
        ]
        with frozen_now(NOW):
            for bookings, expected in rows:
                with self.subTest(bookings=bookings):
                    Reservation.objects.all().delete()
                    for date, time, quantity in bookings:
                        result, _ = self.put(quantity, date, time)  # When: 화면으로 예약을 쌓는다
                        self.assertTrue(result["ok"], result["message"])
                    self.assertEqual(self.rows(), expected)  # Then: 현황 표의 글자

    # 기능: 픽업 예약 화면이 열리고 예약 폼과 「예약 현황」 표가 보인다 (SCREEN) · F-COMMON-002 · T-COMMON-002-FUNC-001
    def test_screen_opens_with_form_and_status_table(self):
        with frozen_now(NOW):
            response = self.client.get("/reservations/new/")  # When: 화면 열기
        html = response.content.decode("utf-8")
        self.assertEqual(response.status_code, 200)  # Then
        self.assertIn("예약하기", html)
        self.assertIn("예약 현황", html)
