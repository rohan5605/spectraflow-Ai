import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest


@pytest.fixture(scope="session")
def client(tmp_path_factory):
    """
    Session-scoped TestClient backed by an isolated temporary SQLite file.
    The DATABASE_URL_OVERRIDE env var must be set *before* app.main (and
    therefore app.data.db) is imported for the first time, which is why
    this fixture does the import itself rather than relying on a
    module-level `from app.main import app`.
    """
    db_file = tmp_path_factory.mktemp("data") / "test_spectraflow.db"
    os.environ["DATABASE_URL_OVERRIDE"] = f"sqlite:///{db_file}"
    os.environ.setdefault("ENVIRONMENT", "test")

    from starlette.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        yield c
