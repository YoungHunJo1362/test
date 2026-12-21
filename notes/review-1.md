# 문제 1 코드 리뷰 (기준: baseline-1)

결론: 필수 수정 없음.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 수정 파일 | 통과 | `[범위] 통과 — baseline-1 뒤 수정 파일 2개 중 2개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 기능 | 회귀 · 화면 | 통과 | `[회귀 테스트] 9개 중 9개 통과` · `[화면] 표 해시 4곳 중 4곳 같음` |
| 요청 | 쿼리 수 | 통과 | `[재현 테스트] 1개 중 1개 통과` · 전체 쿼리 3,002 → 5 |
| 일반성 | 테스트 값 맞춤 | 없음 | `catalog/models.py` 세 속성은 `.all()` 후 파이썬 계산, `catalog/views.py`는 `select_related` · `prefetch_related`만 추가 |

## 참고
- `ingredient_names` · `stock_total` · `rating_summary`(`catalog/models.py`)는 `.all()`을 쓴다. 새 화면에서 부르면 그 뷰에 prefetch가 필요하다. 지금은 상품 목록(prefetch함)과 상품 상세(`rating_summary`, 상품 1개)뿐이다.
- `--label after` 측정을 커밋 전(`baseline-1-dirty`)에 했다. 비교는 유효하다. 커밋 뒤 after만 다시 재면 기록이 깔끔하다.
- 뮤테이션 `extra-query-per-row`를 놓쳤다(G1 테스트 보강 필요). 베이스라인 뒤에는 테스트를 고치지 않으므로 참여자가 판단한다.
