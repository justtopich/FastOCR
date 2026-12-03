import logging
import uuid
from datetime import datetime
from typing import Dict, cast

from fastapi import status
from fastapi.testclient import TestClient

logger = logging.getLogger(__name__)
UNMATCHED_TOKEN = uuid.uuid4()
testTasks = (
    {"lang": "ruru", "fileIn": "fwd.png", "outPath": "/fwd", "outFormat": "txt", "saveIn": True, "saveOut": True},
    {
        "lang": "rurur",
        "fileIn": "path1/path2/fwd.png",
        "outPath": "/fwd1/fwd2",
        "outFormat": "txt",
        "saveIn": True,
        "saveOut": True,
    },
)


def test_task_start(client: TestClient) -> None:
    for task in testTasks:
        response = client.post(
            "/api/v1/task/start",
            json=task,
        )

        assert response.status_code == status.HTTP_201_CREATED

        data: Dict[str, str | bool | None] = response.json()

        uuid.UUID(cast(str, data["token"]))
        logger.info(f'Created task {data["token"]}')

        assert data["statusCode"] == "QUEUED"
        assert data["endAt"] is None
        assert data["lang"] == task["lang"]
        assert data["fileIn"] == task["fileIn"]
        assert data["outPath"] == task["outPath"]
        assert data["outFormat"] == task["outFormat"]
        assert data["saveIn"] == task["saveIn"]
        assert data["saveOut"] == task["saveOut"]

        task["token"] = cast(str, data["token"])
        task["statusCode"] = cast(str, data["statusCode"])
        datetime.fromisoformat(cast(str, data["createdAt"]))


def test_task_read(client: TestClient) -> None:
    for task in testTasks:
        logger.info("Read task %s" % task["token"])

        response = client.get(f"/api/v1/task/read?token={task['token']}")
        assert response.status_code == status.HTTP_200_OK

        data: Dict[str, str | bool | None] = response.json()
        for k, v in task.items():
            assert data[k] == v

        assert data["createdAt"] is not None
        assert data["startAt"] is None
        assert data["endAt"] is None

        task["createdAt"] = cast(str, data["createdAt"])
        task["startAt"] = cast(str, data["startAt"])
        task["endAt"] = cast(str, data["endAt"])


def test_task_status(client: TestClient) -> None:
    for task in testTasks:
        logger.info("Status task %s" % task["token"])

        response = client.get(f"/api/v1/task/read?token={task['token']}")
        assert response.status_code == status.HTTP_200_OK

        data: Dict[str, str | bool | None] = response.json()

        assert data["token"] == task["token"]
        assert data["statusCode"] == task["statusCode"]
        assert data["createdAt"] == task["createdAt"]
        assert data["startAt"] == task["startAt"]
        assert data["endAt"] == task["endAt"]


def test_task_status_not_found(client: TestClient) -> None:
    response = client.get(f"/api/v1/task/status?token={UNMATCHED_TOKEN}")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_task_read_not_found(client: TestClient) -> None:
    response = client.get(f"/api/v1/task/read?token={UNMATCHED_TOKEN}")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_task_start_validation(client: TestClient) -> None:
    task = testTasks[0].copy()
    checkParams = {
        "lang": ("y", "abcdef", 1234),
        "outFormat": ("e", "abcdef", 123),
        "fileIn": (
            "2",
            3,
        ),
        "outPath": (
            "3",
            3,
        ),
    }

    for k, values in checkParams.items():
        for v in values:
            task[k] = v
            response = client.post(
                "/api/v1/task/start",
                json=task,
            )

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        task[k] = testTasks[0][k]
