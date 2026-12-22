import re

LEADING_PREFIX_RE = re.compile(r"^(?:\(?\d+[.)）、:：\s]+|[-*•]\s+)\s*")
PAGE_TOKEN_RE = re.compile(r"\bpp?\.?\s*\d+", re.IGNORECASE)
CJK_SINGLE_LETTER_RE = re.compile(r"(?<=[\u3400-\u9fff])[a-z](?=[^a-z'-]|$)", re.IGNORECASE)
ENGLISH_WORD_RE = re.compile(r"[a-z]+(?:['-][a-z]+)*", re.IGNORECASE)
TRIM_NOTE_RE = re.compile(r"^[\s:：,，/—\-]+|[\s,，/]+$")


def parse_memo_lines(raw_text: str) -> list[tuple[str, str]]:
    """
    清洗杂乱备忘录或图片转录文本：
    - 忽略行首序号、页码 p/pp 和中文语境里的单字母（如“双c双m”“阅读A篇p23”）
    - 单行仅 1 个英文单词时，把该行其余中文/页码保留为个人语境备注
    - 多词行拆分分词，不把整行文字复制给每个词
    - 按出现顺序去重，重复词保留首条非空备注
    """
    found: dict[str, str] = {}
    for raw_line in (raw_text or "").splitlines():
        line = LEADING_PREFIX_RE.sub("", raw_line.strip())
        if not line:
            continue
        cleaned_for_tokens = PAGE_TOKEN_RE.sub(" ", line)
        cleaned_for_tokens = CJK_SINGLE_LETTER_RE.sub(" ", cleaned_for_tokens)
        tokens = [t for t in ENGLISH_WORD_RE.findall(cleaned_for_tokens) if len(t) <= 64]
        if not tokens:
            continue

        for token in tokens:
            word = token.lower()
            note = ""
            if len(tokens) == 1:
                # 只移除匹配到的英文单词本身，保留其余中文释义和页码 p23
                remainder = re.sub(re.escape(token), "", line, count=1, flags=re.IGNORECASE)
                note = TRIM_NOTE_RE.sub("", remainder).strip()[:255]
            if word not in found or (note and not found[word]):
                found[word] = note

    return list(found.items())
