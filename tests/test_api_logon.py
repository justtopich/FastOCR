from typing import Dict, List

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from src.app.core.security import decode_token

from .conftest import ADMIN_LOGIN, ADMIN_PSW


@pytest.mark.asyncio
async def test_logon_admin(client: TestClient, access_token_admin_storage: List[str]) -> None:
    response = client.post(
        "/api/v1/login", data={"grant_type": "password", "username": ADMIN_LOGIN, "password": ADMIN_PSW}
    )

    assert response.status_code == status.HTTP_200_OK
    data: Dict[str, str] = response.json()

    assert data["token_type"] == "bearer"
    access_token_admin_storage.append(data["access_token"])
    payload = await decode_token(data["access_token"])

    assert payload["sub"] == "1"
    assert payload["name"] == ADMIN_LOGIN

    client.headers.update({"Authorization": f"Bearer {data['access_token']}"})
