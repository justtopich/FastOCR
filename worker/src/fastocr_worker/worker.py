import asyncio
import logging
from datetime import datetime as dtime

import aio_pika
import orjson
import torch
from PIL import Image

from .models import StatusCodeEnum, Task, TaskResult
from .settings import workerSettings

logger = logging.getLogger(__name__)


class Worker:
    def __init__(self):
        self.name = workerSettings.AMQP_CONSUMER_TAG

        # operations
        torch.set_num_interop_threads(workerSettings.CPU_THREADS)
        # operation parts
        torch.set_num_threads(workerSettings.CPU_THREADS)

        logger.info(
            f"Inter-op tasks={torch.get_num_interop_threads()}, Intra-op task treads={torch.get_num_threads()}"
        )

    async def run(self):
        connection = await aio_pika.connect_robust(workerSettings.amqp_url)
        channel = await connection.channel()

        task_queue = await channel.declare_queue(workerSettings.tasks_queue, durable=True)
        results_exchange = channel.default_exchange

        logger.info("Worker started, waiting for tasks...")

        async with task_queue.iterator(consumer_tag=workerSettings.AMQP_CONSUMER_TAG) as queue_iter:
            async for message in queue_iter:
                async with message.process():
                    task_data = orjson.loads(message.body)
                    task = Task(**task_data)
                    result = TaskResult(
                        taskId=task.id,
                        token=task.token,
                        statusCode=StatusCodeEnum.INWORK,
                        startAt=dtime.now(),
                        workerName=self.name,
                    )

                    logger.info(f"Processing task: {task.token} ({workerSettings.INPUT_PATH}{task.fileIn})")
                    await results_exchange.publish(
                        aio_pika.Message(body=orjson.dumps(result.to_dict())), routing_key=workerSettings.results_queue
                    )

                    try:
                        await self.process_task(task)
                    except Exception as e:
                        logger.error(f"Error processing task {task.token}: {e}")
                        result.statusCode = StatusCodeEnum.ERROR
                        result.statusDesc = str(e)
                    else:
                        result.statusCode = StatusCodeEnum.DONE

                    result.endAt = dtime.now()

                    await results_exchange.publish(
                        aio_pika.Message(body=orjson.dumps(result.to_dict())), routing_key=workerSettings.results_queue
                    )
                    logger.info(f"Published results for task: {task.token}")

    async def recognize(self, fileIn: str):
        image = Image.open(workerSettings.INPUT_PATH + fileIn)
        for prediction in self.ocrRecognitionPredictor([image], det_predictor=self.ocrDetectionPredictor): #
            yield prediction

    async def process_task(self, task: Task) -> None:
        # surya using all cpu
        predictions = await asyncio.to_thread(self.recognize, task.fileIn)

        # text_lines: List[TextLine] = []
        with open(f"{workerSettings.OUTPUT_PATH}{task.token}.txt", "w", encoding="UTF-8") as f:
            for prediction in predictions:
                for line in prediction.text_lines:
                    f.write(line.text + "\n")
                    # text_lines.append(TextLine(text=line.text, confidence=line.confidence))
