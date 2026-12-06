// Charge chaque carte dans un bac à sable (sans navigateur) et imprime ses dictionnaires i18n en JSON.
const fs = require("fs"), vm = require("vm"), path = require("path");
const dir = process.argv[2];
const names = { "nuki-accesxa-card.js": "NAC_I18N", "nuki-accesxa-calendar-card.js": "NCC_I18N", "nuki-accesxa-history-card.js": "NAH_I18N", "nuki-accesxa-overview-card.js": "NOC_I18N", "nuki-accesxa-map-card.js": "NAM_ED" };
const out = {};
for (const [file, name] of Object.entries(names)) {
  const ctx = { window: { customCards: [] }, console: { info() {}, warn() {}, log() {} }, HTMLElement: class {}, customElements: { define() {}, get() {} }, document: { createElement: () => ({}), head: { appendChild() {} } }, localStorage: {}, navigator: {}, setTimeout, clearTimeout };
  ctx.window.window = ctx.window; vm.createContext(ctx);
  out[file] = vm.runInContext(fs.readFileSync(path.join(dir, file), "utf8") + `\n;(${name})`, ctx);
  if (file === "nuki-accesxa-card.js" || file === "nuki-accesxa-map-card.js") {
    try { const lib = new vm.Script(fs.readFileSync(path.join(dir, "nuki-accesxa-map-lib.js"), "utf8")); lib.runInContext(ctx); out["map-lib"] = ctx.window.NukiAccesXaMap && ctx.window.NukiAccesXaMap.i18n; } catch (e) { out["map-lib"] = { error: String(e) }; }
  }
  out["customCards:" + file] = ctx.window.customCards;
}
process.stdout.write(JSON.stringify(out));
