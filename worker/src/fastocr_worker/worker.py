import asyncio
import logging
from typing import List

import orjson
import aio_pika
from PIL import Image
from surya.foundation import FoundationPredictor
from surya.recognition import RecognitionPredictor, OCRResult
from surya.detection import DetectionPredictor

from .models import Task, TaskResult, StatusCodeEnum, TextLine
from .settings import workerSettings

logger = logging.getLogger(__name__)

class Worker:
    def __init__(self):
        self.foundation_predictor = FoundationPredictor()
        self.recognition_predictor = RecognitionPredictor(self.foundation_predictor)
        self.detection_predictor = DetectionPredictor()

    async def run(self):
        connection = await aio_pika.connect_robust(workerSettings.amqp_url)
        channel = await connection.channel()

        task_queue = await channel.declare_queue(workerSettings.tasks_queue, durable=True)
        results_exchange = channel.default_exchange

        logger.info("Worker started, waiting for tasks...")

        async with task_queue.iterator() as queue_iter:
            async for message in queue_iter:
                async with message.process():
                    task_data = orjson.loads(message.body)
                    task = Task(**task_data)
                    logger.info(f"Processing task: {task.token} ({workerSettings.INPUT_PATH}{task.fileIn})")
                    
                    result = await self.process_task(task)
                    
                    await results_exchange.publish(
                        aio_pika.Message(body=orjson.dumps(result.to_dict())),
                        routing_key=workerSettings.results_queue
                    )
                    logger.info(f"Published results for task: {task.token}")

    def recognize(self, fileIn: str) -> List[OCRResult]:
        image = Image.open(workerSettings.INPUT_PATH + fileIn)
        return self.recognition_predictor([image], det_predictor=self.detection_predictor)

    async def process_task(self, task: Task) -> TaskResult:
        try:
            # surya using all cpu
            predictions = await asyncio.to_thread(self.recognize, task.fileIn)
            
            text_lines: List[TextLine] = []
            with open(f'{workerSettings.OUTPUT_PATH}{task.fileIn}.txt', 'w', encoding='UTF-8') as f:
                for prediction in predictions:
                    for line in prediction.text_lines:
                        f.write(line.text + '\n')
                        text_lines.append(TextLine(text=line.text, confidence=line.confidence))
            
            return TaskResult(
                taskId=task.id,
                token=task.token,
                statusCode=StatusCodeEnum.DONE,
                results=text_lines
            )
        except Exception as e:
            logger.error(f"Error processing task {task.token}: {e}")
            return TaskResult(
                taskId=task.id,
                token=task.token,
                statusCode=StatusCodeEnum.ERROR,
                statusDesc=str(e)
            )
