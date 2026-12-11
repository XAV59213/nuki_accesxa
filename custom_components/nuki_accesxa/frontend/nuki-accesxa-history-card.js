/* Nuki Accès XA — carte historique des passages (profils d'accès).
 * JS pur, thèmes clair/sombre via les variables CSS de Home Assistant.
 * Aucun code Keypad : date, heure, profil, membre (local), type d'acteur et méthode (code / empreinte / appli). */
const NAH_VERSION = "0.14.1";
const NAH_I18N = {
  fr: {
    title: "Historique des accès", loading: "Chargement…", error: "Erreur", empty: "Aucun passage enregistré.",
    all_profiles: "Tous les profils", all_methods: "Toutes les méthodes", all_period: "Toutes les dates",
    today: "Aujourd'hui", week: "7 derniers jours", month: "30 derniers jours",
    method: { keypad_code: "Code Keypad", fingerprint: "Empreinte", app: "Application", tap_to_unlock: "Tap to Unlock", fob: "Télécommande", badge: "Badge NFC", door: "Porte", button: "Bouton", unknown: "Inconnu" },
    kind: { cleaning: "Ménage", doctor: "Médecin", nurse: "Infirmière", guardian: "Gardien", friends: "Amis", family: "Famille", custom: "Personnalisé" },
    actor: { profile_code: "code d'un intervenant", fingerprint: "empreinte", keypad_code: "code Keypad", app: "application", fob: "télécommande", button: "bouton" },
    door_action: { door_opened: "Porte ouverte", door_closed: "Porte fermée", door_ajar: "Porte restée ouverte", door_status_mismatch: "État de porte incohérent", fob_used: "Télécommande", ring: "Sonnerie (Opener)" },
    ring_suppressed: "sonnerie coupée", turnover: "Ménage entre séjours", photo: "Photo de l'entrée", close: "Fermer",
    no_member: "Intervenant", passages: "passage(s)", filter: "Filtres",
    ed: { title: "Titre", property: "Logement", profile: "Profil", language: "Langue", auto: "Automatique", limit: "Nombre de passages", all: "Tous" },
  },
  en: {
    title: "Access history", loading: "Loading…", error: "Error", empty: "No passage recorded.",
    all_profiles: "All profiles", all_methods: "All methods", all_period: "All dates",
    today: "Today", week: "Last 7 days", month: "Last 30 days",
    method: { keypad_code: "Keypad code", fingerprint: "Fingerprint", app: "App", tap_to_unlock: "Tap to Unlock", fob: "Fob", badge: "NFC tag", door: "Door", button: "Button", unknown: "Unknown" },
    kind: { cleaning: "Cleaning", doctor: "Doctor", nurse: "Nurse", guardian: "Caretaker", friends: "Friends", family: "Family", custom: "Custom" },
    actor: { profile_code: "access profile code", fingerprint: "fingerprint", keypad_code: "Keypad code", app: "app", fob: "fob", button: "button" },
    door_action: { door_opened: "Door opened", door_closed: "Door closed", door_ajar: "Door left open", door_status_mismatch: "Door state mismatch", fob_used: "Fob", ring: "Doorbell (Opener)" },
    ring_suppressed: "doorbell muted", turnover: "Cleaning between stays", photo: "Entry photo", close: "Close",
    no_member: "Visitor", passages: "passage(s)", filter: "Filters",
    ed: { title: "Title", property: "Property", profile: "Profile", language: "Language", auto: "Automatic", limit: "Number of passages", all: "All" },
  },
  de: {
    title: "Zugangsverlauf",
    loading: "Wird geladen …",
    error: "Fehler",
    empty: "Kein Durchgang erfasst.",
    all_profiles: "Alle Profile",
    all_methods: "Alle Methoden",
    all_period: "Alle Daten",
    today: "Heute",
    week: "Letzte 7 Tage",
    month: "Letzte 30 Tage",
    method: { keypad_code: "Keypad-Code", fingerprint: "Fingerabdruck", app: "App", tap_to_unlock: "Tap to Unlock", fob: "Fob", badge: "NFC-Tag", door: "Tür", button: "Taste", unknown: "Unbekannt" },
    kind: { cleaning: "Reinigung", doctor: "Arzt", nurse: "Pflegekraft", guardian: "Hausmeister", friends: "Freunde", family: "Familie", custom: "Benutzerdefiniert" },
    actor: { profile_code: "Code eines Zugangsprofils", fingerprint: "Fingerabdruck", keypad_code: "Keypad-Code", app: "App", fob: "Fob", button: "Taste" },
    door_action: { door_opened: "Tür geöffnet", door_closed: "Tür geschlossen", door_ajar: "Tür offen gelassen", door_status_mismatch: "Abweichender Türzustand", fob_used: "Fob", ring: "Türklingel (Opener)" },
    ring_suppressed: "Klingel stummgeschaltet",
    turnover: "Reinigung zwischen Aufenthalten",
    photo: "Eintrittsfoto",
    close: "Schließen",
    no_member: "Besucher",
    passages: "Durchgang/Durchgänge",
    filter: "Filter",
    ed: { title: "Titel", property: "Unterkunft", profile: "Profil", language: "Sprache", auto: "Automatisch", limit: "Anzahl der Durchgänge", all: "Alle" }
  },
  it: {
    title: "Cronologia degli accessi",
    loading: "Caricamento…",
    error: "Errore",
    empty: "Nessun passaggio registrato.",
    all_profiles: "Tutti i profili",
    all_methods: "Tutti i metodi",
    all_period: "Tutte le date",
    today: "Oggi",
    week: "Ultimi 7 giorni",
    month: "Ultimi 30 giorni",
    method: { keypad_code: "codice Keypad", fingerprint: "Impronta digitale", app: "App", tap_to_unlock: "Tap to Unlock", fob: "Fob", badge: "Tag NFC", door: "Porta", button: "Pulsante", unknown: "Sconosciuto" },
    kind: { cleaning: "Pulizia", doctor: "Medico", nurse: "Infermiere", guardian: "Custode", friends: "Amici", family: "Famiglia", custom: "Personalizzato" },
    actor: { profile_code: "codice di un profilo di accesso", fingerprint: "impronta digitale", keypad_code: "codice Keypad", app: "app", fob: "fob", button: "pulsante" },
    door_action: { door_opened: "Porta aperta", door_closed: "Porta chiusa", door_ajar: "Porta lasciata aperta", door_status_mismatch: "Stato della porta non coerente", fob_used: "Fob", ring: "Campanello (Opener)" },
    ring_suppressed: "campanello silenziato",
    turnover: "Pulizia tra i soggiorni",
    photo: "Foto dell'ingresso",
    close: "Chiudi",
    no_member: "Visitatore",
    passages: "passaggio/i",
    filter: "Filtri",
    ed: { title: "Titolo", property: "Alloggio", profile: "Profilo", language: "Lingua", auto: "Automatico", limit: "Numero di passaggi", all: "Tutti" }
  },
  nl: {
    title: "Toegangsgeschiedenis",
    loading: "Laden…",
    error: "Fout",
    empty: "Geen doorgang vastgelegd.",
    all_profiles: "Alle profielen",
    all_methods: "Alle methoden",
    all_period: "Alle datums",
    today: "Vandaag",
    week: "Laatste 7 dagen",
    month: "Laatste 30 dagen",
    method: { keypad_code: "Keypad-code", fingerprint: "Vingerafdruk", app: "App", tap_to_unlock: "Tap to Unlock", fob: "Fob", badge: "NFC-tag", door: "Deur", button: "Knop", unknown: "Onbekend" },
    kind: { cleaning: "Schoonmaak", doctor: "Arts", nurse: "Verpleegkundige", guardian: "Conciërge", friends: "Vrienden", family: "Familie", custom: "Aangepast" },
    actor: { profile_code: "code van een toegangsprofiel", fingerprint: "vingerafdruk", keypad_code: "Keypad-code", app: "app", fob: "fob", button: "knop" },
    door_action: { door_opened: "Deur geopend", door_closed: "Deur gesloten", door_ajar: "Deur open gelaten", door_status_mismatch: "Afwijkende deurstatus", fob_used: "Fob", ring: "Deurbel (Opener)" },
    ring_suppressed: "deurbel gedempt",
    turnover: "Schoonmaak tussen verblijven",
    photo: "Foto van binnenkomst",
    close: "Sluiten",
    no_member: "Bezoeker",
    passages: "doorgang(en)",
    filter: "Filters",
    ed: { title: "Titel", property: "Accommodatie", profile: "Profiel", language: "Taal", auto: "Automatisch", limit: "Aantal doorgangen", all: "Alle" }
  },
};
const nahEsc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
function nahLang(hass, cfg) {
  const l = (cfg && cfg.language) || (hass && (hass.locale?.language || hass.language)) || "en";
  const s = String(l).toLowerCase().slice(0, 2);
  return s === "fr" || s === "de" || s === "it" || s === "nl" ? s : "en";
}
/* Format des dates : langue de l'interface Home Assistant (hass.locale.language, ex. « fr », « en-GB ») ou « language » de la carte,
 * et préférence 12 h / 24 h de l'utilisateur (hass.locale.time_format). Le dictionnaire de textes couvre fr / en / de / it / nl (repli : en). */
const nahLocale = (hass, cfg) => (cfg && cfg.language) || (hass && (hass.locale?.language || hass.language)) || "en";
const nahDt = (hass, o) => { const tf = hass && hass.locale && hass.locale.time_format; return tf === "12" ? { ...o, hourCycle: "h12" } : tf === "24" ? { ...o, hourCycle: "h23" } : o; };

const NAH_ICON = { keypad_code: "mdi:dialpad", fingerprint: "mdi:fingerprint", app: "mdi:cellphone-key", tap_to_unlock: "mdi:gesture-tap", fob: "mdi:remote", badge: "mdi:nfc-variant", door: "mdi:door", door_opened: "mdi:door-open", door_closed: "mdi:door-closed", door_ajar: "mdi:door-open", ring: "mdi:bell-ring", button: "mdi:gesture-tap-button", unknown: "mdi:help-circle-outline" };
const NAH_KIND_ICON = { cleaning: "mdi:broom", doctor: "mdi:stethoscope", nurse: "mdi:medical-bag", guardian: "mdi:shield-home", friends: "mdi:account-group", family: "mdi:human-family", custom: "mdi:account-key" };

class NukiAccesXaHistoryCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._data = null; this._error = null; this._timer = null; this._lastFetch = 0;
    this._flt = { method: "all", period: "all" };
  }
  setConfig(config) {
    this._config = { limit: 50, ...config };
    this._render();
  }
  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first || Date.now() - this._lastFetch > 30000) this._load();
  }
  connectedCallback() { this._timer = setInterval(() => this._load(), 60000); }
  disconnectedCallback() { clearInterval(this._timer); }
  getCardSize() { return 5; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }
  static getConfigElement() { return document.createElement("nuki-accesxa-history-card-editor"); }
  static getStubConfig() { return { limit: 50 }; }

  async _load() {
    if (!this._hass || this._loading) return;
    this._loading = true;
    const c = this._config || {};
    try {
      this._data = await this._hass.callWS({
        type: "nuki_accesxa/profile_history",
        ...(c.property ? { property_id: c.property } : {}),
        ...(c.profile && c.profile !== "all" ? { profile_id: c.profile } : {}),
        limit: Math.min(200, Math.max(1, Number(c.limit) || 50)),
      });
      this._error = null; this._lastFetch = Date.now();
    } catch (e) { this._error = e?.message || String(e); }
    this._loading = false;
    this._render();
  }
  _filtered() {
    const events = this._data?.events || [];
    const method = this._flt.method, period = this._flt.period;
    const now = Date.now();
    const start = { today: new Date().setHours(0, 0, 0, 0), week: now - 7 * 86400000, month: now - 30 * 86400000, all: 0 }[period] || 0;
    return events.filter((e) => {
      if (method !== "all" && (e.method || "keypad_code") !== method) return false;
      if (start && new Date(e.date).getTime() < start) return false;
      return true;
    });
  }
  _fmt(iso, t) {
    if (!iso) return "—";
    const d = new Date(iso); if (isNaN(d)) return "—";
    const loc = nahLocale(this._hass, this._config);
    return d.toLocaleString(loc, nahDt(this._hass, { weekday: "short", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }));
  }
  _day(iso, lang) {
    const d = new Date(iso); if (isNaN(d)) return "";
    return d.toLocaleDateString(nahLocale(this._hass, this._config), { weekday: "long", day: "numeric", month: "long" });
  }
  _render() {
    if (!this._config) return;
    const t = NAH_I18N[nahLang(this._hass, this._config)];
    const lang = nahLang(this._hass, this._config);
    const style = `<style>
      :host{display:block}
      ha-card{padding:16px}
      .hd{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:12px}
      h2{margin:0;font-size:1.15rem;font-weight:500}
      .chip{display:inline-flex;align-items:center;gap:4px;padding:2px 10px;border-radius:12px;font-size:.78rem;background:var(--secondary-background-color);color:var(--primary-text-color)}
      .flt{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}
      .flt select{font:inherit;padding:6px 8px;border-radius:8px;border:1px solid var(--divider-color);background:var(--card-background-color,#fff);color:var(--primary-text-color)}
      .tl{list-style:none;margin:0;padding:0}
      .day{font-size:.75rem;font-weight:600;color:var(--secondary-text-color);text-transform:uppercase;letter-spacing:.04em;margin:12px 0 6px}
      .row{display:grid;grid-template-columns:64px 1fr auto;gap:10px;align-items:center;padding:8px 0;border-bottom:1px solid var(--divider-color)}
      .row:last-child{border-bottom:0}
      .time{font-variant-numeric:tabular-nums;color:var(--secondary-text-color);font-size:.9rem}
      .who{display:flex;flex-direction:column;gap:2px;min-width:0}
      .who b{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
      .muted{color:var(--secondary-text-color);font-size:.85rem}
      .err{color:var(--error-color,#db4437);font-size:.85rem;padding:6px 0}
      .meth{display:inline-flex;align-items:center;gap:4px}
      .side{display:flex;align-items:center;gap:8px}
      .thumb{width:44px;height:44px;border-radius:8px;object-fit:cover;cursor:zoom-in;border:1px solid var(--divider-color);background:var(--secondary-background-color)}
      .lb{position:fixed;inset:0;z-index:9;background:rgba(0,0,0,.8);display:flex;align-items:center;justify-content:center;cursor:zoom-out;padding:16px;box-sizing:border-box}
      .lb img{max-width:100%;max-height:100%;border-radius:8px}
    </style>`;
    let body;
    if (!this._data && !this._error) body = `<div class="muted">${t.loading}</div>`;
    else if (!this._data) body = `<div class="err">${t.error}: ${nahEsc(this._error)}</div>`;
    else {
      const rows = this._filtered();
      const methods = { all: t.all_methods, keypad_code: t.method.keypad_code, fingerprint: t.method.fingerprint, app: t.method.app, fob: t.method.fob, door: t.method.door };
      const periods = { all: t.all_period, today: t.today, week: t.week, month: t.month };
      const opt = (obj, cur) => Object.entries(obj).map(([k, v]) => `<option value="${nahEsc(k)}" ${k === cur ? "selected" : ""}>${nahEsc(v)}</option>`).join("");
      body = `<div class="flt">
        <select data-flt="method">${opt(methods, this._flt.method)}</select>
        <select data-flt="period">${opt(periods, this._flt.period)}</select>
        <span class="chip">${rows.length} ${t.passages}</span>
      </div>`;
      if (!rows.length) body += `<div class="muted">${t.empty}</div>`;
      else {
        let lastDay = "", html = `<ul class="tl">`;
        for (const e of rows) {
          const day = this._day(e.date, lang);
          if (day !== lastDay) { html += `<li class="day">${nahEsc(day)}</li>`; lastDay = day; }
          const method = e.method || (e.channel === "door" ? "door" : e.channel === "fob" ? "fob" : "keypad_code");
          const devEv = e.channel === "door" || e.channel === "ring";
          const who = devEv ? ((t.door_action && t.door_action[e.action]) || e.action) : (e.member_name || e.label || t.no_member);
          const kind = e.turnover ? t.turnover : e.channel === "ring" && e.suppressed ? t.ring_suppressed : (t.kind[e.kind] || e.kind || "");
          const d = new Date(e.date);
          const hm = isNaN(d) ? "—" : d.toLocaleTimeString(nahLocale(this._hass, this._config), nahDt(this._hass, { hour: "2-digit", minute: "2-digit" }));
          const bits = [devEv ? null : e.label, kind, e.property_name].filter((v, i, a) => v && v !== who && a.indexOf(v) === i);
          const leading = NAH_ICON[e.action] || NAH_ICON[method] || (e.kind ? (NAH_KIND_ICON[e.kind] || NAH_KIND_ICON.custom) : NAH_ICON.unknown);
          html += `<li class="row">
            <span class="time">${nahEsc(hm)}</span>
            <span class="who"><b><ha-icon icon="${leading}"></ha-icon> ${nahEsc(who)}</b>
              <span class="muted">${nahEsc(bits.join(" · "))}</span></span>
            <span class="side">${e.photo_url ? `<img class="thumb" data-photo="${nahEsc(e.photo_url)}" src="${nahEsc(e.photo_url)}" alt="${nahEsc(t.photo)}" loading="lazy" referrerpolicy="no-referrer">` : ""}
              <span class="chip meth"><ha-icon icon="${NAH_ICON[method] || NAH_ICON.unknown}"></ha-icon>${nahEsc(t.method[method] || method)}</span></span>
          </li>`;
        }
        body += html + `</ul>`;
      }
    }
    const title = this._config.title ?? t.title;
    const focus = this.shadowRoot.activeElement && this.shadowRoot.activeElement.dataset && this.shadowRoot.activeElement.dataset.flt;
    const focusVal = focus ? this.shadowRoot.activeElement.value : null;
    this.shadowRoot.innerHTML = `${style}<ha-card><div class="hd"><h2>${nahEsc(title)}</h2></div>${body}${this._error && this._data ? `<div class="err">${nahEsc(this._error)}</div>` : ""}</ha-card>`;
    this.shadowRoot.querySelectorAll("img[data-photo]").forEach((img) => {
      img.addEventListener("error", () => { img.style.display = "none"; });  // lien signé expiré ou photo purgée : on masque
      img.addEventListener("click", () => {
        const lb = document.createElement("div");
        lb.className = "lb";
        lb.innerHTML = `<img src="${nahEsc(img.dataset.photo)}" alt="${nahEsc(t.photo)}" referrerpolicy="no-referrer">`;
        lb.addEventListener("click", () => lb.remove());
        this.shadowRoot.appendChild(lb);
      });
    });
    this.shadowRoot.querySelectorAll("[data-flt]").forEach((el) => {
      el.addEventListener("change", () => { this._flt[el.dataset.flt] = el.value; this._render(); });
    });
    if (focus) {
      const el = this.shadowRoot.querySelector(`[data-flt="${focus}"]`);
      if (el) { el.value = focusVal; el.focus(); }
    }
  }
}

class NukiAccesXaHistoryCardEditor extends HTMLElement {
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
    const t = NAH_I18N[nahLang(this._hass, this._config)].ed;
    const props = (this._overview?.properties || []).map((p) => ({ value: p.id, label: p.name }));
    const profs = (this._overview?.properties || []).flatMap((p) => ([...(p.profiles || []), ...(p.imported || [])]).map((pr) => ({ value: pr.id, label: `${p.name} — ${pr.label}` })));
    const schema = [
      { name: "title", selector: { text: {} } },
      { name: "property", selector: { select: { options: [{ value: "", label: t.auto }, ...props], mode: "dropdown" } } },
      { name: "profile", selector: { select: { options: [{ value: "all", label: t.all }, ...profs], mode: "dropdown" } } },
      { name: "limit", selector: { number: { min: 5, max: 200, mode: "box" } } },
      { name: "language", selector: { select: { options: [{ value: "", label: t.auto }, { value: "fr", label: "Français" }, { value: "en", label: "English" }, { value: "de", label: "Deutsch" }, { value: "it", label: "Italiano" }, { value: "nl", label: "Nederlands" }], mode: "dropdown" } } },
    ];
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => t[s.name] || s.name;
      this._form.addEventListener("value-changed", (ev) => {
        const v = { ...ev.detail.value };
        ["property", "profile", "language", "title"].forEach((k) => { if (v[k] === "" || v[k] == null || v[k] === "all") { if (k === "profile") v[k] = "all"; else delete v[k]; } });
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: { ...this._config, ...v } }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.computeLabel = (s) => t[s.name] || s.name;
    this._form.schema = schema;
    this._form.data = { limit: 50, profile: "all", property: "", language: "", ...this._config };
  }
}

customElements.get("nuki-accesxa-history-card") || customElements.define("nuki-accesxa-history-card", NukiAccesXaHistoryCard);
customElements.get("nuki-accesxa-history-card-editor") || customElements.define("nuki-accesxa-history-card-editor", NukiAccesXaHistoryCardEditor);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "nuki-accesxa-history-card")) {
  window.customCards.push({
    type: "nuki-accesxa-history-card", name: "Nuki Accès XA — History / Historique", preview: true,
    documentationURL: "https://github.com/XAV59213/nuki_accesxa",
    description: "History of access passages: date, time, person, method (code or fingerprint). / Historique des passages des profils d'accès : date, heure, intervenant, méthode (code ou empreinte).",
  });
}
console.info(`%c NUKI-ACCESXA-HISTORY-CARD %c ${NAH_VERSION} `, "color:#fff;background:#2196f3;font-weight:700", "color:#2196f3;background:#fff");
