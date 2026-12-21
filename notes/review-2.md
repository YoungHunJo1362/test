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

---

# 두 번째 리뷰 (code-review · baseline-2 ~ fixed-2)

**결론: Spec · Standards 모두 문제 없음 — 필수 수정 없음.** 코드를 읽고 한 리뷰이며 테스트는 돌리지 않았다(테스트 결과는 위 review-diff 절의 검사 출력).

## 필수 수정
없음

## 참고
- Spec: P2 · P3 — 목록(`catalog/templatetags/member.py:14-17`) · 상세(`catalog/shop_views.py:17`) · 장바구니(`catalog/shop_views.py:63`) · 주문(`catalog/shop_views.py:82`)이 모두 `catalog/pricing.py`의 `member_price`를 부른다. 변경 전 장바구니(`Decimal` 반올림 3,920원)와 주문(`0.9` 곱하기)의 불일치가 사라졌다.
- Spec: P4 — 배너가 `{{ member_discount_rate }}%`를 쓴다(`templates/partials/header_extra.html:11`). 값은 `catalog/context_processors.py:13`의 `pricing.discount_rate`라서 실제 할인율과 어긋나지 않는다.
- 제약: 설정 `MEMBER_DISCOUNT_RATES`는 `catalog/pricing.py:8`에서만 읽는다(제약 1). 뷰와 템플릿에서 `0.9` · `10%` 리터럴이 사라졌다(제약 2). `bakery/settings.py`는 diff에 없다(제약 3). 배너는 숫자만 바뀌고 화면 구성은 그대로다(제약 4). 범위 밖 변경은 없다.
- 냄새(가능성만): `catalog/pricing.py:13-14`는 할인율 0이면 정가를 그대로 돌려주고 버림을 건너뛴다. P1에 필요한 분기라 문제 아니다. `catalog/shop_views.py:18`과 `catalog/context_processors.py:14`의 `tier != "basic"` 판정이 둘로 나뉜 것과 `header_extra.html:11`의 `member_tier == "gold"`는 수정 전부터 있던 것이라 이번 수정과 무관하다.
- 추측: 매핑(`notes/FEATURE_MAP.md`)의 「공용」 표시가 맞는지, 수정 파일 목록과 일치하는지는 리뷰에서 확인하지 않았다.
