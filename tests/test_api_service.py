from typing import Dict

from fastapi import status
from fastapi.testclient import TestClient


def test_service(client: TestClient) -> None:
    response = client.get("/api/v1/service/status")
    assert response.status_code == status.HTTP_200_OK

    data: Dict[str, str] = response.json()

    assert isinstance(data["product"], str) and data["product"]
    assert isinstance(data["version"], str) and data["version"]
    assert isinstance(data["uptime"], str) and data["version"]
