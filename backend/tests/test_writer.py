"""Генератор: тексты без выдуманных цифр, проверка качества, обрезка анонсов."""
from app import textkit as tk, writer


def test_numbers_parser():
    assert tk.numbers("Цена 1 990 ₽, помол 18 г, 2,5 минуты") == {"1990", "18", "2.5"}


def test_demo_article_uses_only_known_numbers(client):
    from app import factory
    brand = factory.brand()
    art = writer.demo_article("Как заварить кофе в турке", "guide", "кофе в турке", "Как заварить", brand)
    facts_txt = " ".join(f["body"] for f in art["facts"]) + brand.get("cta", "") + "Как заварить кофе в турке"
    allowed = tk.numbers(facts_txt)
    invented = [x for x in tk.numbers(art["body"]) - allowed if len(x) > 1 and not tk.is_year(x)]
    assert not invented, invented
    assert len(tk.words(art["body"])) >= 120


def test_llm_with_invented_numbers_is_rejected(client, monkeypatch):
    """Если модель придумала цифру, которой нет в фактах, ответ отбрасывается и включается демо-движок."""
    from app import factory

    class Resp:
        def raise_for_status(self):
            pass

        def json(self):
            body = ("Кофе " * 300) + "Скидка 77% только сегодня."
            return {"choices": [{"message": {"content": '{"body": "%s", "telegram": "", "vk": "", "zen": ""}' % body}}]}

    monkeypatch.setattr(writer, "API_KEY", "test-key")
    monkeypatch.setattr(writer.httpx, "post", lambda *a, **k: Resp())
    assert writer.llm_article("Тест", "guide", "", "Как заварить", factory.brand(), "https://x") is None


def test_quality_flags_unknown_numbers():
    body = "## Раздел\n\n" + "Зерно обжариваем партиями по 15 кг. " * 60
    item = {"title": "Как мы обжариваем кофе", "body": body, "keywords": "обжарка", "meta": {"description": "О" * 140}}
    good = tk.quality(item, {}, {"avoid": []}, "Партии по 15 кг")
    bad = tk.quality({**item, "body": body + " Скидка 99%."}, {}, {"avoid": []}, "Партии по 15 кг")
    g = {c["key"]: c for c in good["checks"]}
    b = {c["key"]: c for c in bad["checks"]}
    assert g["facts"]["ok"] and not b["facts"]["ok"] and "99" in b["facts"]["value"]
    assert good["score"] > bad["score"]


def test_clip_ends_cleanly():
    t = "Проводим мастер-класс по завариванию: воронка, аэропресс и френч-пресс за полтора часа. Участие 1 500 ₽ с человека"
    assert tk.clip(t, 100).endswith("часа.")
    assert not tk.clip("Цена от 1 690 ₽ за килограмм при заказе от 3 кг и больше", 40).endswith(("от…", "3…"))


def test_slugify():
    assert tk.slugify("Кения АА Ньери: ягодный кофе") == "keniya-aa-neri-yagodnyy-kofe"
