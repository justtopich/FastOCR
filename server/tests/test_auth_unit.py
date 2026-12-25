from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import AsyncIterator
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from fastocr_server.api import router
from fastocr_server.core.config import settings
from fastocr_server.core.security import (
    create_access_token,
    decode_token,
    get_dummy_hash,
    get_password_hash,
    needs_password_rehash,
    validate_password,
    verify_password,
)
from fastocr_server.crud.user import UserCRUD
from fastocr_server.schemas.token import Token
from fastocr_server.schemas.user import UserCreate, UserRead, UserUpdate
from fastocr_server.services.user_service import UserService
from jose import JWTError, jwt
from pydantic import ValidationError


@pytest.fixture
def unitClient() -> TestClient:
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


@asynccontextmanager
async def _fake_session() -> AsyncIterator[AsyncMock]:
    yield AsyncMock()


def _make_user(
    userId: int = 1,
    name: str = "admin",
    email: str = "admin@example.com",
    password: str = "hash",
    disabled: bool = False,
    superuser: bool = True,
) -> SimpleNamespace:
    return SimpleNamespace(
        id=userId,
        name=name,
        email=email,
        note=None,
        password=password,
        disabled=disabled,
        superuser=superuser,
        createdAt=datetime.now(UTC),
        updatedAt=None,
    )


@pytest.mark.asyncio
async def test_password_hashing_and_dummy_hash() -> None:
    pwHash = await get_password_hash("Str1ngst!")
    assert await verify_password("Str1ngst!", pwHash) is True
    assert await verify_password("Wrong1!!", pwHash) is False
    assert await verify_password("Str1ngst!", "not-a-valid-hash") is False
    assert needs_password_rehash(pwHash) is False

    dummyHash = await get_dummy_hash()
    assert await get_dummy_hash() == dummyHash
    assert await verify_password("anything", dummyHash) is False


@pytest.mark.parametrize(
    "badPassword",
    [
        "Sh0rt!",
        "A" * 31 + "a1!",
        "nouppercase1!",
        "NOLOWERCASE1!",
        "NoDigits!!",
        "NoSpecial12",
        "With Space1!",
        "With\tTab1!",
        "With\nNew1!",
    ],
)
def test_validate_password_rejects_invalid(badPassword: str) -> None:
    with pytest.raises(ValueError):
        validate_password(badPassword)


def test_validate_password_accepts_valid() -> None:
    validate_password("Str1ngst!")
    validate_password("123!aAsD-_#$%fvf")


@pytest.mark.asyncio
async def test_jwt_encode_decode_claims_and_errors() -> None:
    user = _make_user(userId=42, name="alice")
    token = await create_access_token(user)  # type: ignore[arg-type]
    payload = await decode_token(token)

    assert payload["sub"] == "42"
    assert payload["name"] == "alice"
    assert payload["type"] == "access"
    assert isinstance(payload["iat"], int)
    assert isinstance(payload["exp"], int)

    wrongType = jwt.encode({**payload, "type": "refresh"}, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    with pytest.raises(JWTError):
        await decode_token(wrongType)

    expired = jwt.encode(
        {
            **payload,
            "iat": int((datetime.now(UTC) - timedelta(hours=2)).timestamp()),
            "exp": int((datetime.now(UTC) - timedelta(hours=1)).timestamp()),
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    with pytest.raises(JWTError):
        await decode_token(expired)

    noExp = jwt.encode(
        {"sub": "42", "type": "access", "iat": int(datetime.now(UTC).timestamp())},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    with pytest.raises(JWTError):
        await decode_token(noExp)


def test_schemas_validation_and_normalization() -> None:
    user = UserCreate(name="Alice_1", email="Alice@Example.COM", password="Str1ngst!")
    assert user.name == "alice_1"
    assert user.email == "alice@example.com"
    assert user.note is None
    assert user.superuser is False

    update = UserUpdate(email="Bob@Example.COM", password="Str1ngst!")
    assert update.email == "bob@example.com"

    with pytest.raises(ValidationError):
        UserCreate(name="alice", password="weakpassword")

    with pytest.raises(ValidationError):
        UserUpdate(password="weakpassword")

    token = Token(accessToken="tok")
    assert token.model_dump(by_alias=True) == {
        "access_token": "tok",
        "refresh_token": None,
        "token_type": "bearer",
    }


@pytest.mark.asyncio
async def test_crud_read_user_queries() -> None:
    session = AsyncMock()
    session.scalar = AsyncMock(return_value=None)

    await UserCRUD.read_user(session, userId=0)
    assert ".id" in str(session.scalar.call_args.args[0])

    await UserCRUD.read_user(session, usernameOrEmail="Alice@Example.COM")
    assert ".email" in str(session.scalar.call_args.args[0])

    await UserCRUD.read_user(session, usernameOrEmail="Alice")
    assert ".name" in str(session.scalar.call_args.args[0])

    assert await UserCRUD.read_user(session) is None


@pytest.mark.asyncio
async def test_authenticate_user_flows() -> None:
    pwHash = await get_password_hash("Str1ngst!")
    activeUser = _make_user(userId=1, name="alice", password=pwHash, disabled=False)
    disabledUser = _make_user(userId=2, name="bob", password=pwHash, disabled=True)

    with patch("fastocr_server.services.user_service.dataBase.get_session", _fake_session):
        with (
            patch("fastocr_server.services.user_service.UserCRUD.read_user", new=AsyncMock(return_value=None)),
            patch("fastocr_server.services.user_service.verify_password", new=AsyncMock(return_value=False)) as mockV,
        ):
            assert await UserService.authenticate_user("missing", "Str1ngst!") is None
            mockV.assert_awaited_once()

        with patch(
            "fastocr_server.services.user_service.UserCRUD.read_user", new=AsyncMock(return_value=disabledUser)
        ):
            assert await UserService.authenticate_user("bob", "Str1ngst!") is None

        with patch("fastocr_server.services.user_service.UserCRUD.read_user", new=AsyncMock(return_value=activeUser)):
            assert await UserService.authenticate_user("ALICE", "Wrong1!!") is None

        with (
            patch(
                "fastocr_server.services.user_service.UserCRUD.read_user", new=AsyncMock(return_value=activeUser)
            ) as mockRead,
            patch("fastocr_server.services.user_service.needs_password_rehash", return_value=True),
            patch("fastocr_server.services.user_service.UserCRUD.update_password_hash", new=AsyncMock()) as mockRehash,
        ):
            result = await UserService.authenticate_user("ALICE", "Str1ngst!")
            assert result is activeUser
            assert mockRead.await_args.kwargs["usernameOrEmail"] == "alice"
            mockRehash.assert_awaited_once()


@pytest.mark.asyncio
async def test_update_user_email_conflict_logic() -> None:
    userA = _make_user(userId=1, name="alice", email="alice@example.com")
    userB = _make_user(userId=2, name="bob", email="bob@example.com")

    with patch("fastocr_server.services.user_service.dataBase.get_session", _fake_session):
        # Keeping own email is allowed
        with (
            patch(
                "fastocr_server.services.user_service.UserCRUD.read_user",
                new=AsyncMock(side_effect=[userA, userA]),
            ),
            patch("fastocr_server.services.user_service.UserCRUD.update_user", new=AsyncMock(return_value=userA)),
        ):
            res = await UserService.update_user("alice", UserUpdate(email="alice@example.com"))
            assert res is userA

        # Taking another user's email raises KeyError
        with patch(
            "fastocr_server.services.user_service.UserCRUD.read_user",
            new=AsyncMock(side_effect=[userA, userB]),
        ):
            with pytest.raises(KeyError, match="already registered"):
                await UserService.update_user("alice", UserUpdate(email="bob@example.com"))


@pytest.mark.asyncio
async def test_api_auth_enforcement(unitClient: TestClient) -> None:
    normalUser = _make_user(userId=2, name="alice", disabled=False, superuser=False)
    disabledUser = _make_user(userId=3, name="bob", disabled=True, superuser=True)
    adminUser = _make_user(userId=1, name="admin", disabled=False, superuser=True)

    normalToken = await create_access_token(normalUser)  # type: ignore[arg-type]
    disabledToken = await create_access_token(disabledUser)  # type: ignore[arg-type]
    adminToken = await create_access_token(adminUser)  # type: ignore[arg-type]
    badSubToken = jwt.encode(
        {"sub": "not-an-int", "type": "access", "iat": 1, "exp": 9999999999},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )

    # Missing, fake, wrong scheme, and bad sub -> 401
    for headers in (
        {},
        {"Authorization": "Bearer fake-token"},
        {"Authorization": "Basic abc123"},
        {"Authorization": f"Bearer {badSubToken}"},
    ):
        resp = unitClient.get("/api/v1/service/status", headers=headers)
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED
        assert resp.headers.get("www-authenticate") == "Bearer"

    resp = unitClient.get(
        "/api/v1/task/status?token=00000000-0000-0000-0000-000000000000",
        headers={"Authorization": "Bearer fake-token"},
    )
    assert resp.status_code == status.HTTP_401_UNAUTHORIZED

    # Deleted user -> 401
    with patch("fastocr_server.api.dependencies.UserService.get_user", new=AsyncMock(return_value=None)):
        resp = unitClient.get("/api/v1/user/alice", headers={"Authorization": f"Bearer {adminToken}"})
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED

    # Disabled user -> 401
    with patch("fastocr_server.api.dependencies.UserService.get_user", new=AsyncMock(return_value=disabledUser)):
        resp = unitClient.get("/api/v1/service/status", headers={"Authorization": f"Bearer {disabledToken}"})
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED

    # Normal user -> 200 on /service/status, 403 on /user/*
    with patch("fastocr_server.api.dependencies.UserService.get_user", new=AsyncMock(return_value=normalUser)):
        resp = unitClient.get("/api/v1/service/status", headers={"Authorization": f"Bearer {normalToken}"})
        assert resp.status_code == status.HTTP_200_OK

        resp = unitClient.get("/api/v1/user/alice", headers={"Authorization": f"Bearer {normalToken}"})
        assert resp.status_code == status.HTTP_403_FORBIDDEN

    # Superuser -> 200 on /user/{name}, 404 on missing user update, 422 on weak password
    async def _get_user_side_effect(
        userId: int | None = None, username: str | None = None, userEmail: str | None = None
    ) -> SimpleNamespace | None:
        if userId == 1:
            return adminUser
        if username == "alice":
            return normalUser
        return None

    with patch(
        "fastocr_server.api.dependencies.UserService.get_user", new=AsyncMock(side_effect=_get_user_side_effect)
    ):
        resp = unitClient.get("/api/v1/user/alice", headers={"Authorization": f"Bearer {adminToken}"})
        assert resp.status_code == status.HTTP_200_OK
        assert resp.json() == UserRead.model_validate(normalUser).model_dump(mode="json")

        with patch(
            "fastocr_server.api.v1.user.UserService.update_user",
            new=AsyncMock(side_effect=KeyError("User not found")),
        ):
            resp = unitClient.patch(
                "/api/v1/user/missing",
                json={"note": "hi"},
                headers={"Authorization": f"Bearer {adminToken}"},
            )
            assert resp.status_code == status.HTTP_404_NOT_FOUND

        resp = unitClient.patch(
            "/api/v1/user/alice",
            json={"password": "weak"},
            headers={"Authorization": f"Bearer {adminToken}"},
        )
        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    # Login endpoint -> 401 on failure, 200 with no cookie on success
    with patch("fastocr_server.api.v1.login.UserService.authenticate_user", new=AsyncMock(return_value=None)):
        resp = unitClient.post("/api/v1/login", data={"username": "admin", "password": "wrong"})
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED
        assert resp.headers.get("www-authenticate") == "Bearer"

    with patch("fastocr_server.api.v1.login.UserService.authenticate_user", new=AsyncMock(return_value=adminUser)):
        resp = unitClient.post("/api/v1/login", data={"username": "admin", "password": "ok"})
        assert resp.status_code == status.HTTP_200_OK
        assert "set-cookie" not in resp.headers
        assert resp.json()["token_type"] == "bearer"
