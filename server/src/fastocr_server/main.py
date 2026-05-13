import uvicorn

from fastocr_server.api import router
from fastocr_server.core.config import settings
from fastocr_server.core.setup import create_app
from fastocr_server.utils.logger import LOGGING_CONFIG

app = create_app(router)


def main() -> None:
    uvicorn.run(
        "fastocr_server.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        # reload=True,
        workers=2,
        log_config=LOGGING_CONFIG,
        # log_level=None,
    )


if __name__ == "__main__":
    main()
