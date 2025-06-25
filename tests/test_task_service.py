from asyncio import Queue
from typing import Dict

import aiormq
import orjson
import pytest
from aiormq.abc import DeliveredMessage
from pamqp.commands import Basic as pBasic
from pamqp.commands import Queue as pQueue

from src.app.core.config import settings

from .test_api_task import testTasks

queue: Queue[DeliveredMessage] = Queue()


@pytest.mark.asyncio
async def test_task_publish(amqp_connection: aiormq.Connection) -> None:
    cnx = await anext(amqp_connection)
    channel = await cnx.channel()
    await channel.basic_qos(prefetch_count=100)
    assert channel.number

    declare: pQueue.DeclareOk = await channel.queue_declare(queue=settings.AMQP_TASKS_TOPIC)
    _: pBasic.ConsumeOk = await channel.basic_consume(declare.queue, queue.put)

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


# @pytest.mark.asyncio
# async def test_task_update(amqp_connection: aiormq.Connection) -> None:
#     cnx = await anext(amqp_connection)
#     channel = await cnx.channel()
#     declare: pQueue.DeclareOk = await channel.queue_declare(settings.AMQP_REPORTS_TOPIC)
#
#     await channel.basic_publish(body, routing_key='hello')
