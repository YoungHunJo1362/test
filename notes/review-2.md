# 문제 2 수정 리뷰 (review-diff · 기준점 baseline-2)

**결론: 범위 통과 · 기능 통과 · 요청 통과 — 필수 수정 없음**

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 앱 파일 | 수정 파일 5개와 일치 | `catalog/pricing.py`(새) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`. 테스트 · `harness/` · seed · `bakery/` · `docs/` 그대로 |
| 기능 | 회귀 테스트 | 통과 | `[회귀 테스트] 5개 중 5개 통과` (P1 · P2 · P3 · P4 · H1) · `test_2_ids.py` 3개 중 3개 통과 |
| 요청 | 재현 테스트 | 통과 | `[재현 테스트] 3개 중 3개 통과` (C1 · G1 · G2) |
| 요청 | 하드코딩 제거 | 통과 | 앱 코드에서 `0.9` · 「10%」 글자가 사라졌고 계산은 `pricing.py` 한 곳 |
| 일반성 | 값에 맞춘 분기 | 없음 | 정수 연산만 사용, 할인율 0이면 정가 그대로(P1) |

## 참고
- 새 파일 `catalog/pricing.py`는 추적 전이라 `git diff`에 나오지 않는다. 커밋에 포함해야 한다.
- 일반 등급은 배너 자체가 보이지 않으므로 `member_discount_rate`가 0이어도 화면에 영향이 없다.
