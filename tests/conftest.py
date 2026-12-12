import os

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture
def group(client):
    def _create(name="Friday dinner", participants=("Dev", "Rhea", "Asha")):
        response = client.post(
            "/groups",
            json={"name": name, "participants": list(participants)},
        )
        assert response.status_code == 201
        return response.json()

    return _create
