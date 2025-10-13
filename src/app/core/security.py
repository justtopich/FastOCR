import bcrypt


async def get_password_hash(password: str) -> str:
    hashedPassword: str = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    return hashedPassword


async def verify_password(plain: str, hashed: str) -> bool:
    match: bool = bcrypt.checkpw(plain.encode(), hashed.encode())
    return match
