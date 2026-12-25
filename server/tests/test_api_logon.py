from typing import Dict, List

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from fastocr_server.core.security import decode_token

from .conftest import ADMIN_LOGIN, ADMIN_PSW


@pytest.mark.asyncio
async def test_logon_admin(client: TestClient, access_token_admin_storage: List[str]) -> None:
    response = client.post(
        "/api/v1/login", data={"grant_type": "password", "username": ADMIN_LOGIN, "password": ADMIN_PSW}
    )

    assert response.status_code == status.HTTP_200_OK
    assert "set-cookie" not in response.headers
    data: Dict[str, str] = response.json()

    assert data["token_type"] == "bearer"
    access_token_admin_storage.append(data["access_token"])
    payload = await decode_token(data["access_token"])

    assert payload["sub"] == "1"
    assert payload["name"] == ADMIN_LOGIN
    assert payload["type"] == "access"
    assert isinstance(payload["iat"], int)
    assert isinstance(payload["exp"], int)

    client.headers.update({"Authorization": f"Bearer {data['access_token']}"})


def test_logon_case_insensitive(client: TestClient, access_token_admin_storage: List[str]) -> None:
    response = client.post(
        "/api/v1/login", data={"grant_type": "password", "username": ADMIN_LOGIN.upper(), "password": ADMIN_PSW}
    )
    assert response.status_code == status.HTTP_200_OK


def test_logon_wrong_password(client: TestClient, access_token_admin_storage: List[str]) -> None:
    response = client.post(
        "/api/v1/login", data={"grant_type": "password", "username": ADMIN_LOGIN, "password": "wrong-password"}
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.headers.get("www-authenticate") == "Bearer"


def test_logon_unknown_user(client: TestClient, access_token_admin_storage: List[str]) -> None:
    response = client.post(
        "/api/v1/login", data={"grant_type": "password", "username": "no_such_user", "password": "wrong-password"}
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.headers.get("www-authenticate") == "Bearer"


def test_reject_fake_bearer_token(client: TestClient) -> None:
    response = client.get("/api/v1/service/status", headers={"Authorization": "Bearer fake-token"})
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.headers.get("www-authenticate") == "Bearer"
