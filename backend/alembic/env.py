from alembic import context
from sqlalchemy import create_engine

from app.config import settings

with create_engine(settings.database_url).connect() as conn:
    context.configure(connection=conn)
    with context.begin_transaction():
        context.run_migrations()
