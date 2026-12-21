"""ID 검사 공통 로직: notes/FEATURE_MAP.md(매핑)와 테스트 주석의 기능 ID · 테스트 ID를 대조한다.

규칙은 CLAUDE.md 「기능 ID · 테스트 ID」. 각 함수는 문제 목록(문자열)을 돌려주고, 비어 있으면 통과다.
테스트 칸이 비었거나 `T-` ID가 없는 행은 건너뛴다.
"""

import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAP_PATH = ROOT / "notes" / "FEATURE_MAP.md"
DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")

FEATURE_RE = re.compile(r"^F-(%s)-(\d{3})$" % "|".join(DOMAINS))
TEST_RE = re.compile(r"^T-(%s)-(\d{3})-(%s)-(\d{3})$" % ("|".join(DOMAINS), "|".join(TYPES)))
# `T-도메인-숫자…`로 시작하는 것은 테스트 ID로 읽는다(「T-ID 없음」 같은 글은 걸리지 않는다).
TEST_TOKEN_RE = re.compile(r"T-[A-Z]+-\d[\w-]*")
FEATURE_TOKEN_RE = re.compile(r"F-[A-Z]+-\d[\w-]*")
PAIR_RE = re.compile(r"(T-[A-Z]+-\d[\w-]*)\s*→\s*(test_\w+)")


class MapRow:
    def __init__(self, feature_id, tests_cell):
        self.feature_id = feature_id
        self.tests_cell = tests_cell
        self.test_tokens = TEST_TOKEN_RE.findall(tests_cell)
        self.pairs = PAIR_RE.findall(tests_cell)  # [(T-ID, 테스트 이름)]

    @property
    def domain(self):
        m = re.match(r"^F-([A-Z]+)-", self.feature_id)
        return m.group(1) if m else ""


def load_map_rows():
    """매핑의 `| F-…` 행을 읽는다. 열: 기능 ID | 기능 | 코드 | 테스트 | 검증 기준."""
    rows = []
    for line in MAP_PATH.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| F-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        tests_cell = cells[3] if len(cells) > 3 else ""
        rows.append(MapRow(cells[0], tests_cell))
    return rows


def load_test_comments():
    """모든 `*/tests/test_*.py`에서 `T-` ID가 든 주석과 그 아래 테스트 함수 이름을 읽는다.

    돌려주는 값: [(T-ID, F-ID 또는 None, 테스트 이름 또는 None, 파일 경로)]
    """
    found = []
    for path in sorted(ROOT.glob("*/tests/test_*.py")):
        lines = path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            stripped = line.strip()
            if not stripped.startswith("#"):
                continue
            t_ids = TEST_TOKEN_RE.findall(stripped)
            if not t_ids:
                continue
            f_ids = FEATURE_TOKEN_RE.findall(stripped)
            name = None
            for nxt in lines[i + 1:i + 4]:
                m = re.match(r"\s*def (test_\w+)", nxt)
                if m:
                    name = m.group(1)
                    break
            rel = path.relative_to(ROOT).as_posix()
            for t_id in t_ids:
                found.append((t_id, f_ids[0] if f_ids else None, name, rel))
    return found


def _domain_of_token(token):
    m = re.match(r"^[FT]-([A-Z]+)-", token)
    return m.group(1) if m else ""


def _rows(domains):
    return [r for r in load_map_rows() if r.domain in domains or _bad_domain(r, domains)]


def _bad_domain(row, domains):
    # 도메인이 알려진 값이 아닌 행은 형식 오류로 잡기 위해 모든 검사에 넣는다.
    return row.domain not in DOMAINS


def _comments(domains):
    return [c for c in load_test_comments() if _domain_of_token(c[0]) in domains or _domain_of_token(c[0]) not in DOMAINS]


def check_format(domains):
    problems = []
    for row in _rows(domains):
        if not FEATURE_RE.match(row.feature_id):
            problems.append(f"기능 ID 형식 오류: {row.feature_id}")
        for token in row.test_tokens:
            m = TEST_RE.match(token)
            if not m:
                problems.append(f"{row.feature_id}: 테스트 ID 형식 오류: {token}")
            elif f"F-{m.group(1)}-{m.group(2)}" != row.feature_id:
                problems.append(f"{row.feature_id}: 테스트 ID {token}의 도메인 · 기능 번호가 행의 기능 ID와 다르다")
    for t_id, _f, _name, path in _comments(domains):
        if not TEST_RE.match(t_id):
            problems.append(f"{path}: 주석의 테스트 ID 형식 오류: {t_id}")
    return problems


def check_duplicates(domains):
    problems = []
    rows = _rows(domains)
    for fid, n in Counter(r.feature_id for r in rows).items():
        if n > 1:
            problems.append(f"기능 ID 중복(매핑 {n}행): {fid}")
    map_tests = [t for r in rows for t, _name in r.pairs]
    for tid, n in Counter(map_tests).items():
        if n > 1:
            problems.append(f"테스트 ID 중복(매핑 {n}곳): {tid}")
    for tid, n in Counter(c[0] for c in _comments(domains)).items():
        if n > 1:
            problems.append(f"테스트 ID 중복(테스트 주석 {n}곳): {tid}")
    return problems


def check_consistency(domains):
    """매핑과 테스트 주석의 어긋남: 끊어진 참조 · 이름 · 기능 ID 불일치 · 매핑에 없는 주석 ID."""
    problems = []
    rows = _rows(domains)
    comments = _comments(domains)
    by_id = {}
    for t_id, f_id, name, path in comments:
        by_id.setdefault(t_id, (f_id, name, path))

    mapped = set()
    for row in rows:
        for t_id, name in row.pairs:
            mapped.add(t_id)
            if t_id not in by_id:
                problems.append(f"{row.feature_id}: 끊어진 참조 — 테스트 주석에 {t_id}가 없다")
                continue
            c_fid, c_name, c_path = by_id[t_id]
            if c_name != name:
                problems.append(f"{t_id}: 매핑의 테스트 이름 {name} ≠ 주석 아래 함수 {c_name} ({c_path})")
            if c_fid != row.feature_id:
                problems.append(f"{t_id}: 매핑의 기능 {row.feature_id} ≠ 주석의 기능 {c_fid} ({c_path})")
        # 이름 없이 ID만 적은 토큰도 참조로 본다.
        for token in row.test_tokens:
            if token not in {t for t, _n in row.pairs}:
                problems.append(f"{row.feature_id}: {token}에 `→ 테스트 이름`이 없다")
                mapped.add(token)
                if token not in by_id:
                    problems.append(f"{row.feature_id}: 끊어진 참조 — 테스트 주석에 {token}가 없다")

    for t_id, (f_id, name, path) in by_id.items():
        if t_id not in mapped:
            problems.append(f"{t_id}: 테스트 주석({path})에 있으나 매핑에 없다")
    return problems
