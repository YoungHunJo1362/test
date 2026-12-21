"""문제 2 회귀 테스트: 고치기 전후 모두 통과해야 하는 회원가의 기능(harness/CONTRACT-2.md 「지킬 기능」).

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 화면은 제공 도구 screen_prices가 읽은 글자만 확인한다.
장바구니 단가가 규칙과 다른 문제(C1)는 test_2_problem.py가 맡는다. 그래서 4,350원 골드 데이터는 장바구니 단가를 보지 않는다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier

BANNER_GOLD_10 = "골드 회원 10% 할인"


class MemberPriceFeatureTests(TestCase):
    def setUp(self):
        self.category = make_category("식빵", "bread", 1)

    def product(self, price, slug):
        return make_product(f"빵 {slug}", self.category, price=price, slug=slug)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        # Given: 정답 데이터셋 한 줄 = 한 행 (등급 · 정가 · 수량 · 화면에서 확인할 칸 → 정답)
        rows = [
            ("basic", 4350, 1, {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원", "banner": ""}),
            ("gold", 4350, 1, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            ("basic", 2995, 3, {"list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "cart_line": "8,985원",
                                "order_unit": "2,995원", "order_total": "8,985원", "banner": ""}),
        ]
        for index, (tier, price, quantity, expected) in enumerate(rows):
            with self.subTest(tier=tier, price=price, quantity=quantity):
                product = self.product(price, f"p1-{index}")
                # When: 제공 도구로 목록 · 상세 · 장바구니 · 주문 화면을 연다
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)
                # Then: 화면에 보이는 금액 · 문구를 확인한다
                for key, value in expected.items():
                    self.assertEqual(seen[key], value, f"{tier} 정가 {price}원 {quantity}개: {key} 화면 {seen[key]!r} (규칙: {value!r})")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        # Given: 정답 데이터셋 한 줄 = 한 행. 4,350 × 90 ÷ 100 = 3,915 → 3,910 / 5,000 × 90 ÷ 100 = 4,500 / 2,990 × 90 ÷ 100 = 2,691 → 2,690(규칙의 예시)
        rows = [
            (4350, "3,910원", ("list", "detail", "order_unit")),  # 장바구니 단가는 C1(재현)이 맡는다
            (5000, "4,500원", ("list", "detail", "cart_unit", "order_unit")),
            (2990, "2,690원", ("list", "detail", "cart_unit", "order_unit")),
        ]
        for price, expected, screens in rows:
            with self.subTest(price=price):
                product = self.product(price, f"p2-{price}")
                # When
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")
                # Then
                for key in screens:
                    self.assertEqual(seen[key], expected, f"골드 정가 {price}원: {key} 화면 {seen[key]!r} (규칙: {expected!r})")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_amount_and_total(self):
        # Given: 골드, 정가 4,350원(회원가 3,910원) 2개
        with self.subTest(case="3,910원 2개"):
            product = self.product(4350, "p3-a")
            # When
            seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")
            # Then: 줄 금액 3,910 × 2 = 7,820원, 주문 금액도 7,820원
            self.assertEqual(seen["order_total"], "7,820원")

        # Given: 골드, 3,910원 2개 + 4,500원 1개를 한 장바구니에 담는다
        with self.subTest(case="3,910원 2개 + 4,500원 1개"):
            first = self.product(4350, "p3-b1")
            second = self.product(5000, "p3-b2")
            set_tier(self.client, "gold")
            self.client.post("/cart/clear/")
            self.client.post(f"/cart/add/{first.slug}/", {"quantity": 2})
            self.client.post(f"/cart/add/{second.slug}/", {"quantity": 1})
            # When: 주문한다
            page = self.client.post("/order/", follow=True).content.decode("utf-8")
            lines = {row["slug"]: row for row in _rows(page, "data-line")}
            # Then: 줄 금액 7,820원 · 4,500원, 주문 금액 7,820 + 4,500 = 12,320원
            self.assertEqual(lines[first.slug]["line_total"], "7,820원")
            self.assertEqual(lines[second.slug]["line_total"], "4,500원")
            self.assertEqual(_text(page, "order-total"), "12,320원")

        # Given: 장바구니 쪽 계산도 지킨다 — 골드, 정가 5,000원(회원가 4,500원) 2개
        with self.subTest(case="장바구니 4,500원 2개"):
            product = self.product(5000, "p3-c")
            # When
            seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")
            # Then: 줄 금액 4,500 × 2 = 9,000원, 합계 9,000원, 주문 금액 9,000원
            self.assertEqual(seen["cart_line"], "9,000원")
            self.assertEqual(seen["cart_total"], "9,000원")
            self.assertEqual(seen["order_total"], "9,000원")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_applied_rate(self):
        # Given: 할인율 10%인 골드 등급 + 상품 하나
        product = self.product(4350, "p4-a")
        with self.subTest(screen="흐름(상세)"):
            # When
            seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")
            # Then: 「골드 회원 10% 할인」
            self.assertEqual(seen["banner"], BANNER_GOLD_10)
        # 배너는 헤더에 있어 화면마다 같은 문구여야 한다(헤더를 쓰는 화면 모두)
        for url in ["/", "/products/", f"/products/{product.slug}/", "/cart/", "/reservations/new/"]:
            with self.subTest(screen=url):
                page = self.client.get(url).content.decode("utf-8")
                self.assertEqual(_text(page, "member-banner"), BANNER_GOLD_10)
        with self.subTest(screen="주문 완료"):
            self.client.post(f"/cart/add/{product.slug}/", {"quantity": 1})
            page = self.client.post("/order/", follow=True).content.decode("utf-8")
            self.assertEqual(_text(page, "member-banner"), BANNER_GOLD_10)


class MemberTierKeptTests(TestCase):
    # 기능: 헤더에서 회원 등급을 고르면 다른 화면으로 가도 그 등급이 유지된다 (H1) · F-COMMON-001 · T-COMMON-001-FUNC-001
    def test_h1_header_tier_choice_persists_across_screens(self):
        # Given: 정가 4,350원 상품
        product = make_product("호두 깜빠뉴", make_category("식빵", "bread", 1), price=4350, slug="h1-a")
        url = f"/products/{product.slug}/"
        # When: 헤더에서 골드를 고른 뒤 상세를 연다
        set_tier(self.client, "gold")
        gold_page = self.client.get(url).content.decode("utf-8")
        # Then: 골드 회원가 3,910원
        self.assertEqual(_text(gold_page, "member-price"), "3,910원")
        # When: 이어서 일반으로 다시 고르고 같은 상세를 연다
        set_tier(self.client, "basic")
        basic_page = self.client.get(url).content.decode("utf-8")
        # Then: 정가 4,350원(회원가 칸 없음)
        self.assertEqual(_text(basic_page, "list-price"), "4,350원")
        self.assertEqual(_text(basic_page, "member-price"), "")
