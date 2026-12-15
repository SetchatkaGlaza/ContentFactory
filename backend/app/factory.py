"""Логика конвейера: план → текст → обложка → согласование → расписание → публикация."""
from __future__ import annotations

import secrets
import threading
import traceback
from datetime import datetime, timedelta

from . import covers, db, kb, publishers, textkit as tk, writer
from .seed_data import PLAN_TOPICS, TOPICS

STATUSES = ["idea", "draft", "review", "approved", "scheduled", "published"]
STATUS_RU = {"idea": "Идея", "draft": "Черновик", "review": "На согласовании", "approved": "Одобрено",
             "scheduled": "Запланировано", "published": "Опубликовано", "failed": "Ошибка"}
CHANNELS = ["site", "telegram", "vk", "zen"]
CHANNEL_RU = {"site": "Сайт", "telegram": "Telegram", "vk": "ВКонтакте", "zen": "Дзен"}
DAYS_BY_COUNT = {1: [2], 2: [1, 4], 3: [0, 2, 4], 4: [0, 1, 3, 4], 5: [0, 1, 2, 3, 4], 6: [0, 1, 2, 3, 4, 5],
                 7: [0, 1, 2, 3, 4, 5, 6]}


def brand() -> dict:
    return db.get("brand", {})


def rubrics() -> dict[int, dict]:
    return {r["id"]: r for r in db.q("SELECT * FROM rubrics ORDER BY id")}


def comment(item_id: int, author: str, text: str, kind: str = "comment") -> None:
    db.ex("INSERT INTO comments(item_id, author, kind, text, created_at) VALUES(?,?,?,?,?)",
          (item_id, author, kind, text, db.iso()))


def get_item(item_id: int, full: bool = True) -> dict | None:
    it = db.one("SELECT * FROM items WHERE id=?", (item_id,))
    if not it:
        return None
    return serialize(it, full)


def serialize(it: dict, full: bool = False) -> dict:
    it = dict(it)
    it["meta"] = db.unj(it["meta"], {})
    it["quality"] = db.unj(it["quality"], {})
    it["status_ru"] = STATUS_RU.get(it["status"], it["status"])
    it["format_ru"] = writer.FORMATS.get(it["format"], it["format"])
    it["cover_url"] = f"/media/{it['cover']}" if it.get("cover") else None
    vs = db.q("SELECT * FROM variants WHERE item_id=? ORDER BY id", (it["id"],))
    for v in vs:
        v["stats"] = db.unj(v["stats"], {})
    it["channels"] = {v["channel"]: {"enabled": bool(v["enabled"]), "status": v["status"], "url": v["url"]} for v in vs}
    it["views"] = sum(v["stats"].get("views", 0) for v in vs)
    if full:
        it["variants"] = {v["channel"]: v for v in vs}
        for v in vs:
            v["html"] = tk.md_to_html(v["text"]) if v["channel"] in ("site", "zen") else None
            v["tg_html"] = tk.md_to_telegram(v["text"]) if v["channel"] == "telegram" else None
            v["length"] = tk.visible_len(v["text"])
        it["body_html"] = tk.md_to_html(it["body"])
        it["comments"] = db.q("SELECT * FROM comments WHERE item_id=? ORDER BY id", (it["id"],))
        ids = it["meta"].get("facts", [])
        it["facts"] = db.q(f"SELECT id, title, kind, body FROM facts WHERE id IN ({','.join('?' * len(ids))})", ids) if ids else []
        slug = it["meta"].get("slug") or tk.slugify(it["title"])
        it["link"] = publishers.site_link(slug)
        it["blog_url"] = it["link"] if publishers.is_live("site") else f"/blog/{slug}"
    return it


def new_item(title: str, rubric_id: int, fmt: str = "guide", keywords: str = "", publish_at: str | None = None,
             status: str = "idea", author: str = "AI") -> int:
    t = db.iso()
    iid = db.ex("""INSERT INTO items(title, rubric_id, format, keywords, status, publish_at, author, review_token, meta,
                   created_at, updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (title, rubric_id, fmt, keywords, status, publish_at, author, secrets.token_urlsafe(9),
                 db.j({"slug": tk.slugify(title)}), t, t))
    on = brand().get("channels", {})
    for ch in CHANNELS:
        db.ex("INSERT INTO variants(item_id, channel, enabled) VALUES(?,?,?)", (iid, ch, int(on.get(ch, True))))
    return iid


def recheck(item_id: int) -> dict:
    it = db.one("SELECT * FROM items WHERE id=?", (item_id,))
    it["meta"] = db.unj(it["meta"], {})
    vs = {v["channel"]: v["text"] for v in db.q("SELECT channel, text FROM variants WHERE item_id=? AND enabled=1", (item_id,))}
    vs.pop("site", None)
    q = tk.quality(it, vs, brand(), writer.facts_text())
    db.ex("UPDATE items SET quality=? WHERE id=?", (db.j(q), item_id))
    return q


def write_item(item_id: int, author: str = "AI", cover_style: str | None = None) -> dict:
    it = db.one("SELECT * FROM items WHERE id=?", (item_id,))
    rub = rubrics().get(it["rubric_id"], {"name": "", "color": "#2f6b4f"})
    b = brand()
    old_meta = db.unj(it["meta"], {})
    slug = old_meta.get("slug") or tk.slugify(it["title"])
    res = writer.write(it, b, rub["name"], publishers.site_link(slug))
    meta = {**res["meta"], "format": it["format"]}
    status = it["status"] if it["status"] not in ("idea", "failed") else "draft"
    db.ex("UPDATE items SET body=?, meta=?, status=?, updated_at=? WHERE id=?",
          (res["body"], db.j(meta), status, db.iso(), item_id))
    for ch, text in res["variants"].items():
        db.ex("UPDATE variants SET text=?, status='pending', error=NULL WHERE item_id=? AND channel=?", (text, item_id, ch))
    style = cover_style or it.get("cover_style") or "photo"
    fresh = dict(it, id=item_id)
    name = covers.render(fresh, rub, b, style)
    db.ex("UPDATE items SET cover=?, cover_style=? WHERE id=?", (name, style, item_id))
    engine = "нейросеть" if meta.get("engine") == "llm" else "демо-движок"
    comment(item_id, author, f"Текст, версии для каналов и обложка подготовлены ({engine}, фактов: {len(meta['facts'])})", "system")
    recheck(item_id)
    if not b.get("approval", True) and status == "draft" and it["publish_at"]:
        db.ex("UPDATE items SET status='scheduled' WHERE id=?", (item_id,))
    return get_item(item_id)


def set_status(item_id: int, status: str, author: str, note: str = "") -> dict:
    it = db.one("SELECT * FROM items WHERE id=?", (item_id,))
    if status == "approved" and it["publish_at"]:
        status = "scheduled"
    db.ex("UPDATE items SET status=?, updated_at=? WHERE id=?", (status, db.iso(), item_id))
    text = {"review": "Отправлено на согласование", "approved": "Материал одобрен",
            "scheduled": "Одобрено и поставлено в расписание", "draft": "Возвращено в черновики"}.get(status, STATUS_RU.get(status, status))
    if it["publish_at"] and status == "scheduled":
        text += f" на {fmt_dt(it['publish_at'])}"
    comment(item_id, author, text + (f": {note}" if note else ""), "approve" if status in ("approved", "scheduled") else "system")
    return get_item(item_id)


MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]


def fmt_dt(s: str) -> str:
    d = db.parse(s)
    return f"{d.day} {MONTHS[d.month - 1]}, {d:%H:%M}"


# ---------------------------------------------------------------- публикация
_pub_lock = threading.Lock()


def publish(item_id: int, author: str = "Автопилот") -> dict:
    with _pub_lock:
        it = get_item(item_id)
        if not it["body"]:
            raise ValueError("Сначала нужно подготовить текст")
        cover_path = db.MEDIA_DIR / it["cover"] if it.get("cover") else None
        ok_all = True
        q = it["quality"].get("score", 80)
        for ch, v in it["variants"].items():
            if not v["enabled"] or v["status"] == "published":
                continue
            try:
                res = publishers.PUBLISHERS[ch](it, v["text"], cover_path)
                stats = publishers.demo_stats(ch, f"{item_id}{it['title']}", q) if res.get("demo") else {}
                if res.get("demo"):  # только что вышло: показываем первые часы
                    stats = {k: int(val * 0.08) for k, val in stats.items()}
                db.ex("UPDATE variants SET status='published', url=?, published_at=?, error=NULL, stats=? WHERE id=?",
                      (res.get("url"), db.iso(), db.j(stats), v["id"]))
                publishers.log(item_id, ch, "publish", it["title"], "demo" if res.get("demo") else "ok",
                               res.get("note") or res.get("url"))
            except Exception as e:  # noqa: BLE001
                ok_all = False
                db.ex("UPDATE variants SET status='failed', error=? WHERE id=?", (str(e)[:300], v["id"]))
                publishers.log(item_id, ch, "publish", it["title"], "error", str(e))
                traceback.print_exc()
        status = "published" if ok_all else "failed"
        upd = "UPDATE items SET status=?, updated_at=?" + (", publish_at=?" if ok_all and (not it["publish_at"] or db.parse(it["publish_at"]) > db.now()) else "") + " WHERE id=?"
        params = (status, db.iso()) + ((db.iso(),) if "publish_at=?" in upd else ()) + (item_id,)
        db.ex(upd, params)
        comment(item_id, author, "Опубликовано во всех выбранных каналах" if ok_all else "Часть каналов вернула ошибку, подробности в журнале", "system")
        return get_item(item_id)


def due_items() -> list[int]:
    return [r["id"] for r in db.q("SELECT id FROM items WHERE status='scheduled' AND publish_at <= ?", (db.iso(),))]


def tick() -> int:
    n = 0
    for iid in due_items():
        try:
            publish(iid)
            n += 1
        except Exception:  # noqa: BLE001
            traceback.print_exc()
    return n


# ---------------------------------------------------------------- план
def topic_bank() -> list[tuple[str, str, str, str]]:
    """Темы из банка + темы, собранные из фактов. Уже использованные заголовки исключаются."""
    bank = list(TOPICS) + list(PLAN_TOPICS)
    for f in db.q("SELECT title, kind, tags FROM facts ORDER BY id"):
        t, k = f["title"], f["kind"]
        if k == "product":
            bank.append(("Сорта и регионы", "review", f"{t}: как заварить и с чем пить", f["tags"].split()[0] + " " + f["tags"].split()[1]))
        elif k == "recipe":
            name = t.removeprefix("Рецепт: ")
            bank.append(("Как заварить", "guide", f"Рецепт недели: {name} за 5 минут", name))
        elif k == "tip":
            bank.append(("Как заварить", "list", f"Совет бариста: {t[:1].lower() + t[1:]}", " ".join(f["tags"].split()[:2])))
    used = {r["title"].lower() for r in db.q("SELECT title FROM items")}
    seen, out = set(), []
    for row in bank:
        if row[2].lower() not in used and row[2].lower() not in seen:
            seen.add(row[2].lower())
            out.append(row)
    return out


def plan(start: datetime, weeks: int, per_week: int, time_hm: str = "10:00") -> list[int]:
    rubs = {r["name"]: r for r in rubrics().values()}
    bank = topic_bank()
    hh, mm = (int(x) for x in time_hm.split(":"))
    days = DAYS_BY_COUNT.get(per_week, DAYS_BY_COUNT[3])
    slots = []
    monday = (start - timedelta(days=start.weekday())).replace(hour=hh, minute=mm, second=0, microsecond=0)
    want = weeks * per_week
    # идём по неделям от текущей, пока не наберём weeks × per_week свободных дней
    # (если план стартует в середине недели, хвост переносится на следующую)
    for w in range(weeks + 3):
        for d in days:
            t = monday + timedelta(weeks=w, days=d)
            if len(slots) < want and t > start and \
                    not db.one("SELECT id FROM items WHERE substr(publish_at,1,10)=?", (t.date().isoformat(),)):
                slots.append(t)
    counts = {name: 0 for name in rubs}
    for r in db.q("SELECT r.name, COUNT(*) n FROM items i JOIN rubrics r ON r.id=i.rubric_id GROUP BY r.name"):
        counts[r["name"]] = r["n"]
    created = []
    for t in slots:
        if not bank:
            break
        total = sum(counts.values()) + 1
        # рубрика с наибольшим отставанием от целевой доли
        need = sorted(rubs.values(), key=lambda r: counts.get(r["name"], 0) / total - r["share"] / 100)
        chosen = None
        for r in need:
            chosen = next((b for b in bank if b[0] == r["name"]), None)
            if chosen:
                break
        chosen = chosen or bank[0]
        bank.remove(chosen)
        rub = rubs.get(chosen[0]) or next(iter(rubs.values()))
        iid = new_item(chosen[2], rub["id"], chosen[1], chosen[3], db.iso(t))
        counts[rub["name"]] = counts.get(rub["name"], 0) + 1
        created.append(iid)
    return created


# ---------------------------------------------------------------- фоновые задачи
JOBS: dict[str, dict] = {}


def run_batch(ids: list[int], author: str) -> str:
    jid = secrets.token_hex(4)
    JOBS[jid] = {"total": len(ids), "done": 0, "current": None, "finished": False}

    def work():
        for iid in ids:
            it = db.one("SELECT title FROM items WHERE id=?", (iid,))
            JOBS[jid]["current"] = it["title"] if it else None
            try:
                write_item(iid, author)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
            JOBS[jid]["done"] += 1
        JOBS[jid]["finished"] = True
        JOBS[jid]["current"] = None

    threading.Thread(target=work, daemon=True).start()
    return jid
