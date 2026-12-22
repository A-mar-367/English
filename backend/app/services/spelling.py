from datetime import date, timedelta

REVIEW_INTERVALS_DAYS = [0, 1, 3, 7, 14, 30]


def levenshtein(a: str, b: str) -> int:
    """计算两个单词之间的 Levenshtein 编辑距离。"""
    m, n = len(a), len(b)
    if m == 0:
        return n
    if n == 0:
        return m
    prev = list(range(n + 1))
    curr = [0] * (n + 1)
    for i in range(1, m + 1):
        curr[0] = i
        ch_a = a[i - 1]
        for j in range(1, n + 1):
            cost = 0 if ch_a == b[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev, curr = curr, prev
    return prev[n]


def suggest_corrections(raw_word: str, dict_words: list[str], limit: int = 3) -> list[str]:
    """根据编辑距离从词典中推荐最接近的候选拼写。"""
    clean = raw_word.strip().lower()
    if not clean:
        return []
    threshold = max(2, len(clean) // 2)
    scored: list[tuple[int, str]] = []
    for candidate in dict_words:
        if abs(len(candidate) - len(clean)) > threshold:
            continue
        dist = levenshtein(clean, candidate)
        if 0 < dist <= threshold:
            scored.append((dist, candidate))
    scored.sort(key=lambda pair: (pair[0], pair[1]))
    return [word for _, word in scored[:limit]]


def compute_spelling_diff(expected_raw: str, actual_raw: str) -> tuple[bool, list[dict[str, str]]]:
    """基于 LCS 计算逐字母红笔批改 Diff（same / del / ins）。"""
    expected = expected_raw.strip().lower()
    actual = actual_raw.strip().lower()
    m, n = len(expected), len(actual)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            if expected[i] == actual[j]:
                dp[i][j] = dp[i + 1][j + 1] + 1
            else:
                dp[i][j] = max(dp[i + 1][j], dp[i][j + 1])

    segments: list[dict[str, str]] = []
    i = j = 0
    while i < m and j < n:
        if expected[i] == actual[j]:
            segments.append({"type": "same", "ch": expected[i]})
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            segments.append({"type": "ins", "ch": expected[i]})
            i += 1
        else:
            segments.append({"type": "del", "ch": actual[j]})
            j += 1
    while i < m:
        segments.append({"type": "ins", "ch": expected[i]})
        i += 1
    while j < n:
        segments.append({"type": "del", "ch": actual[j]})
        j += 1
    return expected == actual, segments


def schedule_next_review(mastery_level: int, is_correct: bool, today: date | None = None) -> tuple[int, date]:
    """根据答对/答错更新掌握度等级与下次复听日期。"""
    base_day = today or date.today()
    if is_correct:
        next_level = min(5, max(0, mastery_level) + 1)
        return next_level, base_day + timedelta(days=REVIEW_INTERVALS_DAYS[next_level])
    return 0, base_day
