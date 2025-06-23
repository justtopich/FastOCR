import uvicorn

from app.api import router
from app.core.config import settings
from app.core.setup import create_app

app = create_app(router)


def main() -> None:
    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True,
        workers=2,
        log_config=None,
        log_level=None,
    )


if __name__ == "__main__":
    main()
