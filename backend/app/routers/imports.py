from datetime import date
import re
import time
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import DictEntry, ImportLog, User, WordItem, Wordbook
from app.schemas import (
    CandidateOut,
    ImportCommitRequest,
    ImportCommitResponse,
    ImportParseResponse,
    ImportWordbookOption,
    MemoParseRequest,
    OcrImportResponse,
)
from app.services.ocr_client import recognize_image_words
from app.services.spelling import suggest_corrections
from app.services.text_parser import parse_memo_lines

router = APIRouter(prefix="/api/imports", tags=["速录导入"])

WORD_FORMAT_RE = re.compile(r"^[a-z]+(?:['-][a-z]+)*$")
DEMO_HANDWRITTEN_TEXT = (
    "1. amibgous 模棱两可 p23\n"
    "2. accomodate 容纳（双c双m）\n"
    "3. resilient 有韧性的\n"
    "4. pragmatic 务实的\n"
    "5. scrutinze 仔细审视\n"
    "6. threshold 门槛/临界值"
)
MAX_IMAGE_BYTES = 10 * 1024 * 1024


def _load_dict_index(db: Session) -> tuple[dict[str, DictEntry], list[str]]:
    entries = db.scalars(select(DictEntry)).all()
    mapping = {e.word.lower(): e for e in entries}
    return mapping, list(mapping.keys())


def _build_candidate(word: str, user_note: str, dict_map: dict[str, DictEntry], dict_words: list[str]) -> CandidateOut:
    clean = word.strip().lower()
    hit = dict_map.get(clean)
    return CandidateOut(
        word=clean,
        user_note=user_note.strip()[:255],
        phonetic=hit.phonetic_us if hit else "",
        meaning_zh=hit.meaning_zh if hit else "",
        matched=hit is not None,
        suggestions=[] if hit else suggest_corrections(clean, dict_words, limit=3),
    )


def _write_import_log(
    db: Session,
    user: User,
    import_type: str,
    engine_name: str,
    extracted_count: int,
    matched_count: int,
    latency_ms: int,
    status_str: str,
    error_message: str = "",
) -> None:
    db.add(
        ImportLog(
            user_id=user.id,
            username=user.username,
            import_type=import_type,
            engine_name=engine_name,
            extracted_count=extracted_count,
            matched_count=matched_count,
            latency_ms=max(0, latency_ms),
            status=status_str,
            error_message=error_message[:500],
        )
    )


@router.get("/wordbooks", response_model=list[ImportWordbookOption])
def list_my_import_wordbooks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ImportWordbookOption]:
    rows = (
        db.execute(
            select(
                Wordbook.id,
                Wordbook.title,
                Wordbook.source_type,
                Wordbook.is_public,
                func.count(WordItem.id).label("word_count"),
            )
            .outerjoin(WordItem, WordItem.wordbook_id == Wordbook.id)
            .where(Wordbook.user_id == current_user.id)
            .group_by(Wordbook.id)
            .order_by(Wordbook.created_at.desc(), Wordbook.id.desc())
        )
        .all()
    )
    return [
        ImportWordbookOption(
            id=r.id,
            title=r.title,
            source_type=r.source_type,
            is_public=r.is_public,
            word_count=r.word_count,
        )
        for r in rows
    ]


@router.get("/lookup", response_model=CandidateOut)
def lookup_single_word(
    word: str = Query(..., min_length=1, max_length=64),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CandidateOut:
    _ = current_user
    dict_map, dict_words = _load_dict_index(db)
    return _build_candidate(word, "", dict_map, dict_words)


@router.post("/memo", response_model=ImportParseResponse)
def parse_memo_endpoint(
    payload: MemoParseRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ImportParseResponse:
    t0 = time.perf_counter()
    pairs = parse_memo_lines(payload.raw_text)
    dict_map, dict_words = _load_dict_index(db)
    candidates = [_build_candidate(w, note, dict_map, dict_words) for w, note in pairs]
    matched_count = sum(1 for c in candidates if c.matched)
    latency_ms = max(1, round((time.perf_counter() - t0) * 1000))

    import_type = "transcript" if payload.source_type == "transcript" else "memo"
    _write_import_log(
        db=db,
        user=current_user,
        import_type=import_type,
        engine_name="local-regex-parser",
        extracted_count=len(candidates),
        matched_count=matched_count,
        latency_ms=latency_ms,
        status_str="parsed" if candidates else "empty",
    )
    db.commit()
    return ImportParseResponse(
        candidates=candidates,
        extracted_count=len(candidates),
        matched_count=matched_count,
        latency_ms=latency_ms,
        engine_name="local-regex-parser",
    )


@router.post("/demo-sample", response_model=OcrImportResponse)
def load_demo_photo_sample(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OcrImportResponse:
    """显式模拟手写纸条演示入口：复用真实后端清洗、词典查库、编辑距离纠偏与审计日志。"""
    t0 = time.perf_counter()
    pairs = parse_memo_lines(DEMO_HANDWRITTEN_TEXT)
    dict_map, dict_words = _load_dict_index(db)
    candidates = [_build_candidate(w, note, dict_map, dict_words) for w, note in pairs]
    matched_count = sum(1 for c in candidates if c.matched)
    latency_ms = max(1, round((time.perf_counter() - t0) * 1000))

    _write_import_log(
        db=db,
        user=current_user,
        import_type="ocr",
        engine_name="demo-handwritten-sample",
        extracted_count=len(candidates),
        matched_count=matched_count,
        latency_ms=latency_ms,
        status_str="parsed",
    )
    db.commit()
    return OcrImportResponse(
        status="parsed",
        engine_name="demo-handwritten-sample",
        message="已载入模拟手写纸条样本：后端真实提取 6 词，其中 3 个疑似手写误差已标黄并计算编辑距离推荐。",
        raw_text=DEMO_HANDWRITTEN_TEXT,
        candidates=candidates,
        extracted_count=len(candidates),
        matched_count=matched_count,
        latency_ms=latency_ms,
    )


@router.post("/ocr", response_model=OcrImportResponse)
async def upload_photo_ocr(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OcrImportResponse:
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请上传 JPG/PNG/WebP 等图片文件")

    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="上传图片为空")
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="图片体积超过 10MB 限制")

    t0 = time.perf_counter()
    ocr = recognize_image_words(raw_bytes, file.content_type or "image/jpeg")

    candidates: list[CandidateOut] = []
    if ocr.ok and ocr.raw_text:
        pairs = parse_memo_lines(ocr.raw_text)
        dict_map, dict_words = _load_dict_index(db)
        candidates = [_build_candidate(w, note, dict_map, dict_words) for w, note in pairs]

    matched_count = sum(1 for c in candidates if c.matched)
    latency_ms = max(1, round((time.perf_counter() - t0) * 1000))

    _write_import_log(
        db=db,
        user=current_user,
        import_type="ocr" if ocr.ok else "image",
        engine_name=ocr.engine_name,
        extracted_count=len(candidates),
        matched_count=matched_count,
        latency_ms=latency_ms,
        status_str=ocr.status,
        error_message=ocr.error_message,
    )
    db.commit()

    return OcrImportResponse(
        status=ocr.status,
        engine_name=ocr.engine_name,
        message=ocr.error_message or (
            f"云端 OCR 识别完成，提取 {len(candidates)} 词，命中词典 {matched_count} 词。"
            if candidates
            else "图片已接收，未识别出英文单词，请在下方手动转录。"
        ),
        raw_text=ocr.raw_text,
        candidates=candidates,
        extracted_count=len(candidates),
        matched_count=matched_count,
        latency_ms=latency_ms,
    )


@router.post("/commit", response_model=ImportCommitResponse, status_code=status.HTTP_201_CREATED)
def commit_import(
    payload: ImportCommitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ImportCommitResponse:
    if not payload.candidates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请至少勾选 1 个单词后再保存")

    dict_map, _ = _load_dict_index(db)

    # 1. 校验每个提交词的合法性与未收录词确认状态
    normalized: list[tuple[str, str, str, str, bool]] = []
    seen_in_batch: set[str] = set()
    for item in payload.candidates:
        w = item.word.strip().lower()
        if not w or len(w) > 64 or not WORD_FORMAT_RE.match(w):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"单词格式不合法：{item.word}")
        if w in seen_in_batch:
            continue
        seen_in_batch.add(w)
        hit = dict_map.get(w)
        if hit is None and not item.confirmed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"存在未确认的未收录词「{w}」，请先修正、点击保留原词或取消勾选",
            )
        phonetic = (item.phonetic or "").strip() or (hit.phonetic_us if hit else "")
        meaning_zh = (item.meaning_zh or "").strip() or (hit.meaning_zh if hit else "自定义生词（可手动补充释义）")
        user_note = (item.user_note or "").strip()[:255]
        normalized.append((w, phonetic, meaning_zh, user_note, hit is not None))

    # 2. 定位或新建目标词单（严格检查归属，防越权 403）
    book: Wordbook
    created_new_book = False
    if payload.target_wordbook_id is None:
        title = (payload.new_wordbook_title or "").strip()
        if not title or len(title) > 40:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="新词单名称需要 1–40 个字符")
        dup_book = db.scalar(
            select(Wordbook.id).where(Wordbook.user_id == current_user.id, Wordbook.title == title)
        )
        if dup_book is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="词单名称已存在，请换名或保存到已有词单")

        source_desc = {
            "photo": "拍照识词入库",
            "memo": "手机备忘录解析入库",
            "manual": "手动录入词单",
        }.get(payload.source_type, "速录导入")
        book = Wordbook(
            user_id=current_user.id,
            title=title,
            source_type=payload.source_type if payload.source_type in ("photo", "memo", "manual") else "memo",
            description=source_desc,
            is_public=False,
        )
        db.add(book)
        db.flush()
        created_new_book = True
    else:
        existing_book = db.get(Wordbook, payload.target_wordbook_id)
        if existing_book is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="目标词单不存在")
        if existing_book.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权向他人词单导入生词")
        if existing_book.is_public and not payload.confirmed_public:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"《{existing_book.title}》是公开词单，确认公开展示新词后再保存",
            )
        book = existing_book

    # 3. 同词单去重，不覆盖已有单词的备注与复习进度
    existing_words = set(
        w.lower()
        for w in db.scalars(select(WordItem.word).where(WordItem.wordbook_id == book.id)).all()
    )
    today = date.today()
    added_count = 0
    skipped_count = 0
    matched_added = 0

    for w, phonetic, meaning_zh, user_note, is_matched in normalized:
        if w in existing_words:
            skipped_count += 1
            continue
        existing_words.add(w)
        db.add(
            WordItem(
                wordbook_id=book.id,
                user_id=current_user.id,
                word=w,
                phonetic=phonetic,
                meaning_zh=meaning_zh,
                user_note=user_note,
                mastery_level=0,
                wrong_count=0,
                correct_count=0,
                next_review_at=today,
            )
        )
        added_count += 1
        if is_matched:
            matched_added += 1

    if added_count == 0:
        if created_new_book:
            db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="所选词在目标词单中已全部存在，没有重复保存",
        )

    _write_import_log(
        db=db,
        user=current_user,
        import_type=payload.import_type,
        engine_name=payload.engine_name[:64] or "commit-import",
        extracted_count=len(normalized),
        matched_count=matched_added,
        latency_ms=payload.latency_ms,
        status_str="success",
    )
    db.commit()

    return ImportCommitResponse(
        wordbook_id=book.id,
        wordbook_title=book.title,
        added_count=added_count,
        skipped_count=skipped_count,
    )
