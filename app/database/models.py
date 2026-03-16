import datetime
import os
from sqlalchemy import DateTime, BigInteger, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine
from dotenv import load_dotenv

load_dotenv()

# Используем SQLite вместо MySQL
DATABASE_PATH = os.path.join(os.path.dirname(__file__), '../../data/astro_tinder.db')
os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
DATABASE_URL = f"sqlite+aiosqlite:///{DATABASE_PATH}"

engine = create_async_engine(DATABASE_URL, echo=False, future=True)
async_session = async_sessionmaker(engine, expire_on_commit=False)


class Base(AsyncAttrs, DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    tg_id = mapped_column(BigInteger, unique=True)
    name: Mapped[str] = mapped_column(String(16))
    birthdate: Mapped[datetime.datetime] = mapped_column(DateTime)
    gender: Mapped[str] = mapped_column(String(1))
    city: Mapped[str] = mapped_column(String(32))
    profile_pic: Mapped[str] = mapped_column(String(128),
                        nullable=True)


async def async_main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
