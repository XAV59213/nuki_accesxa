/* Nuki Accès XA — bibliothèque carte partagée (carte principale + carte « map »).
 * Leaflet est chargé à la demande depuis unpkg (SRI vérifié) uniquement quand une carte est affichée ;
 * les tuiles viennent d'OpenStreetMap. Sans réseau ou si le chargement échoue : liste de coordonnées + liens.
 * Aucune donnée n'est envoyée à ces services en dehors des tuiles de la zone affichée. */
(() => {
  if (window.NukiAccesXaMap) return;
  const LEAFLET = {
    js: "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js", jsSri: "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=",
    css: "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css", cssSri: "sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=",
  };
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const I18N = {
    fr: { map: "Carte", no_location: "Aucun emplacement configuré", google: "Google Maps", waze: "Waze", apple: "Apple Plans", offline: "Carte indisponible : coordonnées et liens ci-dessous", people: "Famille", property: "Logement" },
    en: { map: "Map", no_location: "No location configured", google: "Google Maps", waze: "Waze", apple: "Apple Maps", offline: "Map unavailable: coordinates and links below", people: "Family", property: "Property" },
    de: { map: "Karte", no_location: "Kein Standort eingerichtet", google: "Google Maps", waze: "Waze", apple: "Apple Karten", offline: "Karte nicht verfügbar: Koordinaten und Links unten", people: "Familie", property: "Unterkunft" },
    it: { map: "Mappa", no_location: "Nessuna posizione configurata", google: "Google Maps", waze: "Waze", apple: "Apple Maps", offline: "Mappa non disponibile: coordinate e link qui sotto", people: "Famiglia", property: "Alloggio" },
    nl: { map: "Kaart", no_location: "Geen locatie geconfigureerd", google: "Google Maps", waze: "Waze", apple: "Apple Kaarten", offline: "Kaart niet beschikbaar: coördinaten en links hieronder", people: "Familie", property: "Accommodatie" },
  };
  let loading = null;
  function ensureLeaflet() {
    if (window.L && window.L.map) return Promise.resolve(window.L);
    if (loading) return loading;
    loading = new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = LEAFLET.js; s.integrity = LEAFLET.jsSri; s.crossOrigin = "anonymous";
      s.onload = () => (window.L ? resolve(window.L) : reject(new Error("leaflet")));
      s.onerror = () => { loading = null; reject(new Error("leaflet")); };
      document.head.appendChild(s);
    });
    return loading;
  }
  const lang = (hass, cfg) => {
    const l = (cfg && cfg.language) || (hass && (hass.locale?.language || hass.language)) || "en";
    const s = String(l).toLowerCase().slice(0, 2);
    return s === "fr" || s === "de" || s === "it" || s === "nl" ? s : "en";
  };
  /* Points : logements (coordonnées configurées) + personnes liées (positions de hass.states). */
  function points(overview, hass, opts = {}) {
    const out = [];
    const ids = opts.properties && opts.properties.length ? opts.properties : null;
    for (const p of (overview?.properties || [])) {
      if (ids && !ids.includes(p.id)) continue;
      const loc = p.location || {};
      if (loc.latitude != null && loc.longitude != null) {
        out.push({ kind: "property", id: p.id, name: p.name, lat: loc.latitude, lon: loc.longitude, address: loc.address, links: loc.links || {} });
      }
      if (opts.show_persons !== false) {
        for (const ent of (p.persons || [])) {
          const st = hass?.states?.[ent]; const a = st?.attributes || {};
          if (a.latitude != null && a.longitude != null) {
            out.push({ kind: "person", id: ent, name: a.friendly_name || ent, lat: a.latitude, lon: a.longitude, state: st.state });
          }
        }
      }
    }
    return out;
  }
  function linksHtml(links, t) {
    if (!links || !links.google_maps) return "";
    return `<span class="mlinks"><a href="${esc(links.google_maps)}" target="_blank" rel="noopener">${t.google}</a> · <a href="${esc(links.waze)}" target="_blank" rel="noopener">${t.waze}</a> · <a href="${esc(links.apple_maps)}" target="_blank" rel="noopener">${t.apple}</a></span>`;
  }
  function listHtml(pts, t, showLinks = true) {
    if (!pts.length) return `<div class="muted">${t.no_location}</div>`;
    return `<ul class="mlist">${pts.map((p) => `<li><b>${esc(p.name)}</b> <span class="muted">${p.lat.toFixed(4)}, ${p.lon.toFixed(4)}${p.address ? ` · ${esc(p.address)}` : ""}</span>${showLinks && p.kind === "property" ? ` ${linksHtml(p.links, t)}` : ""}</li>`).join("")}</ul>`;
  }
  const CSS = `
    .mapwrap{position:relative;border-radius:12px;overflow:hidden;background:var(--secondary-background-color)}
    .mapbox{width:100%}
    .mapbox.dark .leaflet-tile-pane{filter:invert(1) hue-rotate(180deg) brightness(.95) contrast(.9)}
    .mlist{list-style:none;margin:6px 0 0;padding:0;font-size:.85rem}
    .mlist li{padding:3px 0}
    .mlinks a{color:var(--primary-color)}
    .mk{display:flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);background:var(--primary-color,#03a9f4);border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.4)}
    .mk>span{transform:rotate(45deg);font-size:15px;line-height:1}
    .mk.person{background:#7e57c2;border-radius:50%;transform:none}
    .mk.person>span{transform:none}
    .leaflet-container a{color:#0078a8}`;
  /* Monte la carte dans `host` (élément du shadow DOM). Retourne { destroy }. */
  async function mount(host, pts, { zoom = 15, height = 260, dark = false, t = I18N.en } = {}) {
    host.innerHTML = `<link rel="stylesheet" href="${LEAFLET.css}" integrity="${LEAFLET.cssSri}" crossorigin="anonymous"><div class="mapwrap"><div class="mapbox ${dark ? "dark" : ""}" style="height:${Number(height) || 260}px"></div></div>`;
    let L;
    try { L = await ensureLeaflet(); } catch (e) { host.innerHTML = `<div class="muted">${t.offline}</div>${listHtml(pts, t)}`; return { destroy() {} }; }
    const el = host.querySelector(".mapbox");
    if (!el.isConnected) return { destroy() {} };
    const map = L.map(el, { zoomControl: true, attributionControl: true, scrollWheelZoom: false });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>' }).addTo(map);
    const bounds = [];
    for (const p of pts) {
      const icon = L.divIcon({ className: "", html: `<div class="mk ${p.kind}"><span>${p.kind === "person" ? "👤" : "🏠"}</span></div>`, iconSize: [30, 30], iconAnchor: p.kind === "person" ? [15, 15] : [15, 30] });
      const popup = `<b>${esc(p.name)}</b>${p.address ? `<br>${esc(p.address)}` : ""}${p.kind === "property" ? `<br>${linksHtml(p.links, t)}` : ""}`;
      L.marker([p.lat, p.lon], { icon, title: p.name }).addTo(map).bindPopup(popup);
      bounds.push([p.lat, p.lon]);
    }
    if (bounds.length > 1) map.fitBounds(bounds, { padding: [30, 30], maxZoom: Number(zoom) || 15 });
    else if (bounds.length === 1) map.setView(bounds[0], Number(zoom) || 15);
    setTimeout(() => map.invalidateSize(), 200);
    return { destroy() { map.remove(); } };
  }
  window.NukiAccesXaMap = { ensureLeaflet, points, mount, listHtml, linksHtml, css: CSS, i18n: I18N, lang, esc, version: "0.14.3" };
})();
