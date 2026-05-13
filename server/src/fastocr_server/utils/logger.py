import logging
import os.path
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
LOGS_PATH = "logs"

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
        "app_file_handler": {
            "formatter": "standard",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": f"{LOGS_PATH}/app.log",
            "maxBytes": parse_size(settings.LOG_MAX_SIZE),
            "backupCount": settings.LOG_MAX_FILES,
        },
        "requests_file_handler": {
            "formatter": "standard",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": f"{LOGS_PATH}/requests.log",
            "maxBytes": parse_size(settings.LOG_MAX_SIZE),
            "backupCount": settings.LOG_MAX_FILES,
        },
        "uvicorn_file_handler": {
            "formatter": "standard",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": f"{LOGS_PATH}/uvicorn.log",
            "maxBytes": parse_size(settings.LOG_MAX_SIZE),
            "backupCount": settings.LOG_MAX_FILES,
        },
        "celery.utils.functional": {
            "formatter": "standard",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": f"{LOGS_PATH}/celery.log",
            "maxBytes": parse_size(settings.LOG_MAX_SIZE),
            "backupCount": settings.LOG_MAX_FILES,
        },
    },
    "loggers": {
        "root": {
            "handlers": ["default", "app_file_handler"],
            "level": settings.LOG_LEVEL,
            "propagate": False,
        },
        "uvicorn": {"handlers": ["default", "uvicorn_file_handler"], "level": settings.LOG_LEVEL, "propagate": False},
        "uvicorn.access": {
            "handlers": ["default", "requests_file_handler"],
            "level": settings.LOG_LEVEL,
            "propagate": False,
        },
        "uvicorn.error": {
            "handlers": ["default", "uvicorn_file_handler"],
            "level": settings.LOG_LEVEL,
            "propagate": False,
        },
        "uvicorn.asgi": {
            "handlers": ["default", "uvicorn_file_handler"],
            "level": settings.LOG_LEVEL,
            "propagate": False,
        },
        "task_service": {
            "handlers": ["default", "app_file_handler"],
            "level": settings.LOG_LEVEL,
            "propagate": False,
        },
        "task_cleaner": {
            "handlers": ["default", "app_file_handler"],
            "level": settings.LOG_LEVEL,
            "propagate": False,
        },
        "celery": {
            "handlers": ["default", "app_file_handler"],
            "level": settings.LOG_LEVEL,
            "propagate": False,
        },
        "security": {"handlers": ["default", "app_file_handler"], "level": settings.LOG_LEVEL, "propagate": False},
        "database": {"handlers": ["default", "app_file_handler"], "level": settings.LOG_LEVEL, "propagate": False},
    },
}

if not os.path.exists(LOGS_PATH):
    os.mkdir(LOGS_PATH)


# loggers = (
#     "uvicorn",
#     "uvicorn.access",
#     "uvicorn.error",
#     "fastapi",
#     "asyncio",
#     "starlette",
#     # "sqlalchemy.engine.Engine"
# )
