"""문제 3 ID 검사: PICKUP 영역의 기능 ID · 테스트 ID가 매핑과 맞는지 본다."""

from django.test import SimpleTestCase

from catalog.tests import ids

DOMAINS = ("PICKUP",)


class IdChecks(SimpleTestCase):
    def test_id_format(self):
        self.assertEqual(ids.check_format(DOMAINS), [])

    def test_id_no_duplicates(self):
        self.assertEqual(ids.check_duplicates(DOMAINS), [])

    def test_map_matches_test_comments(self):
        self.assertEqual(ids.check_consistency(DOMAINS), [])
