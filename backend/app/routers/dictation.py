from datetime import date
import json
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import DictationRecord, DictationSession, User, WordItem, Wordbook
from app.schemas import (
    DictationQueueOut,
    DictationRecordOut,
    DictationSessionOut,
    DictationSubmitRequest,
    DictationWordOut,
    DiffSegmentOut,
)
from app.services.spelling import compute_spelling_diff, schedule_next_review

router = APIRouter(prefix="/api/dictation", tags=["听写考场"])


def _to_dictation_word(w: WordItem) -> DictationWordOut:
    return DictationWordOut(
        id=w.id,
        wordbook_id=w.wordbook_id,
        word=w.word,
        phonetic=w.phonetic,
        meaning_zh=w.meaning_zh,
        user_note=w.user_note,
        mastery_level=w.mastery_level,
        wrong_count=w.wrong_count,
        correct_count=w.correct_count,
        next_review_at=w.next_review_at.isoformat(),
    )


def _parse_diff(raw_json: str) -> list[DiffSegmentOut]:
    try:
        arr = json.loads(raw_json or "[]")
        return [DiffSegmentOut(type=s["type"], ch=s["ch"]) for s in arr if "type" in s and "ch" in s]
    except Exception:
        return []


def _to_session_out(session: DictationSession, records: list[DictationRecord]) -> DictationSessionOut:
    return DictationSessionOut(
        id=session.id,
        wordbook_id=session.wordbook_id,
        wordbook_title=session.wordbook_title,
        mode=session.mode,
        total_count=session.total_count,
        correct_count=session.correct_count,
        accuracy=session.accuracy,
        duration_sec=session.duration_sec,
        created_at=session.created_at,
        records=[
            DictationRecordOut(
                id=r.id,
                word_item_id=r.word_item_id,
                expected_word=r.expected_word,
                user_input=r.user_input,
                is_correct=r.is_correct,
                diff=_parse_diff(r.error_diff_json),
            )
            for r in records
        ],
    )


@router.get("/queue", response_model=DictationQueueOut)
def get_dictation_queue(
    scope: str = Query(default="due", pattern=r"^(due|wrong|book|word)$"),
    book_id: int | None = Query(default=None),
    word_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DictationQueueOut:
    today = date.today()

    if scope == "word":
        if word_id is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="缺少 word_id 参数")
        item = db.get(WordItem, word_id)
        if item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="单词不存在")
        if item.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权练习他人词条")
        return DictationQueueOut(
            scope="word",
            title=f"单词复听 · {item.word}",
            wordbook_id=item.wordbook_id,
            words=[_to_dictation_word(item)],
        )

    if scope == "book":
        if book_id is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="缺少 book_id 参数")
        book = db.get(Wordbook, book_id)
        if book is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="词单不存在")
        if book.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权听写他人私有词单")
        words = (
            db.scalars(
                select(WordItem)
                .where(WordItem.wordbook_id == book.id, WordItem.user_id == current_user.id)
                .order_by(WordItem.id.asc())
            )
            .all()
        )
        return DictationQueueOut(
            scope="book",
            title=book.title,
            wordbook_id=book.id,
            words=[_to_dictation_word(w) for w in words],
        )

    if scope == "wrong":
        words = (
            db.scalars(
                select(WordItem)
                .where(WordItem.user_id == current_user.id, WordItem.wrong_count > 0)
                .order_by(WordItem.wrong_count.desc(), WordItem.id.desc())
            )
            .all()
        )
        return DictationQueueOut(
            scope="wrong",
            title="高频错词专项队列",
            wordbook_id=None,
            words=[_to_dictation_word(w) for w in words],
        )

    # Default: due words
    words = (
        db.scalars(
            select(WordItem)
            .where(WordItem.user_id == current_user.id, WordItem.next_review_at <= today)
            .order_by(WordItem.next_review_at.asc(), WordItem.wrong_count.desc(), WordItem.id.asc())
        )
        .all()
    )
    return DictationQueueOut(
        scope="due",
        title="今日到期复听队列",
        wordbook_id=None,
        words=[_to_dictation_word(w) for w in words],
    )


@router.post("/sessions", response_model=DictationSessionOut, status_code=status.HTTP_201_CREATED)
def submit_dictation_session(
    payload: DictationSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DictationSessionOut:
    """单事务完成整轮听写批改、红笔 LCS Diff 留存、历史场次归档及遗忘曲线重排。"""
    if payload.wordbook_id is not None:
        book = db.get(Wordbook, payload.wordbook_id)
        if book is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="关联词单不存在")
        if book.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权提交他人词单的听写记录")

    today = date.today()
    graded_rows: list[tuple[WordItem | None, str, str, bool, list[dict[str, str]]]] = []

    for rec in payload.records:
        word_obj: WordItem | None = None
        if rec.word_item_id is not None:
            found = db.get(WordItem, rec.word_item_id)
            if found is not None and found.user_id == current_user.id:
                word_obj = found

        expected = (word_obj.word if word_obj else rec.expected_word).strip().lower()
        if payload.mode == "typing":
            user_input = rec.user_input.strip()
            is_correct, diff_segs = compute_spelling_diff(expected, user_input)
        else:
            is_correct = bool(rec.is_correct) if rec.is_correct is not None else True
            user_input = "纸笔自检：正确" if is_correct else "纸笔自检：写错"
            diff_segs = []

        graded_rows.append((word_obj, expected, user_input, is_correct, diff_segs))

    total = len(graded_rows)
    correct = sum(1 for _, _, _, ok, _ in graded_rows if ok)
    accuracy = round(100 * correct / total) if total else 0

    session_obj = DictationSession(
        user_id=current_user.id,
        wordbook_id=payload.wordbook_id,
        wordbook_title=payload.wordbook_title.strip(),
        mode=payload.mode,
        total_count=total,
        correct_count=correct,
        accuracy=accuracy,
        duration_sec=max(1, payload.duration_sec),
    )
    db.add(session_obj)
    db.flush()

    created_records: list[DictationRecord] = []
    for word_obj, expected, user_input, is_correct, diff_segs in graded_rows:
        db_rec = DictationRecord(
            session_id=session_obj.id,
            word_item_id=word_obj.id if word_obj else None,
            expected_word=expected,
            user_input=user_input,
            is_correct=is_correct,
            error_diff_json=json.dumps(diff_segs, ensure_ascii=False),
        )
        db.add(db_rec)
        created_records.append(db_rec)

        if word_obj is not None:
            next_level, next_due = schedule_next_review(word_obj.mastery_level, is_correct, today)
            word_obj.mastery_level = next_level
            word_obj.next_review_at = next_due
            if is_correct:
                word_obj.correct_count += 1
            else:
                word_obj.wrong_count += 1

    db.commit()
    db.refresh(session_obj)
    for r in created_records:
        db.refresh(r)

    return _to_session_out(session_obj, created_records)


@router.get("/sessions/{session_id}", response_model=DictationSessionOut)
def get_dictation_session_detail(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DictationSessionOut:
    session_obj = db.get(DictationSession, session_id)
    if session_obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="听写场次不存在")
    if session_obj.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权查看他人听写记录")

    records = (
        db.scalars(
            select(DictationRecord)
            .where(DictationRecord.session_id == session_obj.id)
            .order_by(DictationRecord.id.asc())
        )
        .all()
    )
    return _to_session_out(session_obj, records)
