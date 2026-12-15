import os
import sys
import tempfile
from pathlib import Path

import pytest

os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="contentfactory-test-")
os.environ["ACCESS_PASSWORD"] = "test"
os.environ["DEMO_MODE"] = "1"
os.environ["SCHEDULER_INTERVAL"] = "3600"
for k in ("LLM_API_KEY", "IMAGE_API_KEY", "WP_URL", "WP_USER", "WP_APP_PASSWORD", "TELEGRAM_BOT_TOKEN",
          "TELEGRAM_CHANNEL", "VK_TOKEN", "VK_GROUP_ID", "ZEN_CHANNEL"):
    os.environ.pop(k, None)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:
        token = c.post("/api/login", json={"name": "Мария Кузнецова", "password": "test"}).json()["token"]
        c.headers["Authorization"] = "Bearer " + token
        yield c


@pytest.fixture()
def idea_id(client):
    """Свежая идея без текста для каждого теста, который её меняет."""
    ideas = [i for i in client.get("/api/items").json() if i["status"] == "idea"]
    assert ideas, "в демо-данных должны быть идеи"
    return ideas[0]["id"]
