from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import DictationSession, User, WordItem
from app.routers.auth import build_user_out
from app.routers.dictation import _to_dictation_word
from app.schemas import DailyTrendPoint, DashboardOverviewOut, DictationSessionSummaryOut

router = APIRouter(prefix="/api/dashboard", tags=["复听看板"])


@router.get("/overview", response_model=DashboardOverviewOut)
def get_dashboard_overview(
    days: int = Query(default=14, ge=7, le=30),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardOverviewOut:
    today = date.today()
    user_out = build_user_out(current_user, db)

    due_words = (
        db.scalars(
            select(WordItem)
            .where(WordItem.user_id == current_user.id, WordItem.next_review_at <= today)
            .order_by(WordItem.next_review_at.asc(), WordItem.wrong_count.desc(), WordItem.id.asc())
        )
        .all()
    )

    top_wrong = (
        db.scalars(
            select(WordItem)
            .where(WordItem.user_id == current_user.id, WordItem.wrong_count > 0)
            .order_by(WordItem.wrong_count.desc(), WordItem.id.desc())
            .limit(10)
        )
        .all()
    )

    start_day = today - timedelta(days=days - 1)
    start_dt = datetime.combine(start_day, datetime.min.time())
    period_sessions = (
        db.scalars(
            select(DictationSession)
            .where(DictationSession.user_id == current_user.id, DictationSession.created_at >= start_dt)
            .order_by(DictationSession.created_at.asc())
        )
        .all()
    )

    # 按自然日汇总总答对题数 / 总题数（不平均各场百分比，未练日期返回 accuracy=None）
    day_totals: dict[str, list[int]] = {}
    for s in period_sessions:
        key = s.created_at.date().isoformat()
        if key not in day_totals:
            day_totals[key] = [0, 0]
        day_totals[key][0] += s.correct_count
        day_totals[key][1] += s.total_count

    daily_trend: list[DailyTrendPoint] = []
    for offset in range(days):
        d_str = (start_day + timedelta(days=offset)).isoformat()
        if d_str in day_totals and day_totals[d_str][1] > 0:
            corr, tot = day_totals[d_str]
            daily_trend.append(
                DailyTrendPoint(date=d_str, total=tot, correct=corr, accuracy=round(100 * corr / tot))
            )
        else:
            daily_trend.append(DailyTrendPoint(date=d_str, total=0, correct=0, accuracy=None))

    recent_sessions = (
        db.scalars(
            select(DictationSession)
            .where(DictationSession.user_id == current_user.id)
            .order_by(DictationSession.created_at.desc(), DictationSession.id.desc())
            .limit(15)
        )
        .all()
    )

    return DashboardOverviewOut(
        stats=user_out.stats,
        due_words=[_to_dictation_word(w) for w in due_words],
        top_wrong_words=[_to_dictation_word(w) for w in top_wrong],
        daily_trend=daily_trend,
        recent_sessions=[
            DictationSessionSummaryOut(
                id=s.id,
                wordbook_id=s.wordbook_id,
                wordbook_title=s.wordbook_title,
                mode=s.mode,
                total_count=s.total_count,
                correct_count=s.correct_count,
                accuracy=s.accuracy,
                duration_sec=s.duration_sec,
                created_at=s.created_at,
            )
            for s in recent_sessions
        ],
    )
