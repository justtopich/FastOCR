import logging
from datetime import datetime
from typing import Any, Callable, Dict, cast

from fastapi import status
from fastapi.testclient import TestClient

logger = logging.getLogger(__name__)
testUsers = [
    {"name": "123", "email": "1@1.com", "note": None, "password": "12345678aA!", "superuser": False},
    {
        "name": "-sE_" * 10,
        "email": f"{'1' * 94}@1.com",
        "note": "1" * 300,
        "password": "123!aAsD-_#$%fvf",
        "superuser": False,
    },
]


def verify_user_response(user: dict[str, Any], body: dict[str, int | str | None], updated=False) -> None:
    assert len(body.keys()) == 7, "user receive excess fields"

    assert body["name"] == user["name"].lower()
    assert body["email"] == user["email"].lower()
    assert body["note"] == user["note"]
    assert body["superuser"] == user["superuser"]

    assert isinstance(body["id"], int)
    datetime.fromisoformat(cast(str, body["createdAt"]))

    if updated:
        datetime.fromisoformat(cast(str, body["updatedAt"]))
    else:
        assert body["updatedAt"] is None


def test_add_user_bad_email(client: TestClient, fake_user: Callable[[], Dict[str, str]]) -> None:
    user = fake_user()
    emails = ("", "dfdf.com", "g" * 31, "sdsd@sds")

    for email in emails:
        user["email"] = email

        response = client.post(
            "/api/v1/user/add",
            json=user,
        )
        assert response.status_code == 422


def test_add_user_bad_name(client: TestClient, fake_user: Callable[[], Dict[str, str]]) -> None:
    user = fake_user()
    names = (None, "", "g" * 400)

    for name in names:
        user["name"] = name  # type: ignore[assignment]

        response = client.post(
            "/api/v1/user/add",
            json=user,
        )

        assert response.status_code == 422


def test_add_user_bad_password(client: TestClient, fake_user: Callable[[], Dict[str, str]]) -> None:
    user = fake_user()
    passwords = (
        None,
        "",
        "f" * 5,
        "g" * 400,
        "12345678",
        "nouppercase1!",
        "NOLOWERCASE1!",
        "NoDigits!!",
        "NoSpecial12",
        "With Space1!",
    )

    for psw in passwords:
        user["password"] = psw  # type: ignore[assignment]

        response = client.post(
            "/api/v1/user/add",
            json=user,
        )

        assert response.status_code == 422


def test_add_user(client: TestClient, fake_user: Callable[[], Dict[str, str]]) -> None:
    for _ in range(10):
        testUsers.append(fake_user())

    for user in testUsers:
        response = client.post(
            "/api/v1/user/add",
            json=user,
        )
        if response.status_code != status.HTTP_201_CREATED:
            logger.error("create user %s: %s" % (user["name"], response.text))

        assert response.status_code == status.HTTP_201_CREATED
        verify_user_response(user, response.json())

        logger.info(f'Created user {user["name"]}')

        response = client.get(
            f"/api/v1/user/{user['name']}",
        )
        assert response.status_code == status.HTTP_200_OK
        verify_user_response(user, response.json())


def test_add_user_uniq(client: TestClient, fake_user: Callable[[], Dict[str, str]]) -> None:
    user = fake_user()

    response = client.post(
        "/api/v1/user/add",
        json=user,
    )
    if response.status_code != status.HTTP_201_CREATED:
        logger.error("create user %s: %s" % (user["name"], response.text))

    assert response.status_code == status.HTTP_201_CREATED

    for k in (
        "name",
        "email",
    ):
        user2 = fake_user()
        user2[k] = user[k]

        response = client.post(
            "/api/v1/user/add",
            json=user2,
        )

        assert response.status_code == 409


def test_delete_user(client: TestClient, fake_user: Callable[[], Dict[str, str]]) -> None:
    user = fake_user()

    response = client.post("/api/v1/user/add", json=user)
    assert response.status_code == status.HTTP_201_CREATED

    response = client.delete(f"/api/v1/user/{user['name']}")
    assert response.status_code == status.HTTP_200_OK

    response = client.get(f"/api/v1/user/{user['name']}")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_update_user(client: TestClient, fake_user: Callable[[], Dict[str, str]]) -> None:
    userA = fake_user()
    userB = fake_user()
    userC = fake_user()

    response = client.post("/api/v1/user/add", json=userA)
    assert response.status_code == status.HTTP_201_CREATED

    verify_user_response(userA, response.json())

    for k in ("email", "note"):
        response = client.patch(f"/api/v1/user/{userA['name']}", json={k: userB[k]})
        assert response.status_code == status.HTTP_200_OK

        userA[k] = userB[k]
        verify_user_response(userA, response.json(), updated=True)

    response = client.patch(f"/api/v1/user/{userA['name']}", json={"email": userC["email"], "note": userC["note"]})
    assert response.status_code == status.HTTP_200_OK

    userA["email"] = userC["email"]
    userA["note"] = userC["note"]
    verify_user_response(userA, response.json(), updated=True)
