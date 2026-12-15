"""Работа с текстом: мини-markdown → HTML / Telegram / ВК, транслит для slug, проверки качества."""
from __future__ import annotations

import html
import re

# ---------------------------------------------------------------- markdown (подмножество)
_INLINE = [
    (re.compile(r"\*\*(.+?)\*\*"), r"<strong>\1</strong>"),
    (re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])"), r"<em>\1</em>"),
    (re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)"), r'<a href="\2">\1</a>'),
]


def inline(text: str) -> str:
    s = html.escape(text, quote=False)
    for rx, rep in _INLINE:
        s = rx.sub(rep, s)
    return s


def md_blocks(md: str) -> list[tuple[str, object]]:
    """Разбить markdown на блоки: h2, h3, p, ul, ol, quote."""
    blocks: list[tuple[str, object]] = []
    para: list[str] = []
    lst: list[str] = []
    kind = None

    def flush():
        nonlocal para, lst, kind
        if para:
            blocks.append(("p", " ".join(para)))
            para = []
        if lst:
            blocks.append((kind, lst))
            lst = []
        kind = None

    for raw in (md or "").replace("\r", "").split("\n"):
        line = raw.strip()
        if not line:
            flush()
            continue
        if line.startswith("### "):
            flush(); blocks.append(("h3", line[4:]))
        elif line.startswith("## "):
            flush(); blocks.append(("h2", line[3:]))
        elif line.startswith("> "):
            flush(); blocks.append(("quote", line[2:]))
        elif re.match(r"^[-•]\s+", line):
            if para or kind == "ol":
                flush()
            kind = "ul"; lst.append(re.sub(r"^[-•]\s+", "", line))
        elif re.match(r"^\d+[.)]\s+", line):
            if para or kind == "ul":
                flush()
            kind = "ol"; lst.append(re.sub(r"^\d+[.)]\s+", "", line))
        else:
            if lst:
                flush()
            para.append(line)
    flush()
    return blocks


def md_to_html(md: str) -> str:
    out = []
    for kind, val in md_blocks(md):
        if kind in ("ul", "ol"):
            out.append(f"<{kind}>" + "".join(f"<li>{inline(x)}</li>" for x in val) + f"</{kind}>")
        elif kind == "quote":
            out.append(f"<blockquote>{inline(val)}</blockquote>")
        else:
            out.append(f"<{kind}>{inline(val)}</{kind}>")
    return "\n".join(out)


def md_to_plain(md: str) -> str:
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", md or "")
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", s)
    s = re.sub(r"^#{2,3}\s+", "", s, flags=re.M)
    s = re.sub(r"^>\s+", "", s, flags=re.M)
    return s.strip()


def md_to_telegram(md: str) -> str:
    """Telegram parse_mode=HTML: только b, i, a."""
    lines = []
    for raw in (md or "").split("\n"):
        line = raw.rstrip()
        m = re.match(r"^#{2,3}\s+(.*)", line)
        if m:
            line = f"**{m.group(1)}**"
        line = re.sub(r"^[-•]\s+", "• ", line)
        lines.append(line)
    s = html.escape("\n".join(lines), quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    return s.strip()


def visible_len(md: str) -> int:
    return len(md_to_plain(md))


# ---------------------------------------------------------------- slug
_TR = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
               ["a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t",
                "u", "f", "h", "ts", "ch", "sh", "sch", "", "y", "", "e", "yu", "ya"]))


def slugify(text: str, limit: int = 60) -> str:
    s = "".join(_TR.get(ch, ch) for ch in (text or "").lower())
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if len(s) > limit:
        s = s[:limit].rsplit("-", 1)[0]
    return s or "post"


_TAIL_STOP = {"около", "после", "перед", "через", "между", "чтобы", "потому", "поэтому", "который", "которые",
              "если", "когда", "только", "более", "менее", "всего", "минерализацией", "заказе", "заказа"}


def clip(text: str, n: int) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= n:
        return text
    head = text[: n - 1]
    # если в пределах лимита есть конец предложения не слишком рано, режем по нему
    m = list(re.finditer(r"[.!?](?=\s)", head))
    if m and m[-1].end() >= n * 0.72:
        return head[: m[-1].end()]
    cut = head.rsplit(" ", 1)[0].rstrip(" ,;:—-")
    # не обрываем на предлоге, союзе или числе: «при заказе от…», «80–150…»
    words = cut.split(" ")
    while len(words) > 4 and (len(words[-1]) <= 3 or re.fullmatch(r"[\d\s.,–—%₽°-]+", words[-1])
                              or words[-1].lower() in _TAIL_STOP):
        words.pop()
    cut = " ".join(words).rstrip(" ,;:—-")
    if cut.endswith((".", "!", "?")):
        return cut
    return cut + "…"


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?…])\s+(?=[А-ЯЁA-Z«\d])", (text or "").strip())
    return [p.strip() for p in parts if p.strip()]


# ---------------------------------------------------------------- проверки качества
WATER = set("""
очень весьма довольно просто именно также ещё уже вообще конечно наверное действительно
практически буквально абсолютно совершенно определённо разумеется собственно фактически
является являются осуществлять осуществляем данный данная данное данные рамках
""".split())

STOP_RU = set("""
и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по только ее её мне было вот от
меня о из ему теперь когда даже ну ли если или ни быть был него до вас нибудь опять уж вам ведь там потом
себя ничего ей может они тут где есть надо ней для мы тебя их чем была сам чтоб без будто чего раз тоже
себе под будет ж тогда кто этот того потому этого какой совсем ним здесь этом один почти мой тем чтобы нее
были куда зачем всех никогда можно при наконец два об другой хоть после над больше тот через эти нас про
всего них какая много разве три эту моя впрочем хорошо свою этой перед иногда лучше чуть том нельзя такой
им более всегда конечно всю между это так этот эта эти г мл мин
""".split())

NUM_RX = re.compile(r"\d+(?:[.,]\d+)?(?:[\s\u00a0]\d{3})*")


def numbers(text: str) -> set[str]:
    found = set()
    for m in NUM_RX.finditer(text or ""):
        n = re.sub(r"[\s\u00a0]", "", m.group(0)).replace(",", ".")
        found.add(n)
    return found


def is_year(x: str) -> bool:
    return x.isdigit() and 1990 <= int(x) <= 2035


def words(text: str) -> list[str]:
    return re.findall(r"[а-яёa-z]+", (text or "").lower())


def quality(item: dict, variants: dict[str, str], brand: dict, facts_text: str) -> dict:
    """Набор проверок материала. Возвращает score 0–100 и список пунктов."""
    body = item.get("body") or ""
    meta = item.get("meta") or {}
    plain = md_to_plain(body)
    faq_text = " ".join(f"{f.get('q', '')} {f.get('a', '')}" for f in meta.get("faq", []))
    ws = words(plain + " " + faq_text)
    n = len(ws) or 1
    checks = []

    def add(key, label, ok, value, hint="", weight=1, warn=False):
        checks.append({"key": key, "label": label, "ok": bool(ok), "warn": bool(warn and not ok),
                       "value": value, "hint": hint, "weight": weight})

    add("length", "Объём статьи", 250 <= n <= 2500, f"{n} слов · {max(1, round(n / 180))} мин чтения",
        "Практической статье хватает 250+ слов, SEO-лонгриду лучше 800+", 2,
        warn=120 <= n < 250 or item.get("format") == "news")
    sents = sentences(plain.replace("\n", " "))
    avg = round(n / max(1, len(sents)), 1)
    add("readability", "Читаемость", avg <= 18, f"{str(avg).replace('.', ',')} слов в предложении", "Длинные предложения лучше разбить", 1)
    water = sum(1 for w in ws if w in WATER) / n * 100
    add("water", "Водность", water < 2.5, f"{water:.1f}%".replace(".", ","), "Слова-паразиты: «очень», «является», «данный»…", 1)
    banned = [w for w in brand.get("avoid", []) if w.lower() in plain.lower()]
    add("voice", "Голос бренда", not banned, "без запрещённых слов" if not banned else ", ".join(banned),
        "Слова из списка «Не используем» в настройках голоса", 2)
    heads = sum(1 for k, _ in md_blocks(body) if k in ("h2", "h3"))
    add("structure", "Структура", heads >= 3, f"{heads} подзаголовков", "Хотя бы 3 подзаголовка H2/H3", 1)
    kw = [w for w in words(item.get("keywords", "")) if w not in STOP_RU]
    first = " ".join(words(" ".join(sentences(plain)[:3])))
    title_l = (meta.get("seo_title") or item.get("title", "")).lower()
    stem = lambda k: k[:max(4, len(k) - 2)]
    kw_ok = bool(kw) and any(stem(k) in title_l for k in kw) and any(stem(k) in first for k in kw)
    add("keyword", "Ключевой запрос", kw_ok, item.get("keywords") or "не задан",
        "Ключ в заголовке и в первом абзаце", 1, warn=True)
    st = meta.get("seo_title") or ""
    add("seo_title", "SEO-заголовок", 20 <= len(st) <= 65, f"{len(st)} симв.", "До 65 символов", 1, warn=True)
    ds = meta.get("description") or ""
    add("description", "Мета-описание", 110 <= len(ds) <= 170, f"{len(ds)} симв.", "120–160 символов", 1, warn=True)
    # фактчек: каждая цифра в тексте должна встречаться в базе фактов
    known = numbers(facts_text) | numbers(brand.get("cta", "")) | numbers(item.get("title", ""))
    all_text = body + "\n" + "\n".join(variants.values())
    unknown = sorted(x for x in numbers(all_text) - known if len(x) > 1 and not is_year(x))
    add("facts", "Сверка цифр с базой фактов", not unknown,
        "все цифры подтверждены" if not unknown else "не найдено в фактах: " + ", ".join(unknown[:5]),
        "Цены, сроки и проценты берутся только из базы фактов", 3)
    tg = variants.get("telegram", "")
    if tg:
        L = visible_len(tg)
        add("tg_len", "Telegram: подпись к фото", L <= 1024, f"{L} / 1024 симв.", "Лимит подписи к фото в Telegram", 1)
    vk = variants.get("vk", "")
    if vk:
        tags = len(re.findall(r"#\w+", vk))
        add("vk_tags", "ВКонтакте: хештеги", 1 <= tags <= 5, f"{tags} шт.", "1–5 хештегов", 1, warn=True)
    total = sum(c["weight"] for c in checks)
    got = sum(c["weight"] for c in checks if c["ok"]) + 0.5 * sum(c["weight"] for c in checks if c["warn"])
    return {"score": round(got / total * 100) if total else 0, "checks": checks, "words": n}
