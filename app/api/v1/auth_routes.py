# app/api/v1/auth_routes.py

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_db, get_current_user
from app.core.rate_limit import LoginBloqueado, criar_limitador
from app.services.auth_service import register_user, authenticate_user
from app.schemas.user_schema import UserCreate, UserLogin, UserResponse


router = APIRouter(
    prefix="/auth",
    tags=["Auth"]
)

login_limiter = criar_limitador(settings)


def _ip(request: Request) -> str:
    return request.client.host if request.client else "desconhecido"


@router.post("/register", response_model=UserResponse)
def register(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    if not settings.REGISTRATION_OPEN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cadastro de novos usuários desativado."
        )

    return register_user(db, user_data)


@router.post("/login")
def login(
    login_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    ip = _ip(request)

    try:
        login_limiter.verificar(ip, login_data.email)
    except LoginBloqueado as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitas tentativas. Tente novamente mais tarde.",
            headers={"Retry-After": str(exc.retry_after)},
        )

    try:
        resultado = authenticate_user(db, login_data)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_401_UNAUTHORIZED:
            login_limiter.registrar_falha(ip, login_data.email)
        raise

    login_limiter.zerar_email(login_data.email)
    return resultado


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user = Depends(get_current_user)
):
    return current_user
