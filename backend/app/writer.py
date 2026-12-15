"""Генератор контента.

Два движка с одинаковым результатом (статья + SEO + FAQ + версии для Telegram, ВК и Дзена):
  • демо-движок без нейросети: собирает материал из базы фактов бренда по шаблонам формата.
    Ничего не выдумывает: каждое предложение с цифрой взято из фактов.
  • LLM-движок: любой OpenAI-совместимый API (OpenAI, OpenRouter, polza.ai, YandexGPT-прокси).
    Получает голос бренда и найденные факты, возвращает JSON. Если ответ невалиден, не прошёл
    сверку цифр или API недоступен, автоматически используется демо-движок.
"""
from __future__ import annotations

import json
import os
import re

import httpx

from . import db, kb, textkit as tk

API_KEY = os.getenv("LLM_API_KEY", "").strip()
BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
TIMEOUT = float(os.getenv("LLM_TIMEOUT", "60"))

FORMATS = {
    "guide": "Инструкция",
    "list": "Подборка",
    "review": "Обзор",
    "compare": "Сравнение",
    "news": "Новость",
    "story": "История",
}

FAQ_Q = {
    "Как хранить зерно": "Где хранить кофе дома?",
    "Когда кофе вкуснее всего": "Сколько дней после обжарки кофе вкуснее всего?",
    "Помол перед завариванием": "Можно ли купить уже молотый кофе?",
    "Какая вода нужна": "Какую воду лучше брать для кофе?",
    "Частые ошибки дома": "Почему дома кофе получается горьким?",
    "Кислый или горький кофе": "Что делать, если кофе кислый?",
    "Доставка": "Как быстро вы доставляете?",
    "Свежесть обжарки": "Насколько свежее зерно приходит в посылке?",
    "Кофейни": "Где можно купить зерно в Вологде?",
    "Программа лояльности": "Есть ли бонусы для постоянных покупателей?",
    "Корпоративным клиентам": "Можно ли заказать кофе в офис?",
    "Подарочный сертификат": "Есть ли подарочные сертификаты?",
    "Мастер-классы": "Где научиться варить кофе дома?",
}


def llm_enabled() -> bool:
    return bool(API_KEY)


def engine_status() -> dict:
    return {"llm": llm_enabled(), "model": MODEL if llm_enabled() else None,
            "label": f"Нейросеть · {MODEL}" if llm_enabled() else "Демо-движок · сборка из фактов"}


# ---------------------------------------------------------------- подбор фактов
CAPS = {  # сколько фактов каждого типа берёт формат
    "guide": {"recipe": 1, "tip": 3, "product": 2, "policy": 1, "place": 1, "promo": 1, "story": 0},
    "list": {"recipe": 2, "tip": 4, "product": 4, "policy": 2, "place": 1, "promo": 4, "story": 1},
    "review": {"recipe": 2, "tip": 2, "product": 2, "policy": 1, "place": 1, "promo": 1, "story": 1},
    "compare": {"recipe": 2, "tip": 1, "product": 3, "policy": 1, "place": 0, "promo": 1, "story": 0},
    "news": {"recipe": 0, "tip": 0, "product": 2, "policy": 1, "place": 1, "promo": 2, "story": 2},
    "story": {"recipe": 0, "tip": 1, "product": 1, "policy": 1, "place": 1, "promo": 0, "story": 3},
}


def pick_facts(title: str, keywords: str, fmt: str, k: int = 7) -> list[dict]:
    query = f"{title} {keywords}"
    found = kb.search(query, k=14)
    top = found[0]["score"] if found else 0
    caps = dict(CAPS.get(fmt, CAPS["guide"]))
    main: list[dict] = []
    for f in found:
        if f["score"] < top * 0.2 or caps.get(f["kind"], 1) <= 0:
            continue
        caps[f["kind"]] = caps.get(f["kind"], 1) - 1
        main.append(f)
    m = re.search(r"(\d+)\s+(идеи|идей|ошиб|прав|совет|пункт|способ)", title)
    if m and fmt == "list":
        main = main[: int(m.group(1))]
    ids = {f["id"] for f in main}
    # каждому формату нужен хотя бы один факт «про покупку», чтобы был честный призыв к действию
    if not any(f["kind"] in ("product", "promo", "policy", "place") for f in main):
        main += kb.search(query + " зерно сорт", k=1, kinds=("product",), exclude=ids)
    if fmt == "guide" and not any(f["kind"] == "tip" for f in main):
        main += kb.search(query + " ошибки горечь", k=1, kinds=("tip",), exclude=ids)
    return main[: k + 1]


def _first(text: str) -> str:
    s = tk.sentences(text)
    return s[0] if s else text


def _lower_first(s: str) -> str:
    return s[:1].lower() + s[1:] if s and not s[:2].isupper() else s


# ---------------------------------------------------------------- демо-движок
def _product_line(f: dict) -> str:
    """Пункт списка товаров: если описание начинается с названия, выделяем его внутри фразы, а не повторяем."""
    title, body = f["title"].strip(), f["body"].strip()
    if body.lower().startswith(title.lower()):
        return f"- **{body[:len(title)]}**{body[len(title):]}"
    return f"- **{title}.** {body}"


def demo_article(title: str, fmt: str, keywords: str, rubric: str, brand: dict) -> dict:
    facts = pick_facts(title, keywords, fmt)
    by: dict[str, list[dict]] = {}
    for f in facts:
        by.setdefault(f["kind"], []).append(f)
    lead_fact = (by.get("recipe") or by.get("product") or by.get("promo") or by.get("story") or facts or [{}])[0]
    author = brand.get("author", "")
    topic = title.split(":")[0].strip()

    intro = {
        "guide": [f"Хорошая чашка дома не требует дорогого оборудования: нужны точные пропорции и пара привычек бариста.",
                  f"{author.split(',')[0]} делится тем, как мы сами готовим кофе за стойкой, и разбирает ошибки, из-за которых вкус получается плоским или горьким."],
        "list": ["Собрали то, о чём нас чаще всего спрашивают за стойкой.",
                 "Коротко, с цифрами и без лишней теории, чтобы можно было сразу применить."],
        "review": [_first(lead_fact.get("body", "")),
                   "Рассказываем, чем этот кофе интересен, как его заварить и кому он понравится больше всего."],
        "compare": ["Выбор зерна зависит от того, как вы пьёте кофе: с молоком или без, в кофемашине или в воронке.",
                    "Сравним по вкусу, способам заваривания и цене, чтобы выбрать без лишних покупок."],
        "news": [_first(lead_fact.get("body", "")), "Рассказываем подробности."],
        "story": ["Покупатели часто спрашивают, что происходит с кофе до того, как он попадает в пачку.",
                  "Рассказываем, как это устроено у нас, без красивых легенд и с реальными цифрами."],
    }.get(fmt, [title])
    parts: list[str] = [" ".join(x for x in intro if x)]
    used: list[int] = []

    def section_recipe(f):
        steps = tk.sentences(f["body"])
        parts.append(f"## Пошаговый рецепт: {f['title'].removeprefix('Рецепт: ')}")
        parts.append("\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)))
        used.append(f["id"])

    def section_paragraph(f, h=None):
        parts.append(f"## {h or f['title']}")
        parts.append(f["body"])
        used.append(f["id"])

    order = {
        "guide": ["recipe", "tip", "product", "policy", "place", "promo", "story"],
        "list": ["tip", "recipe", "product", "promo", "policy", "place", "story"],
        "review": ["product", "recipe", "tip", "story", "policy", "promo", "place"],
        "compare": ["product", "recipe", "tip", "policy", "promo", "place", "story"],
        "news": ["promo", "story", "product", "place", "policy", "tip", "recipe"],
        "story": ["story", "product", "tip", "policy", "place", "recipe", "promo"],
    }.get(fmt, ["tip", "recipe", "product"])

    tips_block: list[dict] = []
    products: list[dict] = []
    for kind in order:
        for f in by.get(kind, []):
            if kind == "recipe" and fmt in ("guide", "review", "compare"):
                section_recipe(f)
            elif kind == "tip" and fmt in ("guide", "review", "compare"):
                tips_block.append(f)
            elif kind == "product" and fmt in ("guide", "list", "news", "story"):
                products.append(f)
            elif fmt == "news" and f is lead_fact:
                rest = " ".join(tk.sentences(f["body"])[1:])
                if rest:
                    parts.append(rest)
                used.append(f["id"])
            elif fmt == "list":
                section_paragraph(f, f"{len([p for p in parts if p.startswith('## ')]) + 1}. {f['title']}")
            else:
                section_paragraph(f)
        if kind == "tip" and tips_block:
            parts.append("## Что ещё влияет на вкус" if any(p.startswith("## ") for p in parts) else "## Что влияет на вкус")
            for f in tips_block:
                parts.append(f"### {f['title']}")
                parts.append(f["body"])
                used.append(f["id"])
            tips_block = []
        if kind == "product" and products:
            parts.append("## Какое зерно выбрать" if fmt != "news" else "## Что попробовать")
            parts.append("\n".join(_product_line(f) for f in products))
            used.extend(f["id"] for f in products)
            products = []

    # честный блок «где купить» из фактов о доставке и кофейнях
    buy = [f for f in db.q("SELECT id, title, body FROM facts WHERE kind IN ('policy','place') AND title IN ('Доставка','Кофейни')")
           if f["id"] not in used]
    if buy and fmt != "story":
        parts.append("## Где купить")
        parts.append(" ".join(f["body"] for f in buy))
        used.extend(f["id"] for f in buy)
        facts = facts + [dict(f, kind="policy") for f in buy]

    summary = [_first(f["body"]) for f in facts if f["id"] in used and f["kind"] not in ("policy", "place")][:3]
    if summary:
        parts.append("## Коротко")
        parts.append("\n".join(f"- {s}" for s in summary))
    if brand.get("cta"):
        parts.append(f"> {brand['cta']}")
    body = "\n\n".join(parts)

    faq = [{"q": FAQ_Q[f["title"]], "a": f["body"]} for f in facts if f["title"] in FAQ_Q][:3]
    # описание без повтора заголовка и без дублей: первое предложение главного факта + вступление
    seen, desc_parts = set(), []
    used_set = set(used)
    best = next((f for f in kb.search(f"{title} {keywords}", 6) if f["id"] in used_set), None) or lead_fact
    for sent in tk.sentences(best.get("body", ""))[:2] + tk.sentences(" ".join(intro)):
        key = sent.lower()[:40]
        if key not in seen and len(sent) > 28:
            seen.add(key); desc_parts.append(sent)
    description = tk.clip(" ".join(desc_parts), 158)
    meta = {"seo_title": tk.clip(title, 65), "description": description, "slug": tk.slugify(title),
            "faq": faq, "facts": used, "engine": "demo", "zen_title": zen_title(title, fmt)}
    return {"body": body, "meta": meta, "facts": facts}


def zen_title(title: str, fmt: str) -> str:
    """Заголовок для Дзена отличается от сайта, чтобы не было дублей в выдаче."""
    base = title.split(":")[0].strip()
    tail = {"guide": "проверенный способ бариста", "list": "коротко и по делу", "review": "честный обзор",
            "compare": "что выбрать и почему", "news": "подробности", "story": "как это устроено изнутри"}.get(fmt, "")
    return f"{base}: {tail}" if tail and ":" in title else title


def demo_variants(title: str, body: str, meta: dict, brand: dict, link: str) -> dict:
    plain_sents = [s for s in tk.sentences(tk.md_to_plain(body).split("\n\n")[0])]
    lead = " ".join(plain_sents[:2])
    blocks = tk.md_blocks(body)
    points: list[str] = []
    for kind, val in blocks:
        if kind in ("ul", "ol"):
            points += [tk.md_to_plain(v) for v in val]
        if len(points) >= 6:
            break
    if not points:
        points = [tk.sentences(v)[0] for k, v in blocks if k == "p"][1:4]
    pts = [tk.clip(re.sub(r"^\*\*?|\*\*", "", p), 110) for p in points[:3]]
    tags = " ".join(brand.get("hashtags", [])[:3])

    tg = f"**{title}**\n\n{lead}\n\n" + "\n".join(f"• {p}" for p in pts) + \
         f"\n\nПолная версия с ответами на частые вопросы: [читать на сайте]({link})\n\n{tags}"
    if tk.visible_len(tg) > 1000:
        tg = f"**{title}**\n\n{lead}\n\n" + "\n".join(f"• {p}" for p in pts[:2]) + \
             f"\n\n[Читать полностью]({link})\n\n{tags}"
    question = {"guide": "А каким способом вы варите кофе дома? Расскажите в комментариях.",
                "list": "Что из этого вы уже пробовали? Делитесь в комментариях.",
                "review": "Пробовали этот сорт? Напишите, с чем пьёте.",
                "compare": "А вы за какой вариант? Пишите в комментариях.",
                "news": "Ждём вас и отвечаем на вопросы в комментариях.",
                "story": "Что ещё хотите узнать о нашей работе? Спрашивайте в комментариях."}
    fmt = meta.get("format", "guide")
    vk = f"{title}\n\n{lead}\n\n" + "\n".join(f"— {p}" for p in pts) + \
         f"\n\n{question.get(fmt, '')}\n\nПодробно на сайте: {link}\n\n{tags}"
    zen_lead = f"{lead}"
    zen_body = re.sub(r"^.*?\n\n", "", body, count=1, flags=re.S)
    zen_body = re.sub(r"\n\n> .*$", "", zen_body, flags=re.S)
    zen = f"{zen_lead}\n\n{zen_body}\n\nБольше рецептов и свежее зерно: {brand.get('site', '')}"
    return {"site": body, "telegram": tg, "vk": vk, "zen": zen}


# ---------------------------------------------------------------- LLM-движок
SYSTEM = """Ты редактор контента бренда «{name}». {about}
Аудитория: {audience}. Тон: {tone}; обращение {address}.
Никогда не используй слова: {avoid}.
Пиши по-русски, живо и конкретно. Используй ТОЛЬКО факты из списка ниже: не придумывай цены, сроки, проценты,
адреса и названия. Если для утверждения нет факта, не пиши его.
Верни строго JSON без пояснений:
{{"body": "статья в markdown (## и ### подзаголовки, списки, 700–1200 слов, в конце блок ## Коротко)",
 "seo_title": "до 60 символов, с ключевым запросом",
 "description": "мета-описание 130–160 символов",
 "faq": [{{"q": "...", "a": "..."}}],
 "telegram": "пост до 900 символов, **жирный** заголовок, 3 пункта через •, ссылка {{LINK}}, хештеги",
 "vk": "пост ВКонтакте 600–1200 символов без markdown, вопрос к аудитории, ссылка {{LINK}}, 2–3 хештега",
 "zen_title": "другой заголовок для Дзена",
 "zen": "версия для Дзена в markdown: другой лид, без хештегов"}}"""


def llm_article(title: str, fmt: str, keywords: str, rubric: str, brand: dict, link: str) -> dict | None:
    if not llm_enabled():
        return None
    facts = pick_facts(title, keywords, fmt, k=8)
    facts_txt = "\n".join(f"[{f['title']}] {f['body']}" for f in facts)
    sysmsg = SYSTEM.format(name=brand["name"], about=brand["about"], audience=brand["audience"], tone=brand["tone"],
                           address=brand["address"], avoid=", ".join(brand.get("avoid", [])))
    user = (f"Тема: {title}\nФормат: {FORMATS.get(fmt, fmt)}\nРубрика: {rubric}\nКлючевой запрос: {keywords}\n"
            f"Автор: {brand.get('author', '')}\nПризыв в конце статьи: {brand.get('cta', '')}\n"
            f"Хештеги: {' '.join(brand.get('hashtags', []))}\n\nФакты:\n{facts_txt}")
    try:
        r = httpx.post(f"{BASE_URL}/chat/completions", timeout=TIMEOUT,
                       headers={"Authorization": f"Bearer {API_KEY}"},
                       json={"model": MODEL, "temperature": 0.6, "response_format": {"type": "json_object"},
                             "messages": [{"role": "system", "content": sysmsg}, {"role": "user", "content": user}]})
        r.raise_for_status()
        raw = r.json()["choices"][0]["message"]["content"]
        data = json.loads(raw[raw.find("{"): raw.rfind("}") + 1])
    except Exception:
        return None
    body = (data.get("body") or "").strip()
    if len(tk.words(body)) < 250:
        return None
    # страховка: цифры, которых нет в фактах, не пропускаем
    allowed = tk.numbers(facts_txt + brand.get("cta", "") + title)
    text_all = body + data.get("telegram", "") + data.get("vk", "") + data.get("zen", "")
    bad = [x for x in tk.numbers(text_all) - allowed if len(x) > 1 and not tk.is_year(x)]
    if bad:
        return None
    sub = lambda s: (s or "").replace("{LINK}", link)
    meta = {"seo_title": tk.clip(data.get("seo_title") or title, 65), "description": tk.clip(data.get("description", ""), 165),
            "slug": tk.slugify(title), "faq": data.get("faq") or [], "facts": [f["id"] for f in facts],
            "engine": "llm", "model": MODEL, "zen_title": data.get("zen_title") or zen_title(title, fmt)}
    variants = {"site": body, "telegram": sub(data.get("telegram")), "vk": sub(data.get("vk")), "zen": sub(data.get("zen"))}
    return {"body": body, "meta": meta, "variants": variants, "facts": facts}


# ---------------------------------------------------------------- общий вход
def write(item: dict, brand: dict, rubric: str, link: str) -> dict:
    fmt = item.get("format") or "guide"
    res = llm_article(item["title"], fmt, item.get("keywords", ""), rubric, brand, link)
    if res is None:
        res = demo_article(item["title"], fmt, item.get("keywords", ""), rubric, brand)
        res["meta"]["format"] = fmt
        res["variants"] = demo_variants(item["title"], res["body"], res["meta"], brand, link)
        if llm_enabled():
            res["meta"]["fallback"] = True
    kb.hit(res["meta"]["facts"])
    return res


def facts_text(ids: list[int] | None = None) -> str:
    rows = db.q("SELECT title, body FROM facts")
    return "\n".join(f"{r['title']} {r['body']}" for r in rows)
