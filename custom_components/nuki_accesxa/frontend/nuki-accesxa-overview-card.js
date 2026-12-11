/* Nuki Accès XA — carte « Vue d'ensemble » : tous les logements d'un coup d'œil + page Statut.
 * JS pur, thèmes clair/sombre via les variables CSS de Home Assistant (couleur d'accent configurable).
 * Aucun code Keypad, aucun nom de voyageur : dates, occupation, serrures, compteurs de codes, état de la synchronisation. */
const NOC_VERSION = "0.14.2";
const NOC_I18N = {
  fr: {
    title: "Nuki Accès XA", loading: "Chargement…", error: "Erreur", no_property: "Aucun logement configuré.",
    tab_homes: "Logements", tab_status: "Statut",
    care: { vac: "Vacances", vac_to: "jusqu'au {d}", late: "{n} pas encore rentré(s)", home_all: "Enfants rentrés", expected: "{n} attendu(s)", autolock: "Verrouillage auto", autolock_on: "activé", autolock_off: "désactivé", temp: "{n} code(s) temporaire(s)", night: "Mode nuit", night_on: "activé", photo: "Photos", photo_days: "{n} j", bat: "Batterie ≈ {n} j", bat_keypad: "Keypad : batterie critique" },
    hh: { home: "À la maison", nobody: "Personne", unknown: "Inconnu", last_open: "Dernière ouverture", never: "jamais", missed: "visite non constatée", family: "Famille", carers: "Soignants", friends: "Amis", services: "Services", other: "Autres", n: "{n} personne(s)", badge_primary: "Maison principale", badge_rental: "Location", sec_primary: "Maison principale", sec_rental: "Locations" },
    occupied: "Occupé", free: "Libre", primary: "Maison principale", until: "jusqu'au", nights: "nuit(s)",
    arrival: "Prochaine arrivée", departure: "Départ", none: "—", in_days: "dans {n} j", today: "aujourd'hui", tomorrow: "demain",
    cleaning: "Ménage", no_cleaning: "Aucun ménage prévu", timeline: "{n} prochains jours", slot: "créneau(x)",
    profiles_active: "Accès actifs", codes: "Codes Keypad", limit: "limite", battery: "Batterie", door: "Porte", lock_state: "Serrure",
    offline: "Hors ligne", critical: "critique", real_arrival: "Arrivée détectée",
    ls: { uncalibrated: "Non calibrée", locked: "Verrouillée", unlocking: "Déverrouillage…", unlocked: "Déverrouillée", locking: "Verrouillage…", unlatched: "Porte ouverte", unlocked_lock_n_go: "Déverrouillée (lock'n'go)", unlatching: "Ouverture…", online: "En ligne", ring_to_open_active: "Ring to Open actif", open: "Ouvert", opening: "Ouverture…", untrained: "Non appris", boot_run: "Démarrage", error_wrong_code: "Code erroné", error_wrong_fingerprint: "Empreinte erronée", motor_blocked: "Moteur bloqué", undefined: "Indéfini", unknown: "Inconnu" },
    ds: { closed: "Fermée", opened: "Ouverte", unavailable: "Pas de capteur", deactivated: "Désactivé", unknown: "Inconnu", calibrating: "Calibrage", uncalibrated: "Non calibré", removed: "Retiré" },
    st: {
      health: "État général", ok: "Tout va bien", warning: "À surveiller", error: "Problème", stale: "Données anciennes",
      last_sync: "Dernière synchronisation", locks_sync: "Serrures", interval: "Intervalle", every: "toutes les {n} min", ago: "il y a {n}", never: "jamais",
      api: "API Nuki Web", per_min: "par minute", per_hour: "par heure", last_status: "Dernière réponse", rate_limited: "refus (429)",
      codes: "Codes Keypad", soft: "limite logicielle", webhook: "Webhooks", wh: { registered: "Actif", pending: "En attente", failed: "Échec", disabled: "Désactivé", unregistered: "Non enregistré" }, wh_events: "événement(s) reçu(s)",
      pending: "Rotations en cours", pending_none: "aucune", errors: "Erreurs de synchronisation", errors_none: "Aucune erreur",
      kind: { rate_limited: "Limite de requêtes Nuki atteinte", calendar: "Calendrier injoignable ou illisible", api_error: "Erreur de l'API Nuki" }, issues: "Réparations en attente", issues_none: "Aucune réparation en attente",
      issue: { calendar_unreachable: "Calendrier injoignable", no_keypad: "Keypad non appairé", mass_delete_blocked: "Suppression de masse bloquée", code_limit: "Limite de codes atteinte", code_limit_near: "Limite de codes proche", invalid_code: "Tentatives de code refusées", unmanaged_auth_created: "Nouvelle autorisation extérieure", door_left_open: "Porte restée ouverte", door_locked_open: "Porte ouverte, serrure verrouillée", webhook_not_authorized: "Webhook non autorisé" },
      sync_now: "Synchroniser maintenant", syncing: "Synchronisation…", admin_only: "Réservé aux administrateurs",
    },
    dr: { open_for: "Porte ouverte depuis {n} min", left: "Porte restée ouverte", closed: "Porte fermée", ack: "Pris en compte", snooze: "Reporter {n} min", acked: "pris en compte", snoozed: "reporté", strong: "Alerte renforcée", reminders: "{n} rappel(s)", last: "Dernière ouverture", never: "jamais", reasons: { night: "mode nuit", away: "tout le monde est parti", vacation: "mode vacances", vacant: "location vide" } },
    cl: { title: "Code ménage", next: "Prochain ménage", none: "Aucun ménage prévu", from: "du", to: "au", guard: "Écritures Nuki : {u}/{l} par heure", st: { waiting: "en attente du départ", pending: "à créer", scheduled: "planifié", active: "actif", ended: "terminé", blocked: "bloqué (limite)", skipped: "ignoré", too_short: "créneau trop court", overlap: "séjour qui se chevauche" } },
    ed: { title: "Titre", view: "Vue", homes: "Logements", status: "Statut", days: "Fenêtre de la frise", d7: "7 jours", d14: "14 jours", show_tabs: "Afficher les onglets", show_locks: "Afficher les serrures", accent: "Couleur d'accent", language: "Langue", auto: "Automatique" },
  },
  en: {
    title: "Nuki Accès XA", loading: "Loading…", error: "Error", no_property: "No property configured.",
    tab_homes: "Properties", tab_status: "Status",
    care: { vac: "Vacation", vac_to: "until {d}", late: "{n} not home yet", home_all: "Children home", expected: "{n} expected", autolock: "Auto-lock", autolock_on: "on", autolock_off: "off", temp: "{n} temporary code(s)", night: "Night mode", night_on: "on", photo: "Photos", photo_days: "{n} d", bat: "Battery ≈ {n} d", bat_keypad: "Keypad: battery critical" },
    hh: { home: "At home", nobody: "Nobody", unknown: "Unknown", last_open: "Last opening", never: "never", missed: "visit not seen", family: "Family", carers: "Carers", friends: "Friends", services: "Services", other: "Other", n: "{n} people", badge_primary: "Primary home", badge_rental: "Rental", sec_primary: "Primary home", sec_rental: "Rentals" },
    occupied: "Occupied", free: "Vacant", primary: "Primary home", until: "until", nights: "night(s)",
    arrival: "Next arrival", departure: "Departure", none: "—", in_days: "in {n} d", today: "today", tomorrow: "tomorrow",
    cleaning: "Cleaning", no_cleaning: "No cleaning planned", timeline: "Next {n} days", slot: "slot(s)",
    profiles_active: "Active access", codes: "Keypad codes", limit: "limit", battery: "Battery", door: "Door", lock_state: "Lock",
    offline: "Offline", critical: "critical", real_arrival: "Arrival detected",
    ls: { uncalibrated: "Not calibrated", locked: "Locked", unlocking: "Unlocking…", unlocked: "Unlocked", locking: "Locking…", unlatched: "Door open", unlocked_lock_n_go: "Unlocked (lock'n'go)", unlatching: "Unlatching…", online: "Online", ring_to_open_active: "Ring to Open active", open: "Open", opening: "Opening…", untrained: "Untrained", boot_run: "Booting", error_wrong_code: "Wrong code", error_wrong_fingerprint: "Wrong fingerprint", motor_blocked: "Motor blocked", undefined: "Undefined", unknown: "Unknown" },
    ds: { closed: "Closed", opened: "Open", unavailable: "No sensor", deactivated: "Deactivated", unknown: "Unknown", calibrating: "Calibrating", uncalibrated: "Not calibrated", removed: "Removed" },
    st: {
      health: "Overall state", ok: "All good", warning: "Needs attention", error: "Problem", stale: "Stale data",
      last_sync: "Last synchronisation", locks_sync: "Locks", interval: "Interval", every: "every {n} min", ago: "{n} ago", never: "never",
      api: "Nuki Web API", per_min: "per minute", per_hour: "per hour", last_status: "Last response", rate_limited: "refusals (429)",
      codes: "Keypad codes", soft: "soft limit", webhook: "Webhooks", wh: { registered: "Active", pending: "Pending", failed: "Failed", disabled: "Disabled", unregistered: "Not registered" }, wh_events: "event(s) received",
      pending: "Rotations in progress", pending_none: "none", errors: "Synchronisation errors", errors_none: "No errors",
      kind: { rate_limited: "Nuki request limit reached", calendar: "Calendar unreachable or unreadable", api_error: "Nuki API error" }, issues: "Pending repairs", issues_none: "No pending repair",
      issue: { calendar_unreachable: "Calendar unreachable", no_keypad: "Keypad not paired", mass_delete_blocked: "Mass deletion blocked", code_limit: "Code limit reached", code_limit_near: "Code limit close", invalid_code: "Refused code attempts", unmanaged_auth_created: "New outside authorization", door_left_open: "Door left open", door_locked_open: "Door open while locked", webhook_not_authorized: "Webhook not authorized" },
      sync_now: "Synchronise now", syncing: "Synchronising…", admin_only: "Administrators only",
    },
    dr: { open_for: "Door open for {n} min", left: "Door left open", closed: "Door closed", ack: "Got it", snooze: "Snooze {n} min", acked: "acknowledged", snoozed: "snoozed", strong: "Stronger alert", reminders: "{n} reminder(s)", last: "Last opening", never: "never", reasons: { night: "night mode", away: "everyone is away", vacation: "vacation mode", vacant: "vacant rental" } },
    cl: { title: "Cleaning code", next: "Next cleaning", none: "No cleaning planned", from: "from", to: "to", guard: "Nuki writes: {u}/{l} per hour", st: { waiting: "waiting for departure", pending: "to create", scheduled: "scheduled", active: "active", ended: "ended", blocked: "blocked (limit)", skipped: "skipped", too_short: "slot too short", overlap: "overlapping stay" } },
    ed: { title: "Title", view: "View", homes: "Properties", status: "Status", days: "Timeline window", d7: "7 days", d14: "14 days", show_tabs: "Show tabs", show_locks: "Show locks", accent: "Accent colour", language: "Language", auto: "Automatic" },
  },
  de: {
    title: "Nuki Accès XA",
    loading: "Wird geladen …",
    error: "Fehler",
    no_property: "Keine Unterkunft eingerichtet.",
    tab_homes: "Unterkünfte",
    tab_status: "Status",
    care: { vac: "Urlaub", vac_to: "bis {d}", late: "{n} noch nicht zu Hause", home_all: "Kinder zu Hause", expected: "{n} erwartet", autolock: "Auto-Verriegelung", autolock_on: "an", autolock_off: "aus", temp: "{n} temporäre(r) Code(s)", night: "Nachtmodus", night_on: "an", photo: "Fotos", photo_days: "{n} T", bat: "Batterie ≈ {n} T", bat_keypad: "Keypad: Batterie kritisch" },
    hh: { home: "Zu Hause", nobody: "Niemand", unknown: "Unbekannt", last_open: "Letztes Öffnen", never: "nie", missed: "Besuch nicht festgestellt", family: "Familie", carers: "Pflegekräfte", friends: "Freunde", services: "Dienste", other: "Sonstige", n: "{n} Personen", badge_primary: "Hauptwohnsitz", badge_rental: "Vermietung", sec_primary: "Hauptwohnsitz", sec_rental: "Vermietungen" },
    occupied: "Belegt",
    free: "Frei",
    primary: "Hauptwohnsitz",
    until: "bis",
    nights: "Nacht/Nächte",
    arrival: "Nächste Anreise",
    departure: "Abreise",
    none: "—",
    in_days: "in {n} T",
    today: "heute",
    tomorrow: "morgen",
    cleaning: "Reinigung",
    no_cleaning: "Keine Reinigung geplant",
    timeline: "Nächste {n} Tage",
    slot: "Zeitfenster",
    profiles_active: "Aktive Zugänge",
    codes: "Keypad-Codes",
    limit: "Limit",
    battery: "Batterie",
    door: "Tür",
    lock_state: "Schloss",
    offline: "Offline",
    critical: "kritisch",
    real_arrival: "Anreise erkannt",
    ls: { uncalibrated: "Nicht kalibriert", locked: "Verriegelt", unlocking: "Wird entriegelt …", unlocked: "Entriegelt", locking: "Wird verriegelt …", unlatched: "Tür offen", unlocked_lock_n_go: "Entriegelt (Lock ’n’ Go)", unlatching: "Falle wird zurückgezogen …", online: "Online", ring_to_open_active: "Ring to Open aktiv", open: "Offen", opening: "Wird geöffnet …", untrained: "Nicht angelernt", boot_run: "Startet", error_wrong_code: "Falscher Code", error_wrong_fingerprint: "Falscher Fingerabdruck", motor_blocked: "Motor blockiert", undefined: "Undefiniert", unknown: "Unbekannt" },
    ds: { closed: "Geschlossen", opened: "Offen", unavailable: "Kein Sensor", deactivated: "Deaktiviert", unknown: "Unbekannt", calibrating: "Wird kalibriert", uncalibrated: "Nicht kalibriert", removed: "Entfernt" },
    st: {
      health: "Gesamtzustand",
      ok: "Alles in Ordnung",
      warning: "Erfordert Aufmerksamkeit",
      error: "Problem",
      stale: "Veraltete Daten",
      last_sync: "Letzte Synchronisierung",
      locks_sync: "Schlösser",
      interval: "Intervall",
      every: "alle {n} Min.",
      ago: "vor {n}",
      never: "nie",
      api: "Nuki-Web-API",
      per_min: "pro Minute",
      per_hour: "pro Stunde",
      last_status: "Letzte Antwort",
      rate_limited: "Ablehnungen (429)",
      codes: "Keypad-Codes",
      soft: "weiche Grenze",
      webhook: "Webhooks",
      wh: { registered: "Aktiv", pending: "Ausstehend", failed: "Fehlgeschlagen", disabled: "Deaktiviert", unregistered: "Nicht registriert" },
      wh_events: "Ereignis(se) empfangen",
      pending: "Laufende Rotationen",
      pending_none: "keine",
      errors: "Synchronisierungsfehler",
      errors_none: "Keine Fehler",
      kind: { rate_limited: "Anfragelimit von Nuki erreicht", calendar: "Kalender nicht erreichbar oder nicht lesbar", api_error: "Nuki-API-Fehler" },
      issues: "Ausstehende Reparaturen",
      issues_none: "Keine ausstehende Reparatur",
      issue: { calendar_unreachable: "Kalender nicht erreichbar", no_keypad: "Keypad nicht gekoppelt", mass_delete_blocked: "Massenlöschung blockiert", code_limit: "Codelimit erreicht", code_limit_near: "Codelimit nahe", invalid_code: "Abgelehnte Code-Eingaben", unmanaged_auth_created: "Neue externe Berechtigung", door_left_open: "Tür offen gelassen", door_locked_open: "Tür offen bei verriegeltem Schloss", webhook_not_authorized: "Webhook nicht autorisiert" },
      sync_now: "Jetzt synchronisieren",
      syncing: "Wird synchronisiert …",
      admin_only: "Nur Administratoren"
    },
    dr: {
      open_for: "Tür seit {n} Min. offen",
      left: "Tür offen gelassen",
      closed: "Tür geschlossen",
      ack: "Verstanden",
      snooze: "{n} Min. später erinnern",
      acked: "bestätigt",
      snoozed: "zurückgestellt",
      strong: "Stärkerer Alarm",
      reminders: "{n} Erinnerung(en)",
      last: "Letztes Öffnen",
      never: "nie",
      reasons: { night: "Nachtmodus", away: "alle sind abwesend", vacation: "Urlaubsmodus", vacant: "leere Vermietung" }
    },
    cl: {
      title: "Reinigungscode",
      next: "Nächste Reinigung",
      none: "Keine Reinigung geplant",
      from: "von",
      to: "bis",
      guard: "Nuki-Schreibzugriffe: {u}/{l} pro Stunde",
      st: { waiting: "wartet auf die Abreise", pending: "zu erstellen", scheduled: "geplant", active: "aktiv", ended: "beendet", blocked: "blockiert (Limit)", skipped: "übersprungen", too_short: "Zeitfenster zu kurz", overlap: "überlappender Aufenthalt" }
    },
    ed: { title: "Titel", view: "Ansicht", homes: "Unterkünfte", status: "Status", days: "Zeitfenster der Zeitleiste", d7: "7 Tage", d14: "14 Tage", show_tabs: "Reiter anzeigen", show_locks: "Schlösser anzeigen", accent: "Akzentfarbe", language: "Sprache", auto: "Automatisch" }
  },
  it: {
    title: "Nuki Accès XA",
    loading: "Caricamento…",
    error: "Errore",
    no_property: "Nessun alloggio configurato.",
    tab_homes: "Alloggi",
    tab_status: "Stato",
    care: { vac: "Vacanza", vac_to: "fino al {d}", late: "{n} non ancora a casa", home_all: "Bambini a casa", expected: "{n} previsti", autolock: "Blocco automatico", autolock_on: "attivo", autolock_off: "disattivato", temp: "{n} codice/i temporaneo/i", night: "Modalità notte", night_on: "attivo", photo: "Foto", photo_days: "{n} g", bat: "Batteria ≈ {n} g", bat_keypad: "Keypad: batteria critica" },
    hh: { home: "In casa", nobody: "Nessuno", unknown: "Sconosciuto", last_open: "Ultima apertura", never: "mai", missed: "visita non rilevata", family: "Famiglia", carers: "Assistenti", friends: "Amici", services: "Servizi", other: "Altri", n: "{n} persone", badge_primary: "Residenza principale", badge_rental: "Affitto", sec_primary: "Residenza principale", sec_rental: "Affitti" },
    occupied: "Occupato",
    free: "Libero",
    primary: "Residenza principale",
    until: "fino al",
    nights: "notte/i",
    arrival: "Prossimo arrivo",
    departure: "Partenza",
    none: "—",
    in_days: "tra {n} g",
    today: "oggi",
    tomorrow: "domani",
    cleaning: "Pulizia",
    no_cleaning: "Nessuna pulizia pianificata",
    timeline: "Prossimi {n} giorni",
    slot: "fascia/e",
    profiles_active: "Accessi attivi",
    codes: "Codici Keypad",
    limit: "limite",
    battery: "Batteria",
    door: "Porta",
    lock_state: "Serratura",
    offline: "Offline",
    critical: "critico",
    real_arrival: "Arrivo rilevato",
    ls: { uncalibrated: "Non calibrata", locked: "Bloccata", unlocking: "Sblocco in corso…", unlocked: "Sbloccata", locking: "Blocco in corso…", unlatched: "Porta aperta", unlocked_lock_n_go: "Sbloccata (lock'n'go)", unlatching: "Ritiro dello scrocco in corso…", online: "Online", ring_to_open_active: "Ring to Open attivo", open: "Aperta", opening: "Apertura in corso…", untrained: "Non addestrata", boot_run: "Avvio", error_wrong_code: "Codice errato", error_wrong_fingerprint: "Impronta digitale errata", motor_blocked: "Motore bloccato", undefined: "Non definito", unknown: "Sconosciuto" },
    ds: { closed: "Chiusa", opened: "Aperta", unavailable: "Nessun sensore", deactivated: "Disattivato", unknown: "Sconosciuto", calibrating: "Calibrazione in corso", uncalibrated: "Non calibrata", removed: "Rimosso" },
    st: {
      health: "Stato generale",
      ok: "Tutto a posto",
      warning: "Richiede attenzione",
      error: "Problema",
      stale: "Dati obsoleti",
      last_sync: "Ultima sincronizzazione",
      locks_sync: "Serrature",
      interval: "Intervallo",
      every: "ogni {n} min",
      ago: "{n} fa",
      never: "mai",
      api: "API Web di Nuki",
      per_min: "al minuto",
      per_hour: "all'ora",
      last_status: "Ultima risposta",
      rate_limited: "rifiuti (429)",
      codes: "Codici Keypad",
      soft: "limite indicativo",
      webhook: "Webhook",
      wh: { registered: "Attivo", pending: "In attesa", failed: "Non riuscito", disabled: "Disattivato", unregistered: "Non registrato" },
      wh_events: "evento/i ricevuto/i",
      pending: "Rotazioni in corso",
      pending_none: "nessuna",
      errors: "Errori di sincronizzazione",
      errors_none: "Nessun errore",
      kind: { rate_limited: "Limite di richieste Nuki raggiunto", calendar: "Calendario non raggiungibile o illeggibile", api_error: "Errore dell'API Nuki" },
      issues: "Riparazioni in sospeso",
      issues_none: "Nessuna riparazione in sospeso",
      issue: { calendar_unreachable: "Calendario non raggiungibile", no_keypad: "Keypad non associato", mass_delete_blocked: "Eliminazione di massa bloccata", code_limit: "Limite di codici raggiunto", code_limit_near: "Limite di codici vicino", invalid_code: "Tentativi di codice rifiutati", unmanaged_auth_created: "Nuova autorizzazione esterna", door_left_open: "Porta lasciata aperta", door_locked_open: "Porta aperta con serratura bloccata", webhook_not_authorized: "Webhook non autorizzato" },
      sync_now: "Sincronizza ora",
      syncing: "Sincronizzazione in corso…",
      admin_only: "Solo amministratori"
    },
    dr: {
      open_for: "Porta aperta da {n} min",
      left: "Porta lasciata aperta",
      closed: "Porta chiusa",
      ack: "Ricevuto",
      snooze: "Posticipa {n} min",
      acked: "confermato",
      snoozed: "posticipato",
      strong: "Allarme più forte",
      reminders: "{n} promemoria",
      last: "Ultima apertura",
      never: "mai",
      reasons: { night: "modalità notte", away: "tutti sono fuori", vacation: "modalità vacanza", vacant: "affitto vuoto" }
    },
    cl: {
      title: "Codice di pulizia",
      next: "Prossima pulizia",
      none: "Nessuna pulizia pianificata",
      from: "dal",
      to: "al",
      guard: "Scritture Nuki: {u}/{l} all'ora",
      st: { waiting: "in attesa della partenza", pending: "da creare", scheduled: "pianificato", active: "attivo", ended: "terminato", blocked: "bloccato (limite)", skipped: "saltato", too_short: "fascia troppo breve", overlap: "soggiorno sovrapposto" }
    },
    ed: { title: "Titolo", view: "Vista", homes: "Alloggi", status: "Stato", days: "Finestra della cronologia", d7: "7 giorni", d14: "14 giorni", show_tabs: "Mostra le schede", show_locks: "Mostra le serrature", accent: "Colore di risalto", language: "Lingua", auto: "Automatico" }
  },
  nl: {
    title: "Nuki Accès XA",
    loading: "Laden…",
    error: "Fout",
    no_property: "Geen accommodatie geconfigureerd.",
    tab_homes: "Accommodaties",
    tab_status: "Status",
    care: { vac: "Vakantie", vac_to: "tot {d}", late: "{n} nog niet thuis", home_all: "Kinderen thuis", expected: "{n} verwacht", autolock: "Automatisch vergrendelen", autolock_on: "aan", autolock_off: "uit", temp: "{n} tijdelijke code(s)", night: "Nachtmodus", night_on: "aan", photo: "Foto's", photo_days: "{n} d", bat: "Batterij ≈ {n} d", bat_keypad: "Keypad: batterij kritiek" },
    hh: { home: "Thuis", nobody: "Niemand", unknown: "Onbekend", last_open: "Laatste opening", never: "nooit", missed: "bezoek niet gezien", family: "Familie", carers: "Zorgverleners", friends: "Vrienden", services: "Diensten", other: "Overig", n: "{n} personen", badge_primary: "Hoofdwoning", badge_rental: "Verhuur", sec_primary: "Hoofdwoning", sec_rental: "Verhuur" },
    occupied: "Bezet",
    free: "Vrij",
    primary: "Hoofdwoning",
    until: "tot",
    nights: "nacht(en)",
    arrival: "Volgende aankomst",
    departure: "Vertrek",
    none: "—",
    in_days: "over {n} d",
    today: "vandaag",
    tomorrow: "morgen",
    cleaning: "Schoonmaak",
    no_cleaning: "Geen schoonmaak gepland",
    timeline: "Volgende {n} dagen",
    slot: "tijdvak(ken)",
    profiles_active: "Actieve toegang",
    codes: "Keypad-codes",
    limit: "limiet",
    battery: "Batterij",
    door: "Deur",
    lock_state: "Slot",
    offline: "Offline",
    critical: "kritiek",
    real_arrival: "Aankomst gedetecteerd",
    ls: { uncalibrated: "Niet gekalibreerd", locked: "Vergrendeld", unlocking: "Wordt ontgrendeld…", unlocked: "Ontgrendeld", locking: "Wordt vergrendeld…", unlatched: "Deur open", unlocked_lock_n_go: "Ontgrendeld (lock'n'go)", unlatching: "Dagschoot wordt ingetrokken…", online: "Online", ring_to_open_active: "Ring to Open actief", open: "Open", opening: "Wordt geopend…", untrained: "Niet getraind", boot_run: "Start op", error_wrong_code: "Verkeerde code", error_wrong_fingerprint: "Verkeerde vingerafdruk", motor_blocked: "Motor geblokkeerd", undefined: "Ongedefinieerd", unknown: "Onbekend" },
    ds: { closed: "Dicht", opened: "Open", unavailable: "Geen sensor", deactivated: "Gedeactiveerd", unknown: "Onbekend", calibrating: "Wordt gekalibreerd", uncalibrated: "Niet gekalibreerd", removed: "Verwijderd" },
    st: {
      health: "Algemene status",
      ok: "Alles in orde",
      warning: "Vraagt aandacht",
      error: "Probleem",
      stale: "Verouderde gegevens",
      last_sync: "Laatste synchronisatie",
      locks_sync: "Sloten",
      interval: "Interval",
      every: "elke {n} min",
      ago: "{n} geleden",
      never: "nooit",
      api: "Nuki Web API",
      per_min: "per minuut",
      per_hour: "per uur",
      last_status: "Laatste antwoord",
      rate_limited: "weigeringen (429)",
      codes: "Keypad-codes",
      soft: "zachte limiet",
      webhook: "Webhooks",
      wh: { registered: "Actief", pending: "In afwachting", failed: "Mislukt", disabled: "Uitgeschakeld", unregistered: "Niet geregistreerd" },
      wh_events: "gebeurtenis(sen) ontvangen",
      pending: "Lopende rotaties",
      pending_none: "geen",
      errors: "Synchronisatiefouten",
      errors_none: "Geen fouten",
      kind: { rate_limited: "Verzoeklimiet van Nuki bereikt", calendar: "Kalender onbereikbaar of onleesbaar", api_error: "Nuki API-fout" },
      issues: "Openstaande herstellingen",
      issues_none: "Geen openstaande herstelling",
      issue: { calendar_unreachable: "Kalender onbereikbaar", no_keypad: "Keypad niet gekoppeld", mass_delete_blocked: "Massale verwijdering geblokkeerd", code_limit: "Codelimiet bereikt", code_limit_near: "Codelimiet dichtbij", invalid_code: "Geweigerde codepogingen", unmanaged_auth_created: "Nieuwe externe autorisatie", door_left_open: "Deur open gelaten", door_locked_open: "Deur open terwijl vergrendeld", webhook_not_authorized: "Webhook niet geautoriseerd" },
      sync_now: "Nu synchroniseren",
      syncing: "Synchroniseren…",
      admin_only: "Alleen beheerders"
    },
    dr: {
      open_for: "Deur al {n} min open",
      left: "Deur open gelaten",
      closed: "Deur gesloten",
      ack: "Begrepen",
      snooze: "Sluimeren {n} min",
      acked: "bevestigd",
      snoozed: "gesluimerd",
      strong: "Sterkere melding",
      reminders: "{n} herinnering(en)",
      last: "Laatste opening",
      never: "nooit",
      reasons: { night: "nachtmodus", away: "iedereen is weg", vacation: "vakantiemodus", vacant: "lege verhuur" }
    },
    cl: {
      title: "Schoonmaakcode",
      next: "Volgende schoonmaak",
      none: "Geen schoonmaak gepland",
      from: "van",
      to: "tot",
      guard: "Nuki-schrijfacties: {u}/{l} per uur",
      st: { waiting: "wacht op vertrek", pending: "aan te maken", scheduled: "gepland", active: "actief", ended: "beëindigd", blocked: "geblokkeerd (limiet)", skipped: "overgeslagen", too_short: "tijdvak te kort", overlap: "overlappend verblijf" }
    },
    ed: { title: "Titel", view: "Weergave", homes: "Accommodaties", status: "Status", days: "Tijdlijnvenster", d7: "7 dagen", d14: "14 dagen", show_tabs: "Tabbladen tonen", show_locks: "Sloten tonen", accent: "Accentkleur", language: "Taal", auto: "Automatisch" }
  },
};
const nocEsc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
function nocLang(hass, cfg) {
  const l = (cfg && cfg.language) || (hass && (hass.locale?.language || hass.language)) || "en";
  const s = String(l).toLowerCase().slice(0, 2);
  return s === "fr" || s === "de" || s === "it" || s === "nl" ? s : "en";
}
/* Dates : langue de l'interface Home Assistant (ex. « fr », « en-GB ») et préférence 12 h / 24 h ; textes fr / en (repli : en). */
const nocLocale = (hass, cfg) => (cfg && cfg.language) || (hass && (hass.locale?.language || hass.language)) || "en";
const nocDt = (hass, o) => { const tf = hass && hass.locale && hass.locale.time_format; return tf === "12" ? { ...o, hourCycle: "h12" } : tf === "24" ? { ...o, hourCycle: "h23" } : o; };
const nocDay = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
const nocAdd = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
const nocKey = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const nocFill = (s, o) => String(s || "").replace(/\{(\w+)\}/g, (_, k) => (o[k] ?? ""));
const NOC_LS_ICON = { locked: "mdi:lock", unlocked: "mdi:lock-open-variant", unlatched: "mdi:lock-open", unlocking: "mdi:lock-clock", locking: "mdi:lock-clock", unlatching: "mdi:lock-clock", unlocked_lock_n_go: "mdi:lock-open-variant", online: "mdi:doorbell", ring_to_open_active: "mdi:bell-ring", open: "mdi:door-open", opening: "mdi:door-open" };

class NukiAccesXaOverviewCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._ov = null; this._stays = []; this._slots = []; this._status = null; this._error = null;
    this._timer = null; this._lastFetch = 0; this._tab = null; this._syncing = false;
  }
  setConfig(config) {
    this._config = { view: "homes", days: 7, show_tabs: true, show_locks: true, ...config };
    this._tab = null;
    this._render();
  }
  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first || Date.now() - this._lastFetch > 30000) this._load();
  }
  connectedCallback() { this._timer = setInterval(() => this._load(), 60000); }
  disconnectedCallback() { clearInterval(this._timer); }
  getCardSize() { return 6; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }
  static getConfigElement() { return document.createElement("nuki-accesxa-overview-card-editor"); }
  static getStubConfig() { return { view: "homes", days: 7 }; }

  _days() { return Number(this._config?.days) === 14 ? 14 : 7; }
  async _load() {
    if (!this._hass || this._loading) return;
    this._loading = true;
    const start = nocDay(new Date()), end = nocAdd(start, this._days());
    const range = { start: start.toISOString(), end: end.toISOString() };
    try {
      const [ov, st] = await Promise.all([
        this._hass.callWS({ type: "nuki_accesxa/overview" }),
        this._hass.callWS({ type: "nuki_accesxa/stays", ...range }),
      ]);
      this._ov = ov; this._stays = st.stays || [];
      this._error = null; this._lastFetch = Date.now();
    } catch (e) { this._error = e?.message || String(e); }
    try { this._slots = (await this._hass.callWS({ type: "nuki_accesxa/profile_slots", ...range })).slots || []; } catch (e) { this._slots = []; }
    try { this._status = await this._hass.callWS({ type: "nuki_accesxa/status" }); } catch (e) { this._status = null; }
    this._loading = false;
    this._render();
  }
  async _syncNow() {
    if (this._syncing || !this._hass) return;
    this._syncing = true; this._render();
    try { await this._hass.callService("nuki_accesxa", "refresh", {}); } catch (e) { this._error = e?.message || String(e); }
    this._syncing = false;
    await this._load();
  }
  _fmtDate(iso, o) {
    const d = new Date(iso); if (isNaN(d)) return "—";
    return d.toLocaleDateString(nocLocale(this._hass, this._config), o || { weekday: "short", day: "numeric", month: "short" });
  }
  _fmtDateTime(iso) {
    const d = new Date(iso); if (isNaN(d)) return "—";
    return d.toLocaleString(nocLocale(this._hass, this._config), nocDt(this._hass, { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }));
  }
  _rel(iso, t) {
    if (!iso) return t.st.never;
    const s = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 1000));
    const n = s < 90 ? `${s} s` : s < 5400 ? `${Math.round(s / 60)} min` : s < 129600 ? `${Math.round(s / 3600)} h` : `${Math.round(s / 86400)} j`;
    return nocFill(t.st.ago, { n });
  }
  _until(iso, t) {
    const days = Math.round((nocDay(new Date(iso)) - nocDay(new Date())) / 86400000);
    return days <= 0 ? t.today : days === 1 ? t.tomorrow : nocFill(t.in_days, { n: days });
  }
  _timeline(p, stays, slots, t) {
    const n = this._days(), today = nocDay(new Date());
    const mine = stays.filter((s) => s.property_id === p.id);
    const clean = new Set(slots.filter((x) => x.property_id === p.id && (x.turnover || x.cleaner || x.kind === "cleaning")).map((x) => x.date));
    const loc = nocLocale(this._hass, this._config);
    let cells = "";
    for (let i = 0; i < n; i++) {
      const d0 = nocAdd(today, i), d1 = nocAdd(d0, 1);
      let occ = false, arr = false, dep = false;
      for (const s of mine) {
        const a = new Date(s.start), b = new Date(s.end);
        if (a < d1 && b > d0) { occ = true; if (a >= d0) arr = true; if (b <= d1) dep = true; }
      }
      const cls = occ ? (arr && dep ? "both" : arr ? "arr" : dep ? "dep" : "occ") : "";
      cells += `<div class="day ${i === 0 ? "today" : ""}"><span class="dn">${nocEsc(d0.toLocaleDateString(loc, { weekday: "narrow" }))}</span><span class="bar ${cls}"></span><span class="dd">${d0.getDate()}</span><span class="cl">${clean.has(nocKey(d0)) ? "🧹" : ""}</span></div>`;
    }
    return `<div class="tl" style="grid-template-columns:repeat(${n},1fr)" role="img" aria-label="${nocEsc(nocFill(t.timeline, { n }))}">${cells}</div>`;
  }
  _lockHtml(id, ov, t) {
    const lock = ov.locks?.[id]; if (!lock) return "";
    const s = lock.snapshot || {}, ls = s.lock_state || "unknown", au = lock.auths;
    const pct = s.battery_pct, bat = s.is_opener ? "" : (pct != null ? `<span class="chip ${s.battery_critical || pct < 15 ? "bad" : pct < 30 ? "warn" : ""}"><ha-icon icon="mdi:battery${pct >= 90 ? "" : "-" + Math.max(10, Math.round(pct / 10) * 10)}"></ha-icon>${pct}%</span>` : "");
    const door = s.door_sensor_paired ? `<span class="chip ${s.door_state === "opened" ? (ls === "locked" ? "bad" : "warn") : ""}"><ha-icon icon="mdi:door-${s.door_state === "opened" ? "open" : "closed"}"></ha-icon>${nocEsc(t.ds[s.door_state] || s.door_state)}</span>` : "";
    const used = au ? au.keypad_codes : null, lim = au ? au.limit : 200;
    const lvl = used == null ? "" : used >= 190 ? "bad" : used >= 180 ? "warn" : "";
    const codes = used == null ? "" : `<span class="codes ${lvl}" title="${nocEsc(t.codes)}"><span class="cb"><i style="width:${Math.min(100, Math.round(used / lim * 100))}%"></i></span><b>${used}</b>/${lim}</span>`;
    return `<div class="lk"><span class="lkn"><ha-icon icon="${NOC_LS_ICON[ls] || "mdi:lock-question"}"></ha-icon>${nocEsc(t.ls[ls] || ls)}</span>${s.online === false ? `<span class="chip bad">${t.offline}</span>` : ""}${door}${bat}${s.keypad_battery_critical ? `<span class="chip bad">Keypad ${t.critical}</span>` : ""}${codes}</div>`;
  }
  _doorHtml(p, t) {
    const d = p.door, D = t.dr; if (!d || !d.watched) return "";
    const chips = [];
    if (!d.open) {
      chips.push(`<span class="chip"><ha-icon icon="mdi:door-closed"></ha-icon>${nocEsc(D.closed)}</span>`);
      if (d.last_opening) chips.push(`<span class="chip"><ha-icon icon="mdi:history"></ha-icon>${nocEsc(D.last)} · ${nocEsc(this._fmtDateTime(d.last_opening))}</span>`);
      return `<div class="pr dr">${chips.join("")}</div>`;
    }
    const cls = d.left_open ? (d.strong ? "bad" : "warn") : "";
    chips.push(`<span class="chip ${cls}"><ha-icon icon="mdi:door-open"></ha-icon>${nocEsc(d.left_open ? D.left : nocFill(D.open_for, { n: d.open_minutes }))}${d.left_open ? " · " + nocEsc(nocFill(D.open_for, { n: d.open_minutes })) : ""}</span>`);
    if (d.left_open && d.strong) chips.push(`<span class="chip bad"><ha-icon icon="mdi:alert"></ha-icon>${nocEsc(D.strong)}</span>`);
    for (const r of d.reasons || []) chips.push(`<span class="chip warn">${nocEsc(D.reasons[r] || r)}</span>`);
    if (d.reminders) chips.push(`<span class="chip">${nocEsc(nocFill(D.reminders, { n: d.reminders }))}</span>`);
    if (d.acknowledged) chips.push(`<span class="chip free">${nocEsc(D.acked)}</span>`);
    else if (d.snoozed) chips.push(`<span class="chip free">${nocEsc(D.snoozed)}</span>`);
    const admin = this._ov?.is_admin;
    const btns = d.left_open ? `<span class="dact"><button class="sbtn" data-door="ack" data-pid="${nocEsc(p.id)}"><ha-icon icon="mdi:bell-check"></ha-icon>${nocEsc(D.ack)}</button><button class="sbtn" data-door="snooze" data-pid="${nocEsc(p.id)}" data-min="${Number(d.snooze_minutes) || 30}"><ha-icon icon="mdi:bell-sleep"></ha-icon>${nocEsc(nocFill(D.snooze, { n: Number(d.snooze_minutes) || 30 }))}</button></span>` : "";
    return `<div class="pr dr">${chips.join("")}${admin ? btns : ""}</div>`;
  }
  _cleanerHtml(p, t) {
    const c = p.cleaner, C = t.cl; if (!c || !c.enabled) return "";
    const n = c.next, st = n ? (C.st[n.state] || n.state) : "";
    const when = n && n.from && n.until ? `${C.from} ${this._fmtDateTime(n.from)} ${C.to} ${this._fmtDateTime(n.until)}` : "";
    const g = c.guard || {}, hot = g.limit && g.used >= g.limit;
    return `<div class="pr cl"><span class="chip ${c.active ? "free" : ""}"><ha-icon icon="mdi:broom"></ha-icon>${nocEsc(C.title)} · ${n ? nocEsc(st) : nocEsc(C.none)}</span>${when ? `<span class="muted">${nocEsc(when)}</span>` : ""}${hot ? `<span class="chip warn">${nocEsc(nocFill(C.guard, { u: g.used, l: g.limit }))}</span>` : ""}</div>`;
  }
  _homeHtml(p, ov, t) {
    const rental = p.residence_type !== "primary";
    const cur = p.current, next = p.next;
    let head;
    const badge = `<span class="chip tbadge ${rental ? "tr" : "tp"}"><ha-icon icon="${rental ? "mdi:bag-suitcase" : "mdi:home-heart"}"></ha-icon>${nocEsc(rental ? t.hh.badge_rental : t.hh.badge_primary)}</span>`;
    if (!rental) head = "";
    else if (cur) head = `<span class="chip occ">${t.occupied} · ${t.until} ${nocEsc(this._fmtDate(cur.end))}</span>`;
    else head = `<span class="chip free">${t.free}</span>`;
    const facts = [];
    if (rental) {
      facts.push(`<div><span class="lb">${t.arrival}</span><b>${next ? nocEsc(this._fmtDate(next.start)) : t.none}</b>${next ? `<span class="muted">${nocEsc(this._until(next.start, t))} · ${next.nights} ${t.nights}</span>` : ""}</div>`);
      facts.push(`<div><span class="lb">${t.departure}</span><b>${cur ? nocEsc(this._fmtDate(cur.end)) : next ? nocEsc(this._fmtDate(next.end)) : t.none}</b>${cur ? `<span class="muted">${nocEsc(this._until(cur.end, t))}${cur.actual_arrival ? " · " + t.real_arrival : ""}</span>` : ""}</div>`);
      const cl = this._slots.filter((x) => x.property_id === p.id && (x.turnover || x.cleaner || x.kind === "cleaning")).sort((a, b) => (a.date + a.from).localeCompare(b.date + b.from));
      facts.push(`<div><span class="lb">${t.cleaning}</span><b>${cl.length ? `${cl.length} ${t.slot}` : t.none}</b><span class="muted">${cl.length ? nocEsc(`${this._fmtDate(cl[0].date + "T12:00:00")} ${cl[0].from}`) : t.no_cleaning}</span></div>`);
    }
    let family = "";
    if (!rental && p.household) {
      const hh = p.household, H = t.hh, fam = hh.family || {}, lo = hh.last_opening;
      const homeTxt = fam.someone_home == null ? H.unknown : fam.count ? `${nocFill(H.n, { n: fam.count })}${fam.names?.length ? " · " + nocEsc(fam.names.join(", ")) : ""}` : H.nobody;
      facts.push(`<div><span class="lb">${H.home}</span><b>${homeTxt}</b></div>`);
      facts.push(`<div><span class="lb">${H.last_open}</span><b>${lo ? nocEsc(lo.who) : H.never}</b>${lo ? `<span class="muted">${nocEsc(this._fmtDateTime(lo.when))}</span>` : ""}</div>`);
      family = (hh.groups || []).length ? `<div class="pr">${hh.groups.map((g) => `<span class="chip ${g.missed ? "bad" : ""}">${nocEsc(H[g.id] || g.id)} ${g.present}/${g.total}${g.missed ? " · " + nocEsc(H.missed) : ""}</span>`).join("")}</div>` : "";
    }
    let care = "";
    if (!rental && p.care) {
      const c = p.care, C = t.care, kids = c.children || [], v = c.vacation || {}, chips = [];
      if (v.state && v.state !== "off") chips.push(`<span class="chip warn"><ha-icon icon="mdi:beach"></ha-icon>${nocEsc(C.vac)}${v.end ? " · " + nocEsc(nocFill(C.vac_to, { d: this._fmtDate(v.end) })) : ""}</span>`);
      const late = kids.filter((k) => k.state === "late").length, wait = kids.filter((k) => k.state === "waiting").length;
      if (late) chips.push(`<span class="chip bad"><ha-icon icon="mdi:school-outline"></ha-icon>${nocEsc(nocFill(C.late, { n: late }))}</span>`);
      else if (kids.length && kids.every((k) => k.returned_today)) chips.push(`<span class="chip free"><ha-icon icon="mdi:school"></ha-icon>${nocEsc(C.home_all)}</span>`);
      else if (wait) chips.push(`<span class="chip"><ha-icon icon="mdi:school"></ha-icon>${nocEsc(nocFill(C.expected, { n: wait }))}</span>`);
      const al = c.autolock || {};
      chips.push(`<span class="chip ${al.enabled ? "free" : ""}"><ha-icon icon="mdi:lock-clock"></ha-icon>${nocEsc(C.autolock)} · ${al.enabled ? C.autolock_on : C.autolock_off}</span>`);
      const tc = (c.temp_codes || []).filter((x) => x.status === "active" || x.status === "pending").length;
      if (tc) chips.push(`<span class="chip"><ha-icon icon="mdi:key-clock"></ha-icon>${nocEsc(nocFill(C.temp, { n: tc }))}</span>`);
      if (c.night && c.night.enabled) chips.push(`<span class="chip free"><ha-icon icon="mdi:weather-night"></ha-icon>${nocEsc(C.night)} · ${C.night_on}${c.night.in_night ? ` · ${nocEsc(c.night.start)}–${nocEsc(c.night.end)}` : ""}</span>`);
      if (c.photo && c.photo.enabled) chips.push(`<span class="chip"><ha-icon icon="mdi:camera-outline"></ha-icon>${nocEsc(C.photo)} · ${nocEsc(nocFill(C.photo_days, { n: c.photo.retention_days }))}</span>`);
      for (const id of p.locks || []) {
        const b = ((this._ov && this._ov.locks) || {})[id]?.battery;
        if (!b) continue;
        if (b.days != null && b.days <= 30) chips.push(`<span class="chip ${b.days <= 7 ? "bad" : "warn"}"><ha-icon icon="mdi:battery-clock-outline"></ha-icon>${nocEsc(nocFill(C.bat, { n: Math.round(b.days) }))}</span>`);
        if (b.keypad_critical) chips.push(`<span class="chip bad"><ha-icon icon="mdi:battery-alert-variant-outline"></ha-icon>${nocEsc(C.bat_keypad)}</span>`);
      }
      care = `<div class="pr">${chips.join("")}</div>`;
    }
    const act = (p.profiles || []).filter((x) => x.status === "active");
    const profs = act.length ? `<div class="pr"><span class="lb">${t.profiles_active}</span>${act.map((x) => `<span class="chip">${nocEsc(x.label)}</span>`).join("")}</div>` : "";
    const locks = this._config.show_locks ? (p.locks || []).map((id) => this._lockHtml(id, ov, t)).join("") : "";
    return `<section class="home ${rental ? "rt" : "pm"}"><div class="hh"><h3><ha-icon icon="${rental ? "mdi:key-variant" : "mdi:home-heart"}"></ha-icon>${nocEsc(p.name)}</h3><span class="hbadges">${badge}${head}</span></div>
      ${facts.length ? `<div class="facts">${facts.join("")}</div>` : ""}${rental ? this._timeline(p, this._stays, this._slots, t) : ""}${family}${care}${this._doorHtml(p, t)}${rental ? this._cleanerHtml(p, t) : ""}${rental ? profs : ""}${locks}</section>`;
  }
  _barHtml(v, max, level) { return `<span class="cb big ${level || ""}"><i style="width:${Math.min(100, Math.round(v / Math.max(1, max) * 100))}%"></i></span>`; }
  _statusHtml(t) {
    const s = this._status;
    if (!s) return `<div class="muted">${this._error ? `${t.error}: ${nocEsc(this._error)}` : t.loading}</div>`;
    const admin = s.is_admin, st = t.st;
    return s.entries.map((e) => {
      const lvl = e.level;
      const rows = [];
      rows.push(`<div class="srow"><span class="lb">${st.health}</span><span class="chip ${lvl === "ok" ? "free" : lvl === "warning" ? "warn" : "bad"}">${st[lvl] || lvl}${e.stale ? " · " + st.stale : ""}</span></div>`);
      rows.push(`<div class="srow"><span class="lb">${st.last_sync}</span><span><b>${nocEsc(this._rel(e.last_sync, t))}</b> <span class="muted">${e.last_sync ? nocEsc(this._fmtDateTime(e.last_sync)) : ""}</span></span></div>`);
      rows.push(`<div class="srow"><span class="lb">${st.locks_sync}</span><span><b>${nocEsc(this._rel(e.last_sync_locks, t))}</b> <span class="muted">${nocEsc(nocFill(st.every, { n: Math.max(1, Math.round(e.interval_locks_s / 60)) }))}</span></span></div>`);
      rows.push(`<div class="srow"><span class="lb">${st.interval}</span><span>${nocEsc(nocFill(st.every, { n: Math.max(1, Math.round(e.interval_s / 60)) }))}</span></div>`);
      const a = e.api || {};
      rows.push(`<div class="srow col"><span class="lb">${st.api}</span>
        <span class="meter">${this._barHtml(a.per_minute || 0, a.limit_per_minute, (a.per_minute || 0) > 80 ? "bad" : (a.per_minute || 0) > 50 ? "warn" : "")}<span><b>${a.per_minute ?? 0}</b>/${a.limit_per_minute ?? 100} ${st.per_min}</span></span>
        <span class="meter">${this._barHtml(a.per_hour || 0, a.limit_per_hour, (a.per_hour || 0) > 800 ? "bad" : (a.per_hour || 0) > 500 ? "warn" : "")}<span><b>${a.per_hour ?? 0}</b>/${a.limit_per_hour ?? 1000} ${st.per_hour}</span></span>
        <span class="muted">${st.last_status}: ${a.last_status ?? "—"} · ${st.rate_limited}: ${a.rate_limited_count ?? 0}</span></div>`);
      for (const l of e.locks || []) {
        rows.push(`<div class="srow col"><span class="lb">${st.codes} …${nocEsc(String(l.id).slice(-4))}</span>
          <span class="meter">${this._barHtml(l.codes, l.limit, l.level === "blocked" ? "bad" : l.level === "near" ? "warn" : "")}<span><b>${l.codes}</b>/${l.limit}</span></span>
          <span class="muted">${st.soft}: ${l.soft_limit}</span></div>`);
      }
      if (e.webhook) rows.push(`<div class="srow"><span class="lb">${st.webhook}</span><span><span class="chip ${e.webhook.status === "registered" ? "free" : "warn"}">${nocEsc(st.wh[e.webhook.status] || e.webhook.status)}</span> <span class="muted">${e.webhook.received ?? 0} ${st.wh_events}</span></span></div>`);
      rows.push(`<div class="srow"><span class="lb">${st.pending}</span><span>${e.pending ? `<b>${e.pending}</b>` : st.pending_none}</span></div>`);
      rows.push(`<div class="srow col"><span class="lb">${st.errors}</span>${e.errors.length ? e.errors.map((x) => `<span class="chip bad">${nocEsc(x.property_name)} — ${nocEsc(st.kind[x.kind] || x.kind)}</span>`).join("") : `<span class="muted">${st.errors_none}</span>`}</div>`);
      rows.push(`<div class="srow col"><span class="lb">${st.issues}</span>${e.issues.length ? e.issues.map((x) => `<span class="chip warn">${nocEsc(st.issue[x.key] || x.key)}${x.property ? " — " + nocEsc(x.property) : ""}</span>`).join("") : `<span class="muted">${st.issues_none}</span>`}</div>`);
      return rows.join("");
    }).join("") + `<div class="act"><button class="btn" data-sync ${admin && !this._syncing ? "" : "disabled"} title="${admin ? "" : nocEsc(st.admin_only)}"><ha-icon icon="mdi:sync"></ha-icon> ${this._syncing ? st.syncing : st.sync_now}</button></div>`;
  }
  _render() {
    if (!this._config) return;
    const lang = nocLang(this._hass, this._config), t = NOC_I18N[lang];
    const tab = this._tab || (this._config.view === "status" ? "status" : "homes");
    const accent = this._config.accent ? `--noc-accent:${nocEsc(this._config.accent)};` : "";
    const style = `<style>
      :host{display:block;${accent}}
      ha-card{padding:16px;--a:var(--noc-accent,var(--primary-color,#03a9f4))}
      .hd{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:12px;flex-wrap:wrap}
      h2{margin:0;font-size:1.15rem;font-weight:500} h3{margin:0;font-size:1rem;font-weight:600;display:flex;align-items:center;gap:6px}
      .tabs{display:inline-flex;border:1px solid var(--divider-color);border-radius:10px;overflow:hidden}
      .tabs button{font:inherit;border:0;padding:6px 14px;background:transparent;color:var(--primary-text-color);cursor:pointer}
      .tabs button.on{background:var(--a);color:var(--text-primary-color,#fff)}
      .home{border:1px solid var(--divider-color);border-radius:12px;padding:12px;margin-bottom:12px;background:var(--card-background-color)}
      .home:last-child{margin-bottom:0}
      .home.pm{border-left:4px solid #2e7d32}.home.rt{border-left:4px solid #ef6c00}
      .tbadge{color:#fff;font-weight:600}.tbadge.tp{background:#2e7d32}.tbadge.tr{background:#ef6c00}
      .hbadges{display:inline-flex;gap:6px;flex-wrap:wrap}.sect{margin:10px 0 6px;font-size:.78rem;text-transform:uppercase;letter-spacing:.05em;color:var(--secondary-text-color)}
      .hh{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:8px}
      .facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin-bottom:10px}
      .facts>div{display:flex;flex-direction:column;gap:2px}
      .lb{font-size:.72rem;text-transform:uppercase;letter-spacing:.04em;color:var(--secondary-text-color)}
      .muted{color:var(--secondary-text-color);font-size:.82rem}
      .chip{display:inline-flex;align-items:center;gap:4px;padding:2px 10px;border-radius:12px;font-size:.78rem;background:var(--secondary-background-color);color:var(--primary-text-color)}
      .chip ha-icon{--mdc-icon-size:14px}
      .chip.occ{background:var(--a);color:var(--text-primary-color,#fff)}
      .chip.free{background:color-mix(in srgb,var(--success-color,#43a047) 22%,transparent);color:var(--primary-text-color)}
      .chip.warn{background:color-mix(in srgb,var(--warning-color,#ffa600) 28%,transparent)}
      .chip.bad{background:color-mix(in srgb,var(--error-color,#db4437) 26%,transparent)}
      .tl{display:grid;gap:3px;margin:4px 0 10px}
      .day{display:flex;flex-direction:column;align-items:center;gap:2px;font-size:.68rem;color:var(--secondary-text-color);min-width:0}
      .day.today .dd{font-weight:700;color:var(--primary-text-color)}
      .bar{display:block;width:100%;height:12px;border-radius:4px;background:var(--secondary-background-color)}
      .bar.occ{background:var(--a)}
      .bar.arr{background:linear-gradient(90deg,var(--secondary-background-color) 45%,var(--a) 45%)}
      .bar.dep{background:linear-gradient(90deg,var(--a) 55%,var(--secondary-background-color) 55%)}
      .bar.both{background:linear-gradient(90deg,var(--secondary-background-color) 15%,var(--a) 15%,var(--a) 85%,var(--secondary-background-color) 85%)}
      .cl{height:14px;font-size:.7rem;line-height:14px}
      .pr{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:8px}
      .lk{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding-top:8px;border-top:1px dashed var(--divider-color);margin-top:4px}
      .lkn{display:inline-flex;align-items:center;gap:4px;font-weight:500}
      .codes{margin-left:auto;display:inline-flex;align-items:center;gap:6px;font-size:.82rem}
      .cb{display:inline-block;width:70px;height:8px;border-radius:4px;background:var(--secondary-background-color);overflow:hidden}
      .cb.big{width:auto;flex:1;min-width:40px;height:10px}
      .cb i{display:block;height:100%;background:var(--a);border-radius:4px}
      .codes.warn .cb i,.cb.warn i{background:var(--warning-color,#ffa600)} .codes.bad .cb i,.cb.bad i{background:var(--error-color,#db4437)}
      .srow{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:8px 0;border-bottom:1px solid var(--divider-color)}
      .srow.col{flex-direction:column;align-items:stretch;gap:6px}
      .srow.col .chip{align-self:flex-start}
      .meter{display:flex;align-items:center;gap:10px}.meter>span:last-child{white-space:nowrap;font-size:.85rem;min-width:110px;text-align:right}
      .act{margin-top:12px;display:flex;justify-content:flex-end}
      .btn{font:inherit;display:inline-flex;align-items:center;gap:6px;padding:8px 14px;border:0;border-radius:10px;background:var(--a);color:var(--text-primary-color,#fff);cursor:pointer}
      .sbtn{font:inherit;display:inline-flex;align-items:center;gap:4px;padding:3px 10px;border:1px solid var(--divider-color);border-radius:12px;background:transparent;color:var(--primary-text-color);cursor:pointer;font-size:.78rem}
      .sbtn ha-icon{--mdc-icon-size:14px}
      .dact{display:inline-flex;gap:6px;flex-wrap:wrap}
      .btn[disabled]{opacity:.5;cursor:not-allowed}
      .err{color:var(--error-color,#db4437);font-size:.85rem;padding:6px 0}
    </style>`;
    let body;
    if (tab === "status") body = this._statusHtml(t);
    else if (!this._ov && !this._error) body = `<div class="muted">${t.loading}</div>`;
    else if (!this._ov) body = `<div class="err">${t.error}: ${nocEsc(this._error)}</div>`;
    else if (!this._ov.properties.length) body = `<div class="muted">${t.no_property}</div>`;
    else {
      // Maisons principales d'abord, puis locations ; les intitulés de section n'apparaissent que si les deux types coexistent.
      const prim = this._ov.properties.filter((p) => p.residence_type === "primary"), rent = this._ov.properties.filter((p) => p.residence_type !== "primary");
      const mixed = prim.length && rent.length;
      body = [[prim, t.hh.sec_primary], [rent, t.hh.sec_rental]].filter(([l]) => l.length).map(([l, name]) => (mixed ? `<div class="sect">${nocEsc(name)}</div>` : "") + l.map((p) => this._homeHtml(p, this._ov, t)).join("")).join("");
    }
    const tabs = this._config.show_tabs ? `<div class="tabs"><button data-tab="homes" class="${tab === "homes" ? "on" : ""}">${t.tab_homes}</button><button data-tab="status" class="${tab === "status" ? "on" : ""}">${t.tab_status}</button></div>` : "";
    const title = this._config.title ?? t.title;
    this.shadowRoot.innerHTML = `${style}<ha-card><div class="hd"><h2>${nocEsc(title)}</h2>${tabs}</div>${body}${this._error && this._ov ? `<div class="err">${nocEsc(this._error)}</div>` : ""}</ha-card>`;
    this.shadowRoot.querySelectorAll("[data-tab]").forEach((b) => b.addEventListener("click", () => { this._tab = b.dataset.tab; this._render(); }));
    this.shadowRoot.querySelectorAll("[data-door]").forEach((b) => b.addEventListener("click", async () => {
      try {
        await this._hass.callService("nuki_accesxa", "acknowledge_door_open", b.dataset.door === "snooze" ? { property_id: b.dataset.pid, snooze_minutes: Number(b.dataset.min) || 30 } : { property_id: b.dataset.pid });
      } catch (e) { this._error = e?.message || String(e); }
      await this._load();
    }));
    const sync = this.shadowRoot.querySelector("[data-sync]");
    if (sync) sync.addEventListener("click", () => this._syncNow());
  }
}

class NukiAccesXaOverviewCardEditor extends HTMLElement {
  setConfig(config) { this._config = config; this._render(); }
  set hass(hass) { this._hass = hass; if (this._form) this._form.hass = hass; }
  _render() {
    if (!this._config) return;
    const t = NOC_I18N[nocLang(this._hass, this._config)].ed;
    const schema = [
      { name: "title", selector: { text: {} } },
      { name: "view", selector: { select: { options: [{ value: "homes", label: t.homes }, { value: "status", label: t.status }], mode: "dropdown" } } },
      { name: "days", selector: { select: { options: [{ value: "7", label: t.d7 }, { value: "14", label: t.d14 }], mode: "dropdown" } } },
      { name: "show_tabs", selector: { boolean: {} } },
      { name: "show_locks", selector: { boolean: {} } },
      { name: "accent", selector: { text: {} } },
      { name: "language", selector: { select: { options: [{ value: "", label: t.auto }, { value: "fr", label: "Français" }, { value: "en", label: "English" }, { value: "de", label: "Deutsch" }, { value: "it", label: "Italiano" }, { value: "nl", label: "Nederlands" }], mode: "dropdown" } } },
    ];
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.addEventListener("value-changed", (ev) => {
        const v = { ...ev.detail.value };
        v.days = Number(v.days) === 14 ? 14 : 7;
        ["language", "title", "accent"].forEach((k) => { if (v[k] === "" || v[k] == null) delete v[k]; });
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: { ...this._config, ...v } }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.computeLabel = (s) => t[s.name] || s.name;
    this._form.schema = schema;
    this._form.data = { view: "homes", show_tabs: true, show_locks: true, language: "", ...this._config, days: String(Number(this._config.days) === 14 ? 14 : 7) };
  }
}

customElements.get("nuki-accesxa-overview-card") || customElements.define("nuki-accesxa-overview-card", NukiAccesXaOverviewCard);
customElements.get("nuki-accesxa-overview-card-editor") || customElements.define("nuki-accesxa-overview-card-editor", NukiAccesXaOverviewCardEditor);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "nuki-accesxa-overview-card")) {
  window.customCards.push({
    type: "nuki-accesxa-overview-card", name: "Nuki Accès XA — Overview / Vue d'ensemble", preview: true,
    documentationURL: "https://github.com/XAV59213/nuki_accesxa",
    description: "All your properties at a glance (occupancy, next arrival and departure, cleaning, locks, codes vs limit) plus a status page. / Tous vos logements d'un coup d'œil (occupation, prochaine arrivée et départ, ménage, serrures, codes et limite) et une page Statut.",
  });
}
console.info(`%c NUKI-ACCESXA-OVERVIEW-CARD %c ${NOC_VERSION} `, "color:#fff;background:#2196f3;font-weight:700", "color:#2196f3;background:#fff");
