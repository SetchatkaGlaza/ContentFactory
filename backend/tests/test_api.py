"""Сквозные проверки API: вход, конвейер, публикация, согласование, блог и RSS для Дзена."""


def test_auth_required():
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    assert c.get("/api/items").status_code == 401
    assert c.post("/api/login", json={"name": "Кто-то", "password": "wrong"}).status_code in (401, 403)


def test_demo_seeded(client):
    items = client.get("/api/items").json()
    statuses = {i["status"] for i in items}
    assert len(items) >= 25
    assert {"idea", "draft", "review", "scheduled", "published"} <= statuses
    assert len(client.get("/api/facts").json()) >= 30
    dash = client.get("/api/dashboard").json()
    assert dash


def test_write_review_approve_publish(client, idea_id):
    it = client.post(f"/api/items/{idea_id}/write", json={}).json()
    assert it["body"] and it["cover"]
    assert it["quality"]["score"] >= 80
    assert set(it["variants"]) == {"site", "telegram", "vk", "zen"}
    assert client.post(f"/api/items/{idea_id}/status", json={"status": "review"}).json()["status"] == "review"
    approved = client.post(f"/api/items/{idea_id}/status", json={"status": "approved"}).json()
    assert approved["status"] in ("approved", "scheduled")
    pub = client.post(f"/api/items/{idea_id}/publish").json()
    assert pub["status"] == "published"
    urls = {ch: v["url"] for ch, v in pub["variants"].items()}
    assert urls["site"].startswith("/blog/")
    assert urls["telegram"].startswith("https://t.me/")
    assert urls["vk"].startswith("https://vk.com/wall-")
    page = client.get(urls["site"])
    assert page.status_code == 200 and pub["title"] in page.text
    assert client.post(f"/api/items/{idea_id}/write", json={}).status_code == 400


def test_status_needs_text(client, idea_id):
    r = client.post(f"/api/items/{idea_id}/status", json={"status": "review"})
    assert r.status_code == 400


def test_client_review_link(client):
    it = next(i for i in client.get("/api/items").json() if i["status"] == "review")
    full = client.get(f"/api/items/{it['id']}").json()
    token = full["review_token"]
    page = client.get(f"/review/{token}")
    assert page.status_code == 200 and full["title"] in page.text
    bad = client.post(f"/api/review/{token}", json={"action": "changes", "name": "Ольга", "text": ""})
    assert bad.status_code == 400
    ok = client.post(f"/api/review/{token}", json={"action": "changes", "name": "Ольга", "text": "Добавьте цену набора"})
    assert ok.json()["status"] == "draft"
    assert client.get("/review/nope").status_code == 404


def test_plan_fills_free_days(client):
    before = len(client.get("/api/items").json())
    r = client.post("/api/plan", json={"weeks": 1, "per_week": 3, "time": "10:00"}).json()
    assert r["created"] == 3
    days = [i["publish_at"][:10] for i in r["items"]]
    assert len(set(days)) == 3
    assert len(client.get("/api/items").json()) == before + 3


def test_facts_search(client):
    hits = client.post("/api/facts/search", json={"q": "доставка по России"}).json()
    assert hits and any("достав" in (h.get("title", "") + h.get("body", "")).lower() for h in hits)


def test_blog_and_zen_rss(client):
    blog = client.get("/blog")
    assert blog.status_code == 200 and "Северная обжарка" in blog.text
    rss = client.get("/rss/zen.xml")
    assert rss.status_code == 200
    assert "<rss" in rss.text and "<item>" in rss.text
    assert "content:encoded" in rss.text


def test_analytics(client):
    a = client.get("/api/analytics?days=30").json()
    assert a["totals"]["materials"] > 0
    assert set(a["channels"]) == {"site", "telegram", "vk", "zen"}
    assert len(a["weekdays"]) == 7
