from fastapi import APIRouter, HTTPException, status

from api.deps import AuthServiceDep
from api.schemas.auth import AuthResponse, LoginRequest, SignupRequest
from services.exceptions import EmailAlreadyRegisteredError, InvalidCredentialsError

router = APIRouter(prefix="/auth", tags=["Auth"])

_INVALID_CREDENTIALS = "Неверный email или пароль"


@router.post(
    "/signup",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
async def signup(payload: SignupRequest, service: AuthServiceDep) -> AuthResponse:
    try:
        result = await service.signup(
            email=str(payload.email),
            password=payload.password,
            name=payload.name,
        )
    except EmailAlreadyRegisteredError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким email уже зарегистрирован",
        ) from error

    return AuthResponse.from_result(result)


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, service: AuthServiceDep) -> AuthResponse:
    try:
        result = await service.login(
            email=str(payload.email),
            password=payload.password,
        )
    except InvalidCredentialsError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=_INVALID_CREDENTIALS,
            headers={"WWW-Authenticate": "Bearer"},
        ) from error

    return AuthResponse.from_result(result)
