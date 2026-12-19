import hashlib

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Customer
from app.models.account import Account, AuthSession
from app.schemas.auth import AccountRead, AuthResponse, LoginRequest, RegisterRequest
from app.services.auth_service import create_session, get_current_account, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    has_accounts = db.scalar(select(Account.id).limit(1)) is not None
    if db.scalar(select(Account.id).where(Account.email == payload.email)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

    account = Account(name=payload.name, email=payload.email, password_hash=hash_password(payload.password))
    db.add(account)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from error
    db.refresh(account)

    if not has_accounts:
        db.execute(
            update(Customer)
            .where(Customer.account_id.is_(None))
            .values(account_id=account.id)
        )
        db.commit()

    token, expires_at = create_session(db, account)
    return AuthResponse(access_token=token, expires_at=expires_at, account=AccountRead.model_validate(account))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    account = db.scalar(select(Account).where(Account.email == payload.email))
    if account is None or not verify_password(payload.password, account.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")

    token, expires_at = create_session(db, account)
    return AuthResponse(access_token=token, expires_at=expires_at, account=AccountRead.model_validate(account))


@router.get("/me", response_model=AccountRead)
def get_me(account: Account = Depends(get_current_account)) -> Account:
    return account


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    authorization: str | None = Header(default=None),
    _account: Account = Depends(get_current_account),
    db: Session = Depends(get_db),
) -> Response:
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    token_hash = hashlib.sha256(token.encode("ascii", errors="ignore")).hexdigest()
    auth_session = db.get(AuthSession, token_hash)
    if auth_session is not None:
        db.delete(auth_session)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
