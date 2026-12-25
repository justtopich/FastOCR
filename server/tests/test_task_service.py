import asyncio
from asyncio import Queue
from datetime import datetime, timezone
from typing import Any, Callable, Dict

import aiormq
import orjson
import pytest
from aiormq.abc import DeliveredMessage
from fastapi import status
from fastapi.testclient import TestClient
from fastocr_server.core.config import settings
from fastocr_server.models.status_code import StatusCodeEnum

queue: Queue[DeliveredMessage] = Queue()


async def post_task(client: TestClient, channel: aiormq.Channel, task: Dict[str, str | bool]) -> Dict[str, Any]:
    resp = client.post(
        "/api/v1/task/start",
        json=task,
    )

    assert resp.status_code == status.HTTP_201_CREATED
    respBody = resp.json()
    task["token"] = respBody["token"]

    await channel.basic_consume(settings.AMQP_TASKS_TOPIC, queue.put)
    message: DeliveredMessage = await queue.get()
    await message.channel.basic_ack(message.delivery.delivery_tag)

    workerTask = orjson.loads(message.body)
    for k in workerTask.keys():
        if k == "id":
            assert isinstance(workerTask["id"], int)
        else:
            assert workerTask[k] == task[k]

    queue.task_done()
    return workerTask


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
async def test_task_publish(
    client: TestClient, amqp_connection: aiormq.Connection, fake_task_post: Callable[[], Dict[str, Any]]
) -> None:
    cnx = await anext(amqp_connection)
    channel: aiormq.Channel = await cnx.channel()
    await channel.queue_purge(settings.AMQP_TASKS_TOPIC)
    await channel.basic_qos(prefetch_count=100)
    assert channel.number

    await post_task(client, channel, fake_task_post())
    await post_task(client, channel, fake_task_post())
    await post_task(client, channel, fake_task_post())


@pytest.mark.asyncio
async def test_task_report_done(
    client: TestClient, amqp_connection: aiormq.Connection, fake_task_post: Callable[[], Dict[str, str | bool]]
) -> None:
    cnx = await anext(amqp_connection)
    channel = await cnx.channel()

    task = await post_task(client, channel, fake_task_post())
    startAt = datetime.now(timezone.utc)

    report = {
        "taskId": task["id"],
        "token": task["token"],
        "startAt": startAt.isoformat(),
        "endAt": None,
        "statusCode": StatusCodeEnum.INWORK.name,
        "statusDesc": "",
        "workerName": "Test work",
    }

    taskStatus = await send_report(client, channel, report)
    # breakpoint()
    assert taskStatus["token"] == report["token"]
    assert taskStatus["statusCode"] == "INWORK"
    assert taskStatus["endAt"] is None
    assert datetime.fromisoformat(taskStatus["startAt"]) == startAt

    # check that task status don't downgrade
    report["startAt"] = None
    report["endAt"] = datetime.now(timezone.utc).isoformat()
    report["statusCode"] = StatusCodeEnum.QUEUED.name

    taskStatus = await send_report(client, channel, report)
    assert taskStatus["token"] == report["token"]
    assert taskStatus["statusCode"] == "INWORK"
    assert datetime.fromisoformat(taskStatus["startAt"]) == startAt
    assert taskStatus["endAt"] is None

    # task DONE
    endAt = datetime.now(timezone.utc)
    report["startAt"] = None
    report["endAt"] = endAt.isoformat()
    report["statusCode"] = StatusCodeEnum.DONE.name

    taskStatus = await send_report(client, channel, report)
    assert taskStatus["token"] == report["token"]
    assert taskStatus["statusCode"] == "DONE"
    assert datetime.fromisoformat(taskStatus["startAt"]) == startAt
    assert datetime.fromisoformat(taskStatus["endAt"]) == endAt

    # check that task with status DONE not rewriting by ERROR
    report["startAt"] = None
    report["endAt"] = datetime.now(timezone.utc).isoformat()
    report["statusCode"] = StatusCodeEnum.ERROR.name

    taskStatus = await send_report(client, channel, report)
    assert taskStatus["token"] == report["token"]
    assert taskStatus["statusCode"] == "DONE"
    assert datetime.fromisoformat(taskStatus["startAt"]) == startAt
    assert datetime.fromisoformat(taskStatus["endAt"]) == endAt

    # check that task with status DONE not rewriting by CANCELED
    report["startAt"] = None
    report["endAt"] = datetime.now(timezone.utc).isoformat()
    report["statusCode"] = StatusCodeEnum.CANCELED.name

    taskStatus = await send_report(client, channel, report)
    assert taskStatus["token"] == report["token"]
    assert taskStatus["statusCode"] == "DONE"
    assert datetime.fromisoformat(taskStatus["startAt"]) == startAt
    assert datetime.fromisoformat(taskStatus["endAt"]) == endAt


@pytest.mark.asyncio
async def test_task_report_error(
    client: TestClient, amqp_connection: aiormq.Connection, fake_task_post: Callable[[], Dict[str, str | bool]]
) -> None:
    cnx = await anext(amqp_connection)
    channel = await cnx.channel()

    task = await post_task(client, channel, fake_task_post())
    startAt = datetime.now(timezone.utc)

    report = {
        "taskId": task["id"],
        "token": task["token"],
        "startAt": startAt.isoformat(),
        "endAt": None,
        "statusCode": StatusCodeEnum.ERROR.name,
        "statusDesc": "",
        "workerName": "Test work",
    }

    taskStatus = await send_report(client, channel, report)
    assert taskStatus["token"] == report["token"]
    assert taskStatus["statusCode"] == "ERROR"
    assert datetime.fromisoformat(taskStatus["startAt"]) == startAt
    assert taskStatus["endAt"] is None

    # check that task with status ERROR not rewriting by DONE
    report["startAt"] = None
    report["endAt"] = datetime.now(timezone.utc).isoformat()
    report["statusCode"] = StatusCodeEnum.DONE.name

    taskStatus = await send_report(client, channel, report)
    assert taskStatus["token"] == report["token"]
    assert taskStatus["statusCode"] == "ERROR"
    assert datetime.fromisoformat(taskStatus["startAt"]) == startAt
    assert taskStatus["endAt"] is None
