/* ContentFactory — интерфейс редакции (vanilla JS, без сборки) */
"use strict";

const S = { token: localStorage.getItem("cf_token") || "", boot: null, route: "", tab: "site", edit: false, calMonth: null };
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"];
const MONTHS_N = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"];
const DOW = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"];
const DOW_FULL = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"];
const KIND = { product: "Товар", recipe: "Рецепт", tip: "Совет", policy: "Условия", place: "Место", story: "О компании", promo: "Акция", fact: "Факт" };
const CH_COLOR = { site: "#3f5a8c", telegram: "#2a9ed8", vk: "#0077ff", zen: "#111111" };

const ICON = {
  site: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></svg>',
  telegram: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M21.4 4.2 2.9 11.3c-1.3.5-1.2 1.2-.2 1.5l4.7 1.5 1.8 5.6c.2.6.4.8.9.8.4 0 .6-.2.9-.4l2.3-2.2 4.7 3.5c.9.5 1.5.2 1.7-.8l3.1-14.6c.3-1.3-.5-1.9-1.4-1.5zM8.6 14l9.2-5.8c.4-.3.8-.1.5.2l-7.6 6.9-.3 3.2L8.6 14z"/></svg>',
  vk: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12.8 18C6.5 18 2.9 13.7 2.8 6.5h3.2c.1 5.3 2.4 7.5 4.3 8V6.5h3v4.5c1.8-.2 3.8-2.3 4.4-4.5h3c-.5 2.8-2.5 4.9-4 5.7 1.5.7 3.8 2.5 4.6 5.8h-3.3c-.7-2.2-2.5-3.9-4.7-4.1V18h-.5z"/></svg>',
  zen: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2c.1 5.6 4.4 9.9 10 10-5.6.1-9.9 4.4-10 10-.1-5.6-4.4-9.9-10-10 5.6-.1 9.9-4.4 10-10z"/></svg>',
  plus: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 5v14M5 12h14"/></svg>',
  spark: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/></svg>',
  clock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
  alert: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 8v5M12 16.5v.5"/><circle cx="12" cy="12" r="9"/></svg>',
  check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
  send: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 12l16-8-6 16-2.5-6.5z"/></svg>',
  eye: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>',
  edit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4"/></svg>',
  refresh: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7"/></svg>',
  copy: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/></svg>',
  ext: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>',
  trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/></svg>',
  heart: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg>',
  chat: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 5h16v11H9l-5 4z"/></svg>',
  share: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 5l7 7-7 7v-4c-5 0-8 1.5-10 5 1-5 4-9 10-10z"/></svg>',
};

// ------------------------------------------------------------------ утилиты
async function api(path, opts = {}) {
  const o = { method: opts.method || "GET", headers: { "Content-Type": "application/json" } };
  if (S.token) o.headers.Authorization = "Bearer " + S.token;
  if (opts.body !== undefined) o.body = JSON.stringify(opts.body);
  const r = await fetch(path, o);
  if (r.status === 401) { logout(); throw new Error("Нужно войти"); }
  const d = await r.json().catch(() => ({}));
  if (!r.ok) {
    const msg = typeof d.detail === "string" ? d.detail : "Проверьте заполнение полей";
    toast(msg, true); throw new Error(msg);
  }
  return d;
}
function toast(text, err = false) {
  const t = document.createElement("div");
  t.className = "toast" + (err ? " err" : "");
  t.textContent = text;
  $("#toasts").appendChild(t);
  setTimeout(() => t.remove(), 3600);
}
// Все времена показываем в часовом поясе редакции (сервера), а не браузера
const dt = (s) => { const m = String(s).match(/^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/); return m ? new Date(+m[1], +m[2] - 1, +m[3], +(m[4] || 0), +(m[5] || 0)) : new Date(s); };
const srvOffset = () => ((S.boot && S.boot.now.match(/([+-]\d{2}:\d{2})$/)) || [0, "+03:00"])[1];
function nowW() {
  const off = srvOffset(), sign = off[0] === "-" ? -1 : 1, mins = sign * (+off.slice(1, 3) * 60 + +off.slice(4, 6));
  return new Date(Date.now() + (mins + new Date().getTimezoneOffset()) * 6e4);
}
const pad = (n) => String(n).padStart(2, "0");
const hm = (s) => { const d = dt(s); return pad(d.getHours()) + ":" + pad(d.getMinutes()); };
const dayMonth = (s) => { const d = dt(s); return d.getDate() + " " + MONTHS[d.getMonth()]; };
const fullDate = (s) => dayMonth(s) + ", " + hm(s);
const isoLocal = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
const sameDay = (a, b) => a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
function relDayShort(s) { const r = relDay(s); if (/^\d/.test(r)) { const d = dt(s); return d.getDate() + " " + MONTHS[d.getMonth()].slice(0, 3); } return r; }
function relDay(s) {
  const d = dt(s), now = nowW();
  const diff = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()) - new Date(now.getFullYear(), now.getMonth(), now.getDate())) / 864e5);
  if (diff === 0) return "Сегодня";
  if (diff === 1) return "Завтра";
  if (diff === -1) return "Вчера";
  return dayMonth(s);
}
function num(n) { return Number(n || 0).toLocaleString("ru-RU"); }
function short(n) {
  n = Number(n || 0);
  if (n >= 1e6) return (n / 1e6).toFixed(1).replace(".", ",") + " млн";
  if (n >= 1e4) return Math.round(n / 1e3) + " тыс.";
  if (n >= 1e3) return (n / 1e3).toFixed(1).replace(".", ",") + " тыс.";
  return String(n);
}
function plural(n, a, b, c) { n = Math.abs(n) % 100; const n1 = n % 10; if (n > 10 && n < 20) return c; if (n1 > 1 && n1 < 5) return b; if (n1 === 1) return a; return c; }
function serverOffsetDate(s) { return s ? isoLocal(dt(s)) : ""; }
// поле даты: «16.12.2026 10:00» — не зависит от языка браузера
function dateField(local) { if (!local) return ""; const [d, t] = local.split("T"); const [y, m, dd] = d.split("-"); return `${dd}.${m}.${y} ${t.slice(0, 5)}`; }
function parseField(v) {
  const m = String(v).trim().match(/^(\d{1,2})\.(\d{1,2})\.(\d{4})(?:\s+(\d{1,2}):(\d{2}))?$/);
  if (!m) return null;
  const [_, d, mo, y, h = "10", mi = "00"] = m;
  if (+mo < 1 || +mo > 12 || +d < 1 || +d > 31 || +h > 23 || +mi > 59) return null;
  return `${y}-${pad(mo)}-${pad(d)}T${pad(h)}:${pad(mi)}`;
}
function toIso(local) { return local ? `${local.slice(0, 16)}:00${srvOffset()}` : null; }
const rubric = (id) => (S.boot.rubrics.find((r) => r.id === id) || { name: "Без рубрики", color: "#999" });
const pill = (st, name) => `<span class="pill st-${st}">${esc(name || S.boot.statuses.find((x) => x.id === st)?.name || st)}</span>`;
const scoreBadge = (q) => (q && q.score != null ? `<span class="score ${q.score >= 85 ? "" : q.score >= 70 ? "mid" : "low"}" title="Оценка качества">${q.score}</span>` : "");
function chIcons(it) {
  return `<span class="chs">${["site", "telegram", "vk", "zen"].map((c) => {
    const v = it.channels?.[c] || {}; const cls = !v.enabled ? "off" : v.status === "published" ? "ok" : v.status === "failed" ? "err" : "";
    return `<span class="ch ${cls}" title="${esc(chName(c))}">${ICON[c]}</span>`;
  }).join("")}</span>`;
}
const chName = (c) => ({ site: "Сайт", telegram: "Telegram", vk: "ВКонтакте", zen: "Дзен" }[c]);
const initials = (n) => (n || "?").split(/\s+/).map((x) => x[0]).slice(0, 2).join("").toUpperCase();
function modal(title, body, onMount) {
  const bg = document.createElement("div");
  bg.className = "modal-bg";
  bg.innerHTML = `<div class="modal" role="dialog"><div class="modal-h"><h2>${esc(title)}</h2><button aria-label="Закрыть">×</button></div><div class="modal-b">${body}</div></div>`;
  const close = () => { bg.remove(); document.removeEventListener("keydown", onKey); };
  const onKey = (e) => { if (e.key === "Escape") close(); };
  bg.addEventListener("mousedown", (e) => { if (e.target === bg) close(); });
  $(".modal-h button", bg).onclick = close;
  document.addEventListener("keydown", onKey);
  document.body.appendChild(bg);
  onMount && onMount(bg, close);
  return close;
}
function logout() { S.token = ""; localStorage.removeItem("cf_token"); S.boot = null; render(); }

// ------------------------------------------------------------------ вход
function loginView() {
  $("#app").innerHTML = `<div class="login">
  <div class="login-art" style="background-image:url(/stock/stock_pourover.jpg)">
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:auto"><span class="logo-mark" style="background:#f4eee3;color:#211b14">Cf</span><b style="font:600 20px var(--serif)">ContentFactory</b></div>
    <h2>Контент-завод для блога и соцсетей</h2>
    <p>План на месяц, статьи и посты из фактов вашего бренда, обложки, согласование с клиентом и автопубликация на сайт, в Telegram, ВКонтакте и Дзен.</p>
  </div>
  <div class="login-form"><form id="lf">
    <h1>Вход в редакцию</h1>
    <p class="muted" style="margin:-6px 0 4px">Демо-бренд: кофейня и обжарщик «Северная обжарка»</p>
    <label class="field">Ваше имя<input class="inp" name="name" value="Мария Кузнецова" required minlength="2"></label>
    <label class="field">Пароль<input class="inp" name="password" type="password" value="demo"></label>
    <button class="btn primary" style="height:44px">Войти</button>
    <div class="hint">Демо-доступ: пароль <b>demo</b>. Ключи нейросети не нужны: тексты собираются из базы фактов бренда.</div>
    <a class="studio" href="https://setchatkaglaza.site" target="_blank" rel="noopener">Разработка <img src="/static/logo_full_black.png" alt="SetchatkaGlaza"></a>
  </form></div></div>`;
  $("#lf").onsubmit = async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    try {
      const d = await api("/api/login", { method: "POST", body: { name: f.get("name"), password: f.get("password") } });
      S.token = d.token; localStorage.setItem("cf_token", d.token); render();
    } catch (_) { /* тост уже показан */ }
  };
}

// ------------------------------------------------------------------ каркас
const NAV = [["", "Обзор"], ["plan", "План"], ["board", "Конвейер"], ["facts", "Факты бренда"], ["voice", "Голос бренда"], ["channels", "Каналы"], ["analytics", "Аналитика"]];
function shell() {
  const b = S.boot;
  $("#app").innerHTML = `<header class="top"><div class="top-in">
    <a class="logo" href="#/"><span class="logo-mark">Cf</span><span><b>ContentFactory</b><small>${esc(b.brand.name)}</small></span></a>
    <nav class="nav">${NAV.map(([r, n]) => `<a href="#/${r}" data-r="${r}">${n}</a>`).join("")}</nav>
    <div class="top-right">
      <span class="engine ${b.engine.llm ? "llm" : ""}" title="${b.engine.llm ? "Тексты пишет нейросеть по фактам бренда" : "Без ключа нейросети: тексты собираются из базы фактов. Добавьте LLM_API_KEY, чтобы писала нейросеть"}"><i></i><span>${esc(b.engine.label)}</span></span>
      <button class="avatar" id="me" title="${esc(b.user)}">${esc(initials(b.user))}</button>
    </div></div></header>
  <main id="view"></main>
  <footer class="foot"><div class="foot-in"><span>ContentFactory 1.0 · данные демо-бренда обновляются при сбросе</span>
    <a class="studio" href="https://setchatkaglaza.site" target="_blank" rel="noopener">Разработка <img src="/static/logo_full_black.png" alt="SetchatkaGlaza"></a></div></footer>`;
  $("#me").onclick = () => modal(b.user, `<p class="lead">Вы вошли как <b>${esc(b.user)}</b>.</p>
    ${b.demo ? `<div class="plan-preview">Сброс демо вернёт бренд, факты и месяц публикаций в исходное состояние. Даты пересчитаются от сегодняшнего дня.</div>` : ""}
    <div class="modal-f">${b.demo ? `<button class="btn" id="reset">Сбросить демо</button>` : ""}<button class="btn primary" id="out">Выйти</button></div>`, (m, close) => {
    $("#out", m).onclick = () => { close(); logout(); };
    const r = $("#reset", m);
    if (r) r.onclick = async () => { r.disabled = true; await api("/api/demo/reset", { method: "POST" }); close(); toast("Демо-данные восстановлены"); S.boot = await api("/api/bootstrap"); route(); };
  });
}
async function render() {
  if (!S.token) {
    try { S.boot = await fetch("/api/bootstrap").then((r) => (r.ok ? r.json() : null)); } catch (_) { S.boot = null; }
    if (!S.boot) return loginView();
  }
  if (!S.boot) {
    try { S.boot = await api("/api/bootstrap"); } catch (_) { return; }
  }
  shell(); route();
}
window.addEventListener("hashchange", () => S.boot && route());

async function route() {
  const h = location.hash.replace(/^#\/?/, "");
  const [r, id] = h.split("/");
  $$(".nav a").forEach((a) => a.classList.toggle("on", a.dataset.r === (r === "item" ? "board" : r)));
  $$(".modal-bg").forEach((m) => m.remove());
  const v = $("#view");
  window.scrollTo(0, 0);
  try {
    if (!r) await viewDashboard(v);
    else if (r === "plan") await viewPlan(v);
    else if (r === "board") await viewBoard(v);
    else if (r === "item") await viewItem(v, +id);
    else if (r === "facts") await viewFacts(v);
    else if (r === "voice") await viewVoice(v);
    else if (r === "channels") await viewChannels(v);
    else if (r === "analytics") await viewAnalytics(v);
    else location.hash = "#/";
  } catch (e) { console.error(e); }
}

// ------------------------------------------------------------------ обзор
function greeting() { const h = nowW().getHours(); return h < 5 ? "Доброй ночи" : h < 12 ? "Доброе утро" : h < 18 ? "Добрый день" : "Добрый вечер"; }
function countdown(s) {
  const ms = dt(s) - nowW(); if (ms <= 0) return "сейчас";
  const m = Math.round(ms / 6e4), h = Math.floor(m / 60), d = Math.floor(h / 24);
  if (d >= 1) return `через ${d} ${plural(d, "день", "дня", "дней")}`;
  if (h >= 1) return `через ${h} ч ${m % 60} мин`;
  return `через ${m} мин`;
}
async function viewDashboard(v) {
  const d = await api("/api/dashboard");
  const now = nowW();
  const first = S.boot.user.split(" ")[0];
  v.innerHTML = `
  <div class="hello"><div><h1>${greeting()}, ${esc(first)}</h1>
    <p>${DOW_FULL[(now.getDay() + 6) % 7][0].toUpperCase() + DOW_FULL[(now.getDay() + 6) % 7].slice(1)}, ${now.getDate()} ${MONTHS[now.getMonth()]}. На этой неделе ${d.kpi.plan_week} ${plural(d.kpi.plan_week, "публикация", "публикации", "публикаций")}, ${d.kpi.ready_week} уже ${plural(d.kpi.ready_week, "готова", "готовы", "готовы")} и ${plural(d.kpi.ready_week, "стоит", "стоят", "стоят")} в расписании.</p></div>
    ${d.next ? `<a class="autopilot" href="#/item/${d.next.id}" style="text-decoration:none"><span class="ap-ic"><span class="pulse"></span></span><span><b>Автопилот включён · следующая публикация ${countdown(d.next.at)}</b><span>${esc(d.next.title)}</span></span></a>` : ""}
  </div>
  <div class="kpis">
    <div class="card kpi"><span>Опубликовано за 30 дней</span><b>${d.kpi.published}</b><small>материалов в 4 каналах</small></div>
    <div class="card kpi"><span>Охват за 30 дней</span><b>${short(d.kpi.reach)}</b><small>просмотров на сайте и в соцсетях</small></div>
    <div class="card kpi"><span>Вовлечённость в соцсетях</span><b>${String(d.kpi.er).replace(".", ",")}%</b><small>реакции и репосты от просмотров</small></div>
    <div class="card kpi"><span>Ждут согласования</span><b>${d.kpi.review}</b><small>${d.kpi.review ? "клиент получил ссылку" : "всё согласовано"}</small></div>
  </div>
  <div class="grid2">
    <div class="stack">
      <div class="card"><div class="card-h"><h2>Ближайшие публикации</h2><a href="#/plan">Весь план →</a></div>
        <div class="card-b"><ul class="timeline">${d.upcoming.map((i) => `
          <li data-id="${i.id}"><div class="tl-date"><b>${relDay(i.publish_at)}</b>${hm(i.publish_at)}</div>
          ${i.cover_url ? `<img class="thumb" src="${i.cover_url}" alt="">` : `<span class="thumb empty">нет обложки</span>`}
          <div class="tl-main"><h3>${esc(i.title)}</h3><div class="meta"><span class="chip" style="--c:${rubric(i.rubric_id).color}">${esc(rubric(i.rubric_id).name)}</span>${chIcons(i)}</div></div>
          <div class="tl-side">${pill(i.status, i.status_ru)}${scoreBadge(i.quality)}</div></li>`).join("") || `<li class="muted">План пуст. Сгенерируйте его в разделе «План».</li>`}</ul></div></div>
      <div class="card"><div class="card-h"><h2>Охват по неделям</h2><div class="legend">${["site", "telegram", "vk", "zen"].map((c) => `<span><i style="background:${CH_COLOR[c]}"></i>${chName(c)}</span>`).join("")}</div></div>
        <div class="card-b">${stackChart(d.weeks, d.series)}</div></div>
    </div>
    <div class="stack">
      <div class="card"><div class="card-h"><h2>Требует внимания</h2></div><div class="card-b">
        <ul class="attn">${d.attention.map((a) => `<li class="k-${a.kind}" data-id="${a.item}"><span class="dot">${a.kind === "review" ? ICON.clock : a.kind === "approved" ? ICON.check : ICON.alert}</span><div><b>${esc(a.title)}</b><span>${esc(a.text)}</span></div></li>`).join("") || `<li><span class="dot" style="background:var(--green-bg);color:var(--green)">${ICON.check}</span><div><b>Всё под контролем</b><span>Нет просроченных и зависших материалов</span></div></li>`}</ul></div></div>
      <div class="card"><div class="card-h"><h2>Конвейер</h2><a href="#/board">Открыть →</a></div><div class="card-b">
        <div class="pipe">${S.boot.statuses.map((s) => `<div onclick="location.hash='#/board'"><b>${d.pipeline[s.id] || 0}</b><span>${s.name}</span></div>`).join("")}</div></div></div>
      <div class="card"><div class="card-h"><h2>Лучшее за 30 дней</h2><a href="#/analytics">Аналитика →</a></div><div class="card-b">
        <ul class="top-list">${d.top.map((i, k) => `<li data-id="${i.id}"><span class="n">${k + 1}</span><img src="${i.cover_url}" alt=""><div><b>${esc(i.title)}</b><span>${num(i.views)} просмотров · ${esc(rubric(i.rubric_id).name)}</span></div></li>`).join("")}</ul></div></div>
    </div>
  </div>`;
  $$("[data-id]", v).forEach((el) => (el.onclick = () => (location.hash = "#/item/" + el.dataset.id)));
}
function stackChart(weeks, series) {
  const W = 760, H = 240, pl = 46, pb = 28, pt = 24;
  const totals = weeks.map((_, i) => ["site", "telegram", "vk", "zen"].reduce((s, c) => s + series[c][i], 0));
  const max = Math.max(1000, ...totals);
  const step = Math.pow(10, Math.floor(Math.log10(max))) / 2;
  const top = Math.ceil(max / step) * step;
  const bw = (W - pl - 10) / weeks.length;
  let g = "";
  for (let k = 0; k <= 4; k++) {
    const y = pt + (H - pt - pb) * (1 - k / 4);
    g += `<line x1="${pl}" x2="${W}" y1="${y}" y2="${y}" stroke="#e6dbc8" stroke-dasharray="${k ? "3 4" : ""}"/><text x="${pl - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="#857561">${short(top * k / 4)}</text>`;
  }
  weeks.forEach((w, i) => {
    let y = H - pb;
    const x = pl + i * bw + bw * 0.22, ww = bw * 0.56;
    ["site", "telegram", "vk", "zen"].forEach((c) => {
      const h = (series[c][i] / top) * (H - pt - pb);
      if (h > 0) { y -= h; g += `<rect x="${x}" y="${y}" width="${ww}" height="${Math.max(0, h - 1.5)}" rx="3" fill="${CH_COLOR[c]}" opacity="${c === "zen" ? .85 : .9}"><title>${chName(c)}: ${num(series[c][i])}</title></rect>`; }
    });
    const d = dt(w), e = new Date(d.getTime() + 6 * 864e5), m3 = (x) => MONTHS[x.getMonth()].slice(0, 3);
    const lbl = d.getMonth() === e.getMonth() ? `${d.getDate()}–${e.getDate()} ${m3(e)}` : `${d.getDate()} ${m3(d)} – ${e.getDate()} ${m3(e)}`;
    g += `<text x="${x + ww / 2}" y="${H - 8}" text-anchor="middle" font-size="11.5" fill="#857561">${lbl}</text>`;
    if (totals[i]) g += `<text x="${x + ww / 2}" y="${y - 6}" text-anchor="middle" font-size="11" font-weight="600" fill="#4a3f33">${short(totals[i])}</text>`;
  });
  return `<svg class="chart" viewBox="0 0 ${W} ${H}">${g}</svg>`;
}

// ------------------------------------------------------------------ план (календарь)
async function viewPlan(v) {
  const now = nowW();
  if (!S.calMonth) S.calMonth = new Date(now.getFullYear(), now.getMonth(), 1);
  const m = S.calMonth;
  const start = new Date(m); start.setDate(1 - ((m.getDay() + 6) % 7));
  const end = new Date(start); end.setDate(start.getDate() + 42);
  const items = await api(`/api/items?start=${encodeURIComponent(toIso(isoLocal(start)))}&end=${encodeURIComponent(toIso(isoLocal(end)))}`);
  const all = await api(`/api/items`);
  const byDay = {};
  items.forEach((i) => { const d = dt(i.publish_at); const k = d.toDateString(); (byDay[k] = byDay[k] || []).push(i); });
  const weeksNeeded = Math.ceil((((m.getDay() + 6) % 7) + new Date(m.getFullYear(), m.getMonth() + 1, 0).getDate()) / 7);
  const STC = { idea: "#b9ad9b", draft: "#3f5a8c", review: "#c48a1a", approved: "#6b7f2e", scheduled: "#b4532a", published: "#2f6b4f", failed: "#b23a3a" };
  let cells = DOW.map((d) => `<div class="dow">${d}</div>`).join("");
  for (let k = 0; k < weeksNeeded * 7; k++) {
    const d = new Date(start); d.setDate(start.getDate() + k);
    const list = (byDay[d.toDateString()] || []).sort((a, b) => a.publish_at.localeCompare(b.publish_at));
    const cls = [d.getMonth() !== m.getMonth() ? "other" : "", sameDay(d, now) ? "today" : "", d < new Date(now.getFullYear(), now.getMonth(), now.getDate()) ? "past" : "", list.length ? "" : "empty"].join(" ");
    cells += `<div class="day ${cls}"><div class="dn"><span>${d.getDate()}<em class="wd">${MONTHS[d.getMonth()]}, ${DOW_FULL[(d.getDay() + 6) % 7]}</em></span><button class="add" data-day="${isoLocal(d)}" title="Добавить идею">+</button></div>
      ${list.map((i) => `<button class="ev" style="--c:${rubric(i.rubric_id).color}" data-id="${i.id}" title="${esc(i.title)} · ${esc(i.status_ru)}"><span class="t"><span>${hm(i.publish_at)}</span><span class="st" style="background:${STC[i.status]}"></span></span><span class="tt">${esc(i.title)}</span></button>`).join("")}</div>`;
  }
  // баланс рубрик за 30 дней назад и 30 вперёд
  const from = new Date(now); from.setDate(from.getDate() - 30); const to = new Date(now); to.setDate(to.getDate() + 30);
  const span = all.filter((i) => i.publish_at && dt(i.publish_at) >= from && dt(i.publish_at) <= to);
  const total = span.length || 1;
  v.innerHTML = `<div class="page-head"><div><h1>Контент-план</h1><p>Публикации по дням. Цвет — рубрика, точка — статус. Нажмите на материал, чтобы открыть его.</p></div>
    <div class="actions"><button class="btn" id="add">${ICON.plus}Идея</button><button class="btn accent" id="gen">${ICON.spark}Сгенерировать план</button></div></div>
  <div class="cal-bar"><button class="btn sm" id="prev" aria-label="Предыдущий месяц">‹</button><h2>${MONTHS_N[m.getMonth()]} ${m.getFullYear()}</h2><button class="btn sm" id="next" aria-label="Следующий месяц">›</button>
    <button class="btn sm ghost" id="today">Сегодня</button>
    <div class="cal-legend">${Object.entries({ idea: "Идея", draft: "Черновик", review: "Согласование", scheduled: "В расписании", published: "Опубликовано" }).map(([k, n]) => `<span class="legend"><span><i style="background:${STC[k]};border-radius:50%"></i>${n}</span></span>`).join("")}</div></div>
  <div class="cal">${cells}</div>
  <div class="balance">${S.boot.rubrics.map((r) => { const n = span.filter((i) => i.rubric_id === r.id).length; const f = Math.round(n / total * 100); return `
    <div class="card bal" style="--c:${r.color}"><span class="chip" style="--c:${r.color}">${esc(r.name)}</span>
    <div class="bar"><i style="width:${Math.min(100, f)}%"></i><em style="left:${r.share}%" title="Цель ${r.share}%"></em></div>
    <small>${n} ${plural(n, "материал", "материала", "материалов")} · ${f}% при цели ${r.share}%</small></div>`; }).join("")}</div>`;
  $("#prev").onclick = () => { S.calMonth = new Date(m.getFullYear(), m.getMonth() - 1, 1); viewPlan(v); };
  $("#next").onclick = () => { S.calMonth = new Date(m.getFullYear(), m.getMonth() + 1, 1); viewPlan(v); };
  $("#today").onclick = () => { S.calMonth = null; viewPlan(v); };
  $$(".ev", v).forEach((e) => (e.onclick = () => (location.hash = "#/item/" + e.dataset.id)));
  $$(".add", v).forEach((b) => (b.onclick = () => { const d = dt(b.dataset.day); d.setHours(10, 0); ideaModal(isoLocal(d)); }));
  $("#add").onclick = () => { const d = nowW(); d.setDate(d.getDate() + 1); d.setHours(10, 0, 0, 0); ideaModal(isoLocal(d)); };
  $("#gen").onclick = planModal;
}
function ideaModal(when) {
  modal("Новая идея", `
    <label class="field">Тема<input class="inp" id="i-title" placeholder="Например: Как выбрать кофемолку для дома" maxlength="160"></label>
    <div class="row"><label class="field">Рубрика<select class="inp" id="i-rub">${S.boot.rubrics.map((r) => `<option value="${r.id}">${esc(r.name)}</option>`).join("")}</select></label>
    <label class="field">Формат<select class="inp" id="i-fmt">${S.boot.formats.map((f) => `<option value="${f.id}">${f.name}</option>`).join("")}</select></label></div>
    <div class="row"><label class="field">Ключевой запрос<input class="inp" id="i-kw" placeholder="кофемолка для дома"></label>
    <label class="field">Дата и время<input class="inp" id="i-at" value="${dateField(when)}" placeholder="дд.мм.гггг чч:мм"></label></div>
    <div class="modal-f"><button class="btn" data-x>Отмена</button><button class="btn" id="i-save">Сохранить идею</button><button class="btn primary" id="i-write">${ICON.spark}Сохранить и написать</button></div>`, (m, close) => {
    $("[data-x]", m).onclick = close;
    $("#i-title", m).focus();
    const save = async (write) => {
      const title = $("#i-title", m).value.trim();
      if (title.length < 5) return toast("Тема слишком короткая", true);
      if (!parseField($("#i-at", m).value)) return toast("Дата в формате 16.12.2026 10:00", true);
      const it = await api("/api/items", { method: "POST", body: { title, rubric_id: +$("#i-rub", m).value, format: $("#i-fmt", m).value, keywords: $("#i-kw", m).value, publish_at: toIso(parseField($("#i-at", m).value)) } });
      if (write) await api(`/api/items/${it.id}/write`, { method: "POST", body: {} });
      close(); location.hash = "#/item/" + it.id; toast(write ? "Материал подготовлен" : "Идея добавлена в план");
    };
    $("#i-save", m).onclick = () => save(false);
    $("#i-write", m).onclick = (e) => { e.target.disabled = true; save(true).catch(() => (e.target.disabled = false)); };
  });
}
function planModal() {
  const sc = S.boot.schedule || { per_week: 5, time: "10:00" };
  modal("Сгенерировать план", `
    <p class="lead">Темы подбираются из банка идей и базы фактов с учётом целевых долей рубрик. Пустые дни после последней публикации заполнятся идеями, которые можно сразу отправить в работу.</p>
    <div class="row"><label class="field">Период<select class="inp" id="p-w"><option value="1">1 неделя</option><option value="2" selected>2 недели</option><option value="4">4 недели</option></select></label>
    <label class="field">Публикаций в неделю<select class="inp" id="p-n">${[2, 3, 4, 5, 6, 7].map((n) => `<option ${n === sc.per_week ? "selected" : ""}>${n}</option>`).join("")}</select></label>
    <label class="field">Время<input class="inp" id="p-t" value="${sc.time}" placeholder="10:00" maxlength="5"></label></div>
    <div class="plan-preview">${S.boot.rubrics.map((r) => `<span class="chip" style="--c:${r.color};margin-right:14px">${esc(r.name)} ${r.share}%</span>`).join("")}</div>
    <label class="set-row" style="cursor:pointer"><div><b>Сразу написать тексты</b><span>Статья, посты для каналов и обложка для каждой идеи</span></div><span class="switch"><input type="checkbox" id="p-write" checked><span></span></span></label>
    <div id="p-prog" class="hidden"><div class="progress"><i style="width:0"></i></div><p class="muted" style="font-size:13px;margin:8px 0 0" id="p-cur"></p></div>
    <div class="modal-f"><button class="btn" data-x>Отмена</button><button class="btn accent" id="p-go">${ICON.spark}Сгенерировать</button></div>`, (m, close) => {
    $("[data-x]", m).onclick = close;
    $("#p-go", m).onclick = async (e) => {
      const tm = $("#p-t", m).value.trim().padStart(5, "0");
      if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(tm)) return toast("Время в формате 10:00", true);
      $("#p-t", m).value = tm;
      e.target.disabled = true;
      const r = await api("/api/plan", { method: "POST", body: { weeks: +$("#p-w", m).value, per_week: +$("#p-n", m).value, time: $("#p-t", m).value } }).catch(() => null);
      if (!r) return (e.target.disabled = false);
      S.boot.schedule = { per_week: +$("#p-n", m).value, time: $("#p-t", m).value };
      if (!r.created) { toast("Свободных дней или новых тем не нашлось"); close(); return; }
      if ($("#p-write", m).checked) {
        $("#p-prog", m).classList.remove("hidden");
        const job = await api("/api/batch/write", { method: "POST", body: { ids: r.ids } });
        await pollJob(job.job, m);
      }
      close(); toast(`В план добавлено ${r.created} ${plural(r.created, "материал", "материала", "материалов")}`);
      const d = dt(r.items[0].publish_at); S.calMonth = new Date(d.getFullYear(), d.getMonth(), 1);
      route();
    };
  });
}
async function pollJob(id, m) {
  for (;;) {
    const j = await api("/api/jobs/" + id);
    $(".progress i", m).style.width = (j.done / j.total) * 100 + "%";
    $("#p-cur", m).textContent = j.finished ? "Готово" : `Пишем ${j.done + 1} из ${j.total}: ${j.current || ""}`;
    if (j.finished) return;
    await new Promise((r) => setTimeout(r, 450));
  }
}

// ------------------------------------------------------------------ конвейер
async function viewBoard(v) {
  const items = await api("/api/items");
  const now = nowW(); const monthAgo = new Date(now); monthAgo.setDate(now.getDate() - 14);
  const cols = S.boot.statuses.map((s) => ({ ...s, items: items.filter((i) => i.status === s.id || (s.id === "draft" && i.status === "failed")) }));
  const pub = cols.find((c) => c.id === "published");
  pub.items = pub.items.filter((i) => dt(i.publish_at) >= monthAgo).reverse();
  v.innerHTML = `<div class="page-head"><div><h1>Конвейер</h1><p>Каждый материал проходит путь от идеи до публикации. Опубликованные показаны за 2 недели.</p></div>
    <div class="actions"><button class="btn" id="add">${ICON.plus}Идея</button></div></div>
  <div class="board">${cols.map((c) => `<div class="col"><div class="col-h"><b>${c.name}</b><span>${c.items.length}</span></div>
    ${c.id === "idea" && c.items.length ? `<button class="btn sm accent" id="write-all">${ICON.spark}Написать все (${c.items.length})</button>` : ""}
    ${c.items.map((i) => `<div class="bcard" data-id="${i.id}">${i.cover_url ? `<img src="${i.cover_url}" alt="" loading="lazy">` : ""}
      <span class="chip" style="--c:${rubric(i.rubric_id).color}">${esc(rubric(i.rubric_id).name)}</span>
      <h3>${esc(i.title)}</h3>
      <div class="bf"><span>${i.publish_at ? relDayShort(i.publish_at) + ", " + hm(i.publish_at) : "без даты"}</span>${i.status === "published" ? `<span>${ICON.eye.replace("<svg", '<svg width="13" height="13" style="vertical-align:-2px"')} ${short(i.views)}</span>` : scoreBadge(i.quality)}</div></div>`).join("")}
  </div>`).join("")}</div>`;
  $$(".bcard", v).forEach((c) => (c.onclick = () => (location.hash = "#/item/" + c.dataset.id)));
  $("#add").onclick = () => { const d = nowW(); d.setDate(d.getDate() + 1); d.setHours(10, 0, 0, 0); ideaModal(isoLocal(d)); };
  const wa = $("#write-all");
  if (wa) wa.onclick = () => {
    const ids = cols[0].items.map((i) => i.id);
    modal("Написать все идеи", `<p class="lead">Будут подготовлены ${ids.length} ${plural(ids.length, "материал", "материала", "материалов")}: статья, версии для каналов и обложка.</p>
      <div id="p-prog"><div class="progress"><i style="width:0"></i></div><p class="muted" style="font-size:13px;margin:8px 0 0" id="p-cur">Запускаем…</p></div>`, async (m, close) => {
      const job = await api("/api/batch/write", { method: "POST", body: { ids } });
      await pollJob(job.job, m); close(); toast("Черновики готовы"); route();
    });
  };
}

// ------------------------------------------------------------------ материал
const STEP_ORDER = ["idea", "draft", "review", "approved", "scheduled", "published"];
async function viewItem(v, id, keepTab) {
  const it = await api("/api/items/" + id);
  if (!keepTab) { S.tab = "site"; S.edit = false; }
  const rub = rubric(it.rubric_id);
  const si = STEP_ORDER.indexOf(it.status === "failed" ? "scheduled" : it.status);
  const hasText = !!it.body;
  const actions = [];
  if (it.status !== "published") {
    if (!hasText) actions.push(`<button class="btn accent" data-act="write">${ICON.spark}Написать материал</button>`);
    else actions.push(`<button class="btn" data-act="rewrite">${ICON.refresh}Переписать</button>`);
    if (hasText && ["draft", "failed"].includes(it.status)) actions.push(`<button class="btn primary" data-act="review">${ICON.send}На согласование</button>`);
    if (it.status === "review") actions.push(`<button class="btn green" data-act="approve">${ICON.check}Одобрить</button>`);
    if (it.status === "approved") actions.push(`<button class="btn primary" data-act="schedule">${ICON.clock}В расписание</button>`);
    if (hasText) actions.push(`<button class="btn" data-act="publish">Опубликовать сейчас</button>`);
  } else actions.push(`<a class="btn" href="${it.blog_url}" target="_blank" rel="noopener">${ICON.ext}Открыть статью</a>`);

  v.innerHTML = `<div class="crumbs"><a href="#/plan">План</a><span>/</span><a href="#/board">Конвейер</a><span>/</span><span>${esc(it.format_ru)}</span></div>
  <div class="ed-head"><div><h1>${esc(it.title)}</h1>
    <div style="display:flex;gap:12px;align-items:center;margin-top:8px;flex-wrap:wrap">${pill(it.status, it.status_ru)}<span class="chip" style="--c:${rub.color}">${esc(rub.name)}</span>
    <span class="muted" style="font-size:13px">${it.publish_at ? (it.status === "published" ? "Опубликовано " : "Публикация ") + fullDate(it.publish_at) : "Дата не выбрана"}</span>
    ${it.meta.engine ? `<span class="muted" style="font-size:13px">${it.meta.engine === "llm" ? "Написано нейросетью" : "Собрано из фактов"}${it.meta.fallback ? " (нейросеть недоступна)" : ""}${it.meta.edited ? ", отредактировано" : ""}</span>` : ""}</div></div>
    <div class="actions">${actions.join("")}</div></div>
  <ol class="steps">${["Идея", "Черновик", "Согласование", "Одобрено", "В расписании", "Опубликовано"].map((n, k) => `<li class="${k < si || it.status === "published" ? "done" : k === si ? "cur" : ""}"><i>${k < si || it.status === "published" ? "✓" : k + 1}</i>${n}</li>`).join("")}</ol>
  <div class="ed"><div class="card" id="main"></div><div class="side" id="side"></div></div>`;

  renderMain(it); renderSide(it);
  $$("[data-act]", v).forEach((b) => (b.onclick = () => itemAction(it, b.dataset.act, b)));
}
async function itemAction(it, act, btn) {
  const reload = (fresh) => viewItem($("#view"), it.id, true);
  if (btn) btn.disabled = true;
  try {
    if (act === "write" || act === "rewrite") {
      if (act === "rewrite" && !confirm("Переписать текст и версии для каналов заново? Ручные правки будут заменены.")) { btn.disabled = false; return; }
      btn.innerHTML = "Пишем…";
      await api(`/api/items/${it.id}/write`, { method: "POST", body: {} }); toast("Материал подготовлен");
    } else if (act === "review") {
      await api(`/api/items/${it.id}/status`, { method: "POST", body: { status: "review" } });
      toast("Отправлено на согласование. Ссылка для клиента в блоке справа");
    } else if (act === "approve") { await api(`/api/items/${it.id}/status`, { method: "POST", body: { status: "approved" } }); toast("Материал одобрен"); }
    else if (act === "schedule") { await api(`/api/items/${it.id}/status`, { method: "POST", body: { status: "scheduled" } }); toast("Поставлено в расписание"); }
    else if (act === "publish") {
      if (!confirm("Опубликовать сейчас во всех включённых каналах?")) { btn.disabled = false; return; }
      await api(`/api/items/${it.id}/publish`, { method: "POST" }); toast("Опубликовано");
    }
    reload();
  } catch (_) { if (btn) btn.disabled = false; }
}
function renderMain(it) {
  const m = $("#main");
  const tabs = ["site", "telegram", "vk", "zen"];
  const v = it.variants || {};
  m.innerHTML = `<div class="tabs">${tabs.map((t) => `<button class="tab ${S.tab === t ? "on" : ""} ${v[t] && !v[t].enabled ? "offch" : ""}" data-t="${t}">${ICON[t]}${t === "site" ? "Статья" : chName(t)}${v[t]?.text ? `<span class="len">${num(v[t].length)}</span>` : ""}</button>`).join("")}
    <div class="tabbar-r">${S.tab !== "site" && v[S.tab] ? `<span>Публиковать</span><label class="switch"><input type="checkbox" id="ch-on" ${v[S.tab].enabled ? "checked" : ""} ${it.status === "published" ? "disabled" : ""}><span></span></label>` : ""}</div></div>
  <div class="ed-body" id="ed-body"></div>`;
  $$(".tab", m).forEach((b) => (b.onclick = () => { S.tab = b.dataset.t; S.edit = false; renderMain(it); }));
  const on = $("#ch-on", m);
  if (on) on.onchange = async () => { const fresh = await api(`/api/items/${it.id}/variants/${S.tab}`, { method: "PUT", body: { enabled: on.checked } }); Object.assign(it, fresh); renderMain(it); renderSide(it); toast(on.checked ? `${chName(S.tab)}: включено` : `${chName(S.tab)}: не публикуем`); };
  const b = $("#ed-body", m);
  if (!it.body) {
    b.innerHTML = `<div class="empty-state"><h3>Текста пока нет</h3><p>Генератор подберёт факты бренда по теме «${esc(it.title)}», напишет статью, версии для Telegram, ВКонтакте и Дзена и нарисует обложку.</p>
      <button class="btn accent" id="w">${ICON.spark}Написать материал</button></div>`;
    $("#w", b).onclick = (e) => itemAction(it, "write", e.currentTarget);
    return;
  }
  const vv = v[S.tab];
  const editable = it.status !== "published";
  const tools = `<div class="ed-tools"><span class="note">${S.tab === "site" ? `${it.quality.words || 0} слов · ${Math.max(1, Math.round((it.quality.words || 0) / 180))} мин чтения` : S.tab === "telegram" ? `${num(vv.length)} / 1024 символов подписи к фото` : S.tab === "vk" ? `${num(vv.length)} символов` : "Попадёт в RSS-ленту для Дзена"}</span>
    ${editable ? `<div class="actions">${S.edit ? `<button class="btn sm" id="cancel">Отмена</button><button class="btn sm primary" id="save">Сохранить</button>` : `<button class="btn sm" id="edit">${ICON.edit}Редактировать</button>`}</div>` : ""}</div>`;
  if (S.edit) {
    b.innerHTML = tools + `<textarea class="md" id="md">${esc(vv.text)}</textarea><p class="muted" style="font-size:12.5px;margin:8px 0 0">Разметка: ## подзаголовок, **жирный**, - список, 1. нумерованный список, > цитата, [текст](ссылка)</p>`;
    $("#cancel", b).onclick = () => { S.edit = false; renderMain(it); };
    $("#save", b).onclick = async () => { const fresh = await api(`/api/items/${it.id}/variants/${S.tab}`, { method: "PUT", body: { text: $("#md", b).value } }); S.edit = false; Object.assign(it, fresh); renderMain(it); renderSide(it); toast("Сохранено, проверки качества обновлены"); };
    return;
  }
  const b0 = S.boot.brand;
  const cover = it.cover_url ? `<img src="${it.cover_url}" alt="">` : "";
  const when = it.publish_at ? fullDate(it.publish_at) : "";
  let html = "";
  if (S.tab === "site") {
    html = `<div class="sheet"><span class="chip" style="--c:${rubric(it.rubric_id).color}">${esc(rubric(it.rubric_id).name)}</span>
      <h1 class="s-title">${esc(it.title)}</h1><div class="s-by"><span>${esc(b0.author || "")}</span><span>${when}</span></div>
      ${it.cover_url ? `<img class="s-cover" src="${it.cover_url}" alt="">` : ""}
      <div class="prose">${it.body_html}</div>
      ${(it.meta.faq || []).length ? `<div class="faq"><h2 style="font-size:22px;margin-top:14px">Частые вопросы</h2>${it.meta.faq.map((f) => `<h3>${esc(f.q)}</h3><p>${esc(f.a)}</p>`).join("")}</div>` : ""}</div>`;
  } else if (!vv.enabled) {
    html = `<div class="ch-off">${ICON[S.tab].replace("<svg", '<svg width="28" height="28"')}<p>Публикация в «${chName(S.tab)}» для этого материала выключена.<br>Включите переключатель справа вверху, если она нужна.</p></div>`;
  } else if (S.tab === "telegram") {
    const views = vv.stats?.views ? short(vv.stats.views) : "";
    html = `<div class="tg-wrap"><div class="tg-top"><span class="av">СО</span><div><b>${esc(b0.name)}</b><span>канал</span></div></div>
      <div class="tg-msg">${cover}<div class="tx">${vv.tg_html}</div><div class="ft">${views ? `<span>${ICON.eye.replace("<svg", '<svg width="13" height="13" style="vertical-align:-2px"')} ${views}</span>` : ""}<span>${it.publish_at ? hm(it.publish_at) : ""}</span></div></div></div>`;
  } else if (S.tab === "vk") {
    const st = vv.stats || {};
    html = `<div class="vk"><div class="vk-h"><span class="av">СО</span><div><b>${esc(b0.name)} · кофе в Вологде</b><span>${when || "не опубликовано"}</span></div></div>
      <div class="tx">${esc(vv.text)}</div>${cover}
      <div class="vk-f"><span>${ICON.heart}${st.views ? " " + st.reactions : ""}</span><span>${ICON.chat}${st.views ? " " + Math.round((st.reactions || 0) / 9) : ""}</span><span>${ICON.share}${st.views ? " " + st.shares : ""}</span>${st.views ? `<span>${ICON.eye.replace("<svg", '<svg width="15" height="15"')} ${short(st.views)}</span>` : ""}</div></div>`;
  } else if (S.tab === "zen") {
    html = `<div class="zen"><div class="zen-h"><span class="zl">${ICON.zen.replace("<svg", '<svg width="14" height="14" style="color:#fff"')}</span><div><b>${esc(b0.name)}</b><br><span>Дзен · статья</span></div></div>
      <h1>${esc(it.meta.zen_title || it.title)}</h1>${cover}<div class="prose">${vv.html}</div></div>`;
  }
  b.innerHTML = tools + html;
  const e = $("#edit", b);
  if (e) e.onclick = () => { S.edit = true; renderMain(it); };
}
function ring(score) {
  const c = 2 * Math.PI * 26, col = score >= 85 ? "#2f6b4f" : score >= 70 ? "#b9821a" : "#b23a3a";
  return `<div class="ring"><svg viewBox="0 0 62 62"><circle cx="31" cy="31" r="26" fill="none" stroke="#efe7d8" stroke-width="6"/><circle cx="31" cy="31" r="26" fill="none" stroke="${col}" stroke-width="6" stroke-linecap="round" stroke-dasharray="${c * score / 100} ${c}"/></svg><b>${score}</b></div>`;
}
function renderSide(it) {
  const s = $("#side");
  const pubd = it.status === "published";
  const q = it.quality || {};
  const okN = (q.checks || []).filter((c) => c.ok).length;
  const reviewUrl = location.origin + "/review/" + it.review_token;
  const slug = it.meta.slug || "";
  const site = (S.boot.brand.site || "").replace(/^https?:\/\//, "");
  s.innerHTML = `
  <div class="card"><div class="card-h"><h3>${pubd ? "Публикация" : "Когда и где"}</h3></div><div class="card-b">
    ${pubd ? `<div class="pubstat">${["site", "telegram", "vk", "zen"].map((c) => { const v = it.variants[c]; if (!v.enabled) return ""; return `<div><span style="display:flex;gap:8px;align-items:center"><span class="ch ${v.status === "published" ? "ok" : v.status === "failed" ? "err" : ""}">${ICON[c]}</span>${chName(c)}</span><span>${v.stats?.views ? short(v.stats.views) + " просм." : ""} ${v.url ? `<a href="${c === "site" ? it.blog_url : esc(v.url)}" target="_blank" rel="noopener">открыть</a>` : ""}</span></div>${v.error ? `<div style="color:var(--red);font-size:12px">${esc(v.error)}</div>` : ""}`; }).join("")}</div>`
    : `<div class="field" style="margin-bottom:12px">Дата и время<input class="inp" id="s-at" value="${dateField(serverOffsetDate(it.publish_at))}" placeholder="дд.мм.гггг чч:мм"></div>
    <div class="chan-toggles">${["site", "telegram", "vk", "zen"].map((c) => `<label><span>${ICON[c]}${chName(c)}</span><span class="switch"><input type="checkbox" data-ch="${c}" ${it.variants[c].enabled ? "checked" : ""}><span></span></span></label>`).join("")}</div>
    <div class="row" style="margin-top:12px"><label class="field">Рубрика<select class="inp" id="s-rub">${S.boot.rubrics.map((r) => `<option value="${r.id}" ${r.id === it.rubric_id ? "selected" : ""}>${esc(r.name)}</option>`).join("")}</select></label>
    <label class="field">Формат<select class="inp" id="s-fmt">${S.boot.formats.map((f) => `<option value="${f.id}" ${f.id === it.format ? "selected" : ""}>${f.name}</option>`).join("")}</select></label></div>
    <label class="field" style="margin-top:10px">Ключевой запрос<input class="inp" id="s-kw" value="${esc(it.keywords)}"></label>
    ${it.status !== "idea" ? "" : `<label class="field" style="margin-top:10px">Тема<input class="inp" id="s-title" value="${esc(it.title)}"></label>`}
    <div style="display:flex;justify-content:space-between;margin-top:12px"><button class="btn sm ghost" id="s-del" style="color:var(--red)">${ICON.trash}Удалить</button><button class="btn sm" id="s-save">Сохранить</button></div>`}
  </div></div>
  ${it.body ? `
  <div class="card"><div class="card-h"><h3>Качество</h3><span class="muted" style="font-size:12.5px">${okN} из ${(q.checks || []).length} проверок</span></div><div class="card-b">
    <div class="qual">${ring(q.score || 0)}<p><b>${q.score >= 85 ? "Готово к публикации" : q.score >= 70 ? "Можно публиковать, есть замечания" : "Нужна доработка"}</b><br>Цифры сверяются с базой фактов, стиль с голосом бренда.</p></div>
    <ul class="checks">${(q.checks || []).map((c) => `<li class="${c.ok ? "ok" : c.warn ? "warn" : "bad"}"><span class="ic">${c.ok ? "✓" : "!"}</span><div><b>${esc(c.label)}</b><span>${esc(c.value)}${!c.ok && c.hint ? ". " + esc(c.hint) : ""}</span></div></li>`).join("")}</ul></div></div>
  <div class="card"><div class="card-h"><h3>Обложка</h3></div><div class="card-b">
    ${it.cover_url ? `<img class="cover-img" src="${it.cover_url}" alt="">` : ""}
    ${pubd ? "" : `<div class="seg" id="c-style">${[["photo", "Фото"], ["paper", "Бумага"], ["color", "Цвет"]].concat(S.boot.image_ai ? [["ai", "Нейросеть"]] : []).map(([k, n]) => `<button data-s="${k}" class="${it.cover_style === k ? "on" : ""}">${n}</button>`).join("")}</div>
    <div class="stock" id="c-photo">${S.boot.stock.map((f) => `<button data-p="${f}" title="Выбрать фото"><img src="/stock/${f}" alt=""></button>`).join("")}</div>`}
  </div></div>
  <div class="card"><div class="card-h"><h3>Факты в тексте</h3><a href="#/facts">База →</a></div><div class="card-b">
    <ul class="facts-used">${(it.facts || []).map((f) => `<li><b>${esc(f.title)}</b> <span class="kind">${KIND[f.kind] || f.kind}</span><span>${esc(f.body)}</span></li>`).join("") || `<li class="muted">Текст отредактирован вручную</li>`}</ul></div></div>
  <div class="card"><div class="card-h"><h3>SEO</h3></div><div class="card-b">
    <label class="field">Заголовок для поиска<input class="inp" id="seo-t" value="${esc(it.meta.seo_title || "")}" ${pubd ? "disabled" : ""}></label>
    <label class="field" style="margin-top:10px">Описание<textarea class="inp" id="seo-d" rows="3" ${pubd ? "disabled" : ""}>${esc(it.meta.description || "")}</textarea></label>
    <div class="snippet"><div class="u">${esc(site)} › blog › ${esc(slug)}</div><div class="h" id="sn-h">${esc(it.meta.seo_title || it.title)}</div><div class="d" id="sn-d">${esc(it.meta.description || "")}</div></div>
    ${pubd ? "" : `<div style="text-align:right;margin-top:10px"><button class="btn sm" id="seo-save">Сохранить SEO</button></div>`}
  </div></div>` : ""}
  <div class="card"><div class="card-h"><h3>Согласование</h3></div><div class="card-b">
    ${it.body && !pubd ? `<div class="linkbox"><input class="inp" readonly value="${esc(reviewUrl)}" aria-label="Ссылка для клиента"><button class="btn sm" id="copy" title="Скопировать">${ICON.copy}</button><a class="btn sm" href="${esc(reviewUrl)}" target="_blank" rel="noopener" title="Открыть страницу клиента">${ICON.ext}</a></div>
    <p class="muted" style="font-size:12.5px;margin:-4px 0 12px">Клиент открывает ссылку без входа и нажимает «Согласовать» или «Нужны правки».</p>` : ""}
    <ul class="thread">${it.comments.slice().reverse().map((c) => `<li class="${c.kind}"><div class="who"><b>${esc(c.author)}</b><span>${fullDate(c.created_at)}</span></div>${esc(c.text)}</li>`).join("")}</ul>
    <div class="row"><input class="inp" id="cm" placeholder="Комментарий для команды"><button class="btn" id="cm-send" style="flex:none">${ICON.send}</button></div>
  </div></div>`;

  const save = $("#s-save", s);
  if (save) save.onclick = async () => {
    const at = parseField($("#s-at", s).value);
    if ($("#s-at", s).value.trim() && !at) return toast("Дата в формате 16.12.2026 10:00", true);
    const body = { publish_at: toIso(at), rubric_id: +$("#s-rub", s).value, format: $("#s-fmt", s).value, keywords: $("#s-kw", s).value };
    if ($("#s-title", s)) body.title = $("#s-title", s).value.trim();
    await api(`/api/items/${it.id}`, { method: "PATCH", body }); toast("Сохранено"); viewItem($("#view"), it.id, true);
  };
  const del = $("#s-del", s);
  if (del) del.onclick = async () => { if (!confirm("Удалить материал из плана?")) return; await api(`/api/items/${it.id}`, { method: "DELETE" }); toast("Материал удалён"); location.hash = "#/plan"; };
  $$("[data-ch]", s).forEach((c) => (c.onchange = async () => { const fresh = await api(`/api/items/${it.id}/variants/${c.dataset.ch}`, { method: "PUT", body: { enabled: c.checked } }); Object.assign(it, fresh); renderMain(it); }));
  $$("#c-style button", s).forEach((b) => (b.onclick = async () => { b.textContent = "…"; const fresh = await api(`/api/items/${it.id}/cover`, { method: "POST", body: { style: b.dataset.s } }); Object.assign(it, fresh); renderSide(it); renderMain(it); }));
  $$("#c-photo button", s).forEach((b) => (b.onclick = async () => { const st = it.cover_style === "ai" ? "photo" : it.cover_style || "photo"; const fresh = await api(`/api/items/${it.id}/cover`, { method: "POST", body: { style: st, photo: b.dataset.p } }); Object.assign(it, fresh); renderSide(it); renderMain(it); }));
  const st = $("#seo-t", s), sd = $("#seo-d", s);
  if (st) { st.oninput = () => ($("#sn-h", s).textContent = st.value || it.title); sd.oninput = () => ($("#sn-d", s).textContent = sd.value); }
  const ss = $("#seo-save", s);
  if (ss) ss.onclick = async () => { const fresh = await api(`/api/items/${it.id}`, { method: "PATCH", body: { seo_title: st.value, description: sd.value } }); Object.assign(it, fresh); renderSide(it); toast("SEO сохранено"); };
  const cp = $("#copy", s);
  if (cp) cp.onclick = () => { navigator.clipboard?.writeText(reviewUrl); toast("Ссылка скопирована"); };
  const send = async () => { const t = $("#cm", s).value.trim(); if (!t) return; const fresh = await api(`/api/items/${it.id}/comment`, { method: "POST", body: { text: t } }); Object.assign(it, fresh); renderSide(it); };
  $("#cm-send", s).onclick = send;
  $("#cm", s).onkeydown = (e) => { if (e.key === "Enter") send(); };
}

// ------------------------------------------------------------------ факты
async function viewFacts(v, keep) {
  const facts = await api("/api/facts");
  S.factKind = keep ? S.factKind : "";
  const kinds = [...new Set(facts.map((f) => f.kind))];
  v.innerHTML = `<div class="page-head"><div><h1>Факты бренда</h1><p>Единственный источник цифр, цен и обещаний. Генератор берёт факты отсюда и не выдумывает своих.</p></div>
    <div class="actions"><button class="btn primary" id="add">${ICON.plus}Добавить факт</button></div></div>
  <div class="facts-layout"><div>
    <div class="filters"><button data-k="" class="on">Все · ${facts.length}</button>${kinds.map((k) => `<button data-k="${k}">${KIND[k] || k} · ${facts.filter((f) => f.kind === k).length}</button>`).join("")}<input class="inp" id="fq" placeholder="Поиск по фактам"></div>
    <div class="fact-list" id="fl"></div></div>
  <div class="stack"><div class="card"><div class="card-h"><h2>Проверка подбора</h2></div><div class="card-b">
    <p class="muted" style="margin:0 0 10px;font-size:13.5px">Введите тему и посмотрите, какие факты генератор возьмёт в текст.</p>
    <div class="row"><input class="inp" id="probe" value="Как заварить кофе во френч-прессе"><button class="btn" id="probe-go" style="flex:none">Проверить</button></div>
    <ul class="probe-res" id="probe-res"></ul></div></div>
    <div class="card"><div class="card-b" style="font-size:13.5px;color:var(--ink2)"><h3 style="font-size:16px;margin-bottom:8px">Как это работает</h3>
    Поиск по смыслу с учётом словоформ: «френч-прессе» найдёт «френч-пресс». Если в тексте появится цифра, которой нет в фактах, проверка качества подсветит её красным, и материал не уйдёт без внимания редактора.</div></div></div></div>`;
  const draw = () => {
    const q = $("#fq").value.toLowerCase();
    const list = facts.filter((f) => (!S.factKind || f.kind === S.factKind) && (!q || (f.title + f.body + f.tags).toLowerCase().includes(q)));
    $("#fl").innerHTML = list.map((f) => `<div class="card fact" data-id="${f.id}"><div class="fh"><h3>${esc(f.title)}</h3><span class="kind">${KIND[f.kind] || f.kind}</span></div><p>${esc(f.body)}</p><div class="ff"><span>${esc(f.tags.split(" ").slice(0, 4).join(", "))}</span><span>в ${f.uses} ${plural(f.uses, "материале", "материалах", "материалах")}</span></div></div>`).join("") || `<p class="muted">Ничего не найдено</p>`;
    $$(".fact", v).forEach((c) => (c.onclick = () => factModal(facts.find((f) => f.id === +c.dataset.id), v)));
  };
  $$(".filters button", v).forEach((b) => (b.onclick = () => { S.factKind = b.dataset.k; $$(".filters button", v).forEach((x) => x.classList.toggle("on", x === b)); draw(); }));
  $("#fq").oninput = draw;
  draw();
  const probe = async () => {
    const r = await api("/api/facts/search", { method: "POST", body: { q: $("#probe").value, format: "guide" } });
    const max = Math.max(...r.map((x) => x.score), 0.001);
    $("#probe-res").innerHTML = r.map((f) => `<li><b>${esc(f.title)}</b> <span class="kind">${KIND[f.kind] || f.kind}</span><div class="bar"><i style="width:${Math.round(f.score / max * 100)}%"></i></div></li>`).join("") || `<li class="muted">Подходящих фактов нет. Добавьте их, чтобы генератор мог писать на эту тему.</li>`;
  };
  $("#probe-go").onclick = probe;
  $("#probe").onkeydown = (e) => e.key === "Enter" && probe();
  probe();
  $("#add").onclick = () => factModal(null, v);
}
function factModal(f, v) {
  modal(f ? "Факт" : "Новый факт", `
    <label class="field">Название<input class="inp" id="f-t" value="${esc(f?.title || "")}"></label>
    <label class="field">Тип<select class="inp" id="f-k">${Object.entries(KIND).filter(([k]) => k !== "fact").map(([k, n]) => `<option value="${k}" ${f?.kind === k ? "selected" : ""}>${n}</option>`).join("")}</select></label>
    <label class="field">Текст факта<small>Пишите так, как это можно сказать покупателю: цены, сроки, адреса, условия.</small><textarea class="inp" id="f-b" rows="5">${esc(f?.body || "")}</textarea></label>
    <label class="field">Ключевые слова<input class="inp" id="f-g" value="${esc(f?.tags || "")}" placeholder="через пробел"></label>
    <div class="modal-f">${f ? `<button class="btn ghost" id="f-del" style="color:var(--red);margin-right:auto">${ICON.trash}Удалить</button>` : ""}<button class="btn" data-x>Отмена</button><button class="btn primary" id="f-save">Сохранить</button></div>`, (m, close) => {
    $("[data-x]", m).onclick = close;
    $("#f-save", m).onclick = async () => {
      const body = { title: $("#f-t", m).value, kind: $("#f-k", m).value, body: $("#f-b", m).value, tags: $("#f-g", m).value };
      await api(f ? `/api/facts/${f.id}` : "/api/facts", { method: f ? "PUT" : "POST", body });
      close(); toast("Факт сохранён"); viewFacts(v, true);
    };
    const d = $("#f-del", m);
    if (d) d.onclick = async () => { if (!confirm("Удалить факт?")) return; await api(`/api/facts/${f.id}`, { method: "DELETE" }); close(); toast("Факт удалён"); viewFacts(v, true); };
  });
}

// ------------------------------------------------------------------ голос бренда
async function viewVoice(v) {
  const { brand: b, rubrics } = await api("/api/brand");
  const tagsBox = (id, list, cls = "") => `<div class="tags ${cls}" id="${id}">${list.map((t) => `<span>${esc(t)}<button data-t="${esc(t)}" aria-label="Убрать">×</button></span>`).join("")}<input placeholder="добавить и Enter"></div>`;
  v.innerHTML = `<div class="page-head"><div><h1>Голос бренда</h1><p>Эти настройки получает генератор перед каждым текстом. Изменили тон — следующие материалы будут звучать по-новому.</p></div>
    <div class="actions"><button class="btn primary" id="save">Сохранить</button></div></div>
  <div class="voice">
    <div class="stack"><div class="card"><div class="card-h"><h2>Профиль</h2></div><div class="card-b">
      <div class="row"><label class="field">Название бренда<input class="inp" id="b-name" value="${esc(b.name)}"></label><label class="field">Сайт<input class="inp" id="b-site" value="${esc(b.site)}"></label></div>
      <label class="field">О компании<textarea class="inp" id="b-about" rows="3">${esc(b.about)}</textarea></label>
      <label class="field">Аудитория<textarea class="inp" id="b-aud" rows="2">${esc(b.audience)}</textarea></label>
      <div class="row"><label class="field">Автор статей<input class="inp" id="b-author" value="${esc(b.author)}"></label><label class="field">Кто согласует<input class="inp" id="b-client" value="${esc(b.client || "")}"></label></div>
      <label class="field">Призыв в конце статьи<textarea class="inp" id="b-cta" rows="2">${esc(b.cta)}</textarea></label></div></div>
    <div class="card"><div class="card-h"><h2>Автопилот</h2></div><div class="card-b">
      <label class="set-row"><div><b>Согласование с клиентом</b><span>Материал выходит только после одобрения. Если выключить, готовые тексты сразу встают в расписание.</span></div><span class="switch"><input type="checkbox" id="b-appr" ${b.approval ? "checked" : ""}><span></span></span></label>
      <div class="field">Каналы по умолчанию для новых материалов
      <div class="chan-toggles">${["site", "telegram", "vk", "zen"].map((c) => `<label><span>${ICON[c]}${chName(c)}</span><span class="switch"><input type="checkbox" data-dch="${c}" ${b.channels?.[c] !== false ? "checked" : ""}><span></span></span></label>`).join("")}</div></div></div></div></div>
    <div class="stack"><div class="card"><div class="card-h"><h2>Тон и стиль</h2></div><div class="card-b">
      <label class="field">Как мы говорим<textarea class="inp" id="b-tone" rows="3">${esc(b.tone)}</textarea></label>
      <label class="field">Обращение<input class="inp" id="b-addr" value="${esc(b.address)}"></label>
      <div class="field">Не используем<small>Слова, которые проверка качества подсветит в тексте</small>${tagsBox("b-avoid", b.avoid || [])}</div>
      <div class="field">Хештеги для соцсетей${tagsBox("b-hash", b.hashtags || [], "hash")}</div></div></div>
    <div class="card"><div class="card-h"><h2>Рубрики и доли</h2><span class="sum" id="sum"></span></div><div class="card-b" id="rubs">
      ${rubrics.map((r) => `<div class="rub-row" data-id="${r.id}"><input type="color" value="${r.color}"><input class="inp" value="${esc(r.name)}"><input type="range" min="0" max="60" step="5" value="${r.share}"><b>${r.share}%</b></div>`).join("")}
      <p class="muted" style="font-size:12.5px;margin:0">Генератор плана выбирает темы так, чтобы фактическое соотношение рубрик приближалось к целевому.</p></div></div></div></div>`;
  const wireTags = (id) => {
    const box = $("#" + id);
    box.onclick = (e) => { if (e.target.dataset.t !== undefined && e.target.tagName === "BUTTON") e.target.parentElement.remove(); else $("input", box).focus(); };
    $("input", box).onkeydown = (e) => {
      if (e.key === "Enter" && e.target.value.trim()) { e.preventDefault(); const s = document.createElement("span"); const t = e.target.value.trim(); s.innerHTML = `${esc(t)}<button data-t="${esc(t)}" aria-label="Убрать">×</button>`; box.insertBefore(s, e.target); e.target.value = ""; }
    };
  };
  wireTags("b-avoid"); wireTags("b-hash");
  const sum = () => { const t = $$("#rubs input[type=range]").reduce((s, r) => s + +r.value, 0); $("#sum").textContent = `сумма ${t}%`; $("#sum").classList.toggle("bad", t !== 100); };
  $$("#rubs input[type=range]").forEach((r) => (r.oninput = () => { r.nextElementSibling.textContent = r.value + "%"; sum(); }));
  sum();
  $("#save").onclick = async () => {
    const tags = (id) => $$(`#${id} span`).map((s) => s.firstChild.textContent.trim());
    const channels = {}; $$("[data-dch]").forEach((c) => (channels[c.dataset.dch] = c.checked));
    const body = { name: $("#b-name").value, site: $("#b-site").value, about: $("#b-about").value, audience: $("#b-aud").value, author: $("#b-author").value,
      client: $("#b-client").value, cta: $("#b-cta").value, tone: $("#b-tone").value, address: $("#b-addr").value, avoid: tags("b-avoid"), hashtags: tags("b-hash"),
      approval: $("#b-appr").checked, channels };
    const rubs = $$("#rubs .rub-row").map((row) => ({ id: +row.dataset.id, color: $("input[type=color]", row).value, name: $(".inp", row).value, share: +$("input[type=range]", row).value }));
    await api("/api/brand", { method: "PUT", body });
    await api("/api/rubrics", { method: "PUT", body: rubs });
    S.boot = await api("/api/bootstrap"); shell(); route(); toast("Голос бренда сохранён");
  };
}

// ------------------------------------------------------------------ каналы
const CH_INFO = {
  site: { title: "Сайт · WordPress", color: "#3f5a8c", desc: "Статья с обложкой, SEO-описанием и блоком FAQ уходит через WordPress REST API. Пока WordPress не подключён, статьи выходят во встроенном блоге.",
    fields: [["url", "Адрес сайта", "https://example.ru"], ["user", "Пользователь", "editor"], ["password", "Пароль приложения", "xxxx xxxx xxxx xxxx", "password"]] },
  telegram: { title: "Telegram-канал", color: "#2a9ed8", desc: "Пост с обложкой и подписью до 1024 символов. Бот должен быть администратором канала с правом публикации.",
    fields: [["token", "Токен бота от @BotFather", "123456:ABC…", "password"], ["chat", "Канал", "@channel"]],
    steps: ["Создайте бота в @BotFather и скопируйте токен", "Добавьте бота в администраторы канала с правом публикации", "Укажите адрес канала и нажмите «Проверить подключение»"] },
  vk: { title: "ВКонтакте", color: "#0077ff", desc: "Пост на стене сообщества с фото. Нужен ключ доступа сообщества или пользователя-администратора с правами wall и photos.",
    fields: [["token", "Ключ доступа", "vk1.a.…", "password"], ["group_id", "ID сообщества", "218400417"]] },
  zen: { title: "Дзен", color: "#111111", desc: "У Дзена нет API для публикации. Статьи попадают в RSS-ленту в формате Дзена, а Дзен забирает её сам: лента подключается один раз в Студии → Настройки → Свой сайт.",
    fields: [["channel", "Адрес канала", "severobzharka"]] },
};
async function viewChannels(v) {
  const [cfg, log] = await Promise.all([api("/api/channels"), api("/api/log")]);
  const rss = location.origin + "/rss/zen.xml";
  v.innerHTML = `<div class="page-head"><div><h1>Каналы</h1><p>Куда публикуются материалы. Без ключей каналы работают в демо-режиме: публикация имитируется и пишется в журнал.</p></div></div>
  <div class="chan-grid">${Object.entries(CH_INFO).map(([c, i]) => `<div class="card chan" data-c="${c}"><div class="chan-h"><span class="chan-ic" style="background:${i.color}">${ICON[c]}</span><h2>${i.title}</h2>
    <span class="badge pill ${cfg[c].live ? "st-published" : "st-review"}">${cfg[c].live ? "Подключено" : "Демо-режим"}</span></div>
    <p class="desc">${i.desc}</p>
    <div class="fields">${i.fields.map(([k, n, ph, type]) => `<label class="field">${n}${cfg[c].from_env.includes(k) ? " <small>задано в .env</small>" : ""}<input class="inp" data-f="${k}" type="${type === "password" ? "text" : "text"}" placeholder="${ph}" value="${esc(cfg[c][k] || "")}" autocomplete="off" ${cfg[c].from_env.includes(k) ? "disabled" : ""}></label>`).join("")}
    ${c === "zen" ? `<div class="field">RSS-лента для Студии Дзена<div class="linkbox"><input class="inp" readonly value="${esc(rss)}"><a class="btn sm" href="/rss/zen.xml" target="_blank" rel="noopener">${ICON.ext}</a></div></div>` : ""}
    ${i.steps ? `<div class="howto"><b>Как подключить</b><ol>${i.steps.map((x) => `<li>${x}</li>`).join("")}</ol></div>` : ""}
    ${c === "site" ? `<div class="field">Встроенный блог<div class="linkbox"><input class="inp" readonly value="${esc(location.origin + "/blog")}"><a class="btn sm" href="/blog" target="_blank" rel="noopener">${ICON.ext}</a></div></div>` : ""}</div>
    <div class="actions"><button class="btn" data-test>Проверить подключение</button><button class="btn primary" data-save>Сохранить</button></div><div class="res hidden"></div></div>`).join("")}</div>
  <div class="card" style="margin-top:18px"><div class="card-h"><h2>Журнал публикаций</h2><span class="muted" style="font-size:13px">последние ${log.length}</span></div>
    <div class="card-b" style="padding:6px 6px 8px;overflow-x:auto"><table class="tbl"><thead><tr><th>Время</th><th>Канал</th><th>Материал</th><th>Результат</th><th>Ответ</th></tr></thead><tbody>
    ${log.map((l) => `<tr class="click" data-id="${l.item_id}"><td class="num" style="text-align:left">${fullDate(l.created_at)}</td><td><span style="display:flex;gap:7px;align-items:center"><span class="ch">${ICON[l.channel]}</span>${chName(l.channel)}</span></td><td class="t">${esc(l.title || l.payload)}</td>
      <td>${l.status === "ok" ? pill("published", "Успешно") : l.status === "demo" ? pill("review", "Демо") : pill("failed", "Ошибка")}</td><td class="t muted" style="max-width:260px">${esc(l.response || "")}</td></tr>`).join("")}</tbody></table></div></div>`;
  $$(".chan", v).forEach((card) => {
    const c = card.dataset.c, res = $(".res", card);
    const show = (r) => { res.className = "res " + (r.demo ? "demo" : r.ok ? "ok" : "err"); res.textContent = r.message; };
    $("[data-save]", card).onclick = async () => {
      const body = {}; $$("[data-f]", card).forEach((i) => !i.disabled && (body[i.dataset.f] = i.value));
      const r = await api(`/api/channels/${c}`, { method: "PUT", body });
      toast("Настройки сохранены"); S.boot = await api("/api/bootstrap");
      $(".badge", card).className = "badge pill " + (r.live ? "st-published" : "st-review"); $(".badge", card).textContent = r.live ? "Подключено" : "Демо-режим";
    };
    $("[data-test]", card).onclick = async (e) => { e.target.disabled = true; try { show(await api(`/api/channels/${c}/test`, { method: "POST" })); } finally { e.target.disabled = false; } };
  });
  $$("tr.click", v).forEach((r) => (r.onclick = () => r.dataset.id && (location.hash = "#/item/" + r.dataset.id)));
}

// ------------------------------------------------------------------ аналитика
async function viewAnalytics(v) {
  const [a, d] = await Promise.all([api("/api/analytics?days=30"), api("/api/dashboard")]);
  const best = Math.max(...a.weekdays.map((w) => w.avg));
  const bestDay = a.weekdays.find((w) => w.avg === best);
  v.innerHTML = `<div class="page-head"><div><h1>Аналитика</h1><p>Последние 30 дней по всем каналам. В демо-режиме цифры смоделированы, при подключённых каналах берутся из публикаций.</p></div></div>
  <div class="kpis">
    <div class="card kpi"><span>Просмотров</span><b>${short(a.totals.views)}</b><small>сайт и соцсети</small></div>
    <div class="card kpi"><span>Материалов</span><b>${a.totals.materials}</b><small>каждый в нескольких каналах</small></div>
    <div class="card kpi"><span>Переходов на сайт из соцсетей</span><b>${num(a.totals.clicks)}</b><small>по ссылкам в постах</small></div>
    <div class="card kpi"><span>Сэкономлено времени</span><b>${a.totals.hours_saved} ч</b><small>около 2,5 ч на материал вручную</small></div>
  </div>
  <div class="an-ch">${["site", "telegram", "vk", "zen"].map((c) => { const x = a.channels[c]; return `<div class="card"><div class="h"><i style="background:${CH_COLOR[c]}">${ICON[c]}</i>${chName(c)}</div>
    <b class="big">${short(x.views)}</b><div class="sub"><span>${x.posts} ${plural(x.posts, "публикация", "публикации", "публикаций")}</span>${c !== "site" ? `<span>ER ${String(x.er).replace(".", ",")}%</span>` : ""}</div></div>`; }).join("")}</div>
  <div class="grid2">
    <div class="stack">
      <div class="card"><div class="card-h"><h2>Охват по неделям</h2><div class="legend">${["site", "telegram", "vk", "zen"].map((c) => `<span><i style="background:${CH_COLOR[c]}"></i>${chName(c)}</span>`).join("")}</div></div><div class="card-b">${stackChart(d.weeks, d.series)}</div></div>
      <div class="card"><div class="card-h"><h2>Лучшие материалы</h2></div><div class="card-b" style="padding:6px 6px 8px;overflow-x:auto"><table class="tbl top-tbl"><thead><tr><th>Материал</th><th class="num">Просмотры</th><th class="num">Реакции</th><th class="num">Переходы</th></tr></thead><tbody>
        ${a.top.map((t) => `<tr class="click" data-id="${t.id}"><td class="tt"><span class="tt-w"><img src="${t.cover}" alt=""><span><b>${esc(t.title)}</b><span class="chip" style="--c:${(S.boot.rubrics.find((r) => r.name === t.rubric) || {}).color}">${esc(t.rubric)}</span></span></span></td><td class="num">${num(t.views)}</td><td class="num">${num(t.reactions)}</td><td class="num">${num(t.clicks)}</td></tr>`).join("")}</tbody></table></div></div>
    </div>
    <div class="stack">
      <div class="card"><div class="card-h"><h2>Рубрики</h2></div><div class="card-b" style="padding:6px 6px 8px"><table class="tbl rub-tbl"><thead><tr><th>Рубрика</th><th>Доля: факт и цель</th><th class="num">Средний охват</th></tr></thead><tbody>
        ${a.rubrics.map((r) => `<tr><td><span class="chip" style="--c:${r.color}">${esc(r.name)}</span></td><td><div class="sharebar" style="--c:${r.color}"><div class="b"><i style="width:${r.share_fact}%"></i><em style="left:${r.share_plan}%"></em></div>${r.share_fact}%</div></td><td class="num">${r.posts ? num(r.avg) : "—"}</td></tr>`).join("")}</tbody></table></div></div>
      <div class="card"><div class="card-h"><h2>Лучший день для соцсетей</h2></div><div class="card-b">
        <div class="bars">${a.weekdays.map((w) => `<div><b>${w.avg ? short(w.avg) : "—"}</b><i class="${w.avg === best && best ? "best" : ""}" style="height:${best ? Math.max(4, (w.avg / best) * 100) : 4}%"></i><span>${DOW[w.day]}</span></div>`).join("")}</div>
        <p class="muted" style="font-size:13px;margin:12px 0 0">${bestDay && best ? `Больше всего просмотров на пост собирает ${DOW_FULL[bestDay.day]}. Генератор плана ставит важные материалы на сильные дни.` : ""}</p></div></div>
      <div class="card"><div class="card-h"><h2>Форматы</h2></div><div class="card-b" style="padding:6px 6px 8px"><table class="tbl fmt-tbl"><thead><tr><th>Формат</th><th class="num">Материалов</th><th class="num">Средний охват</th></tr></thead><tbody>
        ${a.formats.map((f) => `<tr><td>${f.name}</td><td class="num muted">${f.posts}</td><td class="num">${num(f.avg)}</td></tr>`).join("")}</tbody></table></div></div>
    </div></div>`;
  $$("tr.click", v).forEach((r) => (r.onclick = () => (location.hash = "#/item/" + r.dataset.id)));
}

render();
