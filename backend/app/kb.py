"""Поиск по базе фактов бренда: TF-IDF + лёгкий стемминг русского языка.

Без внешних зависимостей и без векторной базы: на сотнях фактов работает мгновенно.
Найденные факты становятся основой текста, а при подключённой модели передаются ей как контекст.
"""
from __future__ import annotations

import math
import re
from collections import Counter

from . import db

_WORD = re.compile(r"[a-zа-яё0-9]+", re.I)
_ENDINGS = sorted("""
иями ями ами ией иям ием иях ого его ому ему ыми ими ая яя ое ее ые ие ой ей ий ый ым им ом ем ах ях
ую юю ов ев ам ям ой ей ия ья ие ье ию ью ть ти ет ут ют ит ат ят ешь ишь ем им ете ите ал ил ла ли ло
ся сь а я о е ы и у ю ь й
""".split(), key=len, reverse=True)
STOP = set("""
и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по только ее мне было вот от
меня еще нет о из ему теперь когда даже ну вдруг ли если уже или ни быть был него до вас нибудь опять уж
вам ведь там потом себя ничего ей может они тут где есть надо ней для мы тебя их чем была сам чтоб без
будто чего раз тоже себе под будет ж тогда кто этот того потому этого какой совсем ним здесь этом один
почти мой тем чтобы нее сейчас были куда зачем всех никогда можно при наконец два об другой хоть после
над больше тот через эти нас про всего них какая много разве три эту моя впрочем хорошо свою этой перед
иногда лучше чуть том нельзя такой им более всегда конечно всю между это подскажите пожалуйста здравствуйте
добрый день вечер утро хочу хотел хотела можно интересует
как почему зачем какой какие сколько чем
""".split())


def stem(word: str) -> str:
    w = word.lower().replace("ё", "е")
    if len(w) <= 4 or w.isdigit():
        return w
    for end in _ENDINGS:
        if w.endswith(end) and len(w) - len(end) >= 4:
            return w[: -len(end)]
    return w


def tokens(text: str) -> list[str]:
    return [stem(t) for t in _WORD.findall(text.lower()) if t.lower() not in STOP and len(t) > 1]


class Index:
    def __init__(self) -> None:
        self.docs: list[dict] = []
        self.vecs: list[dict[str, float]] = []
        self.idf: dict[str, float] = {}
        self.version = None

    def build(self) -> None:
        self.docs = db.q("SELECT id, title, body, tags, kind FROM facts ORDER BY id")
        df: Counter = Counter()
        raw: list[Counter] = []
        for d in self.docs:
            # заголовок и теги весят больше тела
            c = Counter(tokens(d["body"]))
            for t in tokens(d["title"] + " " + (d["tags"] or "")):
                c[t] += 3
            raw.append(c)
            df.update(c.keys())
        n = max(len(self.docs), 1)
        self.idf = {t: math.log(1 + n / f) for t, f in df.items()}
        self.vecs = []
        for c in raw:
            v = {t: (1 + math.log(tf)) * self.idf[t] for t, tf in c.items()}
            norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
            self.vecs.append({t: x / norm for t, x in v.items()})
        self.version = db.one("SELECT COUNT(*) AS n, MAX(updated_at) AS u FROM facts")

    def ensure(self) -> None:
        cur = db.one("SELECT COUNT(*) AS n, MAX(updated_at) AS u FROM facts")
        if cur != self.version:
            self.build()

    def search(self, query: str, k: int = 3, kinds: tuple | None = None, exclude: set | None = None) -> list[dict]:
        self.ensure()
        qt = Counter(tokens(query))
        if not qt:
            return []
        qv = {t: (1 + math.log(tf)) * self.idf.get(t, 0.0) for t, tf in qt.items()}
        norm = math.sqrt(sum(x * x for x in qv.values())) or 1.0
        scored = []
        for d, v in zip(self.docs, self.vecs):
            if (kinds and d["kind"] not in kinds) or (exclude and d["id"] in exclude):
                continue
            s = sum(w / norm * v.get(t, 0.0) for t, w in qv.items())
            if s > 0:
                scored.append((s, d))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [{"id": d["id"], "title": d["title"], "body": d["body"], "kind": d["kind"], "tags": d["tags"], "score": round(s, 3)}
                for s, d in scored[:k]]


INDEX = Index()


def search(query: str, k: int = 3, kinds: tuple | None = None, exclude: set | None = None) -> list[dict]:
    return INDEX.search(query, k, kinds, exclude)


def hit(article_ids: list[int]) -> None:
    for aid in article_ids:
        db.ex("UPDATE facts SET uses = uses + 1 WHERE id=?", (aid,))
