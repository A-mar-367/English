from datetime import date, datetime, timedelta
import math
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import ImportLog, User, WordItem, Wordbook
from app.schemas import ImportLogOut, PaginatedImportLogsOut, WordbookOut

router = APIRouter(prefix="/api/admin", tags=["管理员运维"])


@router.get("/import-logs", response_model=PaginatedImportLogsOut)
def list_import_logs(
    status_filter: str = Query(default="", max_length=24),
    import_type: str = Query(default="", max_length=24),
    date_str: str = Query(default="", max_length=16),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PaginatedImportLogsOut:
    conds = []
    if status_filter.strip():
        conds.append(ImportLog.status == status_filter.strip())
    if import_type.strip():
        conds.append(ImportLog.import_type == import_type.strip())
    if date_str.strip():
        try:
            d = date.fromisoformat(date_str.strip())
            start_dt = datetime.combine(d, datetime.min.time())
            end_dt = start_dt + timedelta(days=1)
            conds.append(ImportLog.created_at >= start_dt)
            conds.append(ImportLog.created_at < end_dt)
        except ValueError:
            pass

    total = db.scalar(select(func.count(ImportLog.id)).where(*conds)) or 0
    total_pages = max(1, math.ceil(total / page_size))
    safe_page = min(page, total_pages)
    offset = (safe_page - 1) * page_size

    rows = (
        db.scalars(
            select(ImportLog)
            .where(*conds)
            .order_by(ImportLog.created_at.desc(), ImportLog.id.desc())
            .offset(offset)
            .limit(page_size)
        )
        .all()
    )
    return PaginatedImportLogsOut(
        items=[
            ImportLogOut(
                id=l.id,
                user_id=l.user_id,
                username=l.username,
                import_type=l.import_type,
                engine_name=l.engine_name,
                extracted_count=l.extracted_count,
                matched_count=l.matched_count,
                latency_ms=l.latency_ms,
                status=l.status,
                error_message=l.error_message,
                created_at=l.created_at,
            )
            for l in rows
        ],
        total=total,
        page=safe_page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/public-wordbooks", response_model=list[WordbookOut])
def list_admin_public_wordbooks(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[WordbookOut]:
    rows = (
        db.execute(
            select(
                Wordbook,
                User.display_name.label("author_name"),
                func.count(WordItem.id).label("word_count"),
            )
            .join(User, User.id == Wordbook.user_id)
            .outerjoin(WordItem, WordItem.wordbook_id == Wordbook.id)
            .where(Wordbook.is_public.is_(True))
            .group_by(Wordbook.id, User.display_name)
            .order_by(Wordbook.created_at.desc(), Wordbook.id.desc())
        )
        .all()
    )
    return [
        WordbookOut(
            id=r[0].id,
            user_id=r[0].user_id,
            author_name=r.author_name,
            title=r[0].title,
            source_type=r[0].source_type,
            description=r[0].description,
            is_public=r[0].is_public,
            word_count=r.word_count,
            created_at=r[0].created_at,
            updated_at=r[0].updated_at,
        )
        for r in rows
    ]
