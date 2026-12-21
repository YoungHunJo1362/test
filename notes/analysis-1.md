# 문제 1 원인 분석 — 상품 목록이 상품 수에 따라 느려진다

코드는 고치지 않았다. 근거는 `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「문제 기록」 · 직접 읽은 코드다.

## 1. 왜 느린가

### 코드를 따라간 길 (요청 주소 → 뷰 → 템플릿 → 모델)

| 단계 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `bakery/urls.py:5` → `catalog/urls.py:9` | `/products/` → `views.product_list` |
| 뷰 | `catalog/views.py:29` | `Product.objects.filter(is_active=True).order_by(...)` — `select_related` · `prefetch_related` 없음 |
| 뷰 | `catalog/views.py:30-34` | `?category=`가 있으면 `get_object_or_404(Category)` 1번 |
| 뷰 | `catalog/views.py:37` · `9-13` | 종류 필터용 `category_nav()` 1번 |
| 템플릿 | `templates/catalog/product_list.html:5` | `products\|length`가 상품 쿼리를 한 번 실행하고 결과를 캐시(이후 반복문은 같은 결과를 쓴다) |
| 템플릿 | `product_list.html:19-28` | 상품 한 줄마다 아래 표의 접근이 일어난다 |
| 모델 | `catalog/models.py:52-72` | `ingredient_names` · `stock_total` · `rating_summary`가 호출될 때마다 쿼리를 새로 낸다 |

### 상품 한 줄당 쿼리 (코드에서 읽은 값)

| 칸 | 템플릿 줄 | 코드 | 쿼리 |
|---|---|---|---|
| 종류 | `product_list.html:20` `product.category.name` | `select_related` 없어 FK를 줄마다 조회 | 1 |
| 주요 재료 | `:23` `product.ingredient_names` | `models.py:54` `self.ingredients.order_by("name")` | 1 |
| 재고 | `:24` `product.stock_total` (`with`로 1번만) | `models.py:62` `self.stocks.filter(...).aggregate(...)` | 1 |
| 별점 | `:27` `product.rating_summary`를 **두 번** 호출(`if` 조건 + 본문) | `models.py:68` `self.reviews.filter(...).aggregate(...)` | 2 |
| 합계 | | | **5** |

고정 쿼리: 상품 목록 1 + `category_nav` 1 = 2. `?category=`가 붙으면 선택한 종류 조회 1이 더해져 3.
세션은 `SESSION_ENGINE = signed_cookies`(`bakery/settings.py:31`)라 쿼리가 없다.

### 계산한 값 = 잰 값

식: 쿼리 수 = 상품 수 × 5 + 고정(종류 선택 없음 2 / 있음 3)

| 화면 | 상품 수 | 계산 | 잰 값(`measure-repro.json`) | 일치 |
|---|---|---|---|---|
| `?category=cake` | 20 | 20×5 + 3 = 103 | 103 | O |
| `?category=bread` | 120 | 120×5 + 3 = 603 | 603 | O |
| `/products/` | 600 | 600×5 + 2 = 3,002 | 3,002 | O |

세 화면이 모두 맞으므로 원인으로 본다. 시간도 같이 늘어난다(1,036.5ms ÷ 3,002 ≈ 0.35ms/쿼리).

**원인**: 상품 목록이 상품 한 줄을 그릴 때마다 종류 · 재료 · 재고 · 별점을 상품별로 따로 조회한다(N+1). 뷰가 이 값들을 한꺼번에 미리 가져오지 않는다.

## 2. 어떻게 고칠지 — 두 방법 비교

화면 값(R1~R7)은 그대로 둔다. 제약 1(페이지 나누지 않음) · 제약 2(결과 저장 금지)도 지킨다.

| | A. 미리 가져오기 + 모델 속성이 가져온 값을 쓴다 | B. 뷰에서 집계(annotate)하고 템플릿이 그 값을 쓴다 |
|---|---|---|
| 하는 일 | 뷰에 `select_related("category")` + `prefetch_related`(재료 · 재고(+매장) · 리뷰). 모델의 세 속성이 `.all()`로 읽어 파이썬에서 계산 | 뷰에서 재고 합 · 리뷰 수 · 별점 합을 `annotate` 하고, 템플릿이 모델 속성 대신 그 값을 쓴다 |
| 바꾸는 파일 | `catalog/views.py` · `catalog/models.py` (2개) | `catalog/views.py` · `templates/catalog/product_list.html` (2개) |
| 쿼리 수(예상) | 상품 수와 무관: 상품 1 + 재료 1 + 재고 1 + 리뷰 1 + 종류 필터 1 (+ 선택 종류 1) = 5~6 | 재료는 여전히 prefetch가 필요하고, 집계가 맞는지 따로 확인해야 한다 |
| 화면 값 위험 | 낮다. 계산식(`ROUND_HALF_UP` 등)을 그대로 옮긴다 | 높다. 재고 · 리뷰를 한 쿼리에서 함께 join 해 합하면 행이 곱해져 값이 틀어진다(서브쿼리 필요). R3 「외 N개」 · R5 반올림을 뷰나 템플릿에 다시 써야 한다 |
| 규칙이 한 곳에 있나 | 예. R3 · R4 · R5 계산이 모델에 그대로 있다 | 아니오. 모델 속성(상세 화면용)과 뷰 계산 두 곳에 R5가 있게 된다 |

**추천: A.** 파일 수는 같지만(2개) 값이 틀어질 위험이 작고, 규칙 계산이 한 곳에 남는다.

A에서 지켜야 할 것(구현 단계의 주의):
- `models.py`의 속성은 `.order_by` · `.filter`를 새로 부르면 미리 가져온 값을 버리고 쿼리를 다시 낸다. `.all()`로 읽어 파이썬에서 거르고 정렬해야 한다.
- 재료 정렬: DB `order_by("name")`을 파이썬 `sorted`로 바꾼다. 한글은 코드 포인트 순서가 가나다순이라 같을 것으로 본다(「추측」 — 테스트로 확인한다).
- 숨김 리뷰(`is_hidden`) 제외 · 영업 매장(`store.is_open`)만 합산은 파이썬에서 같은 조건으로 한다. 재고는 `stocks`와 `store`를 함께 가져와야 매장 조회가 다시 N+1이 되지 않는다.
- 캐시 · 결과 저장은 쓰지 않는다(제약 2, R7). 미리 가져온 값은 요청 하나 안에서만 산다.

## 3. 영향 범위

| 바꿀 코드 | 함께 쓰는 곳 | 영향받는 화면 · 기능 |
|---|---|---|
| `catalog/views.py:29` `product_list` 쿼리셋 | `product_list.html` 전체 | 상품 목록 전체와 종류 선택 목록: 판매 중 상품만(R1), 정렬(R2) |
| `catalog/models.py:52` `Product.ingredient_names` | `product_list.html:23`만 | 목록의 주요 재료(R3) |
| `catalog/models.py:60` `Product.stock_total` | `product_list.html:24`만 | 목록의 재고 · 품절(R4) |
| `catalog/models.py:66` `Product.rating_summary` | `product_list.html:27`(2번) · **`product_detail.html:21`** | 목록의 별점(R5), **상세 화면 리뷰 제목줄의 평균 별점** |

- 함께 영향받는 화면: **상품 상세**(`/products/<slug>/`)의 리뷰 평균 별점. 상세 화면은 별점 속성만 공유한다. 재료 · 재고는 상세가 별도 쿼리(`shop_views.py:24-26`)로 직접 읽어 영향이 없다.
- 영향 없음(검색으로 확인): `reservations/`는 `Product`를 쓰지만 세 속성을 쓰지 않는다(`reservations/views.py:21`은 `select_related("category")`만). 홈(`home`)은 `category_nav()`만 쓰며 이번에 바꾸지 않는다.
- 건드리지 않을 파일: `catalog/shop_views.py` · `catalog/seeding.py` · `templates/` 전부 · `reservations/` 전부 · `bakery/diagnostics.py` · `harness/` · `docs/`.
- 지킬 기능 체크리스트(`notes/keep-1.md`)에는 예시 한 줄(재고 0이면 「품절」)만 있다. 아래가 체크리스트에 없다: **상품 상세의 평균 별점(리뷰 제목줄)** · 종류 선택 목록 · 상품명 링크(R6). 테스트로 지켜야 한다.

## 4. 사람이 정할 것

- 방법 A로 갈지(추천), B로 갈지.
- 상품 상세의 평균 별점을 지킬 기능에 넣을지(추천: 넣는다 — 이번 수정으로 값이 달라질 수 있는 유일한 다른 화면).
