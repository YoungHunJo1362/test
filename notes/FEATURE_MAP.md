# 기능–코드–테스트 매핑

한 행 = 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호. 규칙은 `CLAUDE.md`의 「기능 ID · 테스트 ID」 · 「공통 규칙」(테스트 선별 · 매핑 유지)을 따른다.

- 쓰는 법: 바뀐 파일을 코드 칸에서 찾아 그 행의 테스트만 먼저 돌린다. 코드 칸에 없거나 아래 「공용 파일」이면 전부 돌린다. 끝은 늘 `check.py all`.
- 문제 2 · 3의 기능 행과 테스트 ID는 3단계에서 메인 대화가 두 담당의 보고를 받아 한 번에 적는다. 테스트 칸이 빈 행은 ID 검사가 건너뛴다.
- 문제 1 테스트는 `baseline-1`에 고정돼 있어 ID 주석이 없다. 테스트 칸에 이름만 적고 「T-ID 없음」으로 표시한다(ID 검사는 `T-` ID가 있는 행만 본다).
- 테스트 칸 형식: `T-ID → test_이름` (여럿이면 `<br>`로 나눈다).

## 문제 1 — 상품 목록 (테스트: `catalog/tests/test_1_features.py` · `test_1_problem.py`)

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list · templates/catalog/product_list.html | T-ID 없음(baseline-1 전 테스트) → test_r1_only_active_products_are_listed | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list · templates/catalog/product_list.html | T-ID 없음(baseline-1 전 테스트) → test_r2_ordered_by_category_then_name | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names · templates/catalog/product_list.html | T-ID 없음(baseline-1 전 테스트) → test_r3_three_ingredients_shown_in_full<br>test_r3_four_ingredients_shows_three_and_one_more<br>test_r3_ingredients_sorted_by_name_not_insertion_order | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total · templates/catalog/product_list.html | T-ID 없음(baseline-1 전 테스트) → test_r4_sums_only_open_stores_even_with_reviews<br>test_r4_only_closed_store_stock_is_soldout<br>test_r4_one_in_stock_is_shown_as_one_not_soldout | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/models.py:Product.rating_summary · templates/catalog/product_list.html | T-ID 없음(baseline-1 전 테스트) → test_r5_average_excludes_hidden_and_rounds_half_up<br>test_r5_average_just_below_half_is_not_rounded_up<br>test_r5_single_review_and_no_visible_review | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | catalog/views.py:product_list · templates/catalog/product_list.html | T-ID 없음(baseline-1 전 테스트) → test_r6_name_links_to_detail_page | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list · catalog/models.py:Product.stock_total · Product.rating_summary | T-ID 없음(baseline-1 전 테스트) → test_r7_stock_change_shows_on_next_request<br>test_r7_new_review_shows_on_next_request | R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | catalog/models.py:Product.rating_summary · templates/catalog/product_detail.html | T-ID 없음(baseline-1 전 테스트) → test_r8_detail_rating_matches_list_rule | R8 |
| F-CATALOG-009 | 종류를 고르면 그 종류의 판매 중인 상품만 같은 순서로 보인다 | catalog/views.py:product_list · templates/catalog/product_list.html | T-ID 없음(baseline-1 전 테스트) → test_r9_category_filter_shows_only_that_category | R9 |
| F-CATALOG-010 | 목록을 여는 쿼리 수가 상품 수와 무관하다 (재현) | catalog/views.py:product_list · catalog/models.py:Product.ingredient_names · Product.stock_total · Product.rating_summary | T-ID 없음(baseline-1 전 테스트) → test_g1_query_count_does_not_grow_with_products | G1 |

## 공용 파일 — 모든 화면이 실행한다. 바뀌면 테스트를 전부 돌린다(「공용」)

| 파일 | 표시 | 비고 |
|---|---|---|
| templates/base.html | 공용 | 모든 화면의 뼈대 |
| templates/partials/header_extra.html | 공용 | 헤더(배너 등) |
| templates/partials/nav_extra.html | 공용 | 메뉴 |
| catalog/context_processors.py:member | 공용 | 모든 템플릿에 회원 정보를 준다 |

별도 기능 행(F-COMMON-…)은 문제 2 · 3 분석 때 채운다.

## 문제 2 — 골드 회원가 (2단계 분석에서 기능 · 코드를 적었다. 테스트 칸은 3단계에 채운다)

코드 칸의 `catalog/pricing.py`는 추천 방법 A로 고친 뒤에 생기는 새 파일이다(지금은 없다). 방법이 정해지면 고쳐 적는다.

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · cart_view · order_create · catalog/pricing.py(새 파일) | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price_everywhere | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · cart_view · order_create · catalog/pricing.py(새 파일) | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view · order_create · templates/catalog/cart.html · templates/catalog/order_complete.html | T-PRICING-003-FUNC-001 → test_p3_line_amount_and_total | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | templates/partials/header_extra.html(공용) · catalog/context_processors.py:member(공용) | T-PRICING-004-FUNC-001 → test_p4_banner_rate_matches_applied_rate | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 (재현) | catalog/shop_views.py:cart_view · product_detail | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_price | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (재현) | catalog/shop_views.py · catalog/templatetags/member.py · catalog/context_processors.py(공용) · templates/partials/header_extra.html(공용) · catalog/pricing.py(새 파일) | T-PRICING-006-REG-001 → test_g1_discount_setting_change_reaches_all_screens | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고 화면 코드에 숫자를 적지 않는다 (재현) | catalog/shop_views.py · catalog/templatetags/member.py · templates/partials/header_extra.html(공용) · catalog/pricing.py(새 파일) | T-PRICING-007-REG-001 → test_g2_rate_read_from_setting_once_without_hardcoding | G2 |

## 문제 3 — 픽업 예약 (2단계 분석에서 기능 · 코드를 적었다. 테스트 칸은 3단계에 채운다)

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new · reservations/models.py:Reservation · Notification | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saves_one_reservation_and_one_notification | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_business_hours_until_30min_before_close | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_pickup_at_least_two_hours_from_now | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten_only | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new · reservations/models.py:DailyCapacity | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit_shows_remaining_and_rejects | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어겨도 안내는 우선순위가 가장 높은 하나만 보인다 | reservations/views.py:reservation_new | T-PICKUP-007-FUNC-001 → test_prio_only_highest_priority_message_is_shown | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (재현) | reservations/views.py:reservation_new · reservations/models.py:PickupSetting.closed_weekday | T-PICKUP-008-REG-001 → test_c1_closed_weekday_monday_is_rejected<br>T-PICKUP-008-REG-002 → test_c1_non_closed_weekday_sunday_is_accepted | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 (재현) | reservations/views.py:reservation_new | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_other_times_same_day_rejects_over<br>T-PICKUP-009-REG-002 → test_c2_daily_limit_counts_other_times_same_day_accepts_exact_fill | C2 |

## 새 기능 행 — 「지킬 기능」 표에 없던 기능 (2단계 분석에서 찾아 더했다)

「지킬 기능」 · 「재현 테스트」 표에는 없고 코드와 화면에만 있는 기능이다. 검증 기준 표에는 3단계에 새 번호로 더한다. 테스트 칸은 3단계에 채운다.

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 |
|---|---|---|---|---|
| F-PICKUP-010 | 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 한도를 규칙대로 보여 준다 (★ — 문제 3 「영향 범위」 표에 있고, 하루 한도 합계를 고쳐도 표가 같은 규칙인지 지킨다) | reservations/status.py:daily_status · templates/reservations/_status.html | T-PICKUP-010-FUNC-001 → test_status_table_shows_daily_totals_and_limit_per_date_store_product | STATUS |
| F-COMMON-001 | 헤더에서 회원 등급을 고르면 모든 화면에서 그 등급이 유지된다 | catalog/shop_views.py:set_tier · templates/partials/header_extra.html(공용) · catalog/context_processors.py:member(공용) | T-COMMON-001-FUNC-001 → test_h1_header_tier_choice_persists_across_screens | H1 |
| F-COMMON-002 | 픽업 예약 화면이 열리고 예약 폼과 현황 표가 보인다 | reservations/views.py:reservation_new · templates/reservations/new.html | T-COMMON-002-FUNC-001 → test_screen_opens_with_form_and_status_table | SCREEN |

메뉴(`templates/partials/nav_extra.html`)는 행을 만들지 않고 위 「공용 파일」 표로 다룬다.

## 결정 기록

- 문제 2 수정 방법: **A** (새 `catalog/pricing.py`, 파일 5개) — 사람이 정했다.
- 새 기능 행 F-PICKUP-010 · F-COMMON-001 · F-COMMON-002 — Claude 추천을 받아 더했다.
