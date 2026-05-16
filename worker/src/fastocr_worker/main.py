import asyncio
import logging

from fastocr_worker import Worker

logging.basicConfig(level=logging.INFO)

def main():
    worker = Worker()
    asyncio.run(worker.run())

if __name__ == "__main__":
    main()
