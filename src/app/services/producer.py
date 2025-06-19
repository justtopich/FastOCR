import asyncio
from typing import Any

import aiormq


async def on_message(message: Any) -> None:
    print(f"Received message {message!r}")
    await asyncio.sleep(5)


async def main() -> None:
    connection = await aiormq.connect("amqp://guest:guest@localhost/")
    channel = await connection.channel()

    declare_ok = await channel.queue_declare("helo")
    consume_ok = await channel.basic_consume(declare_ok.queue, on_message, no_ack=True)
    print(consume_ok)
