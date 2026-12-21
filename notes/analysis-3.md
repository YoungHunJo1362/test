# 문제 3 원인 분석 — 받으면 안 되는 픽업 예약

문제 3 담당 서브에이전트의 보고를 메인 대화가 옮겨 적었다. 코드는 고치지 않았다. 모든 내용은 코드를 읽고 계산한 것이며 직접 실행해 확인한 것은 아니다.

## 추적 경로
`/reservations/new/` → `reservations/urls.py:8` → `views.reservation_new`(`views.py:18`) → 입력 해석(29~39줄) → 규칙 판단 `if/elif` 사슬(47~70줄) → 저장과 알림(78~84줄). 템플릿은 `templates/reservations/new.html` · `done.html` · `_status.html`.

## 결론: 원인은 둘이고 서로 독립이다
같은 파일의 같은 함수(`reservation_new`)에 있어서 `reservations/views.py` 한 파일로 둘 다 고칠 수 있다. 원인 수와 파일 수는 별개다.

### 원인 1 — 휴무 요일 비교가 요일 번호 체계를 섞는다 (`views.py:51`)
- `int(pickup_date.strftime("%w")) == setting.closed_weekday`에서 `%w`는 0=일요일 … 6=토요일이다.
- `closed_weekday`는 0=월요일 … 6=일요일이다(`models.py:14` help_text, `seeding.py:34`). 본점은 `closed_weekday=0`(월요일 휴무).
- 안내 문구는 `WEEKDAYS[setting.closed_weekday]`(`views.py:52`)로 만든다. 선택한 날이 아니라 설정값에서 요일을 가져온다.
- 결과: 월요일은 `%w`=1 ≠ 0이라 휴무 분기를 지나 「예약 완료」, 일요일은 `%w`=0 = 0이라 거절되고 문구는 `WEEKDAYS[0]`이라 「선택한 날(월요일)은 본점 휴무일입니다.」.

### 원인 2 — 하루 한도 합계가 같은 시각만 더한다 (`views.py:65-68`)
- `Reservation.objects.filter(store=store, product=product, pickup_at=pickup_at)`가 픽업 일시가 정확히 같은 예약만 더한다.
- RP6은 같은 날이면 시각이 달라도 더한다(서울 날짜 기준). 한도 12는 `DailyCapacity`(`views.py:63-64`)에서 온다.
- 결과: 11:00에 10개가 있어도 12:00 요청의 `already`는 0이다. 0+10 ≤ 12라 통과하고, 같은 날 11:00 · 12:00에 10개씩 20개가 받아진다.
- 같은 시각 몰림과 다른 날 예약을 세지 않는 경우는 우연히 규칙과 같다.

## 가설과 근거
- 가설 A(휴무 비교가 `%w`와 월=0 체계를 섞음): 월요일 통과 · 일요일 거절 · 문구 월요일 — 측정한 세 경우와 일치.
- 가설 B(합계 쿼리가 `pickup_at` 동일 조건): 11:00 10개 + 12:00 3개도 통과, 12:00 2개도 통과 — 측정한 두 경우와 일치.
- 보조: `status.py:30`은 `pickup_date.weekday()`를 쓰고 서울 날짜(`timezone.localtime`)로 묶는다. 「예약 현황」 표는 이미 규칙대로다.
- 기각: `status.py`가 원인이라는 가설. 표시 전용이고 판단에 쓰이지 않는다(`status.py:3`).

## 추천 방법
- 방법 A(추천): `views.py` 한 파일, 두 곳만 고친다. 요일은 `pickup_date.weekday()`로 비교하고, 합계는 서울 시각 기준 그날 범위(00:00 이상 ~ 다음 날 00:00 미만)로 거르고 `pickup_at=` 조건을 뺀다.
- 방법 B: 규칙 판단을 새 모듈로 뺀다. 파일이 늘고, 우선순위(제약 1)와 문구를 옮기다 어긋날 위험이 있으며 이번 원인과 무관한 구조 변경이다.
- 주의: `elif` 순서와 안내 문구를 바꾸지 않는다. 설정값(`RESERVATION_*` · 한도 · 휴무 요일)을 바꾸지 않는다. 날짜 경계는 UTC가 아니라 서울 시각이다. 일부 값에만 맞춘 분기를 넣지 않는다.

## 수정 파일 · 건드리지 않을 파일
- 수정 파일: `reservations/views.py`
- 건드리지 않을 파일: `reservations/status.py` · `models.py` · `seeding.py` · `urls.py` · `migrations/` · `bakery/settings.py` · `templates/reservations/*` · `catalog/` · `bakery/diagnostics.py` · `reservations/tests/flow.py` · `docs/` · `harness/*.py`

## 체크리스트에 없는 기능 (사람이 정할 것)
- 「예약 현황」 표(`status.py:daily_status`, 날짜 · 매장 · 상품별 합계와 한도)는 「지킬 기능」 표에도 없는 새 기능이다. ★로 더할지 정한다.
- 「다른 날의 예약은 세지 않는다」는 지금은 규칙과 같지만 수정으로 깨질 수 있어 회귀 후보다.
