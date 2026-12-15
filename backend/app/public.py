"""Публичные страницы: встроенный блог, страница согласования для клиента, RSS-лента для Дзена."""
from __future__ import annotations

import html
from email.utils import format_datetime

from . import db, factory, textkit as tk

E = lambda s: html.escape(str(s or ""), quote=True)

HEAD = """<!doctype html><html lang="ru" translate="no"><head><meta charset="utf-8"><meta name="google" content="notranslate">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
{og_image}
<link rel="icon" href="/static/favicon.svg">
<link rel="stylesheet" href="/static/public.css?v=6"></head><body class="{cls}">"""


def date_ru(s: str) -> str:
    d = db.parse(s)
    return f"{d.day} {factory.MONTHS[d.month - 1]} {d.year}"


def header(brand: dict) -> str:
    return f"""<header class="pub-head"><div class="wrap">
<a class="pub-logo" href="/blog"><span class="mark">СО</span><span>{E(brand.get('name'))}<small>блог обжарщика</small></span></a>
<nav><a href="/blog">Все статьи</a><a href="/rss/zen.xml">RSS</a></nav></div></header>"""


def footer(brand: dict) -> str:
    return f"""<footer class="pub-foot"><div class="wrap">
<div>© {E(brand.get('name'))}. Материалы готовятся в ContentFactory.</div>
<a class="studio" href="https://setchatkaglaza.site" target="_blank" rel="noopener">Разработка
<img src="/static/logo_full_black.png" alt="SetchatkaGlaza"></a></div></footer></body></html>"""


def card(it: dict, rubs: dict) -> str:
    rub = rubs.get(it["rubric_id"], {})
    return f"""<a class="post-card" href="/blog/{E(it['meta'].get('slug'))}">
<img src="{E(it['cover_url'])}" alt="" loading="lazy">
<div class="pc-body"><span class="chip" style="--c:{E(rub.get('color'))}">{E(rub.get('name'))}</span>
<h3>{E(it['title'])}</h3><p>{E(tk.clip(excerpt(it), 140))}</p>
<time>{date_ru(it['publish_at'])}</time></div></a>"""


def blog_index(items: list[dict], brand: dict, rubrics: list[dict]) -> str:
    rubs = {r["id"]: r for r in rubrics}
    if not items:
        body = "<p class='empty'>Скоро здесь появятся статьи.</p>"
    else:
        first, rest = items[0], items[1:]
        rub = rubs.get(first["rubric_id"], {})
        body = f"""<a class="hero-post" href="/blog/{E(first['meta'].get('slug'))}">
<img src="{E(first['cover_url'])}" alt=""><div><span class="chip" style="--c:{E(rub.get('color'))}">{E(rub.get('name'))}</span>
<h2>{E(first['title'])}</h2><p>{E(excerpt(first))}</p><time>{date_ru(first['publish_at'])}</time></div></a>
<div class="grid">{''.join(card(i, rubs) for i in rest)}</div>"""
    return HEAD.format(title=E(f"Блог · {brand.get('name')}"), desc=E(brand.get("about")), og_image="", cls="blog") + \
        header(brand) + f"""<main class="wrap"><div class="blog-top"><h1>Блог о кофе</h1>
<p>{E(brand.get('about'))}</p></div>{body}</main>""" + footer(brand)


def blog_post(it: dict, brand: dict, rubs: dict, more: list[dict]) -> str:
    rub = rubs.get(it["rubric_id"], {})
    meta = it["meta"]
    words = len(tk.words(tk.md_to_plain(it["body"])))
    faq = "".join(f"<details><summary>{E(f['q'])}</summary><p>{E(f['a'])}</p></details>" for f in meta.get("faq", []))
    faq_ld = ""
    if meta.get("faq"):
        import json
        faq_ld = '<script type="application/ld+json">' + json.dumps({
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
                           for f in meta["faq"]]}, ensure_ascii=False) + "</script>"
    more_html = ""
    if more:
        more_html = f"<section class='more'><h2>Ещё в рубрике «{E(rub.get('name'))}»</h2><div class='grid'>" + \
            "".join(card(m, rubs) for m in more) + "</div></section>"
    return HEAD.format(title=E(meta.get("seo_title") or it["title"]), desc=E(meta.get("description")),
                       og_image=f'<meta property="og:image" content="{E(it["cover_url"])}">', cls="post") + \
        header(brand) + f"""<main><article class="article">
<div class="wrap narrow"><a class="back" href="/blog">← Все статьи</a>
<span class="chip" style="--c:{E(rub.get('color'))}">{E(rub.get('name'))}</span>
<h1>{E(it['title'])}</h1>
<div class="byline"><span>{E(brand.get('author'))}</span><span>{date_ru(it['publish_at'])}</span><span>{max(1, round(words / 180))} мин чтения</span></div></div>
<div class="wrap cover-wrap"><img class="cover" src="{E(it['cover_url'])}" alt=""></div>
<div class="wrap narrow prose">{it['body_html']}
{f'<section class="faq"><h2>Частые вопросы</h2>{faq}</section>' if faq else ''}</div>
</article>{f'<div class="wrap">{more_html}</div>' if more_html else ''}</main>{faq_ld}""" + footer(brand)


def excerpt(it: dict) -> str:
    """Анонс для ленты: мета-описание без повтора заголовка."""
    d = (it["meta"].get("description") or "").strip()
    for t in (it["title"], it["meta"].get("topic") or ""):
        if t and d.lower().startswith(t.lower().rstrip(".")):
            d = d[len(t.rstrip(".")):].lstrip(" .:—")
    return d[:1].upper() + d[1:]


def review(it: dict, brand: dict) -> str:
    rub = factory.rubrics().get(it["rubric_id"], {})
    v = it["variants"]
    tg = v.get("telegram", {}).get("tg_html") or ""
    vk = E(tk.md_to_plain(v.get("vk", {}).get("text", ""))).replace("\n", "<br>")
    done = it["status"] in ("approved", "scheduled", "published")
    state = {"approved": "Материал одобрен", "scheduled": "Материал одобрен и стоит в расписании",
             "published": "Материал уже опубликован"}.get(it["status"], "")
    when = factory.fmt_dt(it["publish_at"]) if it["publish_at"] else "дата не выбрана"
    human = sorted([c for c in it["comments"] if c["kind"] != "system"], key=lambda c: c["created_at"])
    comments = "".join(
        f"<li class='c-{E(c['kind'])}'><b>{E(c['author'])}<time>{E(factory.fmt_dt(c['created_at']))}</time></b><span>{E(c['text'])}</span></li>"
        for c in human)
    waiting = not done and it["status"] == "draft" and human and human[-1]["kind"] == "changes"
    return HEAD.format(title=E(f"Согласование: {it['title']}"), desc="", og_image="", cls="review") + f"""
<header class="pub-head"><div class="wrap"><span class="pub-logo"><span class="mark">СО</span><span>{E(brand.get('name'))}<small>согласование публикации</small></span></span></div></header>
<main class="wrap review-grid">
<section>
<div class="rv-meta"><span class="chip" style="--c:{E(rub.get('color'))}">{E(rub.get('name'))}</span>
<span>Публикация: <b>{E(when)}</b></span></div>
<h1>{E(it['title'])}</h1>
<img class="cover" src="{E(it['cover_url'])}" alt="">
<div class="tabs" role="tablist">
<button class="on" data-t="site">Статья на сайт</button><button data-t="tg">Telegram</button><button data-t="vk">ВКонтакте</button></div>
<div class="tab prose" data-p="site">{it['body_html']}</div>
<div class="tab" data-p="tg" hidden><div class="tg-bubble"><img src="{E(it['cover_url'])}" alt="">
<div>{tg.replace(chr(10), '<br>')}</div></div></div>
<div class="tab" data-p="vk" hidden><div class="vk-post">{vk}</div></div>
</section>
<aside class="rv-side">
<div class="rv-box">
{f'<div class="rv-done">✓ {state}</div>' if done else f'''
<h2>Ваше решение</h2>{'<div class="rv-wait">Правки отправлены редактору. Когда текст обновится, вы получите новую версию по этой же ссылке.</div>' if waiting else ''}<p>Посмотрите текст и версии для соцсетей. Если всё верно, нажмите «Согласовать», и материал выйдет {E(when)}.</p>
<label>Ваше имя<input id="rv-name" value="{E(brand.get('client', ''))}" autocomplete="name"></label>
<label>Комментарий<textarea id="rv-text" rows="4" placeholder="Например: замените цену во втором абзаце"></textarea></label>
<div class="rv-actions"><button class="btn primary" data-a="approve">Согласовать</button>
<button class="btn" data-a="changes">Нужны правки</button></div><p class="rv-msg" id="rv-msg"></p>'''}
</div>
{f'<div class="rv-box"><h3>Обсуждение</h3><ul class="rv-comments">{comments}</ul></div>' if comments else ''}
</aside></main>
<script>
document.querySelectorAll('.tabs button').forEach(b=>b.onclick=()=>{{
 document.querySelectorAll('.tabs button').forEach(x=>x.classList.toggle('on',x===b));
 document.querySelectorAll('.tab').forEach(p=>p.hidden=p.dataset.p!==b.dataset.t);}});
document.querySelectorAll('[data-a]').forEach(b=>b.onclick=async()=>{{
 const msg=document.getElementById('rv-msg');
 const r=await fetch('/api/review/{E(it["review_token"])}',{{method:'POST',headers:{{'Content-Type':'application/json'}},
  body:JSON.stringify({{action:b.dataset.a,name:document.getElementById('rv-name').value,text:document.getElementById('rv-text').value}})}});
 const d=await r.json();
 if(!r.ok){{msg.textContent=d.detail&&d.detail.map?'Заполните имя':(d.detail||'Ошибка');msg.className='rv-msg err';return;}}
 msg.className='rv-msg ok';msg.textContent=b.dataset.a==='approve'?'Спасибо! Материал одобрен.':'Спасибо! Редактор получил ваши правки.';
 setTimeout(()=>location.reload(),1200);}});
</script>""" + footer(brand)


def zen_rss(items: list[dict], brand: dict, base: str) -> str:
    """RSS в формате Дзена: content:encoded с разрешёнными тегами, обложка в enclosure."""
    out = []
    for it in items:
        z = it["variants"]["zen"]
        link = f"{base}/blog/{it['meta'].get('slug')}"
        img = f"{base}{it['cover_url']}" if it.get("cover_url") else ""
        body = tk.md_to_html(z["text"]).replace("<blockquote>", "<p>").replace("</blockquote>", "</p>")
        if img:
            body = f'<figure><img src="{E(img)}"><figcaption>{E(brand.get("name"))}</figcaption></figure>' + body
        out.append(f"""<item><title>{E(it['meta'].get('zen_title') or it['title'])}</title><link>{E(link)}</link>
<guid>{E(link)}</guid><pubDate>{format_datetime(db.parse(z.get('published_at') or it['publish_at']))}</pubDate>
<media:rating scheme="urn:simple">nonadult</media:rating><category>format-article</category><category>index</category><category>comment-all</category>
{f'<enclosure url="{E(img)}" type="image/jpeg"/>' if img else ''}
<description>{E(it['meta'].get('description'))}</description>
<content:encoded><![CDATA[{body}]]></content:encoded></item>""")
    return f"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:dc="http://purl.org/dc/elements/1.1/"
 xmlns:media="http://search.yahoo.com/mrss/" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:georss="http://www.georss.org/georss">
<channel><title>{E(brand.get('name'))}</title><link>{E(base)}/blog</link><language>ru</language>
<description>{E(brand.get('about'))}</description>
{''.join(out)}
</channel></rss>"""
