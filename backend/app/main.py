"""ContentFactory API (FastAPI)."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import os
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import covers, db, factory, kb, publishers, public, seed, textkit as tk, writer

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
ACCESS_PASSWORD = os.getenv("ACCESS_PASSWORD", "").strip()
SECRET = os.getenv("SECRET_KEY", "contentfactory-demo-secret")
DEMO_MODE = os.getenv("DEMO_MODE", "1") == "1"
TICK = int(os.getenv("SCHEDULER_INTERVAL", "20"))


async def scheduler():
    while True:
        await asyncio.sleep(TICK)
        try:
            await asyncio.to_thread(factory.tick)
        except Exception:  # noqa: BLE001
            pass


@asynccontextmanager
async def lifespan(_app):
    db.connect()
    if DEMO_MODE and db.one("SELECT COUNT(*) n FROM facts")["n"] == 0:
        seed.run()
    task = asyncio.create_task(scheduler())
    yield
    task.cancel()


app = FastAPI(title="ContentFactory", version="1.0.0", lifespan=lifespan,
              docs_url="/api/docs", openapi_url="/api/openapi.json")


# ---------------------------------------------------------------- доступ
def make_token(user: str) -> str:
    name = base64.urlsafe_b64encode(user.encode()).decode().rstrip("=")
    sig = hmac.new(SECRET.encode(), name.encode(), hashlib.sha256).hexdigest()[:32]
    return f"{name}.{sig}"


def read_token(raw: str) -> str | None:
    if "." not in raw:
        return None
    name, sig = raw.rsplit(".", 1)
    good = hmac.new(SECRET.encode(), name.encode(), hashlib.sha256).hexdigest()[:32]
    if not hmac.compare_digest(good, sig):
        return None
    try:
        return base64.urlsafe_b64decode(name + "=" * (-len(name) % 4)).decode()
    except Exception:  # noqa: BLE001
        return None


def user_from(request: Request) -> str:
    raw = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    u = read_token(raw) if raw else None
    if u:
        return u
    if not ACCESS_PASSWORD:
        return "Редактор"
    raise HTTPException(401, "Нужно войти")


class LoginIn(BaseModel):
    name: str = Field(min_length=2, max_length=40)
    password: str = ""


@app.post("/api/login")
def login(body: LoginIn):
    if ACCESS_PASSWORD and not hmac.compare_digest(body.password, ACCESS_PASSWORD):
        raise HTTPException(401, "Неверный пароль")
    return {"token": make_token(body.name.strip()), "name": body.name.strip()}


@app.get("/api/health")
def health():
    return {"ok": True, "items": db.one("SELECT COUNT(*) n FROM items")["n"], "engine": writer.engine_status()}


@app.get("/api/bootstrap")
def bootstrap(user: str = Depends(user_from)):
    return {
        "user": user, "brand": factory.brand(), "rubrics": list(factory.rubrics().values()),
        "statuses": [{"id": s, "name": factory.STATUS_RU[s]} for s in factory.STATUSES],
        "channels": [{"id": c, "name": factory.CHANNEL_RU[c], "live": publishers.is_live(c)} for c in factory.CHANNELS],
        "formats": [{"id": k, "name": v} for k, v in writer.FORMATS.items()],
        "engine": writer.engine_status(), "image_ai": bool(covers.IMAGE_KEY), "stock": covers.stock_list(),
        "demo": DEMO_MODE, "now": db.iso(), "schedule": db.get("schedule", {"per_week": 5, "time": "10:00"}),
    }


# ---------------------------------------------------------------- обзор
def week_start(d):
    return (d - timedelta(days=d.weekday())).replace(hour=0, minute=0, second=0)


@app.get("/api/dashboard")
def dashboard(user: str = Depends(user_from)):
    now = db.now()
    month_ago = db.iso(now - timedelta(days=30))
    items = [factory.serialize(r) for r in db.q("SELECT * FROM items ORDER BY publish_at")]
    pub30 = [i for i in items if i["status"] == "published" and (i["publish_at"] or "") >= month_ago]
    vs = db.q("SELECT v.*, i.publish_at FROM variants v JOIN items i ON i.id=v.item_id WHERE v.status='published'")
    for v in vs:
        v["stats"] = db.unj(v["stats"], {})
    reach30 = sum(v["stats"].get("views", 0) for v in vs if (v["published_at"] or "") >= month_ago)
    react30 = sum(v["stats"].get("reactions", 0) + v["stats"].get("shares", 0) for v in vs
                  if (v["published_at"] or "") >= month_ago and v["channel"] != "site")
    social30 = sum(v["stats"].get("views", 0) for v in vs if (v["published_at"] or "") >= month_ago and v["channel"] != "site")
    upcoming = [i for i in items if i["status"] != "published" and i["publish_at"] and i["publish_at"] >= db.iso(now)][:6]
    week_end = db.iso(now + timedelta(days=7))
    ready_week = [i for i in items if i["status"] in ("scheduled",) and db.iso(now) <= (i["publish_at"] or "") <= week_end]
    plan_week = [i for i in items if i["status"] != "published" and db.iso(now) <= (i["publish_at"] or "") <= week_end]
    attention = []
    for i in items:
        if i["status"] in ("published", "scheduled") or not i["publish_at"]:
            continue
        hrs = (db.parse(i["publish_at"]) - now).total_seconds() / 3600
        if hrs < 0:
            attention.append({"item": i["id"], "title": i["title"], "kind": "late", "text": "Дата публикации прошла, материал не готов"})
        elif i["status"] == "review":
            attention.append({"item": i["id"], "title": i["title"], "kind": "review", "text": "Ждёт согласования клиента"})
        elif i["status"] == "approved":
            attention.append({"item": i["id"], "title": i["title"], "kind": "approved", "text": "Одобрено, осталось поставить в расписание"})
        elif hrs < 72 and i["status"] in ("idea", "draft"):
            attention.append({"item": i["id"], "title": i["title"], "kind": "soon", "text": "Публикация меньше чем через 3 дня, текст ещё не согласован"})
    for v in db.q("SELECT v.item_id, v.channel, v.error, i.title FROM variants v JOIN items i ON i.id=v.item_id WHERE v.status='failed'"):
        attention.append({"item": v["item_id"], "title": v["title"], "kind": "error",
                          "text": f"{factory.CHANNEL_RU[v['channel']]}: {v['error']}"})
    # охват по неделям и каналам
    # скользящие 7-дневные окна, последнее заканчивается сегодня: столбик «этой недели» не бывает пустым по понедельникам
    tomorrow = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    weeks = [tomorrow - timedelta(days=7 * (k + 1)) for k in range(3, -1, -1)]
    series = {c: [0] * len(weeks) for c in factory.CHANNELS}
    for v in vs:
        if not v["published_at"]:
            continue
        p_at = db.parse(v["published_at"])
        for k, w in enumerate(weeks):
            if w <= p_at < w + timedelta(days=7):
                series[v["channel"]][k] += v["stats"].get("views", 0)
    top = sorted(pub30, key=lambda i: i["views"], reverse=True)[:4]
    nxt = next((i for i in items if i["status"] == "scheduled" and (i["publish_at"] or "") >= db.iso(now)), None)
    pipe = {s: sum(1 for i in items if i["status"] == s) for s in factory.STATUSES}
    return {
        "kpi": {"published": len(pub30), "reach": reach30, "er": round(react30 / social30 * 100, 1) if social30 else 0,
                "review": pipe["review"], "ready_week": len(ready_week), "plan_week": len(plan_week)},
        "upcoming": upcoming, "attention": attention[:6], "top": top, "pipeline": pipe,
        "weeks": [w.date().isoformat() for w in weeks], "series": series,
        "next": {"id": nxt["id"], "title": nxt["title"], "at": nxt["publish_at"]} if nxt else None,
    }


# ---------------------------------------------------------------- материалы
@app.get("/api/items")
def list_items(start: str = "", end: str = "", status: str = "", user: str = Depends(user_from)):
    sql, p = "SELECT * FROM items WHERE 1=1", []
    if start:
        sql += " AND publish_at >= ?"; p.append(start)
    if end:
        sql += " AND publish_at < ?"; p.append(end)
    if status:
        sql += " AND status = ?"; p.append(status)
    rows = db.q(sql + " ORDER BY publish_at", p)
    out = []
    for r in rows:
        it = factory.serialize(r)
        it.pop("body", None)
        out.append(it)
    return out


class ItemIn(BaseModel):
    title: str = Field(min_length=5, max_length=160)
    rubric_id: int
    format: str = "guide"
    keywords: str = ""
    publish_at: str | None = None


@app.post("/api/items")
def create_item(body: ItemIn, user: str = Depends(user_from)):
    iid = factory.new_item(body.title.strip(), body.rubric_id, body.format, body.keywords.strip(), body.publish_at, "idea", user)
    factory.comment(iid, user, "Идея добавлена в план", "system")
    return factory.get_item(iid)


def must(item_id: int) -> dict:
    it = factory.get_item(item_id)
    if not it:
        raise HTTPException(404, "Материал не найден")
    return it


@app.get("/api/items/{item_id}")
def item(item_id: int, user: str = Depends(user_from)):
    return must(item_id)


class ItemPatch(BaseModel):
    title: str | None = None
    rubric_id: int | None = None
    format: str | None = None
    keywords: str | None = None
    publish_at: str | None = None
    body: str | None = None
    seo_title: str | None = None
    description: str | None = None
    slug: str | None = None


@app.patch("/api/items/{item_id}")
def patch_item(item_id: int, body: ItemPatch, user: str = Depends(user_from)):
    it = must(item_id)
    meta = it["meta"]
    fields = body.model_dump(exclude_unset=True)
    for k in ("seo_title", "description", "slug"):
        if k in fields:
            meta[k] = tk.slugify(fields.pop(k)) if k == "slug" else fields.pop(k).strip()
    sets, p = ["meta=?", "updated_at=?"], [db.j(meta), db.iso()]
    for k, v in fields.items():
        sets.append(f"{k}=?"); p.append(v)
    if "body" in fields:
        meta["edited"] = True
        p[0] = db.j(meta)
    db.ex(f"UPDATE items SET {', '.join(sets)} WHERE id=?", p + [item_id])
    if "body" in fields:
        db.ex("UPDATE variants SET text=? WHERE item_id=? AND channel='site'", (fields["body"], item_id))
    if "publish_at" in fields and fields["publish_at"]:
        factory.comment(item_id, user, f"Дата публикации: {factory.fmt_dt(fields['publish_at'])}", "system")
    if it["body"]:
        factory.recheck(item_id)
    return factory.get_item(item_id)


class VariantIn(BaseModel):
    text: str | None = None
    enabled: bool | None = None


@app.put("/api/items/{item_id}/variants/{channel}")
def put_variant(item_id: int, channel: str, body: VariantIn, user: str = Depends(user_from)):
    must(item_id)
    if channel not in factory.CHANNELS:
        raise HTTPException(404, "Нет такого канала")
    if body.text is not None:
        db.ex("UPDATE variants SET text=? WHERE item_id=? AND channel=?", (body.text, item_id, channel))
        it = must(item_id)
        db.ex("UPDATE items SET meta=? WHERE id=?", (db.j({**it["meta"], "edited": True}), item_id))
        if channel == "site":
            db.ex("UPDATE items SET body=? WHERE id=?", (body.text, item_id))
    if body.enabled is not None:
        db.ex("UPDATE variants SET enabled=? WHERE item_id=? AND channel=?", (int(body.enabled), item_id, channel))
    factory.recheck(item_id)
    return factory.get_item(item_id)


@app.delete("/api/items/{item_id}")
def delete_item(item_id: int, user: str = Depends(user_from)):
    it = must(item_id)
    if it["status"] == "published":
        raise HTTPException(400, "Опубликованный материал нельзя удалить")
    db.ex("DELETE FROM items WHERE id=?", (item_id,))
    return {"ok": True}


class WriteIn(BaseModel):
    cover_style: str | None = None


@app.post("/api/items/{item_id}/write")
def write_item(item_id: int, body: WriteIn | None = None, user: str = Depends(user_from)):
    it = must(item_id)
    if it["status"] == "published":
        raise HTTPException(400, "Материал уже опубликован")
    return factory.write_item(item_id, user, body.cover_style if body else None)


class CoverIn(BaseModel):
    style: str = "photo"
    photo: str | None = None


@app.post("/api/items/{item_id}/cover")
def cover(item_id: int, body: CoverIn, user: str = Depends(user_from)):
    it = must(item_id)
    if body.style not in ("photo", "paper", "color", "ai"):
        raise HTTPException(400, "Неизвестный стиль")
    if body.photo and body.photo not in covers.STOCK:
        raise HTTPException(400, "Нет такого фото")
    rub = factory.rubrics().get(it["rubric_id"], {"name": "", "color": "#2f6b4f"})
    name = covers.render(it, rub, factory.brand(), body.style, body.photo)
    db.ex("UPDATE items SET cover=?, cover_style=? WHERE id=?", (name, body.style if body.style != "ai" else "photo", item_id))
    return factory.get_item(item_id)


class StatusIn(BaseModel):
    status: str
    note: str = ""


@app.post("/api/items/{item_id}/status")
def status(item_id: int, body: StatusIn, user: str = Depends(user_from)):
    it = must(item_id)
    if body.status not in ("draft", "review", "approved", "scheduled"):
        raise HTTPException(400, "Недопустимый статус")
    if body.status != "draft" and not it["body"]:
        raise HTTPException(400, "Сначала подготовьте текст")
    if body.status == "scheduled" and not it["publish_at"]:
        raise HTTPException(400, "Укажите дату публикации")
    return factory.set_status(item_id, body.status, user, body.note.strip())


@app.post("/api/items/{item_id}/publish")
def publish_now(item_id: int, user: str = Depends(user_from)):
    it = must(item_id)
    if not it["body"]:
        raise HTTPException(400, "Сначала подготовьте текст")
    return factory.publish(item_id, user)


class CommentIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


@app.post("/api/items/{item_id}/comment")
def add_comment(item_id: int, body: CommentIn, user: str = Depends(user_from)):
    must(item_id)
    factory.comment(item_id, user, body.text.strip())
    return factory.get_item(item_id)


# ---------------------------------------------------------------- план и пакетная генерация
class PlanIn(BaseModel):
    weeks: int = Field(2, ge=1, le=8)
    per_week: int = Field(5, ge=1, le=7)
    time: str = Field("10:00", pattern=r"^\d{2}:\d{2}$")


@app.post("/api/plan")
def make_plan(body: PlanIn, user: str = Depends(user_from)):
    db.put("schedule", {"per_week": body.per_week, "time": body.time})
    last = db.one("SELECT MAX(publish_at) m FROM items")["m"]
    start = max(db.now(), db.parse(last)) if last else db.now()
    ids = factory.plan(start, body.weeks, body.per_week, body.time)
    return {"created": len(ids), "ids": ids, "items": [factory.get_item(i, False) for i in ids]}


class BatchIn(BaseModel):
    ids: list[int] = []


@app.post("/api/batch/write")
def batch(body: BatchIn, user: str = Depends(user_from)):
    ids = body.ids or [r["id"] for r in db.q("SELECT id FROM items WHERE status='idea' ORDER BY publish_at")]
    if not ids:
        raise HTTPException(400, "Нет идей без текста")
    return {"job": factory.run_batch(ids, user), "total": len(ids)}


@app.get("/api/jobs/{job_id}")
def job(job_id: str, user: str = Depends(user_from)):
    j = factory.JOBS.get(job_id)
    if not j:
        raise HTTPException(404, "Задача не найдена")
    return j


# ---------------------------------------------------------------- факты
class FactIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    body: str = Field(min_length=10, max_length=3000)
    tags: str = ""
    kind: str = "fact"


@app.get("/api/facts")
def facts(user: str = Depends(user_from)):
    return db.q("SELECT * FROM facts ORDER BY kind, id")


@app.post("/api/facts")
def add_fact(body: FactIn, user: str = Depends(user_from)):
    fid = db.ex("INSERT INTO facts(title, body, tags, kind, updated_at) VALUES(?,?,?,?,?)",
                (body.title.strip(), body.body.strip(), body.tags.strip(), body.kind, db.iso()))
    return db.one("SELECT * FROM facts WHERE id=?", (fid,))


@app.put("/api/facts/{fid}")
def edit_fact(fid: int, body: FactIn, user: str = Depends(user_from)):
    db.ex("UPDATE facts SET title=?, body=?, tags=?, kind=?, updated_at=? WHERE id=?",
          (body.title.strip(), body.body.strip(), body.tags.strip(), body.kind, db.iso(), fid))
    return db.one("SELECT * FROM facts WHERE id=?", (fid,))


@app.delete("/api/facts/{fid}")
def del_fact(fid: int, user: str = Depends(user_from)):
    db.ex("DELETE FROM facts WHERE id=?", (fid,))
    db.ex("UPDATE facts SET updated_at=? WHERE id=(SELECT MAX(id) FROM facts)", (db.iso(),))
    return {"ok": True}


class SearchIn(BaseModel):
    q: str = Field(min_length=2, max_length=200)
    format: str = "guide"


@app.post("/api/facts/search")
def search_facts(body: SearchIn, user: str = Depends(user_from)):
    return writer.pick_facts(body.q, "", body.format)


# ---------------------------------------------------------------- бренд
@app.get("/api/brand")
def get_brand(user: str = Depends(user_from)):
    return {"brand": factory.brand(), "rubrics": list(factory.rubrics().values())}


@app.put("/api/brand")
def put_brand(body: dict, user: str = Depends(user_from)):
    b = factory.brand()
    allowed = {"name", "about", "audience", "tone", "address", "avoid", "cta", "site", "hashtags", "author",
               "editor", "client", "posts_per_week", "approval", "channels"}
    for k, v in body.items():
        if k in allowed:
            b[k] = v
    db.put("brand", b)
    return b


class RubricIn(BaseModel):
    id: int | None = None
    name: str
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    share: int = Field(ge=0, le=100)
    description: str = ""


@app.put("/api/rubrics")
def put_rubrics(body: list[RubricIn], user: str = Depends(user_from)):
    keep = []
    for r in body:
        if r.id:
            db.ex("UPDATE rubrics SET name=?, color=?, share=?, description=? WHERE id=?",
                  (r.name, r.color, r.share, r.description, r.id))
            keep.append(r.id)
        else:
            keep.append(db.ex("INSERT INTO rubrics(name, color, share, description) VALUES(?,?,?,?)",
                              (r.name, r.color, r.share, r.description)))
    return list(factory.rubrics().values())


# ---------------------------------------------------------------- каналы
@app.get("/api/channels")
def channels(user: str = Depends(user_from)):
    return {c: publishers.public_cfg(c) for c in factory.CHANNELS}


@app.put("/api/channels/{channel}")
def put_channel(channel: str, body: dict, user: str = Depends(user_from)):
    if channel not in factory.CHANNELS:
        raise HTTPException(404, "Нет такого канала")
    allc = db.get("channels_cfg", {}) or {}
    cur = allc.get(channel, {})
    for field in publishers.ENV[channel]:
        if field in body:
            v = str(body[field] or "").strip()
            if field in publishers.SECRET_FIELDS and v.startswith("••••"):
                continue  # маска, значение не менялось
            cur[field] = v
    allc[channel] = cur
    db.put("channels_cfg", allc)
    return publishers.public_cfg(channel)


@app.post("/api/channels/{channel}/test")
def test_channel(channel: str, user: str = Depends(user_from)):
    if channel not in factory.CHANNELS:
        raise HTTPException(404, "Нет такого канала")
    return publishers.test(channel)


@app.get("/api/log")
def publish_log(user: str = Depends(user_from)):
    rows = db.q("""SELECT l.*, i.title FROM publish_log l LEFT JOIN items i ON i.id=l.item_id
                   ORDER BY l.created_at DESC, l.id DESC LIMIT 40""")
    return rows


# ---------------------------------------------------------------- аналитика
@app.get("/api/analytics")
def analytics(days: int = 30, user: str = Depends(user_from)):
    since = db.iso(db.now() - timedelta(days=days))
    rows = db.q("""SELECT v.channel, v.stats, v.published_at, i.id, i.title, i.rubric_id, i.format, i.cover
                   FROM variants v JOIN items i ON i.id=v.item_id WHERE v.status='published' AND v.published_at >= ?""", (since,))
    rubs = factory.rubrics()
    ch = {c: {"posts": 0, "views": 0, "reactions": 0, "shares": 0, "clicks": 0} for c in factory.CHANNELS}
    by_rub = defaultdict(lambda: {"posts": set(), "views": 0, "reactions": 0})
    by_fmt = defaultdict(lambda: {"posts": set(), "views": 0})
    by_item = defaultdict(lambda: {"views": 0, "reactions": 0, "clicks": 0, "channels": {}})
    by_day = defaultdict(lambda: {"posts": 0, "views": 0})
    for r in rows:
        s = db.unj(r["stats"], {})
        c = ch[r["channel"]]
        c["posts"] += 1
        for k in ("views", "reactions", "shares", "clicks"):
            c[k] += s.get(k, 0)
        rb = rubs.get(r["rubric_id"], {"name": "Без рубрики"})["name"]
        by_rub[rb]["posts"].add(r["id"]); by_rub[rb]["views"] += s.get("views", 0)
        by_rub[rb]["reactions"] += s.get("reactions", 0)
        by_fmt[r["format"]]["posts"].add(r["id"]); by_fmt[r["format"]]["views"] += s.get("views", 0)
        bi = by_item[r["id"]]
        bi.update(id=r["id"], title=r["title"], cover=f"/media/{r['cover']}" if r["cover"] else None,
                  rubric=rb, published_at=min(bi.get("published_at") or r["published_at"], r["published_at"]))
        bi["views"] += s.get("views", 0); bi["reactions"] += s.get("reactions", 0); bi["clicks"] += s.get("clicks", 0)
        bi["channels"][r["channel"]] = s.get("views", 0)
        if r["channel"] != "site":
            wd = db.parse(r["published_at"]).weekday()
            by_day[wd]["posts"] += 1; by_day[wd]["views"] += s.get("views", 0)
    for c in ch.values():
        c["er"] = round((c["reactions"] + c["shares"]) / c["views"] * 100, 1) if c["views"] else 0
    for r in rubs.values():
        by_rub[r["name"]]  # все рубрики в таблице, даже без публикаций за период
    rub_rows = [{"name": k, "color": next((r["color"] for r in rubs.values() if r["name"] == k), "#999"),
                 "posts": len(v["posts"]), "views": v["views"], "avg": round(v["views"] / max(1, len(v["posts"]))),
                 "share_plan": next((r["share"] for r in rubs.values() if r["name"] == k), 0)} for k, v in by_rub.items()]
    total_posts = sum(r["posts"] for r in rub_rows) or 1
    for r in rub_rows:
        r["share_fact"] = round(r["posts"] / total_posts * 100)
    clicks = sum(c["clicks"] for c in ch.values())
    return {
        "days": days, "channels": ch, "rubrics": sorted(rub_rows, key=lambda r: -r["avg"]),
        "formats": sorted([{"id": k, "name": writer.FORMATS.get(k, k), "posts": len(v["posts"]),
                            "avg": round(v["views"] / max(1, len(v["posts"])))} for k, v in by_fmt.items()], key=lambda r: -r["avg"]),
        "top": sorted(by_item.values(), key=lambda r: -r["views"])[:8],
        "weekdays": [{"day": d, "avg": round(by_day[d]["views"] / by_day[d]["posts"]) if by_day[d]["posts"] else 0} for d in range(7)],
        "totals": {"views": sum(c["views"] for c in ch.values()), "materials": len(by_item), "clicks": clicks,
                   "hours_saved": round(len(by_item) * 2.5)},
    }


# ---------------------------------------------------------------- демо
@app.post("/api/demo/reset")
def demo_reset(user: str = Depends(user_from)):
    if not DEMO_MODE:
        raise HTTPException(403, "Сброс доступен только в демо-режиме")
    seed.run()
    kb.INDEX.ensure()
    return {"ok": True}


@app.post("/api/demo/tick")
def demo_tick(user: str = Depends(user_from)):
    return {"published": factory.tick()}


# ---------------------------------------------------------------- публичные страницы
@app.get("/review/{token}", response_class=HTMLResponse)
def review_page(token: str):
    it = db.one("SELECT id FROM items WHERE review_token=?", (token,))
    if not it:
        raise HTTPException(404, "Ссылка устарела")
    return public.review(factory.get_item(it["id"]), factory.brand())


class ReviewIn(BaseModel):
    action: str = Field(pattern="^(approve|changes)$")
    name: str = Field(min_length=2, max_length=60)
    text: str = Field("", max_length=2000)


@app.post("/api/review/{token}")
def review_action(token: str, body: ReviewIn):
    it = db.one("SELECT id, status FROM items WHERE review_token=?", (token,))
    if not it:
        raise HTTPException(404, "Ссылка устарела")
    if it["status"] == "published":
        raise HTTPException(400, "Материал уже опубликован")
    if body.action == "approve":
        factory.set_status(it["id"], "approved", body.name.strip(), body.text.strip())
    else:
        if not body.text.strip():
            raise HTTPException(400, "Опишите, что поправить")
        db.ex("UPDATE items SET status='draft' WHERE id=?", (it["id"],))
        factory.comment(it["id"], body.name.strip(), body.text.strip(), "changes")
    return {"ok": True, "status": db.one("SELECT status FROM items WHERE id=?", (it["id"],))["status"]}


@app.get("/blog", response_class=HTMLResponse)
def blog_index():
    rows = [factory.get_item(r["id"]) for r in db.q("SELECT id FROM items WHERE status='published' ORDER BY publish_at DESC")]
    return public.blog_index(rows, factory.brand(), list(factory.rubrics().values()))


@app.get("/blog/{slug}", response_class=HTMLResponse)
def blog_post(slug: str):
    for r in db.q("SELECT id, meta FROM items WHERE status='published' ORDER BY publish_at DESC"):
        if db.unj(r["meta"], {}).get("slug") == slug:
            it = factory.get_item(r["id"])
            more = [factory.get_item(x["id"], False) for x in db.q(
                "SELECT id FROM items WHERE status='published' AND rubric_id=? AND id!=? ORDER BY publish_at DESC LIMIT 3",
                (it["rubric_id"], it["id"]))]
            return public.blog_post(it, factory.brand(), factory.rubrics(), more)
    raise HTTPException(404, "Статья не найдена")


@app.get("/rss/zen.xml")
def zen_rss(request: Request):
    base = publishers.base_url() or str(request.base_url).rstrip("/")
    rows = [factory.get_item(r["id"]) for r in db.q(
        "SELECT id FROM items WHERE status='published' ORDER BY publish_at DESC LIMIT 30")]
    rows = [r for r in rows if r["variants"].get("zen", {}).get("enabled") and r["variants"]["zen"]["status"] == "published"]
    return Response(public.zen_rss(rows, factory.brand(), base), media_type="application/rss+xml; charset=utf-8")


@app.get("/media/{name}")
def media(name: str):
    p = (db.MEDIA_DIR / name).resolve()
    if p.parent != db.MEDIA_DIR.resolve() or not p.exists():
        raise HTTPException(404)
    return FileResponse(p, headers={"Cache-Control": "public, max-age=86400"})


@app.get("/stock/{name}")
def stock(name: str):
    if name not in covers.STOCK:
        raise HTTPException(404)
    return FileResponse(covers.STOCK_DIR / name, headers={"Cache-Control": "public, max-age=86400"})


@app.get("/")
def index():
    return FileResponse(WEB_DIR / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")
