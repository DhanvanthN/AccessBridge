from fastapi import APIRouter, HTTPException, Request, status

from app.core.ratelimit import _exempt_tests, limiter

from app.core.deps import CurrentUser, DbSession
from app.core.security import create_access_token
from app.schemas.auth import LoginRequest, MessageResponse, RegisterRequest, TokenResponse
from app.schemas.user import UserPublic
from app.services import auth_service

router = APIRouter()


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
@limiter.limit("8/minute", exempt_when=_exempt_tests)
async def register(request: Request, body: RegisterRequest, db: DbSession) -> UserPublic:
    existing = await auth_service.get_user_by_email(db, body.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists",
        )
    user = await auth_service.create_user(db, body.email, body.password)
    return UserPublic.model_validate(user)


@router.post("/login", response_model=TokenResponse)
@limiter.limit("8/minute", exempt_when=_exempt_tests)
async def login(request: Request, body: LoginRequest, db: DbSession) -> TokenResponse:
    user = await auth_service.authenticate_user(db, body.email, body.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    token = create_access_token(str(user.id))
    return TokenResponse(access_token=token)


@router.post("/logout", response_model=MessageResponse)
async def logout(_: CurrentUser) -> MessageResponse:
    return MessageResponse(message="Logged out. Discard the access token on the client.")


@router.get("/me", response_model=UserPublic)
async def me(current_user: CurrentUser) -> UserPublic:
    return UserPublic.model_validate(current_user)