
import os
import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app import models
from app import worker


load_dotenv(".env.test")


@pytest.fixture
def test_db(monkeypatch):
    url = os.environ["TEST_DATABASE_URL"]

    if url.rsplit("/", 1)[-1] != "callflow_ai_test":
        raise RuntimeError("Unsafe test database")

    engine = create_engine(url, pool_pre_ping=True)
    Base.metadata.create_all(bind=engine)

    TestSession = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    monkeypatch.setattr(worker, "SessionLocal", TestSession)

    try:
        yield TestSession
    finally:
        engine.dispose()
