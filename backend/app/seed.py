"""Демо-данные: бренд «Северная обжарка», месяц публикаций, план на 3 недели вперёд.
Все даты считаются от текущего момента, поэтому календарь всегда «живой»."""
from __future__ import annotations

from datetime import timedelta

from . import db, factory, kb, publishers, textkit as tk
from .seed_data import BRAND, FACTS, RUBRICS, TOPICS
from .seed_hero import HERO

# (смещение в днях от сегодня, заголовок из TOPICS, статус)
PAST = [
    (-27, "Как хранить кофе дома, чтобы он не выдыхался"),
    (-26, "Колумбия Уила: универсальное зерно для любого способа"),
    (-25, "Один день обжарщика: как рождается свежий кофе"),
    (-23, "Френч-пресс без горечи и осадка: пошаговый рецепт"),
    (-21, "Мастер-класс по домашнему завариванию: каждую субботу"),
    (-20, "Бразилия или Колумбия: что выбрать для капучино"),
    (-19, "Кофе в турке, как у бариста: 4 правила"),
    (-17, "Как мы отбираем зерно: в продажу попадают 2 образца из 10"),
    (-16, "Эфиопия Иргачеффе: кофе, который пахнет жасмином"),
    (-14, "5 ошибок, из-за которых домашний кофе горчит"),
    (-13, "Новый лот: Кения АА Ньери уже в продаже"),
    (-11, "Аэропресс для начинающих: самый простой рецепт"),
    (-10, "Декаф: можно ли пить кофе вечером и не жалеть"),
    (-9, "Как заварить кофе в воронке V60: рецепт без ошибок"),
    (-7, "Почему кофе кислый: разбираемся с экстракцией"),
    (-6, "Кофе для офиса: привозим, настраиваем, обучаем"),
    (-5, "Гватемала Антигуа: какао и специи для зимы"),
    (-3, "Какая вода нужна для кофе и почему это важно"),
    (-1, "Скидка 10% на подарочные наборы до конца декабря"),
]
FUTURE = [
    (0, "Пряный раф дома: зимний рецепт за 5 минут", "scheduled", "18:00"),
    (1, "Что подарить кофеману на Новый год: 4 идеи", "review", "10:00"),
    (2, "Эспрессо дома: как настроить помол за 3 шота", "scheduled", "10:00"),
    (3, "Набор «Три региона»: кофейное путешествие в коробке", "approved", "10:00"),
    (6, "Почему мы обжариваем только по вторникам и пятницам", "draft", "10:00"),
    (7, "Кения АА Ньери: ягодный кофе для воронки", "draft", "10:00"),
    (8, "Гейзерная кофеварка: почему кофе горчит и как это исправить", "idea", "10:00"),
    (9, "Подарок для тех, кто только начинает варить кофе", "idea", "10:00"),
    (10, "Эфиопия против Кении: два ярких фильтр-кофе", "idea", "10:00"),
    (13, "От ростера на 1 кг до тонны в год: наша история", "idea", "10:00"),
]

COMMENTS = {
    "Что подарить кофеману на Новый год: 4 идеи": [
        ("Мария Кузнецова", "comment", "Добавила сертификаты третьим пунктом, их часто спрашивают в декабре. Ольга, посмотрите, пожалуйста, цены в наборах."),
        ("Ольга Северова", "changes", "Всё верно, только в Telegram оставьте ссылку на раздел подарков, а не на статью."),
        ("Мария Кузнецова", "comment", "Поправила ссылку в версии для Telegram. Жду одобрения."),
    ],
    "Набор «Три региона»: кофейное путешествие в коробке": [
        ("Ольга Северова", "approve", "Одобряю, ставьте на пятницу."),
    ],
}


def run() -> None:
    db.reset()
    db.put("brand", BRAND)
    for name, color, share, desc in RUBRICS:
        db.ex("INSERT INTO rubrics(name, color, share, description) VALUES(?,?,?,?)", (name, color, share, desc))
    t = db.iso()
    for title, kind, tags, body in FACTS:
        db.ex("INSERT INTO facts(title, body, tags, kind, updated_at) VALUES(?,?,?,?,?)", (title, body, tags, kind, t))
    kb.INDEX.ensure()
    db.put("schedule", {"per_week": 5, "time": "10:00"})
    db.put("channels_cfg", {"telegram": {"chat": "@severobzharka"}, "vk": {"group_id": "218400417"},
                            "zen": {"channel": "severobzharka"}})
    rub_by_name = {r["name"]: r["id"] for r in db.q("SELECT id, name FROM rubrics")}
    topic = {t[2]: t for t in TOPICS}
    today = db.now().replace(hour=10, minute=0, second=0)

    def make(title: str, when, author="AI"):
        rub, fmt, _, kw = topic[title]
        iid = factory.new_item(title, rub_by_name[rub], fmt, kw, db.iso(when), "idea", author)
        return iid

    for off, title in PAST:
        when = today + timedelta(days=off)
        iid = make(title, when)
        factory.write_item(iid, "Мария Кузнецова")
        apply_hero(iid, title)
        it = db.one("SELECT * FROM items WHERE id=?", (iid,))
        q = db.unj(it["quality"], {}).get("score", 85)
        age = min(1.0, (-off) / 5)  # свежие посты ещё набирают просмотры
        for v in db.q("SELECT * FROM variants WHERE item_id=?", (iid,)):
            if not v["enabled"]:
                continue
            st = publishers.demo_stats(v["channel"], f"{iid}{title}", q)
            st = {k: int(x * (0.35 + 0.65 * age)) for k, x in st.items()}
            url = {"site": f"/blog/{db.unj(it['meta'], {}).get('slug')}",
                   "telegram": f"https://t.me/severobzharka/{400 + iid}",
                   "vk": f"https://vk.com/wall-218400417_{1200 + iid}", "zen": "https://dzen.ru/severobzharka"}[v["channel"]]
            db.ex("UPDATE variants SET status='published', url=?, published_at=?, stats=? WHERE id=?",
                  (url, db.iso(when + timedelta(minutes=1)), db.j(st), v["id"]))
            publishers.log(iid, v["channel"], "publish", title, "demo", url)
            db.ex("UPDATE publish_log SET created_at=? WHERE id=(SELECT MAX(id) FROM publish_log)",
                  (db.iso(when + timedelta(minutes=1)),))
        db.ex("UPDATE items SET status='published', created_at=?, updated_at=? WHERE id=?",
              (db.iso(when - timedelta(days=4)), db.iso(when), iid))
        db.ex("UPDATE comments SET created_at=? WHERE item_id=?", (db.iso(when - timedelta(days=3)), iid))
        factory.comment(iid, "Автопилот", "Опубликовано во всех выбранных каналах", "system")
        db.ex("UPDATE comments SET created_at=? WHERE item_id=? AND author='Автопилот'", (db.iso(when), iid))

    for off, title, status, hm in FUTURE:
        if status is None:
            continue
        h, m = (int(x) for x in hm.split(":"))
        when = (today + timedelta(days=off)).replace(hour=h, minute=m)
        if when <= db.now():
            when = db.now().replace(second=0) + timedelta(hours=3)
        iid = make(title, when)
        if status != "idea":
            factory.write_item(iid, "Мария Кузнецова")
            apply_hero(iid, title)
        db.ex("UPDATE items SET status=? WHERE id=?", (status, iid))
        for author, kind, text in COMMENTS.get(title, []):
            factory.comment(iid, author, text, kind)
        if status == "scheduled":
            factory.comment(iid, "Ольга Северова", f"Одобрено и поставлено в расписание на {factory.fmt_dt(db.iso(when))}", "approve")
        # история правдоподобная: события растянуты по последним суткам, а не в одну минуту
        base = db.now().replace(second=0, microsecond=0) - timedelta(hours=20 + (iid % 5) * 7, minutes=(iid * 13) % 50)
        cs = db.q("SELECT id FROM comments WHERE item_id=? ORDER BY id", (iid,))
        for k, c in enumerate(cs):
            db.ex("UPDATE comments SET created_at=? WHERE id=?", (db.iso(base + timedelta(minutes=40 + k * (95 + iid % 4 * 20))), c["id"]))
        db.ex("UPDATE items SET created_at=?, updated_at=? WHERE id=?",
              (db.iso(base), db.iso(base + timedelta(minutes=40 + max(0, len(cs) - 1) * (95 + iid % 4 * 20))), iid))
    # Дзен отключён у новостей: короткие анонсы туда не идут
    db.ex("""UPDATE variants SET enabled=0 WHERE channel='zen' AND status!='published' AND item_id IN
             (SELECT id FROM items WHERE format='news')""")


def apply_hero(iid: int, title: str) -> None:
    h = HERO.get(title)
    if not h:
        return
    it = db.one("SELECT * FROM items WHERE id=?", (iid,))
    meta = db.unj(it["meta"], {})
    meta.update(h.get("meta", {}))
    meta["edited"] = True
    db.ex("UPDATE items SET body=?, meta=? WHERE id=?", (h["body"].strip(), db.j(meta), iid))
    for ch, text in h.get("variants", {}).items():
        db.ex("UPDATE variants SET text=? WHERE item_id=? AND channel=?", (text.strip(), iid, ch))
    db.ex("UPDATE variants SET text=? WHERE item_id=? AND channel='site'", (h["body"].strip(), iid))
    factory.recheck(iid)
