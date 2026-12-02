"""Grant or revoke access to the system configuration console for an existing account."""

import argparse
import asyncio

from sqlalchemy import select

from app.db.models import User
from app.db.session import AsyncSessionLocal, engine


async def change_access(user_id: int, *, grant: bool) -> None:
    try:
        async with AsyncSessionLocal.begin() as session:
            user = await session.scalar(select(User).where(User.id == user_id).with_for_update())
            if user is None:
                raise SystemExit("找不到该用户 ID。")
            user.is_config_admin = grant
        print(f"用户 {user_id} 的系统配置权限已{'授予' if grant else '撤销'}。")
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["grant", "revoke"])
    parser.add_argument("--user-id", required=True, type=int)
    args = parser.parse_args()
    asyncio.run(change_access(args.user_id, grant=args.action == "grant"))


if __name__ == "__main__":
    main()
