"""문제 1 회귀 테스트: 고치기 전후 모두 통과해야 하는 상품 목록의 기능(harness/CONTRACT-1.md 「지킬 기능」).

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 화면은 read_rows로 읽은 글자만 확인한다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


def list_rows(client, url="/products/"):
    return read_rows(client.get(url).content)


def detail_rating(client, slug):
    html = client.get(f"/products/{slug}/").content.decode("utf-8")
    return " ".join(DETAIL_RATING.search(html).group(1).split())


class ProductListFeatureTests(TestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_are_listed(self):
        cake = make_category("케이크", "cake", 1)
        for i in range(5):
            make_product(f"판매 {i}", cake)
        make_product("판매 중지 상품", cake, is_active=False)
        rows = list_rows(self.client)
        self.assertEqual(len(rows), 5, f"판매 중 5개 + 중지 1개 → 목록 {len(rows)}줄(5줄이어야 함)")
        self.assertNotIn("판매 중지 상품", names(rows))

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_ordered_by_category_then_name(self):
        bread = make_category("식빵", "bread", 2)
        cake = make_category("케이크", "cake", 1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        self.assertEqual(names(list_rows(self.client)), ["녹차 롤", "호두 롤", "우유 식빵"])

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_shown_in_full(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료 셋", cake, ingredients=["밀가루", "버터", "달걀"])
        self.assertEqual(by_name(list_rows(self.client))["재료 셋"]["ingredients"], "달걀, 밀가루, 버터")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_shows_three_and_one_more(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료 넷", cake, ingredients=["밀가루", "버터", "달걀", "설탕"])
        self.assertEqual(by_name(list_rows(self.client))["재료 넷"]["ingredients"], "달걀, 밀가루, 버터 외 1개")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_by_name_not_insertion_order(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료 다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        self.assertEqual(by_name(list_rows(self.client))["재료 다섯"]["ingredients"], "달걀, 밀가루, 버터 외 2개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_sums_only_open_stores_even_with_reviews(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam, closed = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        make_product("재고 합산", cake, stocks=[(main, 3), (gangnam, 4), (closed, 10)], reviews=[5, 4, 3])
        self.assertEqual(by_name(list_rows(self.client))["재고 합산"]["stock"], "7개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_only_closed_store_stock_is_soldout(self):
        cake = make_category("케이크", "cake", 1)
        closed = make_store("수원점", is_open=False)
        make_product("휴업 재고만", cake, stocks=[(closed, 5)])
        self.assertEqual(by_name(list_rows(self.client))["휴업 재고만"]["stock"], "품절")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_one_in_stock_is_shown_as_one_not_soldout(self):
        cake = make_category("케이크", "cake", 1)
        main = make_store("본점")
        make_product("재고 하나", cake, stocks=[(main, 1)])
        make_product("재고 없음", cake, stocks=[(main, 0)])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재고 하나"]["stock"], "1개")
        self.assertEqual(rows["재고 없음"]["stock"], "품절")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_average_excludes_hidden_and_rounds_half_up(self):
        cake = make_category("케이크", "cake", 1)
        make_product("별점 반올림", cake, reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(by_name(list_rows(self.client))["별점 반올림"]["rating"], "4.3 (4)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_average_just_below_half_is_not_rounded_up(self):
        cake = make_category("케이크", "cake", 1)
        make_product("별점 4.2", cake, reviews=[4, 4, 4, 4, 5])
        self.assertEqual(by_name(list_rows(self.client))["별점 4.2"]["rating"], "4.2 (5)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review_and_no_visible_review(self):
        cake = make_category("케이크", "cake", 1)
        make_product("리뷰 하나", cake, reviews=[5])
        make_product("리뷰 없음", cake)
        make_product("숨김만", cake, reviews=[(2, True)])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["리뷰 하나"]["rating"], "5.0 (1)")
        self.assertEqual(rows["리뷰 없음"]["rating"], "리뷰 없음")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail_page(self):
        cake = make_category("케이크", "cake", 1)
        make_product("링크 상품", cake, slug="cake-001")
        row = by_name(list_rows(self.client))["링크 상품"]
        self.assertEqual(row["href"], "/products/cake-001/")
        detail = self.client.get(row["href"])
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "링크 상품")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_shows_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("재고 변경", cake, stocks=[(main, 3), (gangnam, 4)])
        self.assertEqual(by_name(list_rows(self.client))["재고 변경"]["stock"], "7개")
        Stock.objects.filter(product=product, store=main).update(quantity=8)
        self.assertEqual(by_name(list_rows(self.client))["재고 변경"]["stock"], "12개")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_new_review_shows_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("리뷰 변경", cake, reviews=[5])
        self.assertEqual(by_name(list_rows(self.client))["리뷰 변경"]["rating"], "5.0 (1)")
        Review.objects.create(product=product, rating=3)
        self.assertEqual(by_name(list_rows(self.client))["리뷰 변경"]["rating"], "4.0 (2)")

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_matches_list_rule(self):
        cake = make_category("케이크", "cake", 1)
        rated = make_product("상세 별점", cake, reviews=[4, 4, 5, 4, (1, True)])
        unrated = make_product("상세 리뷰 없음", cake)
        self.assertEqual(detail_rating(self.client, rated.slug), "4.3 (4)")
        self.assertEqual(detail_rating(self.client, unrated.slug), "리뷰 없음")

    # 종류를 고르면 그 종류의 판매 중인 상품만 같은 순서로 보인다
    def test_r9_category_filter_shows_only_that_category(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        make_product("중지 롤", cake, is_active=False)
        make_product("우유 식빵", bread)
        self.assertEqual(names(list_rows(self.client, "/products/?category=cake")), ["녹차 롤", "호두 롤"])
