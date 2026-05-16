import argparse
import asyncio
from typing import Optional

from fastocr_server.schemas.user import UserCreate
from fastocr_server.services.user_service import UserService



async def create_user_db(
    name: str, password: str, email: Optional[str] = None, desc: Optional[str] = None, su: bool = False
) -> None:
    try:
        user = UserCreate(name=name, password=password, email=email, note=desc, superuser=su)
        await UserService.create_user(user)
    except Exception as e:
        print(f'error: {e}')
    else:
        print(f'Created user {user}')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="creating users for API")
    parser.add_argument("-u", type=str, dest="name", help="user", required=True)
    parser.add_argument("-p", type=str, dest="password", help="password", required=True)
    parser.add_argument("-e", type=str, dest="email", default=None, help="email")
    parser.add_argument("-d", type=str, dest="desc", default=None, help="description")
    parser.add_argument("-su", dest="su", help="flag superuser", default=False, nargs='?')

    args = parser.parse_args()
    args.su = args.su is None
    asyncio.run(create_user_db(**vars(args)))
