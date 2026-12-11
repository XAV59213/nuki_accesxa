/* Nuki Accès XA — carte géographique : logements + personnes de la famille liées (Leaflet à la demande).
 * Aucune donnée personnelle envoyée : les positions viennent de hass.states ; seules les tuiles OSM sont demandées. */
const NAM_VERSION = "0.14.3";
const NAM_ED = {
  fr: { title: "Titre", properties: "Logements (vide = tous)", show_persons: "Positions de la famille", show_links: "Liens Google Maps / Waze / Apple Plans", zoom: "Zoom maximal", height: "Hauteur (px)", language: "Langue", auto: "Automatique" },
  en: { title: "Title", properties: "Properties (empty = all)", show_persons: "Family positions", show_links: "Google Maps / Waze / Apple Maps links", zoom: "Maximum zoom", height: "Height (px)", language: "Language", auto: "Automatic" },
  de: { title: "Titel", properties: "Unterkünfte (leer = alle)", show_persons: "Positionen der Familie", show_links: "Links zu Google Maps / Waze / Apple Karten", zoom: "Maximaler Zoom", height: "Höhe (px)", language: "Sprache", auto: "Automatisch" },
  it: { title: "Titolo", properties: "Alloggi (vuoto = tutti)", show_persons: "Posizioni della famiglia", show_links: "Link a Google Maps / Waze / Apple Maps", zoom: "Zoom massimo", height: "Altezza (px)", language: "Lingua", auto: "Automatico" },
  nl: { title: "Titel", properties: "Accommodaties (leeg = alle)", show_persons: "Posities van de familie", show_links: "Links naar Google Maps / Waze / Apple Kaarten", zoom: "Maximale zoom", height: "Hoogte (px)", language: "Taal", auto: "Automatisch" },
};

class NukiAccesXaMapCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._data = null; this._error = null; this._sig = ""; this._handle = null; this._lastFetch = 0;
  }
  setConfig(config) {
    this._config = { show_persons: true, show_links: true, zoom: 15, height: 280, ...config };
    this._sig = "";
    this._render();
  }
  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first || Date.now() - this._lastFetch > 60000) this._load();
    else this._render();
  }
  disconnectedCallback() { this._destroy(); this._sig = ""; }
  getCardSize() { return 5; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }
  static getConfigElement() { return document.createElement("nuki-accesxa-map-card-editor"); }
  static getStubConfig() { return { show_persons: true, show_links: true }; }
  _destroy() { if (this._handle) { this._handle.destroy(); this._handle = null; } }
  async _load() {
    if (!this._hass || this._loading) return;
    this._loading = true;
    try { this._data = await this._hass.callWS({ type: "nuki_accesxa/overview" }); this._error = null; this._lastFetch = Date.now(); }
    catch (e) { this._error = e?.message || String(e); }
    this._loading = false;
    this._render();
  }
  _render() {
    const M = window.NukiAccesXaMap;
    if (!this._config || !M) { if (!M) setTimeout(() => this._render(), 500); return; }
    const t = M.i18n[M.lang(this._hass, this._config)];
    const pts = this._data ? M.points(this._data, this._hass, this._config) : [];
    const sig = JSON.stringify([pts.map((p) => [p.id, p.lat, p.lon]), this._config.zoom, this._config.height, this._config.show_links, this._error, !!this._data, this._hass?.themes?.darkMode]);
    if (sig === this._sig) return;
    this._sig = sig;
    this._destroy();
    const title = this._config.title ?? t.map;
    this.shadowRoot.innerHTML = `<style>:host{display:block}ha-card{padding:16px}h2{margin:0 0 10px;font-size:1.15rem;font-weight:500}.muted{color:var(--secondary-text-color);font-size:.9rem}.err{color:var(--error-color,#db4437);font-size:.85rem}${M.css}</style>
      <ha-card><h2>${M.esc(title)}</h2><div id="m"></div>${this._error ? `<div class="err">${M.esc(this._error)}</div>` : ""}</ha-card>`;
    const host = this.shadowRoot.getElementById("m");
    if (!this._data) { host.innerHTML = `<div class="muted">…</div>`; return; }
    if (!pts.length) { host.innerHTML = `<div class="muted">${t.no_location}</div>`; return; }
    const dark = !!this._hass?.themes?.darkMode;
    M.mount(host, pts, { zoom: this._config.zoom, height: this._config.height, dark, t }).then((h) => { this._handle = h; });
    if (this._config.show_links) {
      const props = pts.filter((p) => p.kind === "property" && p.links && p.links.google_maps);
      if (props.length) host.insertAdjacentHTML("afterend", `<ul class="mlist nam-links">${props.map((p) => `<li><b>${M.esc(p.name)}</b>${p.address ? ` <span class="muted">${M.esc(p.address)}</span>` : ""} ${M.linksHtml(p.links, t)}</li>`).join("")}</ul>`);
    }
  }
}

class NukiAccesXaMapCardEditor extends HTMLElement {
  setConfig(config) { this._config = config; this._render(); }
  set hass(hass) {
    this._hass = hass;
    if (!this._overview && !this._asked) {
      this._asked = true;
      hass.callWS({ type: "nuki_accesxa/overview" }).then((o) => { this._overview = o; this._render(); }).catch(() => {});
    }
    if (this._form) this._form.hass = hass;
  }
  _render() {
    if (!this._config) return;
    const l = (() => { const s = String(this._config.language || this._hass?.locale?.language || "en").toLowerCase().slice(0, 2); return s === "fr" || s === "de" || s === "it" || s === "nl" ? s : "en"; })();
    const t = NAM_ED[l];
    const props = (this._overview?.properties || []).map((p) => ({ value: p.id, label: p.name }));
    const schema = [
      { name: "title", selector: { text: {} } },
      { name: "properties", selector: { select: { options: props, multiple: true, mode: "list" } } },
      { type: "grid", name: "", schema: [
        { name: "show_persons", selector: { boolean: {} } }, { name: "show_links", selector: { boolean: {} } } ] },
      { name: "zoom", selector: { number: { min: 3, max: 19, mode: "box" } } },
      { name: "height", selector: { number: { min: 150, max: 800, step: 10, mode: "box" } } },
      { name: "language", selector: { select: { options: [{ value: "", label: t.auto }, { value: "fr", label: "Français" }, { value: "en", label: "English" }, { value: "de", label: "Deutsch" }, { value: "it", label: "Italiano" }, { value: "nl", label: "Nederlands" }], mode: "dropdown" } } },
    ];
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.addEventListener("value-changed", (ev) => {
        const v = { ...ev.detail.value };
        ["language", "title"].forEach((k) => { if (v[k] === "" || v[k] == null) delete v[k]; });
        if (!v.properties || !v.properties.length) delete v.properties;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: { ...this._config, ...v } }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.computeLabel = (s) => t[s.name] || s.name;
    this._form.schema = schema;
    this._form.data = { show_persons: true, show_links: true, zoom: 15, height: 280, properties: [], language: "", ...this._config };
  }
}

customElements.get("nuki-accesxa-map-card") || customElements.define("nuki-accesxa-map-card", NukiAccesXaMapCard);
customElements.get("nuki-accesxa-map-card-editor") || customElements.define("nuki-accesxa-map-card-editor", NukiAccesXaMapCardEditor);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "nuki-accesxa-map-card")) {
  window.customCards.push({ type: "nuki-accesxa-map-card", name: "Nuki Accès XA — Map / Carte", preview: false, documentationURL: "https://github.com/XAV59213/nuki_accesxa",
    description: "Map of properties and linked family members' positions (Leaflet / OpenStreetMap). / Carte des logements et des positions des membres de la famille liés (Leaflet / OpenStreetMap)." });
}
console.info(`%c NUKI-ACCESXA-MAP-CARD %c ${NAM_VERSION} `, "color:#fff;background:#7e57c2;font-weight:700", "color:#7e57c2;background:#fff");
