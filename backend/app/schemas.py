from datetime import datetime
from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_]+$")
    display_name: str = Field(..., min_length=1, max_length=40)
    password: str = Field(..., min_length=6, max_length=64)


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=32)
    password: str = Field(..., min_length=1, max_length=64)


class UserSummaryStats(BaseModel):
    wordbook_count: int
    word_count: int
    due_count: int
    wrong_count: int
    session_count: int


class UserOut(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    created_at: datetime
    stats: UserSummaryStats


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class HealthOut(BaseModel):
    status: str
    database: str
    env: str
    dict_entries: int
    users: int


class ImportWordbookOption(BaseModel):
    id: int
    title: str
    source_type: str
    is_public: bool
    word_count: int


class CandidateOut(BaseModel):
    word: str
    user_note: str = ""
    phonetic: str = ""
    meaning_zh: str = ""
    matched: bool = False
    suggestions: list[str] = Field(default_factory=list)


class MemoParseRequest(BaseModel):
    raw_text: str = Field(..., max_length=15000)
    source_type: str = Field(default="memo", pattern=r"^(memo|transcript)$")


class ImportParseResponse(BaseModel):
    candidates: list[CandidateOut]
    extracted_count: int
    matched_count: int
    latency_ms: int
    engine_name: str


class OcrImportResponse(BaseModel):
    status: str
    engine_name: str
    message: str
    raw_text: str = ""
    candidates: list[CandidateOut] = Field(default_factory=list)
    extracted_count: int = 0
    matched_count: int = 0
    latency_ms: int = 0


class CommitCandidateIn(BaseModel):
    word: str = Field(..., min_length=1, max_length=64)
    phonetic: str = Field(default="", max_length=128)
    meaning_zh: str = Field(default="", max_length=500)
    user_note: str = Field(default="", max_length=255)
    confirmed: bool = False


class ImportCommitRequest(BaseModel):
    source_type: str = Field(default="memo", pattern=r"^(photo|memo|manual)$")
    import_type: str = Field(default="memo", pattern=r"^(ocr|image|transcript|manual|memo)$")
    engine_name: str = Field(default="memo-import", max_length=64)
    latency_ms: int = Field(default=0, ge=0)
    target_wordbook_id: int | None = None
    new_wordbook_title: str = Field(default="", max_length=40)
    confirmed_public: bool = False
    candidates: list[CommitCandidateIn] = Field(default_factory=list)


class ImportCommitResponse(BaseModel):
    wordbook_id: int
    wordbook_title: str
    added_count: int
    skipped_count: int


# ===== M3: Wordbooks & Public Plaza =====
class WordbookOut(BaseModel):
    id: int
    user_id: int
    author_name: str
    title: str
    source_type: str
    description: str
    is_public: bool
    word_count: int
    created_at: datetime
    updated_at: datetime


class WordbookCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=40)
    description: str = Field(default="", max_length=255)
    source_type: str = Field(default="manual", pattern=r"^(photo|memo|manual|cloned)$")
    is_public: bool = False


class WordbookUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=40)
    description: str | None = Field(default=None, max_length=255)
    is_public: bool | None = None


class WordItemOut(BaseModel):
    id: int
    wordbook_id: int
    word: str
    phonetic: str
    meaning_zh: str
    user_note: str
    mastery_level: int
    wrong_count: int
    correct_count: int
    next_review_at: str
    created_at: datetime


class PublicWordItemOut(BaseModel):
    id: int
    word: str
    phonetic: str
    meaning_zh: str


class WordItemCreateRequest(BaseModel):
    word: str = Field(..., min_length=1, max_length=64)
    phonetic: str = Field(default="", max_length=128)
    meaning_zh: str = Field(default="", max_length=500)
    user_note: str = Field(default="", max_length=255)


class WordItemUpdateRequest(BaseModel):
    phonetic: str | None = Field(default=None, max_length=128)
    meaning_zh: str | None = Field(default=None, max_length=500)
    user_note: str | None = Field(default=None, max_length=255)


class PaginatedWordItemsOut(BaseModel):
    items: list[WordItemOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class PaginatedPublicWordbooksOut(BaseModel):
    items: list[WordbookOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class PaginatedPublicWordsOut(BaseModel):
    items: list[PublicWordItemOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class CloneWordbookResponse(BaseModel):
    wordbook_id: int
    title: str
    cloned_count: int


# ===== M4: Dictation, Dashboard & Admin Audit =====
class DictationWordOut(BaseModel):
    id: int
    wordbook_id: int
    word: str
    phonetic: str
    meaning_zh: str
    user_note: str
    mastery_level: int
    wrong_count: int
    correct_count: int
    next_review_at: str


class DictationQueueOut(BaseModel):
    scope: str
    title: str
    wordbook_id: int | None = None
    words: list[DictationWordOut]


class DictationRecordIn(BaseModel):
    word_item_id: int | None = None
    expected_word: str = Field(..., min_length=1, max_length=64)
    user_input: str = Field(default="", max_length=64)
    is_correct: bool | None = None


class DictationSubmitRequest(BaseModel):
    wordbook_id: int | None = None
    wordbook_title: str = Field(..., min_length=1, max_length=80)
    mode: str = Field(..., pattern=r"^(typing|paper)$")
    duration_sec: int = Field(default=0, ge=0)
    records: list[DictationRecordIn] = Field(..., min_length=1)


class DiffSegmentOut(BaseModel):
    type: str
    ch: str


class DictationRecordOut(BaseModel):
    id: int
    word_item_id: int | None
    expected_word: str
    user_input: str
    is_correct: bool
    diff: list[DiffSegmentOut] = Field(default_factory=list)


class DictationSessionSummaryOut(BaseModel):
    id: int
    wordbook_id: int | None
    wordbook_title: str
    mode: str
    total_count: int
    correct_count: int
    accuracy: int
    duration_sec: int
    created_at: datetime


class DictationSessionOut(DictationSessionSummaryOut):
    records: list[DictationRecordOut]


class DailyTrendPoint(BaseModel):
    date: str
    total: int
    correct: int
    accuracy: int | None


class DashboardOverviewOut(BaseModel):
    stats: UserSummaryStats
    due_words: list[DictationWordOut]
    top_wrong_words: list[DictationWordOut]
    daily_trend: list[DailyTrendPoint]
    recent_sessions: list[DictationSessionSummaryOut]


class ImportLogOut(BaseModel):
    id: int
    user_id: int
    username: str
    import_type: str
    engine_name: str
    extracted_count: int
    matched_count: int
    latency_ms: int
    status: str
    error_message: str
    created_at: datetime


class PaginatedImportLogsOut(BaseModel):
    items: list[ImportLogOut]
    total: int
    page: int
    page_size: int
    total_pages: int

