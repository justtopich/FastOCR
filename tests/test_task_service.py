import asyncio
from asyncio import Queue
from datetime import datetime, timezone
from typing import Any, Dict

import aiormq
import orjson
import pytest
from aiormq.abc import DeliveredMessage
from fastapi import status
from fastapi.testclient import TestClient

from src.app.core.config import settings
from src.app.models.status_code import StatusCodeEnum

from .test_api_task import testTasks

queue: Queue[DeliveredMessage] = Queue()
testTask = testTasks[0]


async def post_task(client: TestClient, channel: aiormq.Channel) -> Dict[str, Any]:
    response = client.post(
        "/api/v1/task/start",
        json=testTask,
    )

    assert response.status_code == status.HTTP_201_CREATED

    await channel.basic_consume(settings.AMQP_TASKS_TOPIC, queue.put)

    message: DeliveredMessage = await queue.get()
    await message.channel.basic_ack(message.delivery.delivery_tag)

    data = orjson.loads(message.body)
    queue.task_done()
    return data


async def send_report(client: TestClient, channel: aiormq.Channel, report: Dict[str, Any]) -> Dict[str, Any]:
    await channel.basic_publish(
        orjson.dumps(report, default=lambda x: f"{x}"), routing_key=settings.AMQP_REPORTS_TOPIC
    )

    await asyncio.sleep(0.5)

    response = client.get(
        f"/api/v1/task/status?token={report['token']}",
    )

    assert response.status_code == status.HTTP_200_OK
    return response.json()


@pytest.mark.asyncio
async def test_task_publish(amqp_connection: aiormq.Connection) -> None:
    cnx = await anext(amqp_connection)
    channel = await cnx.channel()
    await channel.basic_qos(prefetch_count=100)
    assert channel.number

    await channel.basic_consume(settings.AMQP_TASKS_TOPIC, queue.put)

    while not queue.empty():
        message: DeliveredMessage = await queue.get()
        data = orjson.loads(message.body)
        token = data["token"]

        try:
            task: Dict[str, str] = next(filter(lambda x: x["token"] == token, testTasks))
        except StopIteration:
            raise RuntimeError(f"Unknown queued task {token}")

        for k in data.keys():
            if k == "id":
                assert isinstance(data["id"], int)
            else:
                assert data[k] == task[k]

        await message.channel.basic_ack(message.delivery.delivery_tag)
        queue.task_done()


@pytest.mark.asyncio
async def test_task_report_done(client: TestClient, amqp_connection: aiormq.Connection) -> None:
    cnx = await anext(amqp_connection)
    channel = await cnx.channel()

    task = await post_task(client, channel)
    startAt = datetime.now(timezone.utc)

    report = {
        "taskId": task["id"],
        "token": task["token"],
        "startAt": startAt.isoformat(),
        "endAt": None,
        "statusCode": StatusCodeEnum.INWORK.name,
        "statusDesc": "",
    }

    taskStatus = await send_report(client, channel, report)
    assert taskStatus["token"] == report["token"]
    assert taskStatus["statusCode"] == "INWORK"
    assert taskStatus["endAt"] is None
    assert datetime.fromisoformat(taskStatus["startAt"]) == startAt

    endAt = datetime.now(timezone.utc)
    report["startAt"] = None
    report["endAt"] = endAt.isoformat()
    report["statusCode"] = StatusCodeEnum.DONE.name

    taskStatus = await send_report(client, channel, report)
    assert taskStatus["token"] == report["token"]
    assert taskStatus["statusCode"] == "DONE"
    assert datetime.fromisoformat(taskStatus["startAt"]) == startAt
    assert datetime.fromisoformat(taskStatus["endAt"]) == endAt

    # check that task with status DONE not rewriting
    report["startAt"] = None
    report["endAt"] = datetime.now(timezone.utc).isoformat()
    report["statusCode"] = StatusCodeEnum.ERROR.name

    taskStatus = await send_report(client, channel, report)
    assert taskStatus["token"] == report["token"]
    assert taskStatus["statusCode"] == "DONE"
    assert datetime.fromisoformat(taskStatus["startAt"]) == startAt
    assert datetime.fromisoformat(taskStatus["endAt"]) == endAt
