import logging

from loguru import logger

from ..core.config import settings


class InterceptHandler(logging.Handler):
    """
    Default handler from examples in loguru documentaion.
    See https://loguru.readthedocs.io/en/stable/overview.html#entirely-compatible-with-standard-logging
    """

    def emit(self, record: logging.LogRecord) -> None:
        level: int | str

        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Find caller from where originated the logged message
        frame, depth = logging.currentframe(), 2
        while frame.f_back and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())


def init_logger() -> None:
    LOG_ACTION: str | None

    match settings.LOG_OLD_ACTION:
        case "compress":
            LOG_ACTION = "zip"
        case _:
            LOG_ACTION = None

    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)

    logger.add(
        "logs/fastocr.log",
        enqueue=True,
        level=settings.LOG_LEVEL,
        retention=settings.LOG_MAX_FILES,
        compression=LOG_ACTION,
        format="<level>{level: <8}</level> | {name} | <level>{message}</level>",
    )
    # logger.add(
    #     'logs/requests.log',
    #     filter=lambda record: record.get("name") == 'uvicorn.access',
    #     enqueue=True,
    #     level=settings.LOG_LEVEL,
    #     retention=settings.LOG_MAX_FILES,
    #     compression=LOG_ACTION
    # )

    logger.info(f"Logger level={settings.LOG_LEVEL}, LOG_OLD_ACTION={LOG_ACTION}", features="f-strings")

    logging.basicConfig(handlers=[InterceptHandler()], level=logging.INFO)

    loggers = (
        "uvicorn",
        "uvicorn.access",
        "uvicorn.error",
        "fastapi",
        "asyncio",
        "starlette",
        # "sqlalchemy.engine.Engine"
    )

    for logger_name in loggers:
        logging_logger = logging.getLogger(logger_name)
        logging_logger.handlers = []
        logging_logger.propagate = True


init_logger()
