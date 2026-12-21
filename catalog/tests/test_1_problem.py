"""문제 1 재현 테스트: 고치기 전에는 실패가 정상, 고친 뒤 통과(harness/CONTRACT-1.md 「재현 테스트」)."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

MAX_QUERIES = 8


def list_queries(client):
    with CaptureQueriesContext(connection) as captured:
        response = client.get("/products/")
    assert response.status_code == 200
    return len(captured.captured_queries)


class ProductListQueryCountTests(TestCase):
    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow_with_products(self):
        category = make_category("대량", "bulk", 99)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        few = list_queries(self.client)
        make_products(20, category, stores)
        many = list_queries(self.client)
        self.assertEqual(
            few, many, f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가). 증가 0이어야 한다"
        )
        self.assertLessEqual(many, MAX_QUERIES, f"상품 25개 → 쿼리 {many}개. {MAX_QUERIES}개 이하여야 한다")
