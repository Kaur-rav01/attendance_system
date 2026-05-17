# # app/db/session.py
# from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
# from app.core.config import get_settings

# settings = get_settings()

# # Adjust DATABASE_URL in your .env file to match your DB
# DATABASE_URL = settings.database_url

# engine = create_async_engine(DATABASE_URL, echo=True)
# async_session = async_sessionmaker(engine, expire_on_commit=False)
# app/db/session.py
# import ssl
# from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
# from app.core.config import get_settings

# settings = get_settings()

# DATABASE_URL = settings.database_url

# # Create SSL context for Neon
# ssl_context = ssl.create_default_context()

# engine = create_async_engine(
#     DATABASE_URL,
#     echo=True,
#     connect_args={"ssl": ssl_context},  # enforce SSL here
# )

# async_session = async_sessionmaker(engine, expire_on_commit=False)
# import ssl
# from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
# from app.core.config import get_settings

# settings = get_settings()
# DATABASE_URL = settings.database_url

# ssl_context = ssl.create_default_context()

# engine = create_async_engine(
#     DATABASE_URL,
#     echo=True,
#     connect_args={"ssl": ssl_context},
# )

# async_session = async_sessionmaker(engine, expire_on_commit=False)
import ssl
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.core.config import get_settings

settings = get_settings()
DATABASE_URL = settings.database_url

ssl_context = ssl.create_default_context()

engine = create_async_engine(
    DATABASE_URL,
    echo=True,
    connect_args={"ssl": ssl_context},
)

async_session = async_sessionmaker(engine, expire_on_commit=False)
