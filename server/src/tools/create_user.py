import argparse
import asyncio
import logging
from typing import Optional

from app.schemas.user import UserCreate
from app.services.user_service import UserService

logger = logging.getLogger(__name__)


async def create_user(
    name: str, password: str, email: Optional[str] = None, desc: Optional[str] = None, su: bool = False
) -> None:
    user = UserCreate(name=name, password=password, email=email, note=desc, superuser=su)
    await UserService.create_user(user)
    logger.info("created user " + user.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="creating users for API")
    parser.add_argument("-u", type=str, dest="name", help="user")
    parser.add_argument("-p", type=str, dest="password", help="password")
    parser.add_argument("-e", type=str, dest="email", default=None, help="email")
    parser.add_argument("-d", type=str, dest="desc", default=None, help="description")
    parser.add_argument("-su", type=bool, dest="su", default=None, help="superuser")

    args = parser.parse_args()
    asyncio.run(create_user(**vars(args)))
