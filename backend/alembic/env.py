from logging.config import fileConfig

from alembic import context

from app.database.base import Base
from app.database.connection import engine

# Import all models so Alembic detects their metadata.
from app.models.user import User
from app.models.portfolio import Portfolio
from app.models.transaction import Transaction
from app.models.instrument import Instrument
from app.models.historical_price import HistoricalPrice
from app.models.oauth_token import OAuthToken
from app.models.watchlist import Watchlist, WatchlistItem
from app.market_data.models.candle import MarketCandle

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = engine.url.render_as_string(hide_password=False)

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()