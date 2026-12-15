"""Публикация в каналы.

  site      — WordPress REST API (Application Password) или встроенный блог /blog, если WordPress не подключён;
  telegram  — Bot API: sendPhoto с подписью (до 1024 симв.) или sendMessage, parse_mode=HTML;
  vk        — API ВКонтакте: загрузка фото на стену + wall.post от имени сообщества;
  zen       — у Дзена нет API публикации: материал попадает в RSS-ленту /rss/zen.xml в формате Дзена,
              Дзен забирает её сам (лента подключается один раз в Студии Дзена → Настройки → Свой сайт).

Без ключей каждый канал работает в демо-режиме: публикация имитируется, ссылка и статистика правдоподобные,
всё пишется в журнал. Ключи задаются в .env или в разделе «Каналы» (env имеет приоритет).
"""
from __future__ import annotations

import base64
import hashlib
import os
import random

import httpx

from . import db, textkit as tk

ENV = {
    "site": {"url": "WP_URL", "user": "WP_USER", "password": "WP_APP_PASSWORD"},
    "telegram": {"token": "TELEGRAM_BOT_TOKEN", "chat": "TELEGRAM_CHANNEL"},
    "vk": {"token": "VK_TOKEN", "group_id": "VK_GROUP_ID"},
    "zen": {"channel": "ZEN_CHANNEL"},
}
SECRET_FIELDS = {"password", "token"}
PUBLIC_URL = os.getenv("PUBLIC_URL", "").rstrip("/")
VK_V = "5.199"


def cfg(channel: str) -> dict:
    stored = (db.get("channels_cfg", {}) or {}).get(channel, {})
    out = dict(stored)
    for field, env in ENV[channel].items():
        if os.getenv(env, "").strip():
            out[field] = os.getenv(env).strip()
            out.setdefault("_env", []).append(field)
    return out


def is_live(channel: str) -> bool:
    c = cfg(channel)
    need = {"site": ("url", "user", "password"), "telegram": ("token", "chat"), "vk": ("token", "group_id"),
            "zen": ("channel",)}[channel]
    return all(c.get(k) for k in need)


def public_cfg(channel: str) -> dict:
    c = cfg(channel)
    res = {}
    for k, v in c.items():
        if k == "_env":
            continue
        res[k] = ("••••" + str(v)[-4:]) if k in SECRET_FIELDS and v else v
    res["live"] = is_live(channel)
    res["from_env"] = c.get("_env", [])
    return res


def log(item_id, channel, action, payload, status, response):
    db.ex("INSERT INTO publish_log(item_id, channel, action, payload, status, response, created_at) VALUES(?,?,?,?,?,?,?)",
          (item_id, channel, action, tk.clip(payload or "", 400), status, tk.clip(str(response or ""), 400), db.iso()))


def base_url() -> str:
    return PUBLIC_URL or db.get("public_url", "") or ""


def site_link(slug: str) -> str:
    """Ссылка на статью, которая ставится в посты: WordPress или блог на домене бренда."""
    c = cfg("site")
    if is_live("site"):
        return f"{c['url'].rstrip('/')}/{slug}/"
    site = (db.get("brand", {}) or {}).get("site", "").rstrip("/")
    return f"{site or base_url()}/blog/{slug}"


def demo_stats(channel: str, seed: str, quality: int = 80) -> dict:
    rnd = random.Random(hashlib.md5((channel + seed).encode()).hexdigest())
    base = {"site": 900, "telegram": 2600, "vk": 3400, "zen": 4200}[channel] * (0.6 + quality / 200)
    views = int(base * rnd.uniform(0.55, 1.5))
    er = {"site": 0.0, "telegram": 0.045, "vk": 0.038, "zen": 0.03}[channel] * rnd.uniform(0.7, 1.4)
    return {"views": views, "reactions": int(views * er), "shares": int(views * er * rnd.uniform(0.12, 0.3)),
            "clicks": int(views * rnd.uniform(0.02, 0.06)) if channel != "site" else 0,
            "read_time": rnd.randint(95, 260) if channel in ("site", "zen") else 0}


# ---------------------------------------------------------------- отдельные каналы
def publish_site(item: dict, text: str, cover_path) -> dict:
    meta = item["meta"]
    if not is_live("site"):
        return {"ok": True, "demo": True, "url": f"/blog/{meta['slug']}"}
    c = cfg("site")
    auth = "Basic " + base64.b64encode(f"{c['user']}:{c['password']}".encode()).decode()
    api = c["url"].rstrip("/") + "/wp-json/wp/v2"
    media_id = None
    with httpx.Client(timeout=40, headers={"Authorization": auth}) as cl:
        if cover_path and cover_path.exists():
            r = cl.post(f"{api}/media", content=cover_path.read_bytes(),
                        headers={"Content-Type": "image/jpeg", "Content-Disposition": f'attachment; filename="{cover_path.name}"'})
            if r.status_code < 300:
                media_id = r.json().get("id")
        faq = "".join(f"<h3>{tk.inline(f['q'])}</h3><p>{tk.inline(f['a'])}</p>" for f in meta.get("faq", []))
        content = tk.md_to_html(text) + (f"<h2>Частые вопросы</h2>{faq}" if faq else "")
        body = {"title": item["title"], "content": content, "status": "publish", "slug": meta["slug"],
                "excerpt": meta.get("description", "")}
        if media_id:
            body["featured_media"] = media_id
        r = cl.post(f"{api}/posts", json=body)
        r.raise_for_status()
        return {"ok": True, "url": r.json().get("link")}


def publish_telegram(item: dict, text: str, cover_path) -> dict:
    if not is_live("telegram"):
        chan = (cfg("telegram").get("chat") or "@severobzharka").lstrip("@")
        return {"ok": True, "demo": True, "url": f"https://t.me/{chan}/{400 + item['id']}"}
    c = cfg("telegram")
    api = f"https://api.telegram.org/bot{c['token']}"
    html_text = tk.md_to_telegram(text)
    with httpx.Client(timeout=40) as cl:
        if cover_path and cover_path.exists() and tk.visible_len(text) <= 1024:
            r = cl.post(f"{api}/sendPhoto", data={"chat_id": c["chat"], "caption": html_text, "parse_mode": "HTML"},
                        files={"photo": (cover_path.name, cover_path.read_bytes(), "image/jpeg")})
        else:
            r = cl.post(f"{api}/sendMessage", json={"chat_id": c["chat"], "text": html_text, "parse_mode": "HTML"})
        data = r.json()
        if not data.get("ok"):
            raise RuntimeError(data.get("description", "Ошибка Telegram"))
        msg = data["result"]
        uname = msg.get("chat", {}).get("username")
        return {"ok": True, "url": f"https://t.me/{uname}/{msg['message_id']}" if uname else None}


def publish_vk(item: dict, text: str, cover_path) -> dict:
    if not is_live("vk"):
        gid = cfg("vk").get("group_id") or "218400417"
        return {"ok": True, "demo": True, "url": f"https://vk.com/wall-{gid}_{1200 + item['id']}"}
    c = cfg("vk")
    gid = str(c["group_id"]).lstrip("-")
    params = {"access_token": c["token"], "v": VK_V}
    attach = []
    with httpx.Client(timeout=40) as cl:
        if cover_path and cover_path.exists():
            up = cl.get("https://api.vk.com/method/photos.getWallUploadServer", params={**params, "group_id": gid}).json()
            if "response" in up:
                sent = cl.post(up["response"]["upload_url"],
                               files={"photo": (cover_path.name, cover_path.read_bytes(), "image/jpeg")}).json()
                saved = cl.post("https://api.vk.com/method/photos.saveWallPhoto",
                                data={**params, "group_id": gid, **sent}).json()
                if saved.get("response"):
                    p = saved["response"][0]
                    attach.append(f"photo{p['owner_id']}_{p['id']}")
        r = cl.post("https://api.vk.com/method/wall.post", data={
            **params, "owner_id": f"-{gid}", "from_group": 1, "message": tk.md_to_plain(text),
            "attachments": ",".join(attach)}).json()
        if "error" in r:
            raise RuntimeError(r["error"].get("error_msg", "Ошибка ВКонтакте"))
        return {"ok": True, "url": f"https://vk.com/wall-{gid}_{r['response']['post_id']}"}


def publish_zen(item: dict, text: str, cover_path) -> dict:
    # «Публикация» = материал попадает в ленту; Дзен заберёт его по своему расписанию
    chan = cfg("zen").get("channel") or "severobzharka"
    return {"ok": True, "demo": not is_live("zen"), "url": f"https://dzen.ru/{chan}", "note": "Добавлено в RSS-ленту Дзена"}


PUBLISHERS = {"site": publish_site, "telegram": publish_telegram, "vk": publish_vk, "zen": publish_zen}


def test(channel: str) -> dict:
    """Проверка подключения (без публикации)."""
    if not is_live(channel):
        return {"ok": True, "demo": True, "message": "Демо-режим: ключи не заданы, публикации имитируются"}
    c = cfg(channel)
    try:
        if channel == "site":
            auth = "Basic " + base64.b64encode(f"{c['user']}:{c['password']}".encode()).decode()
            r = httpx.get(c["url"].rstrip("/") + "/wp-json/wp/v2/users/me", headers={"Authorization": auth}, timeout=15)
            r.raise_for_status()
            return {"ok": True, "message": f"WordPress: вход выполнен как {r.json().get('name')}"}
        if channel == "telegram":
            me = httpx.get(f"https://api.telegram.org/bot{c['token']}/getMe", timeout=15).json()
            if not me.get("ok"):
                raise RuntimeError(me.get("description"))
            ch = httpx.get(f"https://api.telegram.org/bot{c['token']}/getChat", params={"chat_id": c["chat"]}, timeout=15).json()
            if not ch.get("ok"):
                raise RuntimeError("Бот не видит канал: добавьте его администратором")
            return {"ok": True, "message": f"Бот @{me['result']['username']} готов публиковать в «{ch['result'].get('title')}»"}
        if channel == "vk":
            r = httpx.get("https://api.vk.com/method/groups.getById",
                          params={"access_token": c["token"], "v": VK_V, "group_id": str(c["group_id"]).lstrip("-")}, timeout=15).json()
            if "error" in r:
                raise RuntimeError(r["error"].get("error_msg"))
            g = r["response"]["groups"][0] if isinstance(r["response"], dict) else r["response"][0]
            return {"ok": True, "message": f"Сообщество «{g.get('name')}» подключено"}
        if channel == "zen":
            return {"ok": True, "message": f"Лента для Дзена: {base_url()}/rss/zen.xml"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "message": str(e)[:300]}
    return {"ok": False, "message": "Неизвестный канал"}
