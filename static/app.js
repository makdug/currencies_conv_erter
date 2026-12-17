const I18N = {
  ru: {
    title: "pay dash",
    subtitle: "Где оплатить зарубежный сервис — выгодно и без сюрпризов",
    loading: "Загрузка...",
    online: "Онлайн",
    cache: "Данные из кэша",
    offline: "Офлайн",
    error: "Ошибка",
    updated: "Обновлено",
    refresh: "Обновить данные",
    amount: "Сумма",
    currency: "Валюта",
    verifiedOnly: "Только проверенные",
    offersTitle: "Где оплатить",
    found: "Найдено",
    cheapestFirst: "сначала дешёвые",
    totalWithFee: "Итого с комиссией",
    best: "лучший",
    moreExpensive: "дороже на",
    littleData: "мало данных",
    noReviews: "рейтинга пока нет — мало отзывов",
    reviewsOne: "отзыв",
    reviewsFew: "отзыва",
    reviewsMany: "отзывов",
    min: "мин",
    details: "Подробнее",
    hide: "Свернуть",
    breakdown: "Разбор цены",
    youPay: "Вы платите",
    serviceRate: "Курс сервиса",
    markupWord: "наценка",
    cost: "Стоимость",
    fee: "Комиссия",
    total: "Итого",
    priceIsEstimate: "Цена — оценка. Проверено",
    reliability: "Надёжность",
    verifiedManual: "проверен вручную",
    goToService: "Перейти в сервис",
    opensNewTab: "Откроется на сайте сервиса — в новой вкладке.",
    howTitle: "Как мы считаем",
    howText: "Берём сумму и валюту, пересчитываем в рубли по курсу из CSV-снимка, добавляем наценку сервиса к курсу и его комиссию — получаем итоговую цену. Данные о сервисах проверяются вручную, у каждой цены есть дата проверки.",
    howFormula: "итого = сумма × (курс + наценка сервиса) + комиссия",
    howNote: "Цены — оценка, а не оферта: факт может отличаться на пару рублей.",
    empty: "Ничего не нашлось — измените сумму или снимите фильтр.",
    loadFailed: "Не удалось загрузить сервисы",
    error_invalid_amount: "Сумма должна быть больше нуля",
    error_invalid_currency: "Неизвестная валюта",
    error_rates_unavailable: "Не удалось получить курс к рублю",
    error_network: "Не удалось связаться с сервером",
    error_unknown: "Неизвестная ошибка",
    footer: "Данные: CSV-снимок курсов и условия сервисов (проверены вручную). Учебный проект, не инвестиционная рекомендация.",
  },
  en: {
    title: "pay dash",
    subtitle: "Where to pay for a foreign service — cheaply and without surprises",
    loading: "Loading...",
    online: "Online",
    cache: "Cached data",
    offline: "Offline",
    error: "Error",
    updated: "Updated",
    refresh: "Refresh data",
    amount: "Amount",
    currency: "Currency",
    verifiedOnly: "Verified only",
    offersTitle: "Where to pay",
    found: "Found",
    cheapestFirst: "cheapest first",
    totalWithFee: "Total with fee",
    best: "best",
    moreExpensive: "more expensive by",
    littleData: "little data",
    noReviews: "no rating yet — few reviews",
    reviewsOne: "review",
    reviewsFew: "reviews",
    reviewsMany: "reviews",
    min: "min",
    details: "Details",
    hide: "Hide",
    breakdown: "Price breakdown",
    youPay: "You pay",
    serviceRate: "Service rate",
    markupWord: "markup",
    cost: "Cost",
    fee: "Fee",
    total: "Total",
    priceIsEstimate: "Price is an estimate. Checked",
    reliability: "Reliability",
    verifiedManual: "manually verified",
    goToService: "Go to service",
    opensNewTab: "Opens on the service website in a new tab.",
    howTitle: "How we calculate",
    howText: "We convert the amount to rubles using the CSV rate snapshot, add the service markup to the rate and its fee — and get the total price. Service data is checked manually, every price has a check date.",
    howFormula: "total = amount × (rate + service markup) + fee",
    howNote: "Prices are estimates, not an offer: the actual charge may differ by a few rubles.",
    empty: "Nothing found — change the amount or clear the filter.",
    loadFailed: "Could not load services",
    error_invalid_amount: "Amount must be greater than zero",
    error_invalid_currency: "Unknown currency",
    error_rates_unavailable: "Could not get the rate to ruble",
    error_network: "Could not reach the server",
    error_unknown: "Unknown error",
    footer: "Data: CSV rate snapshot and service terms (checked manually). Learning project, not investment advice.",
  },
};

const state = {
  currencies: window.CURRENCIES || [],
  lang: "ru",
  amount: "25",
  currency: "EUR",
  verifiedOnly: false,
  data: null,
  error: null,
  expanded: {},
  timer: null,
};

const els = {};

function t(key) {
  return (I18N[state.lang] && I18N[state.lang][key]) || key;
}

function escapeHtml(value) {
  const replacements = {
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  };
  return String(value).replace(/[&<>"']/g, (character) => replacements[character]);
}

function formatNumber(value, minimum = 2, maximum = 2) {
  const number = Number(value);
  if (!Number.isFinite(number)) {
    return "—";
  }
  return new Intl.NumberFormat(state.lang === "ru" ? "ru-RU" : "en-US", {
    minimumFractionDigits: minimum,
    maximumFractionDigits: maximum,
  }).format(number);
}

function formatRate(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) {
    return "—";
  }
  const absolute = Math.abs(number);
  if (absolute >= 1000) {
    return formatNumber(number, 2, 2);
  }
  if (absolute >= 1) {
    return formatNumber(number, 2, 4);
  }
  if (absolute >= 0.01) {
    return formatNumber(number, 4, 6);
  }
  return formatNumber(number, 6, 8);
}

function formatTime(iso) {
  if (!iso) {
    return "";
  }
  const locale = state.lang === "ru" ? "ru-RU" : "en-US";
  if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) {
    return new Intl.DateTimeFormat(locale, {
      dateStyle: "short",
      timeZone: "UTC",
    }).format(new Date(`${iso}T00:00:00Z`));
  }
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return iso;
  }
  const formatted = new Intl.DateTimeFormat(locale, {
    dateStyle: "short",
    timeStyle: "short",
    timeZone: "Europe/Moscow",
  }).format(date);
  return `${formatted} ${state.lang === "ru" ? "МСК" : "MSK"}`;
}

function reviewsWord(count) {
  if (state.lang !== "ru") {
    return count === 1 ? t("reviewsOne") : t("reviewsMany");
  }
  const lastTwo = count % 100;
  const last = count % 10;
  if (last === 1 && lastTwo !== 11) {
    return t("reviewsOne");
  }
  if (last >= 2 && last <= 4 && (lastTwo < 12 || lastTwo > 14)) {
    return t("reviewsFew");
  }
  return t("reviewsMany");
}

function ratingText(offer) {
  if (!offer.reviews) {
    return t("noReviews");
  }
  const rating = offer.rating === null ? "—" : formatNumber(offer.rating, 1, 1);
  return `★ ${rating} · ${offer.reviews} ${reviewsWord(offer.reviews)}`;
}

function errorMessage(error) {
  const key = error && error.code ? `error_${error.code}` : "error_unknown";
  return I18N[state.lang][key] || (error && error.message) || t("error_unknown");
}

function showError(message) {
  els.error.textContent = message;
  els.error.hidden = false;
}

function clearError() {
  els.error.hidden = true;
  els.error.textContent = "";
}

function setStatus() {
  const data = state.data;
  if (!navigator.onLine) {
    els.status.className = "status status-offline";
    els.statusText.textContent = t("offline");
  } else if (state.error) {
    els.status.className = "status status-error";
    els.statusText.textContent = t("error");
  } else if (data && data.stale) {
    els.status.className = "status status-cache";
    els.statusText.textContent = t("cache");
  } else {
    els.status.className = "status status-online";
    els.statusText.textContent = t("online");
  }
  els.updated.textContent = data && data.fetched_at
    ? `${t("updated")}: ${formatTime(data.fetched_at)}`
    : "";
}

function updateRateHint() {
  const data = state.data;
  els.rateHint.textContent = data
    ? `1 ${data.currency} = ${formatRate(data.base_rate_rub)} ₽`
    : "";
}

function offerDetails(offer) {
  const data = state.data;
  const amount = data ? data.amount : state.amount;
  const currency = data ? data.currency : state.currency;
  const feeLabel = offer.fee_pct
    ? `${t("fee")} ${formatNumber(offer.fee_pct, 1, 1)} %`
    : t("fee");
  return `
    <div class="offer-details">
      <div class="breakdown">
        <h4>${t("breakdown")}</h4>
        <div class="row"><span>${t("youPay")}</span><b>${formatNumber(amount, 0, 2)} ${escapeHtml(currency)}</b></div>
        <div class="row"><span>${t("serviceRate")}</span><b>${formatRate(offer.rate_rub)} ₽ (${t("markupWord")} ${formatNumber(offer.markup_pct, 1, 1)} %)</b></div>
        <div class="row"><span>${t("cost")}</span><b>${formatNumber(offer.cost_rub)} ₽</b></div>
        <div class="row"><span>${feeLabel}</span><b>${formatNumber(offer.fee_rub)} ₽</b></div>
        <div class="row total"><span>${t("total")}</span><b>≈ ${formatNumber(offer.total_rub)} ₽</b></div>
        <p class="note">${t("priceIsEstimate")} ${formatTime(offer.checked_at)}</p>
      </div>
      <div class="side">
        <h4>${t("reliability")}</h4>
        <p class="rating-line">${escapeHtml(ratingText(offer))}</p>
        ${offer.verified ? `<p class="verified">✓ ${t("verifiedManual")}</p>` : ""}
        ${offer.notes ? `<p class="note">${escapeHtml(offer.notes)}</p>` : ""}
        <a class="button primary" href="${escapeHtml(offer.url)}" target="_blank" rel="noopener">${t("goToService")}</a>
        <p class="note">${t("opensNewTab")}</p>
      </div>
    </div>`;
}

function offerCard(offer, index) {
  const isBest = index === 0;
  const expanded = Boolean(state.expanded[offer.id]);
  let badge;
  if (isBest) {
    badge = `<span class="badge badge-best">${t("best")}</span>`;
  } else if (!offer.reviews) {
    badge = `<span class="badge badge-warn">${t("littleData")}</span>`;
  } else {
    badge = `<span class="badge">${t("moreExpensive")} ${formatNumber(offer.diff_best_rub, 0, 2)} ₽</span>`;
  }
  return `
    <article class="offer ${isBest ? "offer-best" : ""}">
      <div class="offer-main">
        <div class="offer-name">
          <h3>${escapeHtml(offer.name)}</h3>
          <div class="rating">${escapeHtml(ratingText(offer))}</div>
        </div>
        <div class="offer-price">
          <span class="label">${t("totalWithFee")}</span>
          <strong>≈ ${formatNumber(offer.total_rub)} ₽</strong>
        </div>
        <div class="offer-time">≈ ${offer.avg_minutes} ${t("min")}</div>
        <div class="offer-badges">${badge}</div>
        <button type="button" class="button" data-more="${escapeHtml(offer.id)}">${expanded ? t("hide") : t("details")}</button>
      </div>
      ${expanded ? offerDetails(offer) : ""}
    </article>`;
}

function renderOffers() {
  const data = state.data;
  if (!data) {
    els.count.textContent = "";
    const text = state.error ? t("loadFailed") : t("loading");
    els.offers.innerHTML = `<div class="card empty">${escapeHtml(text)}</div>`;
    return;
  }
  const offers = data.offers || [];
  els.count.textContent = offers.length
    ? `${t("found")}: ${offers.length} · ${t("cheapestFirst")}`
    : "";
  if (!offers.length) {
    els.offers.innerHTML = `<div class="card empty">${escapeHtml(t("empty"))}</div>`;
    return;
  }
  els.offers.innerHTML = offers.map(offerCard).join("");
}

async function api(url) {
  let response;
  try {
    response = await fetch(url, { headers: { Accept: "application/json" } });
  } catch (cause) {
    const error = new Error(t("error_network"));
    error.code = "network";
    throw error;
  }
  let data = null;
  try {
    data = await response.json();
  } catch (cause) {
    data = null;
  }
  if (!response.ok) {
    const error = new Error(
      (data && data.message) || t("error_unknown"),
    );
    error.code = (data && data.error) || "unknown";
    error.status = response.status;
    throw error;
  }
  return data;
}

async function loadOffers(clear = false) {
  if (clear) {
    state.data = null;
    state.error = null;
    renderOffers();
  }
  try {
    const params = new URLSearchParams({
      currency: state.currency,
      amount: String(state.amount),
    });
    if (state.verifiedOnly) {
      params.set("verified", "1");
    }
    const data = await api(`/api/services?${params.toString()}`);
    state.data = data;
    state.error = null;
    clearError();
  } catch (error) {
    state.error = error;
    state.data = null;
    showError(errorMessage(error));
  }
  renderOffers();
  updateRateHint();
  setStatus();
}

function fillCurrencySelect() {
  els.currency.innerHTML = state.currencies
    .map((currency) => {
      const name = state.lang === "ru" && currency.name_ru
        ? currency.name_ru
        : currency.name_en;
      return `<option value="${currency.code}">${currency.code} — ${escapeHtml(name)}</option>`;
    })
    .join("");
  els.currency.value = state.currency;
}

function setLanguage(lang) {
  state.lang = lang === "en" ? "en" : "ru";
  try {
    localStorage.setItem("paydash_lang", state.lang);
  } catch (cause) {
    // localStorage may be unavailable — language just won't be remembered
  }
  document.documentElement.lang = state.lang;
  document.title = t("title");
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    element.textContent = t(element.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-title]").forEach((element) => {
    element.title = t(element.dataset.i18nTitle);
  });
  document.querySelectorAll(".lang-switch button").forEach((button) => {
    button.classList.toggle("active", button.dataset.lang === state.lang);
  });
  fillCurrencySelect();
  renderOffers();
  updateRateHint();
  setStatus();
}

function bindEvents() {
  els.amount.addEventListener("input", () => {
    state.amount = els.amount.value;
    clearTimeout(state.timer);
    state.timer = setTimeout(() => loadOffers(), 500);
  });
  els.currency.addEventListener("change", () => {
    state.currency = els.currency.value;
    loadOffers();
  });
  els.verifiedOnly.addEventListener("change", () => {
    state.verifiedOnly = els.verifiedOnly.checked;
    loadOffers();
  });
  document.getElementById("refresh").addEventListener("click", () => {
    loadOffers(true);
  });
  els.offers.addEventListener("click", (event) => {
    const button = event.target.closest("[data-more]");
    if (!button) {
      return;
    }
    const id = button.dataset.more;
    state.expanded[id] = !state.expanded[id];
    renderOffers();
  });
  document.querySelectorAll(".lang-switch button").forEach((button) => {
    button.addEventListener("click", () => setLanguage(button.dataset.lang));
  });
  window.addEventListener("online", setStatus);
  window.addEventListener("offline", setStatus);
}

function init() {
  els.amount = document.getElementById("amount");
  els.currency = document.getElementById("currency");
  els.verifiedOnly = document.getElementById("verified-only");
  els.offers = document.getElementById("offers");
  els.count = document.getElementById("offers-count");
  els.rateHint = document.getElementById("rate-hint");
  els.status = document.getElementById("status");
  els.statusText = document.getElementById("status-text");
  els.updated = document.getElementById("updated");
  els.error = document.getElementById("error");

  let saved = null;
  try {
    saved = localStorage.getItem("paydash_lang");
  } catch (cause) {
    saved = null;
  }
  state.lang = saved === "en" ? "en" : "ru";
  fillCurrencySelect();
  bindEvents();
  setLanguage(state.lang);
  loadOffers();
  setInterval(() => loadOffers(), 60000);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) {
      loadOffers();
    }
  });
}

init();
