from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import DictationSession, User, WordItem, Wordbook
from app.schemas import AuthResponse, LoginRequest, RegisterRequest, UserOut, UserSummaryStats
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["认证鉴权"])


def build_user_out(user: User, db: Session) -> UserOut:
    today = date.today()
    wordbook_count = db.scalar(select(func.count(Wordbook.id)).where(Wordbook.user_id == user.id)) or 0
    word_count = db.scalar(select(func.count(WordItem.id)).where(WordItem.user_id == user.id)) or 0
    due_count = (
        db.scalar(
            select(func.count(WordItem.id)).where(
                WordItem.user_id == user.id,
                WordItem.next_review_at <= today,
            )
        )
        or 0
    )
    wrong_count = (
        db.scalar(
            select(func.count(WordItem.id)).where(
                WordItem.user_id == user.id,
                WordItem.wrong_count > 0,
            )
        )
        or 0
    )
    session_count = (
        db.scalar(select(func.count(DictationSession.id)).where(DictationSession.user_id == user.id)) or 0
    )
    return UserOut(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=user.role,
        created_at=user.created_at,
        stats=UserSummaryStats(
            wordbook_count=wordbook_count,
            word_count=word_count,
            due_count=due_count,
            wrong_count=wrong_count,
            session_count=session_count,
        ),
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    username = payload.username.strip()
    if db.scalar(select(User.id).where(User.username == username)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该账号已被注册，请更换用户名")

    user = User(
        username=username,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.username, user.role)
    return AuthResponse(access_token=token, user=build_user_out(user, db))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user = db.scalar(select(User).where(User.username == payload.username.strip()))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="账号或密码错误")

    token = create_access_token(user.id, user.username, user.role)
    return AuthResponse(access_token=token, user=build_user_out(user, db))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> UserOut:
    return build_user_out(current_user, db)
