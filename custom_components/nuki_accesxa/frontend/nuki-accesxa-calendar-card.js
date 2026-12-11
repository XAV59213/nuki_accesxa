/* Nuki Accès XA — carte calendrier du mois (séjours en bandes, couleurs par logement).
 * Source : API calendrier de Home Assistant (GET calendars/<entité>), enrichie par l'intégration
 * (état du code, arrivée réelle). Semaine commençant le lundi. Aucun nom de voyageur n'est affiché. */
const NCC_VERSION = "0.14.2";
const NCC_I18N = {
  fr: {
    title: "Séjours", today: "Aujourd'hui", prev: "Mois précédent", next: "Mois suivant", occupancy: "Occupation", nights: "nuits",
    planned_arrival: "Arrivée prévue", real_arrival: "Arrivée réelle", departure: "Départ", code_status: "État du code", code: "Code",
    err: { no_code: "Aucun code pour ce séjour", not_found: "Logement introuvable" }, show_code: "Afficher le code", hide_code: "Masquer", not_yet: "pas encore", stay: "Séjour", close: "Fermer",
    unmanaged: "Séjour non géré par l'intégration (aucun code associé)", loading: "Chargement…", no_entities: "Aucun calendrier configuré", profiles: "Intervenants", turnover: "Ménage entre séjours", cleaner: "Code ménage", cst: { waiting: "En attente du départ", pending: "À créer", scheduled: "Planifié", active: "Actif", ended: "Terminé", blocked: "Bloqué (limite)", skipped: "Ignoré", too_short: "Créneau trop court", overlap: "Séjour qui se chevauche" }, kind: { stay_cleaning: "Code ménage", cleaning: "Ménage", doctor: "Médecin", nurse: "Infirmière", guardian: "Gardien", friends: "Amis", family: "Famille", custom: "Personnalisé" },
    st: { planned: "Planifié", active: "Actif", deleted: "Supprimé", pending: "En attente", none: "Aucun" },
    plan: { title: "Planning des accès", month: "Mois", week: "Semaine", prev_w: "Semaine précédente", next_w: "Semaine suivante", planned: "Créneau prévu", visit: "Passage", missed: "Visite manquée", outside: "Hors créneau", none: "Aucun créneau planifié sur cette période.", more: "de plus", family: "Famille", carers: "Soignants", friends: "Amis", services: "Services", other: "Autres", badge: "Maison principale" },
    ed: { property: "Maison (optionnel)", mode: "Affichage", mode_auto: "Automatique", mode_stays: "Séjours (location)", mode_plan: "Planning des accès (maison principale)", title: "Titre", entities: "Calendriers", show_occupancy: "Résumé d'occupation", show_legend: "Légende", show_profiles: "Créneaux des intervenants", language: "Langue", auto: "Automatique", name: "Nom", color: "Couleur", property_id: "Id logement (optionnel)" },
  },
  en: {
    title: "Stays", today: "Today", prev: "Previous month", next: "Next month", occupancy: "Occupancy", nights: "nights",
    planned_arrival: "Planned arrival", real_arrival: "Actual arrival", departure: "Departure", code_status: "Code status", code: "Code",
    err: { no_code: "No code for this stay", not_found: "Property not found" }, show_code: "Show code", hide_code: "Hide", not_yet: "not yet", stay: "Stay", close: "Close",
    unmanaged: "Stay not managed by the integration (no code attached)", loading: "Loading…", no_entities: "No calendar configured", profiles: "Visitors & services", turnover: "Cleaning between stays", cleaner: "Cleaning code", cst: { waiting: "Waiting for departure", pending: "To create", scheduled: "Scheduled", active: "Active", ended: "Ended", blocked: "Blocked (limit)", skipped: "Skipped", too_short: "Slot too short", overlap: "Overlapping stay" }, kind: { stay_cleaning: "Cleaning code", cleaning: "Cleaning", doctor: "Doctor", nurse: "Nurse", guardian: "Caretaker", friends: "Friends", family: "Family", custom: "Custom" },
    st: { planned: "Planned", active: "Active", deleted: "Deleted", pending: "Pending", none: "None" },
    plan: { title: "Access plan", month: "Month", week: "Week", prev_w: "Previous week", next_w: "Next week", planned: "Planned slot", visit: "Visit", missed: "Missed visit", outside: "Outside slot", none: "No slot planned in this period.", more: "more", family: "Family", carers: "Carers", friends: "Friends", services: "Services", other: "Other", badge: "Primary home" },
    ed: { property: "Home (optional)", mode: "Display", mode_auto: "Automatic", mode_stays: "Stays (rental)", mode_plan: "Access plan (primary home)", title: "Title", entities: "Calendars", show_occupancy: "Occupancy summary", show_legend: "Legend", show_profiles: "Access profile slots", language: "Language", auto: "Automatic", name: "Name", color: "Color", property_id: "Property id (optional)" },
  },
  de: {
    title: "Aufenthalte",
    today: "Heute",
    prev: "Vorheriger Monat",
    next: "Nächster Monat",
    occupancy: "Belegung",
    nights: "Nächte",
    planned_arrival: "Geplante Anreise",
    real_arrival: "Tatsächliche Anreise",
    departure: "Abreise",
    code_status: "Codestatus",
    code: "Code",
    err: { no_code: "Kein Code für diesen Aufenthalt", not_found: "Unterkunft nicht gefunden" },
    show_code: "Code anzeigen",
    hide_code: "Ausblenden",
    not_yet: "noch nicht",
    stay: "Aufenthalt",
    close: "Schließen",
    unmanaged: "Aufenthalt nicht von der Integration verwaltet (kein Code zugeordnet)",
    loading: "Wird geladen …",
    no_entities: "Kein Kalender eingerichtet",
    profiles: "Besucher & Dienste",
    turnover: "Reinigung zwischen Aufenthalten",
    cleaner: "Reinigungscode",
    cst: { waiting: "Wartet auf die Abreise", pending: "Zu erstellen", scheduled: "Geplant", active: "Aktiv", ended: "Beendet", blocked: "Blockiert (Limit)", skipped: "Übersprungen", too_short: "Zeitfenster zu kurz", overlap: "Überlappender Aufenthalt" },
    kind: { stay_cleaning: "Reinigungscode", cleaning: "Reinigung", doctor: "Arzt", nurse: "Pflegekraft", guardian: "Hausmeister", friends: "Freunde", family: "Familie", custom: "Benutzerdefiniert" },
    st: { planned: "Geplant", active: "Aktiv", deleted: "Gelöscht", pending: "Ausstehend", none: "Keiner" },
    plan: { title: "Zugangsplan", month: "Monat", week: "Woche", prev_w: "Vorherige Woche", next_w: "Nächste Woche", planned: "Geplantes Zeitfenster", visit: "Besuch", missed: "Verpasster Besuch", outside: "Außerhalb des Zeitfensters", none: "In diesem Zeitraum ist kein Zeitfenster geplant.", more: "weitere", family: "Familie", carers: "Pflegekräfte", friends: "Freunde", services: "Dienste", other: "Sonstige", badge: "Hauptwohnsitz" },
    ed: { property: "Zuhause (optional)", mode: "Anzeige", mode_auto: "Automatisch", mode_stays: "Aufenthalte (Vermietung)", mode_plan: "Zugangsplan (Hauptwohnsitz)", title: "Titel", entities: "Kalender", show_occupancy: "Belegungsübersicht", show_legend: "Legende", show_profiles: "Zeitfenster der Zugangsprofile", language: "Sprache", auto: "Automatisch", name: "Name", color: "Farbe", property_id: "ID der Unterkunft (optional)" }
  },
  it: {
    title: "Soggiorni",
    today: "Oggi",
    prev: "Mese precedente",
    next: "Mese successivo",
    occupancy: "Occupazione",
    nights: "notti",
    planned_arrival: "Arrivo previsto",
    real_arrival: "Arrivo effettivo",
    departure: "Partenza",
    code_status: "Stato del codice",
    code: "Codice",
    err: { no_code: "Nessun codice per questo soggiorno", not_found: "Alloggio non trovato" },
    show_code: "Mostra il codice",
    hide_code: "Nascondi",
    not_yet: "non ancora",
    stay: "Soggiorno",
    close: "Chiudi",
    unmanaged: "Soggiorno non gestito dall'integrazione (nessun codice associato)",
    loading: "Caricamento…",
    no_entities: "Nessun calendario configurato",
    profiles: "Visitatori e servizi",
    turnover: "Pulizia tra i soggiorni",
    cleaner: "Codice di pulizia",
    cst: { waiting: "In attesa della partenza", pending: "Da creare", scheduled: "Pianificato", active: "Attivo", ended: "Terminato", blocked: "Bloccato (limite)", skipped: "Saltato", too_short: "Fascia troppo breve", overlap: "Soggiorno sovrapposto" },
    kind: { stay_cleaning: "Codice di pulizia", cleaning: "Pulizia", doctor: "Medico", nurse: "Infermiere", guardian: "Custode", friends: "Amici", family: "Famiglia", custom: "Personalizzato" },
    st: { planned: "Pianificato", active: "Attivo", deleted: "Eliminato", pending: "In attesa", none: "Nessuno" },
    plan: { title: "Piano di accesso", month: "Mese", week: "Settimana", prev_w: "Settimana precedente", next_w: "Settimana successiva", planned: "Fascia pianificata", visit: "Visita", missed: "Visita mancata", outside: "Fuori fascia", none: "Nessuna fascia pianificata in questo periodo.", more: "altri", family: "Famiglia", carers: "Assistenti", friends: "Amici", services: "Servizi", other: "Altri", badge: "Residenza principale" },
    ed: { property: "Casa (facoltativo)", mode: "Visualizzazione", mode_auto: "Automatico", mode_stays: "Soggiorni (affitto)", mode_plan: "Piano di accesso (residenza principale)", title: "Titolo", entities: "Calendari", show_occupancy: "Riepilogo dell'occupazione", show_legend: "Legenda", show_profiles: "Fasce dei profili di accesso", language: "Lingua", auto: "Automatico", name: "Nome", color: "Colore", property_id: "ID dell'alloggio (facoltativo)" }
  },
  nl: {
    title: "Verblijven",
    today: "Vandaag",
    prev: "Vorige maand",
    next: "Volgende maand",
    occupancy: "Bezetting",
    nights: "nachten",
    planned_arrival: "Geplande aankomst",
    real_arrival: "Werkelijke aankomst",
    departure: "Vertrek",
    code_status: "Codestatus",
    code: "Code",
    err: { no_code: "Geen code voor dit verblijf", not_found: "Accommodatie niet gevonden" },
    show_code: "Code tonen",
    hide_code: "Verbergen",
    not_yet: "nog niet",
    stay: "Verblijf",
    close: "Sluiten",
    unmanaged: "Verblijf niet door de integratie beheerd (geen code gekoppeld)",
    loading: "Laden…",
    no_entities: "Geen kalender geconfigureerd",
    profiles: "Bezoekers & diensten",
    turnover: "Schoonmaak tussen verblijven",
    cleaner: "Schoonmaakcode",
    cst: { waiting: "Wacht op vertrek", pending: "Aan te maken", scheduled: "Gepland", active: "Actief", ended: "Beëindigd", blocked: "Geblokkeerd (limiet)", skipped: "Overgeslagen", too_short: "Tijdvak te kort", overlap: "Overlappend verblijf" },
    kind: { stay_cleaning: "Schoonmaakcode", cleaning: "Schoonmaak", doctor: "Arts", nurse: "Verpleegkundige", guardian: "Conciërge", friends: "Vrienden", family: "Familie", custom: "Aangepast" },
    st: { planned: "Gepland", active: "Actief", deleted: "Verwijderd", pending: "In afwachting", none: "Geen" },
    plan: { title: "Toegangsschema", month: "Maand", week: "Week", prev_w: "Vorige week", next_w: "Volgende week", planned: "Gepland tijdvak", visit: "Bezoek", missed: "Gemist bezoek", outside: "Buiten tijdvak", none: "Geen tijdvak gepland in deze periode.", more: "meer", family: "Familie", carers: "Zorgverleners", friends: "Vrienden", services: "Diensten", other: "Overig", badge: "Hoofdwoning" },
    ed: { property: "Huis (optioneel)", mode: "Weergave", mode_auto: "Automatisch", mode_stays: "Verblijven (verhuur)", mode_plan: "Toegangsschema (hoofdwoning)", title: "Titel", entities: "Kalenders", show_occupancy: "Bezettingsoverzicht", show_legend: "Legenda", show_profiles: "Tijdvakken van toegangsprofielen", language: "Taal", auto: "Automatisch", name: "Naam", color: "Kleur", property_id: "ID van de accommodatie (optioneel)" }
  },
};
const NCC_GROUP_COLORS = { family: "#43a047", carers: "#e53935", friends: "#fb8c00", services: "#1e88e5", other: "#8e24aa" };
const NCC_COLORS = ["#2196f3", "#ff7043", "#43a047", "#8e24aa", "#fbc02d", "#00acc1", "#e91e63", "#6d4c41"];
const nccEsc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
/* Format des dates : langue de l'interface Home Assistant (hass.locale.language, ex. « fr », « en-GB ») ou « language » de la carte,
 * et préférence 12 h / 24 h de l'utilisateur (hass.locale.time_format). Le dictionnaire de textes couvre fr / en / de / it / nl (repli : en). */
const nccLocale = (hass, cfg) => (cfg && cfg.language) || (hass && (hass.locale?.language || hass.language)) || "en";
const nccDt = (hass, o) => { const tf = hass && hass.locale && hass.locale.time_format; return tf === "12" ? { ...o, hourCycle: "h12" } : tf === "24" ? { ...o, hourCycle: "h23" } : o; };
const nccLang = (hass, cfg) => (() => { const s = String((cfg && cfg.language) || (hass && (hass.locale?.language || hass.language)) || "en").toLowerCase().slice(0, 2); return s === "fr" || s === "de" || s === "it" || s === "nl" ? s : "en"; })();
/* Dates « jour » : toujours à midi local pour éviter les décalages d'heure d'été. */
const nccDay = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate(), 12);
const nccAdd = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
const nccKey = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const nccDiff = (a, b) => Math.round((nccDay(b) - nccDay(a)) / 86400000);
function nccParse(v) { // chaîne ISO ou objet {date}/{dateTime} de l'API REST
  if (v && typeof v === "object") return nccParse(v.dateTime || v.date);
  if (typeof v !== "string") return { d: null, allDay: false };
  if (/^\d{4}-\d{2}-\d{2}$/.test(v)) { const [y, m, d] = v.split("-").map(Number); return { d: new Date(y, m - 1, d, 12), allDay: true }; }
  const d = new Date(v); return { d: isNaN(d) ? null : d, allDay: false };
}
/* Événement -> séjour { first, last (jours affichés, inclus), nightsFrom, nightsTo (nuits, fin exclue) }. */
function nccStay(ev) {
  const s = nccParse(ev.start), e = nccParse(ev.end);
  if (!s.d) return null;
  const first = nccDay(s.d);
  const depart = e.d ? (e.allDay ? nccDay(e.d) : nccDay(e.d)) : nccAdd(first, 1); // jour du départ
  const last = e.allDay ? nccAdd(depart, -1) : depart; // all-day : fin exclusive
  return { first, last: last < first ? first : last, depart: depart <= first ? nccAdd(first, 1) : depart, start: s.d, end: e.d, allDay: s.allDay };
}
const nccIso = (d) => d.toISOString();

class NukiAccesXaCalendarCard extends HTMLElement {
  constructor() {
    super(); this.attachShadow({ mode: "open" });
    const n = new Date(); this._month = new Date(n.getFullYear(), n.getMonth(), 1, 12);
    this._stays = []; this._slots = []; this._plan = null; this._view = "month"; this._anchor = nccDay(n); this._isPlan = false; this._sel = null; this._code = null; this._loadedKey = null; this._error = null;
  }
  setConfig(config) {
    const ents = (config.entities || (config.entity ? [config.entity] : [])).map((e, i) => typeof e === "string" ? { entity: e } : { ...e });
    this._config = { show_occupancy: true, show_legend: true, show_profiles: true, mode: "auto", ...config, entities: ents.map((e, i) => ({ color: NCC_COLORS[i % NCC_COLORS.length], ...e })) };
    this._loadedKey = null; this._render(); if (this._hass) this._load();
  }
  set hass(hass) { const first = !this._hass; this._hass = hass; if (first) this._load(); }
  getCardSize() { return 8; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }
  static getConfigElement() { return document.createElement("nuki-accesxa-calendar-card-editor"); }
  static getStubConfig(hass) {
    const cal = Object.keys(hass?.states || {}).filter((e) => e.startsWith("calendar."));
    return { entities: cal.slice(0, 1) };
  }
  _range() {
    const first = new Date(this._month.getFullYear(), this._month.getMonth(), 1, 12);
    const offset = (first.getDay() + 6) % 7; // lundi = 0
    const start = nccAdd(first, -offset);
    const dim = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate();
    const weeks = Math.ceil((offset + dim) / 7);
    return { first, start, weeks, dim, end: nccAdd(start, weeks * 7) };
  }
  async _load() {
    if (!this._hass || !this._config) return;
    const mode = this._config.mode || "auto";
    // Maison principale : pas de séjours, le planning des accès remplace le calendrier (auto : aucune entité calendrier présente).
    this._isPlan = mode === "plan" || (mode === "auto" && !this._config.entities.some((e) => this._hass.states?.[e.entity]));
    if (this._isPlan) return this._loadPlan();
    const r = this._range(); const key = `${nccKey(r.start)}|${this._config.entities.map((e) => e.entity).join(",")}`;
    if (key === this._loadedKey) return; this._loadedKey = key;
    this._error = null;
    const startIso = nccIso(r.start), endIso = nccIso(r.end);
    const out = [];
    let enrich = [];
    try { enrich = (await this._hass.callWS({ type: "nuki_accesxa/stays", start: startIso, end: endIso })).stays; } catch (e) { enrich = []; }
    this._slots = [];
    if (this._config.show_profiles !== false) {
      try {
        const ids = this._config.entities.map((e) => e.property_id).filter(Boolean);
        const sl = (await this._hass.callWS({ type: "nuki_accesxa/profile_slots", start: startIso, end: endIso })).slots;
        this._slots = ids.length ? sl.filter((x) => ids.includes(x.property_id)) : sl;
      } catch (e) { this._slots = []; }
    }
    await Promise.all(this._config.entities.map(async (cfg, idx) => {
      try {
        const evs = await this._hass.callApi("GET", `calendars/${cfg.entity}?start=${encodeURIComponent(startIso)}&end=${encodeURIComponent(endIso)}`);
        for (const ev of evs) {
          const st = nccStay(ev); if (!st) continue;
          const info = enrich.find((x) => (!cfg.property_id || x.property_id === cfg.property_id) &&
            (ev.uid === x.key || (nccKey(new Date(x.start)) === nccKey(st.start) && nccKey(new Date(x.end)) === nccKey(st.end)) ||
             (nccKey(new Date(x.start)) === nccKey(st.first) && nccKey(new Date(x.end)) === nccKey(st.depart))));
          out.push({ ...st, idx, entity: cfg.entity, color: cfg.color, info, id: `${cfg.entity}|${nccKey(st.first)}|${nccKey(st.depart)}` });
        }
      } catch (e) { this._error = e?.message || String(e); }
    }));
    out.sort((a, b) => a.first - b.first || a.idx - b.idx);
    this._stays = out; this._render();
  }
  _planRange() {
    if (this._view === "week") { const a = nccAdd(this._anchor, -((this._anchor.getDay() + 6) % 7)); return { start: a, end: nccAdd(a, 7), weeks: 1 }; }
    const r = this._range(); return { start: r.start, end: r.end, weeks: r.weeks, first: r.first };
  }
  async _loadPlan(force = false) {
    const r = this._planRange(); const key = `plan|${nccKey(r.start)}|${nccKey(r.end)}|${this._config.property || ""}`;
    if (!force && key === this._loadedKey) return; this._loadedKey = key; this._error = null;
    try {
      const res = await this._hass.callWS({ type: "nuki_accesxa/access_plan", start: nccIso(r.start), end: nccIso(r.end), ...(this._config.property ? { property_id: this._config.property } : {}) });
      const plans = res.plans || [];
      this._plan = { name: plans.length === 1 ? plans[0].property_name : "", slots: plans.flatMap((x) => x.slots), visits: plans.flatMap((x) => x.visits), found: plans.length };
    } catch (e) { this._plan = { name: "", slots: [], visits: [], found: 0 }; this._error = e?.message || String(e); }
    this._render();
  }
  _setView(v) { this._view = v; this._sel = null; this._loadedKey = null; this._load(); this._render(); }
  _planStep(d) {
    if (this._view === "week") this._anchor = nccAdd(this._anchor, 7 * d);
    else this._month = new Date(this._month.getFullYear(), this._month.getMonth() + d, 1, 12);
    this._load(); this._render();
  }
  _planToday() { const n = new Date(); this._anchor = nccDay(n); this._month = new Date(n.getFullYear(), n.getMonth(), 1, 12); this._load(); this._render(); }
  _planChip(sl, t, kind) {
    const c = NCC_GROUP_COLORS[sl.group] || NCC_GROUP_COLORS.other;
    if (kind === "visit") return `<div class="pv${sl.outside ? " out" : ""}" style="border-color:${c}" title="${nccEsc(sl.label)} · ${nccEsc(t.visit)}${sl.outside ? " · " + nccEsc(t.outside) : ""}">● ${nccEsc(new Date(sl.at).toLocaleTimeString(nccLocale(this._hass, this._config), nccDt(this._hass, { hour: "2-digit", minute: "2-digit" })))} ${nccEsc(sl.label)}${sl.outside ? " ⚠" : ""}</div>`;
    return `<div class="ps${sl.missed ? " miss" : ""}" style="background:${c}" title="${nccEsc(sl.label)} · ${nccEsc(sl.from)}–${nccEsc(sl.until)}${sl.missed ? " · " + nccEsc(t.missed) : ""}">${nccEsc(this._view === "week" ? sl.from : sl.from.slice(0, 2) + "h")} ${nccEsc(sl.label)}${sl.missed ? " ✗" : ""}</div>`;
  }
  _renderPlan(style, tt, lang) {
    const t = tt.plan, pl = this._plan || { slots: [], visits: [] }, today = nccKey(new Date());
    const r = this._planRange(), week = this._view === "week";
    const first = week ? r.start : r.first;
    const label = week ? `${r.start.toLocaleDateString(lang, { day: "numeric", month: "short" })} – ${nccAdd(r.end, -1).toLocaleDateString(lang, { day: "numeric", month: "short", year: "numeric" })}` : r.first.toLocaleDateString(lang, { month: "long", year: "numeric" });
    const dows = Array.from({ length: 7 }, (_, i) => nccAdd(r.start, i).toLocaleDateString(lang, { weekday: "short" }));
    const items = (d, max) => {
      const k = nccKey(d), sl = pl.slots.filter((x) => x.date === k), vs = pl.visits.filter((x) => x.date === k);
      const all = [...sl.map((x) => this._planChip(x, t, "slot")), ...vs.map((x) => this._planChip(x, t, "visit"))];
      return all.slice(0, max).join("") + (all.length > max ? `<div class="pmore">+${all.length - max} ${t.more}</div>` : "");
    };
    let grid = "";
    for (let w = 0; w < r.weeks; w++) {
      grid += `<div class="pweek">${Array.from({ length: 7 }, (_, i) => { const d = nccAdd(r.start, w * 7 + i), off = !week && d.getMonth() !== first.getMonth();
        return `<div class="pday${off ? " off" : ""}${nccKey(d) === today ? " today" : ""}"><div class="pn">${week ? d.toLocaleDateString(lang, { weekday: "short", day: "numeric" }) : d.getDate()}</div>${items(d, week ? 30 : 3)}</div>`; }).join("")}</div>`;
    }
    const used = new Set([...pl.slots, ...pl.visits].map((x) => x.group));
    const legend = ["family", "carers", "friends", "services", "other"].filter((g) => used.has(g)).map((g) => `<span><span class="dot" style="background:${NCC_GROUP_COLORS[g]}"></span>${t[g]}</span>`).join("") +
      (pl.visits.length ? `<span>● ${t.visit}</span>` : "") + (pl.slots.some((x) => x.missed) ? `<span>✗ ${t.missed}</span>` : "") + (pl.visits.some((x) => x.outside) ? `<span>⚠ ${t.outside}</span>` : "");
    const pstyle = `<style>
      .hd h2{text-transform:none}.badge{display:inline-flex;align-items:center;gap:4px;font-size:.72rem;padding:2px 8px;border-radius:10px;background:#43a047;color:#fff;margin-left:8px;font-weight:500}
      .seg{display:inline-flex;border-radius:8px;overflow:hidden;margin-right:6px} .seg .nav{border-radius:0} .seg .nav.on{background:var(--primary-color);color:var(--text-primary-color,#fff)}
      .pweek{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));border-top:1px solid var(--divider-color)}
      .pday{min-height:${week ? 120 : 78}px;padding:2px 3px;border-left:1px solid var(--divider-color);overflow:hidden} .pday:first-child{border-left:0}
      .pday.off{background:color-mix(in srgb,var(--secondary-background-color) 55%,transparent)} .pday.today{box-shadow:inset 0 0 0 2px var(--primary-color)}
      .pn{font-size:.76rem;color:var(--secondary-text-color);margin-bottom:2px} .pday.today .pn{color:var(--primary-color);font-weight:700}
      .ps{font-size:.66rem;line-height:15px;color:#fff;border-radius:4px;padding:0 4px;margin-bottom:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
      .ps.miss{background-image:repeating-linear-gradient(45deg,rgba(0,0,0,.28),rgba(0,0,0,.28) 4px,transparent 4px,transparent 8px)}
      .pv{font-size:.66rem;line-height:14px;border-left:3px solid;padding:0 3px;margin-bottom:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--primary-text-color)} .pv.out{background:color-mix(in srgb,var(--warning-color,#ffa600) 28%,transparent)}
      .pmore{font-size:.64rem;color:var(--secondary-text-color)}
    </style>`;
    this.shadowRoot.innerHTML = `${style}${pstyle}<ha-card>
      <div class="hd"><h2>${nccEsc(this._config.title ?? t.title)}${pl.name ? ` · ${nccEsc(pl.name)}` : ""} <span class="badge"><ha-icon icon="mdi:home-heart" style="--mdc-icon-size:14px"></ha-icon>${t.badge}</span></h2>
        <span class="seg"><button class="nav ${week ? "" : "on"}" data-view="month">${t.month}</button><button class="nav ${week ? "on" : ""}" data-view="week">${t.week}</button></span>
        <button class="nav" data-pn="-1" title="${week ? t.prev_w : tt.prev}">‹</button><button class="nav" data-pn="0">${tt.today}</button><button class="nav" data-pn="1" title="${week ? t.next_w : tt.next}">›</button></div>
      <div class="muted" style="margin-bottom:6px;text-transform:capitalize">${nccEsc(label)}</div>
      <div class="dows">${dows.map((d) => `<div>${nccEsc(d)}</div>`).join("")}</div>${grid}
      ${pl.slots.length || pl.visits.length ? "" : `<div class="muted" style="margin-top:8px">${t.none}</div>`}
      ${legend ? `<div class="legend">${legend}</div>` : ""}${this._error ? `<div class="err">${nccEsc(this._error)}</div>` : ""}</ha-card>`;
    this.shadowRoot.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => this._setView(b.dataset.view)));
    this.shadowRoot.querySelectorAll("[data-pn]").forEach((b) => b.addEventListener("click", () => { const n = Number(b.dataset.pn); n === 0 ? this._planToday() : this._planStep(n); }));
  }
  _nav(delta) { this._month = new Date(this._month.getFullYear(), this._month.getMonth() + delta, 1, 12); this._sel = null; this._code = null; this._load(); this._render(); }
  _today() { const n = new Date(); this._month = new Date(n.getFullYear(), n.getMonth(), 1, 12); this._sel = null; this._load(); this._render(); }
  async _toggleCode(st) {
    if (this._code) { this._code = null; clearTimeout(this._ct); return this._render(); }
    const cfg = this._config.entities[st.idx];
    try {
      const r = await this._hass.callWS({ type: "nuki_accesxa/get_code", property_id: st.info.property_id, reservation_key: st.info.key });
      this._code = { id: st.id, value: r.code }; clearTimeout(this._ct);
      this._ct = setTimeout(() => { this._code = null; this._render(); }, 15000);
    } catch (e) { this._error = NCC_I18N[nccLang(this._hass, this._config)].err[e?.code] || e?.message || String(e); }
    this._render();
  }
  _fmt(d, time = true) {
    if (!d) return "—"; const x = d instanceof Date ? d : new Date(d); if (isNaN(x)) return "—";
    const loc = nccLocale(this._hass, this._config);
    return x.toLocaleString(loc, time ? nccDt(this._hass, { weekday: "short", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }) : { weekday: "short", day: "2-digit", month: "short" });
  }
  /* Nuits occupées du mois par calendrier, sans double comptage. */
  _occupancy(r) {
    const days = new Map();
    for (const cfg of this._config.entities) days.set(cfg.entity, new Set());
    for (const s of this._stays) {
      for (let d = s.first; d < s.depart; d = nccAdd(d, 1)) {
        if (d.getMonth() === r.first.getMonth() && d.getFullYear() === r.first.getFullYear()) days.get(s.entity)?.add(nccKey(d));
      }
    }
    return this._config.entities.map((cfg, i) => ({ cfg, n: days.get(cfg.entity).size, pct: Math.round((100 * days.get(cfg.entity).size) / r.dim) }));
  }
  _render() {
    if (!this._config) return;
    const t = NCC_I18N[nccLang(this._hass, this._config)], lang = nccLocale(this._hass, this._config);
    const style = `<style>
      :host{display:block} ha-card{padding:16px}
      .hd{display:flex;align-items:center;gap:6px;margin-bottom:8px}
      .hd h2{margin:0;font-size:1.1rem;font-weight:500;flex:1;text-transform:capitalize}
      .nav{border:0;background:var(--secondary-background-color);color:var(--primary-text-color);border-radius:8px;padding:6px 10px;cursor:pointer;font:inherit}
      .dows,.week .bg,.week .fg{display:grid;grid-template-columns:repeat(7,minmax(0,1fr))}
      .dows div{text-align:center;font-size:.72rem;color:var(--secondary-text-color);padding:4px 0;text-transform:uppercase}
      .week{position:relative;min-height:74px;border-top:1px solid var(--divider-color)}
      .week .bg{position:absolute;inset:0}
      .week .bg div{border-left:1px solid var(--divider-color)} .week .bg div:first-child{border-left:0}
      .week .bg .off{background:color-mix(in srgb,var(--secondary-background-color) 55%,transparent)}
      .week .bg .today{background:color-mix(in srgb,var(--primary-color) 14%,transparent);box-shadow:inset 0 0 0 2px var(--primary-color)}
      .week .fg{position:relative;grid-auto-rows:20px;row-gap:2px;padding-bottom:4px}
      .num{grid-row:1;padding:2px 4px;font-size:.78rem;color:var(--primary-text-color);height:18px}
      .num.off{color:var(--secondary-text-color);opacity:.6} .num.today{font-weight:700;color:var(--primary-color)}
      .band{border:0;font:inherit;font-size:.7rem;line-height:20px;height:20px;color:#fff;padding:0 6px;cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:left;margin:0 2px}
      .band.cs{border-top-left-radius:10px;border-bottom-left-radius:10px;margin-left:10px}
      .band.ce{border-top-right-radius:10px;border-bottom-right-radius:10px;margin-right:10px}
      .slot{border:0;font-size:.66rem;line-height:16px;height:16px;color:#fff;margin:0 3px;padding:0 4px;border-radius:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;background:repeating-linear-gradient(45deg,#546e7a,#546e7a 6px,#78909c 6px,#78909c 12px);align-self:center}
      .slot.cleaner{background:repeating-linear-gradient(45deg,#ef6c00,#ef6c00 6px,#fb8c00 6px,#fb8c00 12px)}
      .slot.turnover{background:repeating-linear-gradient(45deg,#00897b,#00897b 6px,#26a69a 6px,#26a69a 12px)}
      .band.sel{outline:2px solid var(--primary-text-color);outline-offset:1px}
      .legend,.occ{display:flex;flex-wrap:wrap;gap:8px 14px;margin-top:10px;font-size:.82rem}
      .dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px}
      .meter{display:inline-block;width:70px;height:6px;border-radius:3px;background:var(--divider-color);overflow:hidden;vertical-align:middle;margin:0 6px}
      .meter i{display:block;height:100%}
      .detail{margin-top:12px;background:var(--secondary-background-color);border-radius:12px;padding:12px}
      .detail h3{margin:0 0 6px;font-size:1rem;font-weight:500;display:flex;justify-content:space-between;align-items:center}
      .row{display:flex;justify-content:space-between;gap:8px;padding:2px 0;font-size:.9rem} .row span:first-child{color:var(--secondary-text-color)}
      .chip{display:inline-block;padding:2px 10px;border-radius:12px;font-size:.78rem;background:var(--divider-color)}
      .chip.ok{background:color-mix(in srgb,var(--success-color,#43a047) 25%,transparent)} .chip.warn{background:color-mix(in srgb,var(--warning-color,#ffa600) 25%,transparent)}
      .code{font-family:var(--code-font-family,monospace);letter-spacing:.15em}
      .muted{color:var(--secondary-text-color);font-size:.88rem} .err{color:var(--error-color,#db4437);font-size:.85rem;margin-top:6px}
      button.sec{font:inherit;cursor:pointer;border:0;border-radius:8px;padding:6px 12px;margin-top:6px;background:var(--primary-color);color:var(--text-primary-color,#fff)}
    </style>`;
    if (this._isPlan) return this._renderPlan(style, t, lang);
    if (!this._config.entities.length) { this.shadowRoot.innerHTML = `${style}<ha-card><div class="muted">${t.no_entities}</div></ha-card>`; return; }
    const r = this._range(), today = nccKey(new Date());
    const monthLabel = r.first.toLocaleDateString(lang, { month: "long", year: "numeric" });
    const dows = Array.from({ length: 7 }, (_, i) => nccAdd(r.start, i).toLocaleDateString(lang, { weekday: "short" }));
    let weeks = "";
    for (let w = 0; w < r.weeks; w++) {
      const ws = nccAdd(r.start, w * 7), we = nccAdd(ws, 6);
      const days = Array.from({ length: 7 }, (_, i) => nccAdd(ws, i));
      const segs = this._stays.filter((s) => s.first <= we && s.last >= ws).map((s) => {
        const a = Math.max(0, nccDiff(ws, s.first)), b = Math.min(6, nccDiff(ws, s.last));
        return { s, a, b, cs: s.first >= ws, ce: s.last <= we };
      });
      const lanes = []; // lanes[i] = colonne de fin la plus à droite
      segs.forEach((g) => { let l = lanes.findIndex((end) => end < g.a); if (l < 0) { l = lanes.length; lanes.push(-1); } lanes[l] = g.b; g.lane = l; });
      const bg = days.map((d) => `<div class="${d.getMonth() !== r.first.getMonth() ? "off " : ""}${nccKey(d) === today ? "today" : ""}"></div>`).join("");
      const nums = days.map((d, i) => `<div class="num ${d.getMonth() !== r.first.getMonth() ? "off" : ""} ${nccKey(d) === today ? "today" : ""}" style="grid-column:${i + 1}">${d.getDate()}</div>`).join("");
      const bands = segs.map((g) => `<button class="band ${g.cs ? "cs" : ""} ${g.ce ? "ce" : ""} ${this._sel === g.s.id ? "sel" : ""}" data-id="${nccEsc(g.s.id)}" style="grid-column:${g.a + 1}/${g.b + 2};grid-row:${g.lane + 2};background:${nccEsc(g.s.color)}" title="${nccEsc(this._config.entities[g.s.idx].name || g.s.entity)}">${g.cs || g.a === 0 ? nccEsc(this._config.entities[g.s.idx].name || t.stay) : ""}</button>`).join("");
      const base = lanes.length + 2, perDay = days.map(() => 0);
      const slotHtml = this._slots.map((sl) => {
        const i = days.findIndex((d) => nccKey(d) === sl.date); if (i < 0 || perDay[i] >= 3) return "";
        const row = base + perDay[i]++;
        if (sl.cleaner) return `<div class="slot cleaner" style="grid-column:${i + 1};grid-row:${row}" title="${nccEsc(t.cleaner)} · ${nccEsc(t.cst[sl.state] || sl.state)} · ${nccEsc(sl.from)}–${nccEsc(sl.until)}">🧹 ${nccEsc(sl.from.slice(0, 2))}h ${nccEsc(t.cleaner)}</div>`;
        return `<div class="slot${sl.turnover ? " turnover" : ""}" style="grid-column:${i + 1};grid-row:${row}" title="${nccEsc(sl.label)} · ${nccEsc(sl.turnover ? t.turnover : (t.kind[sl.kind] || sl.kind))} · ${nccEsc(sl.from)}–${nccEsc(sl.until)}">${sl.turnover ? "🧹 " : ""}${nccEsc(sl.from.slice(0, 2))}h ${nccEsc(sl.label)}</div>`;
      }).join("");
      weeks += `<div class="week"><div class="bg">${bg}</div><div class="fg">${nums}${bands}${slotHtml}</div></div>`;
    }
    const occ = this._occupancy(r);
    const occHtml = this._config.show_occupancy ? `<div class="occ"><strong>${t.occupancy}</strong>${occ.map((o) => `<span><span class="dot" style="background:${nccEsc(o.cfg.color)}"></span>${nccEsc(o.cfg.name || o.cfg.entity)}<span class="meter"><i style="width:${o.pct}%;background:${nccEsc(o.cfg.color)}"></i></span>${o.pct} % (${o.n}/${r.dim} ${t.nights})</span>`).join("")}</div>` : "";
    const legend = this._config.show_legend && (this._config.entities.length > 1 || this._slots.length) ? `<div class="legend">${this._config.entities.length > 1 ? this._config.entities.map((e) => `<span><span class="dot" style="background:${nccEsc(e.color)}"></span>${nccEsc(e.name || e.entity)}</span>`).join("") : ""}${this._slots.some((x) => !x.turnover && !x.cleaner) ? `<span><span class="dot" style="background:repeating-linear-gradient(45deg,#546e7a,#546e7a 3px,#78909c 3px,#78909c 6px)"></span>${t.profiles}</span>` : ""}${this._slots.some((x) => x.cleaner) ? `<span><span class="dot" style="background:repeating-linear-gradient(45deg,#ef6c00,#ef6c00 3px,#fb8c00 3px,#fb8c00 6px)"></span>${t.cleaner}</span>` : ""}${this._slots.some((x) => x.turnover) ? `<span><span class="dot" style="background:repeating-linear-gradient(45deg,#00897b,#00897b 3px,#26a69a 3px,#26a69a 6px)"></span>${t.turnover}</span>` : ""}</div>` : "";
    this.shadowRoot.innerHTML = `${style}<ha-card>
      <div class="hd"><h2>${nccEsc(this._config.title ?? t.title)} · ${nccEsc(monthLabel)}</h2>
        <button class="nav" data-nav="-1" title="${t.prev}">‹</button><button class="nav" data-nav="0">${t.today}</button><button class="nav" data-nav="1" title="${t.next}">›</button></div>
      <div class="dows">${dows.map((d) => `<div>${nccEsc(d)}</div>`).join("")}</div>${weeks}${occHtml}${legend}${this._detail(t)}
      ${this._error ? `<div class="err">${nccEsc(this._error)}</div>` : ""}</ha-card>`;
    this.shadowRoot.querySelectorAll("[data-nav]").forEach((b) => b.addEventListener("click", () => { const n = Number(b.dataset.nav); n === 0 ? this._today() : this._nav(n); }));
    this.shadowRoot.querySelectorAll(".band").forEach((b) => b.addEventListener("click", () => { this._sel = this._sel === b.dataset.id ? null : b.dataset.id; this._code = null; this._render(); }));
    const cb = this.shadowRoot.querySelector("[data-code]"); if (cb) cb.addEventListener("click", () => this._toggleCode(this._stays.find((s) => s.id === this._sel)));
    const x = this.shadowRoot.querySelector("[data-close]"); if (x) x.addEventListener("click", () => { this._sel = null; this._render(); });
  }
  _detail(t) {
    const st = this._stays.find((s) => s.id === this._sel); if (!st) return "";
    const cfg = this._config.entities[st.idx], info = st.info;
    const nights = Math.max(1, nccDiff(st.first, st.depart));
    const arrival = info ? info.start : st.allDay ? st.first : st.start;
    const departure = info ? info.end : st.allDay ? st.depart : st.end;
    const showing = this._code && this._code.id === st.id;
    const admin = this._hass?.user?.is_admin;
    return `<div class="detail"><h3><span><span class="dot" style="background:${nccEsc(st.color)}"></span>${nccEsc(cfg.name || cfg.entity)}</span><button class="nav" data-close title="${t.close}">✕</button></h3>
      <div class="row"><span>${t.planned_arrival}</span><span>${this._fmt(arrival, !!info || !st.allDay)}</span></div>
      <div class="row"><span>${t.real_arrival}</span><span>${info?.actual_arrival ? this._fmt(info.actual_arrival) : t.not_yet}</span></div>
      <div class="row"><span>${t.departure}</span><span>${this._fmt(departure, !!info || !st.allDay)}</span></div>
      <div class="row"><span>${t.nights}</span><span>${nights}</span></div>
      ${info ? `<div class="row"><span>${t.code_status}</span><span class="chip ${info.code_status === "active" ? "ok" : info.code_status === "pending" ? "warn" : ""}">${nccEsc(t.st[info.code_status] || info.code_status)}</span></div>
        <div class="row"><span>${t.code}</span><span class="code">${showing ? nccEsc(this._code.value) : "••••••"}</span></div>
        ${info.cleaner ? `<div class="row"><span>${t.cleaner}</span><span class="chip ${info.cleaner.state === "active" ? "ok" : ["blocked", "pending"].includes(info.cleaner.state) ? "warn" : ""}">${nccEsc(t.cst[info.cleaner.state] || info.cleaner.state)}</span></div>` : ""}
        ${admin && ["active", "planned", "pending"].includes(info.code_status) ? `<button class="sec" data-code>${showing ? t.hide_code : t.show_code}</button>` : ""}`
        : `<div class="muted">${t.unmanaged}</div>`}</div>`;
  }
}

class NukiAccesXaCalendarCardEditor extends HTMLElement {
  setConfig(config) { this._config = config; this._render(); }
  set hass(h) {
    this._hass = h;
    if (!this._overview && !this._asked) { this._asked = true; h.callWS({ type: "nuki_accesxa/overview" }).then((o) => { this._overview = o; this._render(); }).catch(() => {}); }
    if (this._form) this._form.hass = h;
  }
  _fire(cfg) { this._config = cfg; this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: cfg }, bubbles: true, composed: true })); }
  _ents() { return (this._config.entities || []).map((e, i) => typeof e === "string" ? { entity: e, color: NCC_COLORS[i % NCC_COLORS.length] } : e); }
  _render() {
    if (!this._config) return;
    const t = NCC_I18N[nccLang(this._hass, this._config)].ed;
    const props = (this._overview?.properties || []).map((p) => ({ value: p.id, label: p.name }));
    if (!this._form) {
      this._form = document.createElement("ha-form"); this.appendChild(this._form);
      this._rows = document.createElement("div"); this._rows.style.marginTop = "12px"; this.appendChild(this._rows);
      this._form.addEventListener("value-changed", (ev) => {
        const v = ev.detail.value; const old = this._ents();
        const entities = (v.entities || []).map((e, i) => old.find((o) => o.entity === e) || { entity: e, color: NCC_COLORS[i % NCC_COLORS.length] });
        const next = { ...this._config, property: v.property || undefined, mode: v.mode && v.mode !== "auto" ? v.mode : undefined, title: v.title || undefined, show_occupancy: v.show_occupancy, show_legend: v.show_legend, show_profiles: v.show_profiles, language: v.language || undefined, entities };
        Object.keys(next).forEach((k) => next[k] === undefined && delete next[k]); this._fire(next);
      });
    }
    this._form.hass = this._hass;
    this._form.computeLabel = (s) => t[s.name] || s.name;
    this._form.schema = [
      { name: "title", selector: { text: {} } },
      { name: "mode", selector: { select: { options: [{ value: "auto", label: t.mode_auto }, { value: "stays", label: t.mode_stays }, { value: "plan", label: t.mode_plan }], mode: "dropdown" } } },
      { name: "property", selector: { select: { options: [{ value: "", label: t.mode_auto }, ...props], mode: "dropdown" } } },
      { name: "entities", selector: { entity: { domain: "calendar", multiple: true } } },
      { type: "grid", name: "", schema: [{ name: "show_occupancy", selector: { boolean: {} } }, { name: "show_legend", selector: { boolean: {} } }, { name: "show_profiles", selector: { boolean: {} } }] },
      { name: "language", selector: { select: { options: [{ value: "", label: t.auto }, { value: "fr", label: "Français" }, { value: "en", label: "English" }, { value: "de", label: "Deutsch" }, { value: "it", label: "Italiano" }, { value: "nl", label: "Nederlands" }], mode: "dropdown" } } },
    ];
    this._form.data = { show_occupancy: true, show_legend: true, show_profiles: true, language: "", mode: "auto", property: "", ...this._config, entities: this._ents().map((e) => e.entity) };
    this._rows.innerHTML = this._ents().map((e, i) => `<div style="display:flex;gap:8px;align-items:center;margin:6px 0">
      <span style="flex:0 0 38%;overflow:hidden;text-overflow:ellipsis;font-size:.85rem">${nccEsc(e.entity)}</span>
      <input data-i="${i}" data-f="name" placeholder="${nccEsc(t.name)}" value="${nccEsc(e.name || "")}" style="flex:1;min-width:0">
      <input data-i="${i}" data-f="color" type="color" value="${nccEsc(/^#[0-9a-f]{6}$/i.test(e.color || "") ? e.color : "#2196f3")}" title="${nccEsc(t.color)}">
      <input data-i="${i}" data-f="property_id" placeholder="${nccEsc(t.property_id)}" value="${nccEsc(e.property_id || "")}" style="flex:1;min-width:0"></div>`).join("");
    this._rows.querySelectorAll("input").forEach((inp) => inp.addEventListener("change", () => {
      const ents = this._ents().map((x) => ({ ...x })); const e = ents[Number(inp.dataset.i)];
      if (inp.value) e[inp.dataset.f] = inp.value; else delete e[inp.dataset.f];
      this._fire({ ...this._config, entities: ents });
    }));
  }
}

customElements.get("nuki-accesxa-calendar-card") || customElements.define("nuki-accesxa-calendar-card", NukiAccesXaCalendarCard);
customElements.get("nuki-accesxa-calendar-card-editor") || customElements.define("nuki-accesxa-calendar-card-editor", NukiAccesXaCalendarCardEditor);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "nuki-accesxa-calendar-card")) {
  window.customCards.push({ type: "nuki-accesxa-calendar-card", name: "Nuki Accès XA — Calendar / Calendrier", preview: true, documentationURL: "https://github.com/XAV59213/nuki_accesxa",
    description: "Rentals: monthly view of stays. Primary home: access plan (month and week) of the attached profiles. / Locations : vue mensuelle des séjours. Maison principale : planning des accès (mois et semaine) des profils rattachés." });
}
console.info(`%c NUKI-ACCESXA-CALENDAR-CARD %c ${NCC_VERSION} `, "color:#fff;background:#ff7043;font-weight:700", "color:#ff7043;background:#fff");
