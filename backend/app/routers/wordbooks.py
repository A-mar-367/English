from datetime import date
import math
import re
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import assert_owner_or_admin, get_current_user
from app.models import DictEntry, User, WordItem, Wordbook
from app.schemas import (
    CloneWordbookResponse,
    PaginatedPublicWordbooksOut,
    PaginatedPublicWordsOut,
    PaginatedWordItemsOut,
    PublicWordItemOut,
    WordItemCreateRequest,
    WordItemOut,
    WordItemUpdateRequest,
    WordbookCreateRequest,
    WordbookOut,
    WordbookUpdateRequest,
)

router = APIRouter(tags=["词单与公共广场"])

WORD_FORMAT_RE = re.compile(r"^[a-z]+(?:['-][a-z]+)*$")


def _to_wordbook_out(book: Wordbook, author_name: str, word_count: int) -> WordbookOut:
    return WordbookOut(
        id=book.id,
        user_id=book.user_id,
        author_name=author_name,
        title=book.title,
        source_type=book.source_type,
        description=book.description,
        is_public=book.is_public,
        word_count=word_count,
        created_at=book.created_at,
        updated_at=book.updated_at,
    )


def _to_word_item_out(w: WordItem) -> WordItemOut:
    return WordItemOut(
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
        created_at=w.created_at,
    )


def _get_owned_wordbook(db: Session, book_id: int, current_user: User) -> Wordbook:
    book = db.get(Wordbook, book_id)
    if book is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="词单不存在")
    if book.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权访问或修改他人私有词单")
    return book


# =====================================================================
# Personal Wordbooks CRUD
# =====================================================================
@router.get("/api/wordbooks", response_model=list[WordbookOut])
def list_my_wordbooks(
    q: str = Query(default="", max_length=80),
    source_type: str = Query(default="", max_length=16),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[WordbookOut]:
    stmt = (
        select(
            Wordbook,
            User.display_name.label("author_name"),
            func.count(WordItem.id).label("word_count"),
        )
        .join(User, User.id == Wordbook.user_id)
        .outerjoin(WordItem, WordItem.wordbook_id == Wordbook.id)
        .where(Wordbook.user_id == current_user.id)
        .group_by(Wordbook.id, User.display_name)
        .order_by(Wordbook.created_at.desc(), Wordbook.id.desc())
    )
    if q.strip():
        like_pat = f"%{q.strip()}%"
        stmt = stmt.where(or_(Wordbook.title.ilike(like_pat), Wordbook.description.ilike(like_pat)))
    if source_type in ("photo", "memo", "manual", "cloned"):
        stmt = stmt.where(Wordbook.source_type == source_type)

    rows = db.execute(stmt).all()
    return [_to_wordbook_out(r[0], r.author_name, r.word_count) for r in rows]


@router.post("/api/wordbooks", response_model=WordbookOut, status_code=status.HTTP_201_CREATED)
def create_wordbook(
    payload: WordbookCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WordbookOut:
    title = payload.title.strip()
    if not title:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="词单名称不能为空")
    dup = db.scalar(select(Wordbook.id).where(Wordbook.user_id == current_user.id, Wordbook.title == title))
    if dup is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="词单名称已存在，请换一个名称")

    book = Wordbook(
        user_id=current_user.id,
        title=title,
        source_type=payload.source_type,
        description=payload.description.strip(),
        is_public=payload.is_public,
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    return _to_wordbook_out(book, current_user.display_name, 0)


@router.put("/api/wordbooks/{book_id}", response_model=WordbookOut)
def update_wordbook(
    book_id: int,
    payload: WordbookUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WordbookOut:
    book = _get_owned_wordbook(db, book_id, current_user)

    if payload.title is not None:
        title = payload.title.strip()
        if not title:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="词单名称不能为空")
        dup = db.scalar(
            select(Wordbook.id).where(
                Wordbook.user_id == current_user.id,
                Wordbook.title == title,
                Wordbook.id != book.id,
            )
        )
        if dup is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="已有同名词单，请换一个名称")
        book.title = title

    if payload.description is not None:
        book.description = payload.description.strip()
    if payload.is_public is not None:
        book.is_public = payload.is_public

    db.commit()
    db.refresh(book)
    cnt = db.scalar(select(func.count(WordItem.id)).where(WordItem.wordbook_id == book.id)) or 0
    return _to_wordbook_out(book, current_user.display_name, cnt)


@router.delete("/api/wordbooks/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_wordbook(
    book_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    book = _get_owned_wordbook(db, book_id, current_user)
    db.delete(book)
    db.commit()


# =====================================================================
# Personal Word Items CRUD + Server-Side Search / Filter / Pagination
# =====================================================================
@router.get("/api/wordbooks/{book_id}/words", response_model=PaginatedWordItemsOut)
def list_wordbook_words(
    book_id: int,
    q: str = Query(default="", max_length=80),
    status_filter: str = Query(default="all", pattern=r"^(all|due|wrong|mastered)$"),
    level: int | None = Query(default=None, ge=0, le=5),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=6, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedWordItemsOut:
    _get_owned_wordbook(db, book_id, current_user)

    base_conds = [WordItem.wordbook_id == book_id, WordItem.user_id == current_user.id]
    if q.strip():
        pat = f"%{q.strip()}%"
        base_conds.append(
            or_(
                WordItem.word.ilike(pat),
                WordItem.meaning_zh.ilike(pat),
                WordItem.user_note.ilike(pat),
            )
        )
    if status_filter == "due":
        base_conds.append(WordItem.next_review_at <= date.today())
    elif status_filter == "wrong":
        base_conds.append(WordItem.wrong_count > 0)
    elif status_filter == "mastered":
        base_conds.append(WordItem.mastery_level >= 3)

    if level is not None:
        base_conds.append(WordItem.mastery_level == level)

    total = db.scalar(select(func.count(WordItem.id)).where(*base_conds)) or 0
    total_pages = max(1, math.ceil(total / page_size))
    safe_page = min(page, total_pages)
    offset = (safe_page - 1) * page_size

    rows = (
        db.scalars(
            select(WordItem)
            .where(*base_conds)
            .order_by(WordItem.created_at.desc(), WordItem.id.desc())
            .offset(offset)
            .limit(page_size)
        )
        .all()
    )
    return PaginatedWordItemsOut(
        items=[_to_word_item_out(w) for w in rows],
        total=total,
        page=safe_page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("/api/wordbooks/{book_id}/words", response_model=WordItemOut, status_code=status.HTTP_201_CREATED)
def add_word_item(
    book_id: int,
    payload: WordItemCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WordItemOut:
    book = _get_owned_wordbook(db, book_id, current_user)
    w = payload.word.strip().lower()
    if not WORD_FORMAT_RE.match(w) or len(w) > 64:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请输入单个合法英文单词（最长 64 位）")

    dup = db.scalar(select(WordItem.id).where(WordItem.wordbook_id == book.id, WordItem.word == w))
    if dup is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"词单中已存在单词「{w}」")

    hit = db.scalar(select(DictEntry).where(DictEntry.word == w))
    phonetic = payload.phonetic.strip() or (hit.phonetic_us if hit else "")
    meaning = payload.meaning_zh.strip() or (hit.meaning_zh if hit else "自定义生词（可手动补充释义）")

    item = WordItem(
        wordbook_id=book.id,
        user_id=current_user.id,
        word=w,
        phonetic=phonetic,
        meaning_zh=meaning,
        user_note=payload.user_note.strip(),
        mastery_level=0,
        wrong_count=0,
        correct_count=0,
        next_review_at=date.today(),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return _to_word_item_out(item)


@router.put("/api/wordbooks/{book_id}/words/{word_id}", response_model=WordItemOut)
def update_word_item(
    book_id: int,
    word_id: int,
    payload: WordItemUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WordItemOut:
    _get_owned_wordbook(db, book_id, current_user)
    item = db.scalar(
        select(WordItem).where(
            WordItem.id == word_id,
            WordItem.wordbook_id == book_id,
            WordItem.user_id == current_user.id,
        )
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="单词不存在")

    if payload.phonetic is not None:
        item.phonetic = payload.phonetic.strip()
    if payload.meaning_zh is not None:
        item.meaning_zh = payload.meaning_zh.strip()
    if payload.user_note is not None:
        item.user_note = payload.user_note.strip()

    db.commit()
    db.refresh(item)
    return _to_word_item_out(item)


@router.delete("/api/wordbooks/{book_id}/words/{word_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_word_item(
    book_id: int,
    word_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    _get_owned_wordbook(db, book_id, current_user)
    item = db.scalar(
        select(WordItem).where(
            WordItem.id == word_id,
            WordItem.wordbook_id == book_id,
            WordItem.user_id == current_user.id,
        )
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="单词不存在")
    db.delete(item)
    db.commit()


# =====================================================================
# Public Wordbook Plaza (Privacy-Safe Browse, Clone & Governance)
# =====================================================================
@router.get("/api/public/wordbooks", response_model=PaginatedPublicWordbooksOut)
def list_public_wordbooks(
    q: str = Query(default="", max_length=80),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=6, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedPublicWordbooksOut:
    _ = current_user
    conds = [Wordbook.is_public.is_(True)]
    if q.strip():
        pat = f"%{q.strip()}%"
        conds.append(or_(Wordbook.title.ilike(pat), Wordbook.description.ilike(pat)))

    total = db.scalar(select(func.count(Wordbook.id)).where(*conds)) or 0
    total_pages = max(1, math.ceil(total / page_size))
    safe_page = min(page, total_pages)
    offset = (safe_page - 1) * page_size

    rows = (
        db.execute(
            select(
                Wordbook,
                User.display_name.label("author_name"),
                func.count(WordItem.id).label("word_count"),
            )
            .join(User, User.id == Wordbook.user_id)
            .outerjoin(WordItem, WordItem.wordbook_id == Wordbook.id)
            .where(*conds)
            .group_by(Wordbook.id, User.display_name)
            .order_by(Wordbook.created_at.desc(), Wordbook.id.desc())
            .offset(offset)
            .limit(page_size)
        )
        .all()
    )
    return PaginatedPublicWordbooksOut(
        items=[_to_wordbook_out(r[0], r.author_name, r.word_count) for r in rows],
        total=total,
        page=safe_page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/api/public/wordbooks/{book_id}/words", response_model=PaginatedPublicWordsOut)
def preview_public_wordbook_words(
    book_id: int,
    q: str = Query(default="", max_length=80),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=6, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedPublicWordsOut:
    """公共预览接口严格剥离原作者个人备注与学习成绩。"""
    _ = current_user
    book = db.get(Wordbook, book_id)
    if book is None or not book.is_public:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="公开词单不存在或已下架")

    conds = [WordItem.wordbook_id == book.id]
    if q.strip():
        pat = f"%{q.strip()}%"
        conds.append(or_(WordItem.word.ilike(pat), WordItem.meaning_zh.ilike(pat)))

    total = db.scalar(select(func.count(WordItem.id)).where(*conds)) or 0
    total_pages = max(1, math.ceil(total / page_size))
    safe_page = min(page, total_pages)
    offset = (safe_page - 1) * page_size

    rows = (
        db.scalars(
            select(WordItem)
            .where(*conds)
            .order_by(WordItem.id.asc())
            .offset(offset)
            .limit(page_size)
        )
        .all()
    )
    return PaginatedPublicWordsOut(
        items=[PublicWordItemOut(id=w.id, word=w.word, phonetic=w.phonetic, meaning_zh=w.meaning_zh) for w in rows],
        total=total,
        page=safe_page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("/api/public/wordbooks/{book_id}/clone", response_model=CloneWordbookResponse, status_code=status.HTTP_201_CREATED)
def clone_public_wordbook(
    book_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CloneWordbookResponse:
    """克隆公开词单生成独立私有副本：显式剥离原作者个人备注并重置复习进度。"""
    src = db.get(Wordbook, book_id)
    if src is None or not src.is_public:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="公开词单不存在或已下架")

    author = db.get(User, src.user_id)
    base_title = f"{src.title[:32]}（克隆）"
    candidate_title = base_title
    seq = 2
    while db.scalar(select(Wordbook.id).where(Wordbook.user_id == current_user.id, Wordbook.title == candidate_title)) is not None:
        candidate_title = f"{src.title[:28]}（克隆{seq}）"
        seq += 1

    new_book = Wordbook(
        user_id=current_user.id,
        title=candidate_title,
        source_type="cloned",
        description=f"克隆自 {author.display_name if author else '社区分享'}（已剥离原作者个人备注）",
        is_public=False,
    )
    db.add(new_book)
    db.flush()

    src_words = db.scalars(select(WordItem).where(WordItem.wordbook_id == src.id).order_by(WordItem.id.asc())).all()
    today = date.today()
    for w in src_words:
        db.add(
            WordItem(
                wordbook_id=new_book.id,
                user_id=current_user.id,
                word=w.word,
                phonetic=w.phonetic,
                meaning_zh=w.meaning_zh,
                user_note="",  # 强制清空个人备注，防止隐私泄漏
                mastery_level=0,
                wrong_count=0,
                correct_count=0,
                next_review_at=today,
            )
        )
    db.commit()

    return CloneWordbookResponse(
        wordbook_id=new_book.id,
        title=new_book.title,
        cloned_count=len(src_words),
    )


@router.patch("/api/public/wordbooks/{book_id}/unpublish", response_model=WordbookOut)
def unpublish_public_wordbook(
    book_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WordbookOut:
    book = db.get(Wordbook, book_id)
    if book is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="词单不存在")
    assert_owner_or_admin(book.user_id, current_user)
    book.is_public = False
    db.commit()
    db.refresh(book)
    author = db.get(User, book.user_id)
    cnt = db.scalar(select(func.count(WordItem.id)).where(WordItem.wordbook_id == book.id)) or 0
    return _to_wordbook_out(book, author.display_name if author else "", cnt)
