from enum import IntEnum


class StatusCodeEnum(IntEnum):
    QUEUED = 1
    INWORK = 2
    CANCELED = 3
    DONE = 4
    ERROR = 5
