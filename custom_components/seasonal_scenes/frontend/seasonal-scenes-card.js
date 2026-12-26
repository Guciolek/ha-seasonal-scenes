/* Seasonal Scenes card: pick a background with one tap, or let it follow the day. */
const VERSION = new URL(import.meta.url).searchParams.get("v") ?? "dev";
const BASE = "/seasonal_scenes/scenes";
const THEME = "Seasonal Scenes";
const SEASONS = ["winter", "spring", "summer", "autumn", "christmas", "easter"];
const PERIODS = ["dawn", "morning", "day", "evening", "night"];
const LINKS = [
  ["buycoffee.to", "https://buycoffee.to/guciolek"],
  ["Buy Me a Coffee", "https://buymeacoffee.com/guciolek"],
  ["GitHub Sponsors", "https://github.com/sponsors/Guciolek"],
];
const TEXT = {
  en: {
    winter: "Winter", spring: "Spring", summer: "Summer", autumn: "Autumn", christmas: "Christmas", easter: "Easter",
    dawn: "dawn", morning: "morning", day: "day", evening: "evening", night: "night",
    automatic: "Automatic", next: "Next change", manual: "Picked by hand", none: "No scene",
    noneHint: "Your previous theme is on", off: "Turn scenes off", settings: "Settings", support: "Support the project:",
    missing: "Add the Seasonal Scenes integration first: Settings → Devices & services → Add integration.",
    own: "This device uses its own theme, so the scenes are not visible here.", change: "Change it in your profile",
    title: "Title", show_support: "Show support links", about: "Pick a seasonal background or let it change by itself.",
  },
  pl: {
    winter: "Zima", spring: "Wiosna", summer: "Lato", autumn: "Jesień", christmas: "Boże Narodzenie", easter: "Wielkanoc",
    dawn: "świt", morning: "ranek", day: "dzień", evening: "wieczór", night: "noc",
    automatic: "Automatycznie", next: "Następna zmiana", manual: "Wybrane ręcznie", none: "Bez scenerii",
    noneHint: "Działa poprzedni motyw", off: "Wyłącz scenerie", settings: "Ustawienia", support: "Wesprzyj projekt:",
    missing: "Najpierw dodaj integrację Seasonal Scenes: Ustawienia → Urządzenia i usługi → Dodaj integrację.",
    own: "To urządzenie ma własny motyw, więc scenerii tu nie widać.", change: "Zmień to w profilu",
    title: "Tytuł", show_support: "Pokaż linki wsparcia", about: "Wybierz tło na porę roku albo pozwól mu zmieniać się samemu.",
  },
};
const texts = (language) => TEXT[(language ?? "en").split("-")[0]] ?? TEXT.en;
const image = (scene, kind) => `${BASE}/${scene}/${kind}.webp?v=${VERSION}`;

const STYLE = `
  ha-card { overflow: hidden; }
  button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; }
  button:focus-visible, a:focus-visible { outline: 3px solid var(--primary-color); outline-offset: 2px; }
  h2 { margin: 0; padding: 16px 16px 12px; font-size: 20px; font-weight: 500; }
  .hero { position: relative; aspect-ratio: 16 / 7; min-height: 150px; width: 100%; background: #1b1f45 center 60% / cover; }
  .hero::after { content: ""; position: absolute; inset: 40% 0 0; background: linear-gradient(transparent, rgba(8, 8, 30, .78)); }
  .now { position: absolute; z-index: 1; inset: auto 16px 12px; color: #fff; }
  .now b { display: block; font-size: 22px; font-weight: 500; line-height: 1.25; }
  .hero.none { background: none; aspect-ratio: auto; min-height: 0; height: 76px; }
  .hero.none::after { display: none; }
  .hero.none .now { color: inherit; }
  .auto { display: flex; align-items: center; justify-content: space-between; gap: 16px; width: 100%;
    box-sizing: border-box; min-height: 56px; padding: 8px 16px; font-size: 16px; text-align: start; }
  .track { flex: none; width: 52px; height: 32px; border-radius: 16px; background: rgba(128, 128, 150, .5); transition: background .2s; }
  .track::after { content: ""; display: block; width: 26px; height: 26px; margin: 3px; border-radius: 50%; background: #fff; transition: transform .2s; }
  [aria-checked=true] .track { background: var(--ha-switch-checked-background-color, var(--primary-color)); }
  [aria-checked=true] .track::after { transform: translateX(20px); }
  .note { margin: 0 16px 12px; padding: 12px; border-radius: 12px; background: rgba(255, 170, 40, .18); font-size: 14px; }
  .scenes { padding: 4px 16px 8px; }
  h3 { margin: 12px 0 6px; font-size: 14px; font-weight: 500; }
  .row { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 8px; }
  .scene { min-width: 0; font-size: 12px; line-height: 1.7; text-align: center; color: var(--secondary-text-color); }
  .scene img { display: block; width: 100%; aspect-ratio: 8 / 5; object-fit: cover; object-position: 100%; border-radius: 10px;
    box-sizing: border-box; border: 2px solid transparent; background: rgba(128, 128, 150, .25); }
  .scene[aria-pressed=true] { color: var(--primary-text-color); font-weight: 600; }
  .scene[aria-pressed=true] img { border-color: var(--primary-text-color); }
  .scene:active img { transform: scale(.96); }
  .foot { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0 16px; padding: 4px 16px 8px; font-size: 14px; }
  .foot button, .foot a { min-height: 44px; display: inline-flex; align-items: center; }
  .foot button { text-decoration: underline; }
  .foot button[disabled] { opacity: .5; cursor: default; }
  .support { display: flex; flex-wrap: wrap; gap: 0 10px; align-items: center; padding: 4px 16px 10px; font-size: 12px;
    color: var(--secondary-text-color); border-top: 1px solid var(--divider-color); }
  a { color: inherit; }
  .support a { min-height: 40px; display: inline-flex; align-items: center; }
  .missing { padding: 16px; }
  @container (max-width: 420px) { .scene img { aspect-ratio: 1; } .row { gap: 6px; } }
  .box { container-type: inline-size; }
`;

class SeasonalScenesCard extends HTMLElement {
  setConfig(config) {
    this._config = config ?? {};
    this._built = undefined;
    this._update();
  }

  set hass(hass) {
    this._hass = hass;
    this._update();
  }

  static getStubConfig() {
    return {};
  }

  static getConfigForm() {
    const label = (schema) => texts(document.querySelector("home-assistant")?.hass?.language)[schema.name];
    return {
      schema: [
        { name: "title", selector: { text: {} } },
        { name: "show_support", default: true, selector: { boolean: {} } },
      ],
      computeLabel: label,
    };
  }

  getCardSize() {
    return 12;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  _entity(domain) {
    const found = Object.values(this._hass.entities ?? {}).find(
      (entity) => entity.platform === "seasonal_scenes" && entity.entity_id.startsWith(`${domain}.`)
    );
    return found && this._hass.states[found.entity_id];
  }

  _update() {
    if (!this._hass || !this._config) return;
    const select = this._entity("select");
    const auto = this._entity("switch");
    const key = `${!!(select && auto)}|${this._hass.language}|${this._hass.user?.is_admin}`;
    if (this._built !== key) {
      this._built = key;
      this._shown = undefined;
      this._build(select && auto);
    }
    if (select && auto) this._show(select, auto);
  }

  _build(ready) {
    const t = (this._t = texts(this._hass.language));
    this.shadowRoot ?? this.attachShadow({ mode: "open" });
    const row = (season) => `<h3>${t[season]}</h3><div class="row">${PERIODS.map((period) => {
      const scene = `${season}_${period}`;
      return `<button class="scene" data-scene="${scene}" aria-label="${t[season]} – ${t[period]}">` +
        `<img src="${image(scene, "thumb")}" alt="" loading="lazy">${t[period]}</button>`;
    }).join("")}</div>`;
    const support = `<div class="support">${t.support} ${LINKS.map(
      ([name, url]) => `<a href="${url}" target="_blank" rel="noopener noreferrer">${name}</a>`
    ).join("")}</div>`;
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card><div class="box">${ready ? `
      <h2 hidden></h2>
      <div class="hero"><div class="now"><b></b><span></span></div></div>
      <button class="auto" role="switch">${t.automatic}<span class="track"></span></button>
      <div class="note" hidden>${t.own} <a href="/profile/general">${t.change}</a></div>
      <div class="scenes">${SEASONS.map(row).join("")}</div>
      <div class="foot"><button data-scene="off">${t.off}</button>${this._hass.user?.is_admin
        ? `<a href="/config/integrations/integration/seasonal_scenes">${t.settings}</a>` : ""}</div>
      ${this._config.show_support === false ? "" : support}` : `<div class="missing">${t.missing}</div>`}
    </div></ha-card>`;
    if (!ready) return;
    const title = this.shadowRoot.querySelector("h2");
    title.textContent = this._config.title ?? "";
    title.hidden = !this._config.title;
    this.shadowRoot.querySelectorAll("[data-scene]").forEach((button) =>
      button.addEventListener("click", () =>
        this._hass.callService("select", "select_option", {
          entity_id: this._entity("select").entity_id,
          option: button.dataset.scene,
        })
      )
    );
    this.shadowRoot.querySelector(".auto").addEventListener("click", () =>
      this._hass.callService("switch", "toggle", { entity_id: this._entity("switch").entity_id })
    );
  }

  _show(select, auto) {
    const own = this._hass.selectedTheme?.theme;
    const other = !!own && own !== THEME;
    const shown = [select.state, auto.state, select.attributes.next_change, other].join("|");
    if (this._shown === shown) return;
    this._shown = shown;
    const t = this._t;
    const $ = (selector) => this.shadowRoot.querySelector(selector);
    const [season, period] = select.state.split("_");
    const visible = SEASONS.includes(season);
    const automatic = auto.state === "on";
    const hero = $(".hero");
    hero.classList.toggle("none", !visible);
    hero.style.backgroundImage = visible ? `url("${image(select.state, "landscape")}")` : "";
    $(".now b").textContent = visible ? `${t[season]} – ${t[period]}` : t.none;
    $(".now span").textContent = !visible ? t.noneHint : automatic ? `${t.next}: ${this._time(select.attributes.next_change)}` : t.manual;
    $(".auto").setAttribute("aria-checked", automatic);
    $(".note").hidden = !other || !visible;
    this.shadowRoot.querySelectorAll("[data-scene]").forEach((button) =>
      button.setAttribute("aria-pressed", button.dataset.scene === select.state)
    );
    $('[data-scene="off"]').disabled = !visible;
  }

  _time(value) {
    const moment = new Date(value);
    if (!value || Number.isNaN(moment.getTime())) return "–";
    const zone = { timeZone: this._hass.config.time_zone };
    const day = (date) => date.toLocaleDateString("en-CA", zone);
    const format = this._hass.locale?.time_format;
    const options = { ...zone, hour: "numeric", minute: "2-digit" };
    if (format === "12" || format === "24") options.hour12 = format === "12";
    if (day(moment) !== day(new Date())) options.weekday = "short";
    return moment.toLocaleString(this._hass.language, options);
  }
}

// Home Assistant replaces the registry of custom elements while it starts. A card
// that is defined before that moment gets lost, so wait for the app itself.
customElements.whenDefined("home-assistant").then(() => {
  if (customElements.get("seasonal-scenes-card")) return;
  customElements.define("seasonal-scenes-card", SeasonalScenesCard);
  window.customCards = window.customCards ?? [];
  window.customCards.push({
    type: "seasonal-scenes-card",
    name: "Seasonal Scenes",
    description: texts(navigator.language).about,
    preview: true,
    documentationURL: "https://github.com/Guciolek/ha-seasonal-scenes",
  });
});
