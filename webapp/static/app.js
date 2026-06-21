const tg = window.Telegram?.WebApp;
if (tg) { tg.ready(); tg.expand(); }

const initData = tg?.initData || "";

// ─── API helpers ─────────────────────────────────────────────────────────────

async function api(method, path, body) {
  const opts = {
    method: method || "GET",
    headers: { "X-Init-Data": initData, "Content-Type": "application/json" },
  };
  if (body !== undefined) opts.body = JSON.stringify(body);
  const res = await fetch(path, opts);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

// ─── Toast ───────────────────────────────────────────────────────────────────

let toastTimer;
function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 2500);
}

// ─── Tabs ─────────────────────────────────────────────────────────────────────

document.querySelectorAll(".tab").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(s => s.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
    if (btn.dataset.tab === "matches") loadMatches(0);
    if (btn.dataset.tab === "profile") loadProfile();
  });
});

// ─── Sticker chip rendering ───────────────────────────────────────────────────

function renderChips(containerId, formatted) {
  const el = document.getElementById(containerId);
  el.innerHTML = "";
  if (!formatted) { el.innerHTML = '<span style="color:var(--hint);font-size:13px">пусто</span>'; return; }
  formatted.split(", ").forEach(part => {
    const chip = document.createElement("span");
    chip.className = "chip";
    chip.textContent = part;
    el.appendChild(chip);
  });
}

// ─── HAVE ─────────────────────────────────────────────────────────────────────

async function loadHave() {
  const data = await api("GET", "/api/stickers/have");
  const total = data.stickers.reduce((s, r) => s + r.quantity, 0);
  document.getElementById("have-summary").textContent =
    `${data.stickers.length} позиций · ${total} экз.`;
  renderChips("have-chips", data.formatted);
}

document.getElementById("have-add").addEventListener("click", async () => {
  const val = document.getElementById("have-input").value.trim();
  if (!val) return;
  const res = await api("POST", "/api/stickers/have", { numbers: val });
  if (res.added.length) showToast(`Добавлено: ${res.added.length}`);
  if (res.errors.length) showToast("⚠️ " + res.errors[0]);
  document.getElementById("have-input").value = "";
  loadHave();
});

document.getElementById("have-remove").addEventListener("click", async () => {
  const val = document.getElementById("have-input").value.trim();
  if (!val) return;
  const res = await api("DELETE", "/api/stickers/have", { numbers: val });
  if (res.removed.length) showToast(`Убрано: ${res.removed.length}`);
  document.getElementById("have-input").value = "";
  loadHave();
});

document.getElementById("clear-have").addEventListener("click", async () => {
  if (!confirm("Очистить все дубли?")) return;
  await api("DELETE", "/api/stickers/have/all");
  showToast("Дубли очищены");
  loadHave();
});

// ─── NEED ─────────────────────────────────────────────────────────────────────

async function loadNeed() {
  const data = await api("GET", "/api/stickers/need");
  document.getElementById("need-summary").textContent = `${data.stickers.length} наклеек`;
  renderChips("need-chips", data.formatted);
}

document.getElementById("need-add").addEventListener("click", async () => {
  const val = document.getElementById("need-input").value.trim();
  if (!val) return;
  const res = await api("POST", "/api/stickers/need", { numbers: val });
  if (res.added.length) showToast(`Добавлено: ${res.added.length}`);
  if (res.errors.length) showToast("⚠️ " + res.errors[0]);
  document.getElementById("need-input").value = "";
  loadNeed();
});

document.getElementById("need-remove").addEventListener("click", async () => {
  const val = document.getElementById("need-input").value.trim();
  if (!val) return;
  const res = await api("DELETE", "/api/stickers/need", { numbers: val });
  if (res.removed.length) showToast(`Убрано: ${res.removed.length}`);
  document.getElementById("need-input").value = "";
  loadNeed();
});

document.getElementById("clear-need").addEventListener("click", async () => {
  if (!confirm("Очистить список нужных?")) return;
  await api("DELETE", "/api/stickers/need/all");
  showToast("Список очищен");
  loadNeed();
});

// ─── Matches ──────────────────────────────────────────────────────────────────

let matchesOffset = 0;
const MATCHES_LIMIT = 10;

async function loadMatches(offset) {
  matchesOffset = offset;
  const data = await api("GET", `/api/matches?offset=${offset}&limit=${MATCHES_LIMIT}`);
  const header = document.getElementById("matches-header");
  const list = document.getElementById("matches-list");
  const pag = document.getElementById("matches-pagination");

  header.textContent = data.total
    ? `🔍 Найдено обменников: ${data.total}`
    : "😔 Пока нет подходящих. Добавь дубли и нужные наклейки.";

  list.innerHTML = "";
  data.matches.forEach((m, i) => {
    const card = document.createElement("div");
    card.className = "match-card";

    const nameLink = m.username
      ? `<a href="tg://user?id=${m.user_id}">${m.first_name}</a>`
      : m.first_name;

    card.innerHTML = `
      <div class="match-name">${offset + i + 1}. ${nameLink}</div>
      <div class="match-city">${m.city || ""}</div>
      <div class="match-row">Даст тебе (<span>${m.they_have_i_need.length}</span>):</div>
      <div class="match-nums">${m.they_have_formatted}</div>
      <div class="match-row" style="margin-top:6px">Возьмёт у тебя (<span>${m.they_need_i_have.length}</span>):</div>
      <div class="match-nums">${m.they_need_formatted}</div>
    `;
    list.appendChild(card);
  });

  pag.innerHTML = "";
  if (offset > 0) {
    const prev = document.createElement("button");
    prev.textContent = "⬅️ Назад";
    prev.onclick = () => loadMatches(offset - MATCHES_LIMIT);
    pag.appendChild(prev);
  }
  if (offset + MATCHES_LIMIT < data.total) {
    const next = document.createElement("button");
    next.textContent = "Вперёд ➡️";
    next.onclick = () => loadMatches(offset + MATCHES_LIMIT);
    pag.appendChild(next);
  }
}

// ─── Profile ──────────────────────────────────────────────────────────────────

async function loadProfile() {
  const me = await api("GET", "/api/me");
  const MAX = 980;
  const completion = Math.round(100 * (MAX - me.need_count) / MAX);
  const card = document.getElementById("profile-card");
  card.innerHTML = `
    <div class="profile-row"><span class="profile-label">Имя</span><span class="profile-val">${me.first_name}</span></div>
    <div class="profile-row"><span class="profile-label">Город</span><span class="profile-val">${me.city || "не указан"}</span></div>
    <div class="profile-row"><span class="profile-label">📦 Дублей</span><span class="profile-val">${me.have_count}</span></div>
    <div class="profile-row"><span class="profile-label">🎯 Нужно</span><span class="profile-val">${me.need_count}</span></div>
    <div class="profile-row"><span class="profile-label">🔍 Совпадений</span><span class="profile-val">${me.matches}</span></div>
    <div style="margin-top:12px">
      <div style="font-size:13px;margin-bottom:4px;color:var(--hint)">Прогресс альбома</div>
      <div class="progress-bar"><div class="progress-fill" style="width:${completion}%"></div></div>
      <div class="progress-label">${completion}%</div>
    </div>
  `;
}

// ─── User info header ─────────────────────────────────────────────────────────

async function loadUserInfo() {
  try {
    const me = await api("GET", "/api/me");
    document.getElementById("user-info").textContent =
      `${me.first_name}${me.city ? " · " + me.city : ""}`;
  } catch (e) {
    document.getElementById("user-info").textContent = "Ошибка авторизации";
  }
}

// ─── Init ─────────────────────────────────────────────────────────────────────

(async () => {
  await loadUserInfo();
  await loadHave();
  await loadNeed();
})();
