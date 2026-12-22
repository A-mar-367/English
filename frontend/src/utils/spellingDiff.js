/**
 * 基于 LCS 计算逐字母红笔批改 Diff（same / del / ins），
 * 与后端 app/services/spelling.py 保持完全一致。
 */
export function computeSpellingDiff(expectedRaw, actualRaw) {
  const expected = String(expectedRaw || '').trim().toLowerCase()
  const actual = String(actualRaw || '').trim().toLowerCase()
  const m = expected.length
  const n = actual.length

  const dp = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0))
  for (let i = m - 1; i >= 0; i -= 1) {
    for (let j = n - 1; j >= 0; j -= 1) {
      if (expected[i] === actual[j]) {
        dp[i][j] = dp[i + 1][j + 1] + 1
      } else {
        dp[i][j] = Math.max(dp[i + 1][j], dp[i][j + 1])
      }
    }
  }

  const segments = []
  let i = 0
  let j = 0
  while (i < m && j < n) {
    if (expected[i] === actual[j]) {
      segments.push({ type: 'same', ch: expected[i] })
      i += 1
      j += 1
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      segments.push({ type: 'ins', ch: expected[i] })
      i += 1
    } else {
      segments.push({ type: 'del', ch: actual[j] })
      j += 1
    }
  }
  while (i < m) {
    segments.push({ type: 'ins', ch: expected[i] })
    i += 1
  }
  while (j < n) {
    segments.push({ type: 'del', ch: actual[j] })
    j += 1
  }

  return {
    isCorrect: expected === actual,
    segments
  }
}
