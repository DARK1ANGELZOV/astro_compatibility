from app.database.models import async_session
from app.database.models import User
from sqlalchemy import select



async def add_user(tg_id: int, user_data: dict):
    async with async_session() as session:
        user = await session.scalar(select(User).where(User.tg_id == tg_id))

        if user:
            for key, value in user_data.items():
                if hasattr(user, key):
                    setattr(user, key, value)
        else:
            new_user = User(
                tg_id=tg_id,
                name=user_data.get('name'),
                birthdate=user_data.get('birthdate'),
                gender=user_data.get('gender'),
                city=user_data.get('city'),
                profile_pic=user_data.get('profile_pic', 'AgACAgIAAxkBAAIE2WhDAbBId99gKmCmoja8Oohc0NCQAAJw9TEbzYsYSn0AAeGyhbCc8QEAAwIAA3gAAzYE')
            )
            session.add(new_user)

        await session.commit()


async def get_user_by_tg_id(tg_id: int) -> User | None:
    async with async_session() as session:
        return await session.scalar(select(User).where(User.tg_id == tg_id))
