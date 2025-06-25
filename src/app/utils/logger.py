import logging
import re

from ..core.config import settings


def parse_size(size: str) -> int | None:
    """
    convert human-readable size to bytes

    https://github.com/Delgan/loguru/blob/master/loguru/_string_parsers.py

    :param size: 100 MB, 1000 KB, e.t.c.
    :return: logging.maxBytes
    """

    size = size.strip()
    reg = re.compile(r"([e\+\-\.\d]+)\s*([kmgtpezy])?(i)?(b)", flags=re.I)

    match = reg.fullmatch(size)

    if not match:
        return None

    s, u, i, b = match.groups()

    try:
        s = float(s)
    except ValueError as e:
        raise ValueError("Invalid float value while parsing size: '%s'" % s) from e

    u = "kmgtpezy".index(u.lower()) + 1 if u else 0
    i = 1024 if i else 1000
    b = {"b": 8, "B": 1}[b] if b else 1
    return s * i**u / b


LOGGING_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_ACTION: str | None

match settings.LOG_OLD_ACTION:
    case "compress":
        LOG_ACTION = "zip"
    case _:
        LOG_ACTION = None

logging.basicConfig(level=settings.LOG_LEVEL, format=LOGGING_FORMAT)


LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": True,
    "formatters": {
        "standard": {"format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"},
        "custom_formatter": {
            "format": "%(asctime)s [%(processName)s: %(process)d]"
            " [%(threadName)s: %(thread)d] [%(levelname)s] %(name)s: %(message)s"
        },
    },
    "handlers": {
        "default": {
            "formatter": "standard",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",  # Default is stderr
        },
        "stream_handler": {
            "formatter": "custom_formatter",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",  # Default is stderr
        },
        "main_file_handler": {
            "formatter": "custom_formatter",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "logs/app.log",
            "maxBytes": parse_size(settings.LOG_MAX_SIZE),
            "backupCount": settings.LOG_MAX_FILES,
        },
        "requests_file_handler": {
            "formatter": "custom_formatter",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "logs/requests.log",
            "maxBytes": parse_size(settings.LOG_MAX_SIZE),
            "backupCount": settings.LOG_MAX_FILES,
        },
    },
    "loggers": {
        "uvicorn": {"handlers": ["default", "main_file_handler"], "level": settings.LOG_LEVEL, "propagate": False},
        "uvicorn.access": {
            "handlers": ["stream_handler", "requests_file_handler"],
            "level": settings.LOG_LEVEL,
            "propagate": False,
        },
        "uvicorn.error": {
            "handlers": ["stream_handler", "main_file_handler"],
            "level": settings.LOG_LEVEL,
            "propagate": False,
        },
        "uvicorn.asgi": {
            "handlers": ["stream_handler", "main_file_handler"],
            "level": settings.LOG_LEVEL,
            "propagate": False,
        },
    },
}


# logFactory = logging.getLogRecordFactory()


# def record_factory(*args, **kwargs):
#     record = logFactory(*args, **kwargs)
#     name = record.name
#     return record


# loggers = (
#     "uvicorn",
#     "uvicorn.access",
#     "uvicorn.error",
#     "fastapi",
#     "asyncio",
#     "starlette",
#     # "sqlalchemy.engine.Engine"
# )
