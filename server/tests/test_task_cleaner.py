import logging
import time
from datetime import datetime, timedelta
from typing import Callable, Dict

from fastapi import status
from fastapi.testclient import TestClient
from fastocr_server.core.config import settings
from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

selectTask = """
SELECT
    task_token.task_id,
    task_token.token,
    task_status.created_at
FROM
    task_token,
    task_status
WHERE
    task_token.task_id = task_status.task_id
    and
    task_token.token = :token
"""

updateStatus = """
UPDATE fastocr_test.task_status
SET created_at= :createdAt
WHERE task_id= :taskId;
"""


def test_task_expired_delete(
    client: TestClient, fake_task_post: Callable[[], Dict[str, str | bool]], db: Session
) -> None:
    assert settings.TASK_EXPIRE_H != -1, "Task Cleaner disabled"
    assert settings.TASK_CLEAN_CRON == "* * * * * * *", "set every second"

    response = client.post("/api/v1/task/start", json=fake_task_post())

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()

    row = db.execute(text(selectTask), {"token": body["token"]}).fetchone()

    assert row is not None, f'Task not found in database. Token={body["token"]}'
    pk, token, createAt = row

    newDate: datetime = createAt - timedelta(hours=settings.TASK_EXPIRE_H)

    q = text(updateStatus)
    db.execute(q, {"createdAt": newDate, "taskId": pk})
    db.commit()

    time.sleep(8)  # task Cleaner rate is 5 sec

    response = client.get(
        f"/api/v1/task/status?token={token}",
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND

    row = db.execute(text("SELECT id FROM task WHERE id=:pk"), {"pk": pk}).fetchone()
    assert row is None, "Not deleted from table task"

    row = db.execute(text("SELECT * FROM task_status WHERE task_id=:pk"), {"pk": pk}).fetchone()
    assert row is None, "Not deleted from table task_status"

    row = db.execute(text("SELECT * FROM task_token WHERE task_id=:pk"), {"pk": pk}).fetchone()
    assert row is None, "Not deleted from table task_token"
