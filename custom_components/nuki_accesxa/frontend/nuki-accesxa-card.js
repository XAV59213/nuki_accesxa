/* Nuki Accès XA — carte principale (serrure, séjour, accès, activité).
 * JS pur (aucune dépendance), thèmes clair/sombre via les variables CSS de Home Assistant.
 * Aucune donnée personnelle : pas de nom de voyageur ; le code n'est lu qu'à la demande, par un administrateur. */
const NAC_VERSION = "0.16.0";
const NAC_I18N = {
  fr: {
    title: "Nuki Accès XA", online: "En ligne", offline: "Hors ligne", battery: "Batterie", keypad: "Keypad",
    keypad_critical: "Batterie du Keypad critique", battery_critical: "Batterie critique", charging: "En charge",
    lock: "Verrouiller", unlock: "Déverrouiller", unlatch: "Ouvrir la porte", lock_n_go: "Lock'n'Go",
    confirm_unlatch: "Ouvrir le loquet de la porte ?", yes: "Oui, ouvrir", cancel: "Annuler",
    current_stay: "Séjour en cours", next_stay: "Prochain séjour", no_stay: "Aucun séjour à venir",
    planned_arrival: "Arrivée prévue", real_arrival: "Arrivée réelle", departure: "Départ", nights: "nuit(s)",
    code: "Code", show_code: "Afficher le code", hide_code: "Masquer", copy_code: "Copier le code", copied: "Code copié", code_hint: "Visible 30 s, puis masqué de nouveau.", code_status: "État du code",
    accesses: "Accès", keypad_codes: "Codes Keypad", activity: "Activité récente", no_activity: "Aucune activité récente",
    loading: "Chargement…", err: { no_code: "Aucun code pour ce séjour", not_found: "Logement introuvable" }, error: "Erreur", not_found: "Logement ou serrure introuvable", not_yet: "pas encore",
    door: "Porte", lock_state: "Serrure", optimistic: "confirmation en cours…", admin_only: "Réservé aux administrateurs",
    open_for: "ouverte depuis {n} min", locked_open: "ouverte et verrouillée", doorsensor_critical: "batterie détecteur",
    profiles: "Intervenants", last_pass: "Dernier passage", no_pass: "aucun passage", suspend: "Suspendre", resume: "Activer", map: "Carte", no_profiles: "Aucun intervenant", every_day: "tous les jours",
    pst: { active: "Actif", pending: "En attente", scheduled: "Planifié", waiting: "En attente du prochain événement", between: "Suspendu entre les événements", suspended: "Suspendu", expired: "Expiré" },
    cal: { next: "Événement", none: "aucun événement à venir", keep: "Même code entre les événements", filter: "Titre contient" },
    hh: {
      title: "Maison", family: "Famille", carers: "Soignants", friends: "Amis", services: "Services", other: "Autres",
      home_n: "{n} à la maison", nobody: "Personne à la maison", unknown: "Présence inconnue",
      on_site_done: "Passé", upcoming: "À venir", present: "À la maison", away: "Absent", on_site: "Sur place (estimé)", off_site: "Pas sur place",
      last_visit: "Dernier passage", never: "jamais", visits: "Visites : {d} aujourd'hui · {w} sur 7 j",
      slots: "Prévu aujourd'hui", no_slot: "Pas de créneau aujourd'hui", missed: "Visite non constatée", outside: "Passage hors créneau",
      last_opening: "Dernière ouverture par", suspend: "Suspendre", resume: "Reprendre", extend: "Prolonger", until: "jusqu'au",
      badge_primary: "Maison principale", badge_rental: "Location", today_plan: "Visites prévues aujourd'hui", today_none: "Aucune visite prévue aujourd'hui", manage: "Gérer", pending: "Accès existants à rattacher à cette maison",
      empty: "Aucun profil n'est rattaché à cette maison. Ajoutez un profil (Options de l'intégration) ou rattachez un accès existant ci-dessous.",
      note: "« Sur place » est une estimation d'après le dernier passage au Keypad ou à l'empreinte : Nuki ne signale pas la sortie.",
      details: "Détails des profils et des accès existants", existing: "Accès existant", d: "j",
    },
    wm: {
      clean: "Code ménage", clean_none: "Aucun", clean_skip: "Ignorer", clean_unskip: "Rétablir", clean_regen: "Régénérer", clean_guard: "Écritures Nuki : {u}/{l} par heure",
      cst: { waiting: "en attente du départ", pending: "à créer", scheduled: "planifié", active: "actif", ended: "terminé", blocked: "bloqué (limite)", skipped: "ignoré", too_short: "créneau trop court", overlap: "séjour qui se chevauche" },
      cwin: "du {a} au {b}", welcome: "Message d'accueil", welcome_t: "Message d'accueil prêt", welcome_d: "Rien n'est envoyé au voyageur : copiez le message pour l'envoyer vous-même.",
      with_code: "Inclure le code d'accès (administrateur)", code_note: "Le code apparaît uniquement ici, jamais dans la notification ni les journaux.", make: "Préparer", copy: "Copier", copied: "Copié",
      unknown: "Marqueur(s) inconnu(s) : {n}", no_reveal: "L'affichage des codes est désactivé dans les options.", notify: "Aussi en notification persistante (sans le code)",
      door_open: "Porte ouverte depuis {n} min", door_left: "Porte restée ouverte", door_ack: "Pris en compte", door_snooze: "Reporter {n} min", door_acked: "pris en compte", door_snoozed: "reporté", door_strong: "Alerte renforcée",
      checkout: "Départ anticipé", checkout_q: "Terminer le séjour maintenant ? Le code du voyageur est supprimé et ne sera pas recréé.",
      reasons: { night: "mode nuit", away: "tout le monde est parti", vacation: "mode vacances", vacant: "location vide" }, door_never: "jamais", door_last: "Dernière ouverture", reminders: "{n} rappel(s)",
    },
    kind: { stay_cleaning: "Code ménage", cleaning: "Ménage", doctor: "Médecin", nurse: "Infirmière", guardian: "Gardien", friends: "Amis", family: "Famille", custom: "Personnalisé", temp: "Code temporaire" },
    wd: { mon: "Lun", tue: "Mar", wed: "Mer", thu: "Jeu", fri: "Ven", sat: "Sam", sun: "Dim" },
    st: { planned: "Planifié", active: "Actif", deleted: "Supprimé", pending: "En attente", none: "Aucun" },
    ls: { uncalibrated: "Non calibrée", locked: "Verrouillée", unlocking: "Déverrouillage…", unlocked: "Déverrouillée", locking: "Verrouillage…", unlatched: "Porte ouverte", unlocked_lock_n_go: "Déverrouillée (lock'n'go)", unlatching: "Ouverture…", online: "En ligne", ring_to_open_active: "Ring to Open actif", open: "Ouvert", opening: "Ouverture…", untrained: "Non appris", boot_run: "Démarrage", error_wrong_code: "Code erroné", error_wrong_fingerprint: "Empreinte erronée", motor_blocked: "Moteur bloqué", undefined: "Indéfini", unknown: "Inconnu" },
    ds: { unavailable: "Indisponible", deactivated: "Désactivé", closed: "Fermée", opened: "Ouverte", unknown: "Inconnu", calibrating: "Calibrage", uncalibrated: "Non calibré", removed: "Retiré" },
    ev: { lock: "Verrouillage", unlock: "Déverrouillage", unlatch: "Ouverture du loquet", lock_n_go: "Lock'n'Go", door_opened: "Porte ouverte", door_closed: "Porte fermée", door_ajar: "Porte restée ouverte", door_status_mismatch: "État de porte incohérent", fob_used: "Télécommande", ring: "Sonnerie", rto_activated: "Ring to Open activé", rto_deactivated: "Ring to Open désactivé", opener_open: "Ouverture (gâche)", cm_activated: "Mode continu activé", cm_deactivated: "Mode continu désactivé" },
    op: { title: "Opener", rto: "Ring to Open", cm: "Mode continu", until: "jusqu'à {t}", last_ring: "Dernière sonnerie", suppressed: "sonnerie coupée", none: "—", on: "Actif", off: "Inactif", rto_on: "Activer RTO", rto_off: "Désactiver RTO", cm_on: "Mode continu", cm_off: "Fin mode continu", strike: "Ouvrir", confirm_strike: "Actionner la gâche électrique ?", no_battery: "sans batterie (alimenté par l'interphone)" },
    wh: { active: "Temps réel", registered: "Temps réel (en attente)", manual: "Temps réel (manuel)", not_authorized: "Webhooks non autorisés", no_url: "Webhooks : pas d'URL", error: "Webhooks : erreur" },
    actor: { fingerprint: "empreinte", profile_code: "code d'un intervenant", managed_code: "code d'un séjour", keypad_code: "code Keypad", app: "application", fob: "télécommande", keypad_nfc: "Keypad NFC", button: "bouton", unknown: "inconnu", none: "" },
    by_type: { app: "Appli", bridge: "Bridge", fob: "Télécommande", keypad: "Keypad", keypad_nfc: "Keypad NFC", keypad_code: "Codes", z_key: "Z-Key", virtual: "Virtuel" },
    tab_main: "Vue d'ensemble", tab_auth: "Autorisations",
    imp: {
      title: "Accès existants (importés de Nuki)", badge: "Importé", note: "Codes (avec leurs empreintes), comptes de l'appli, télécommandes et badges déjà présents chez Nuki. Lecture seule : rien n'est créé, renommé ni supprimé, et la rotation n'y touche jamais.",
      st: { active: "Actif", disabled: "Désactivé", scheduled: "Planifié", expired: "Expiré" },
      fingerprints: "empreinte(s)", fp_names: "Empreintes", passes: "passage(s) suivis", adopt: "Adopter", edit: "Modifier", release: "Libérer",
      adopt_t: "Adopter cet accès", adopt_d: "Associez « {n} » à un type de profil et/ou à une personne Home Assistant. Stocké uniquement dans Home Assistant : rien n'est envoyé à Nuki.",
      kind: "Type de profil", no_kind: "— aucun —", person: "Personne", no_person: "— aucune —", save: "Enregistrer",
    },
    au: {
      title: "Toutes les autorisations de la serrure", total: "au total", loading: "Chargement des autorisations…",
      cat: { all: "Toutes les catégories", app: "Comptes de l'appli", keypad_code: "Codes Keypad", fingerprint: "Empreintes", fob: "Télécommandes", badge: "Badges NFC", other: "Autres" },
      cat1: { app: "Compte de l'appli", keypad_code: "Code Keypad", fob: "Télécommande", badge: "Badge NFC", other: "Autre" },
      origin: { all: "Toutes les origines", managed: "Nuki Accès XA", existing: "Existante" },
      status: { all: "Tous les états", active: "Actif", disabled: "Désactivé", scheduled: "Planifié", expired: "Expiré" },
      search: "Rechercher un nom…", last_use: "Dernier usage", never: "jamais", created: "Créé le", remote: "Accès à distance",
      fingerprints: "empreinte(s)", fp_note: "Les empreintes ne sont visibles que comme propriété d'un code Keypad : l'API Nuki Web n'a pas de ressource « empreinte » (pas de liste, pas de suppression individuelle).",
      fp_names: "Empreintes", managed_note: "Géré automatiquement (séjour ou profil) : pas d'action manuelle ici.", every_day: "tous les jours",
      readonly: "Lecture seule pour les autorisations existantes. Pour activer, désactiver ou supprimer : options de l'intégration → « Autoriser … autorisations existantes ».",
      names_hidden: "Les noms sont masqués (option « Afficher les noms des autorisations »).",
      disable: "Désactiver", enable: "Activer", delete: "Supprimer", empty: "Aucune autorisation ne correspond.",
      users: "Utilisateurs du compte Nuki Web", no_users: "Aucun utilisateur visible (portée account absente du jeton ?).", linked: "accès liés", company: "entreprise",
      dlg_delete_t: "Supprimer cette autorisation ?", dlg_delete: "« {n} » sera supprimée définitivement de la serrure. Cette action ne peut pas être annulée et ne concerne qu'une seule autorisation.",
      dlg_disable_t: "Désactiver cette autorisation ?", dlg_disable: "« {n} » ne pourra plus ouvrir la porte jusqu'à sa réactivation (rien n'est effacé).",
      dlg_enable_t: "Réactiver cette autorisation ?", dlg_enable: "« {n} » pourra de nouveau ouvrir la porte.",
      guest: "séjour voyageur", dlg_confirm: "Confirmer", from: "du", until: "au", between: "de", to: "à",
    },
    care: {
      children: "Retour des enfants", home_at: "Rentré à {t}", expected: "Attendu vers {t}", mark_home: "Marquer rentré", no_children: "Aucun enfant désigné (Options → Fonctions maison principale).",
      cs: { returned: "Rentré", waiting: "Attendu", late: "En retard", acked: "Alerte vue", skipped: "Pas de retour prévu", none: "Pas d'heure prévue" },
      via: { code: "code", fingerprint: "empreinte", fob: "télécommande", app: "appli", presence: "présence", manual: "à la main", unknown: "" },
      autolock: "Verrouillage automatique", autolock_on: "Activé", autolock_off: "Désactivé", autolock_delay: "Délai : {n} min", autolock_note: "Ne déverrouille jamais ; ne verrouille pas si la porte est ouverte.",
      als: { off: "Désactivé", unknown: "Présence inconnue", occupied: "Quelqu'un est là", waiting: "Départ en cours : attente du délai", door_open: "Porte restée ouverte : pas de verrouillage", visitor: "Une personne de passage est estimée à l'intérieur", idle: "Prêt : verrouille au prochain départ" },
      temp: "Code temporaire", temp_create: "Créer un code temporaire", temp_none: "Aucun code temporaire actif.", temp_note: "Supprimé automatiquement à l'échéance. Le code n'est montré qu'aux administrateurs.",
      dur: { "30m": "30 min", "1h": "1 h", "2h": "2 h", "4h": "4 h", day: "1 jour" }, duration: "Durée", label: "Libellé", label_ph: "Livreur, Artisan, Visite…",
      labels: { courier: "Livreur", craftsman: "Artisan", visit: "Visite" }, single: "Usage unique", single_note: "Nuki n'a pas de code à usage unique : fenêtre courte (2 h au plus), code supprimé dès le premier passage constaté.",
      make: "Créer le code", made: "Code créé", valid_until: "Valable jusqu'à {t}", once_hint: "Notez-le ou partagez-le maintenant : il disparaît quand vous fermez.", share: "Partager", close: "Fermer",
      share_text: "Code d'accès : {c} (valable jusqu'à {t})", no_reveal: "Code non affiché : l'affichage des codes est désactivé dans les options.",
      ts: { active: "Actif", pending: "En attente", used: "Utilisé", expired: "Expiré", error: "Erreur : non créé sur Nuki" }, ts_err_d: "Ce code n'existe pas sur la serrure : il n'ouvre pas la porte.", retry: "Réessayer", del_t: "Supprimer ce code ?", del_d: "Le code « {n} » sera supprimé de la serrure tout de suite.", del: "Supprimer",
      vac: "Mode vacances", vac_badge: "Vacances", vac_off: "Désactivé", vac_active: "Actif", vac_scheduled: "Planifié", vac_ending: "Fin en cours",
      vs: { off: "Désactivé", active: "Actif", scheduled: "Planifié", ending: "Fin en cours" }, vac_set: "Régler", vac_stop: "Terminer", vac_start: "Début", vac_end: "Fin", vac_dates_hint: "Laissez vide pour un contrôle manuel.",
      vac_family: "Suspendre aussi les codes de la famille", vac_keep: "Accès à garder", vac_keep_none: "Aucun accès à choisir.", vac_next: "Continuer", vac_preview_t: "Confirmer le mode vacances", vac_confirm: "Activer",
      vac_prev: "{p} code(s) de profil et {a} accès adopté(s) seront suspendus (désactivés, pas supprimés) ; {k} accès gardé(s).", vac_guard: "Les accès adoptés sont limités à 5 modifications par heure : comptez environ {h} h pour tous les suspendre.",
      vac_skipped: "{n} accès adopté(s) ne seront pas touchés : activez la gestion des accès existants dans les options.", vac_end_t: "Terminer le mode vacances ?", vac_end_d: "Les accès suspendus par le mode vacances seront rétablis exactement comme avant.",
      vac_sum: "{n} suspendu(s) · {k} gardé(s)", vac_wait: "{n} en attente de la limite horaire", vac_from_to: "du {a} au {b}", loading: "Un instant…",
      watch: "Surveillance de la maison", night: "Mode nuit", night_on: "Activé", night_off: "Désactivé", night_win: "de {a} à {b}",
      night_in: "La nuit est en cours", night_out: "Hors de la nuit", night_note: "Verrouille au début de la nuit si la porte est fermée, alerte les entrées et la porte restée ouverte plus de {n} min. Ne déverrouille jamais.",
      photo: "Photo à chaque entrée", photo_on: "Activée", photo_off: "Désactivée", photo_days: "conservée {n} j", photo_frigate: "Frigate détecté",
      photo_note: "Facultatif. Photos privées, liens signés de courte durée, supprimées après la durée de conservation (réservées aux administrateurs ici).",
      photo_no_camera: "Photo activée sans caméra : aucun cliché ne sera pris.",
      photo_no_notify_target: "Aucune cible de notification : le cliché ne sera pas envoyé.",
      photo_notify_not_mobile: "La cible de notification n’est pas une appli mobile (ex. SMS) : l’image ne pourra pas s’afficher. Choisissez notify.mobile_app_iphone_papa.",
      entries_t: "Dernières entrées", entries_none: "Aucune entrée enregistrée pour l'instant.", entry_night: "Nuit", entry_outside: "Hors créneau", entry_unknown: "Non identifiée", entry_photo: "Photo de l'entrée",
      grp: { family: "Famille", carers: "Soignants", friends: "Amis", services: "Services", other: "Autres", temp: "Codes temporaires", unknown: "Non identifiées" },
      report_t: "Bilan de la semaine", report_on: "Automatique", report_off: "Manuel", report_at: "{d} à {t}", report_last: "Dernier envoi : {t}", report_never: "Aucun envoi pour l'instant",
      report_send: "Envoyer le bilan maintenant", report_ok: "Bilan envoyé.", rp_entries: "{n} entrée(s) sur 7 jours", rp_care: "Visites de soins : {d} faites sur {p}, {m} manquée(s)",
      rp_flags: "Hors créneau : {o} · De nuit : {n}", rp_temp: "Codes temporaires : {c} créé(s), {u} utilisé(s)",
      bat_t: "Batterie anticipée", bat_days: "≈ {n} j restants", bat_date: "Remplacement estimé le {d}", bat_critical: "Batterie critique",
      bat_keypad_crit: "Keypad : batterie critique", bat_keypad_ok: "Keypad : indicateur seul (Nuki ne donne pas de pourcentage)",
      bat_why: { no_data: "Pas encore de relevé", few_points: "Estimation en cours : trop peu de relevés", short_span: "Estimation en cours : trop peu de recul", flat: "Aucune baisse mesurable", low: "Niveau de remplacement atteint" },
      bat_swap: "Pile changée : la tendance repart de zéro", error: "Erreur",
    },
    ed: { show_auth_tab: "Onglet Autorisations (administrateurs)", title: "Titre", property: "Logement", lock: "Serrure", auto: "Automatique", show_buttons: "Boutons de commande", show_stay: "Séjour", show_activity: "Journal d'activité", show_profiles: "Intervenants", show_care: "Fonctions maison principale (enfants, verrouillage, code temporaire, vacances)", show_household: "Vue de la maison (famille et visiteurs)", show_imported: "Accès Nuki existants (profils importés)", show_map: "Section carte (repliable)", show_battery: "Batterie et état", activity_count: "Entrées d'activité", accent_color: "Couleur d'accent", language: "Langue" },
  },
  en: {
    title: "Nuki Accès XA", online: "Online", offline: "Offline", battery: "Battery", keypad: "Keypad",
    keypad_critical: "Keypad battery critical", battery_critical: "Battery critical", charging: "Charging",
    lock: "Lock", unlock: "Unlock", unlatch: "Open door", lock_n_go: "Lock'n'Go",
    confirm_unlatch: "Unlatch the door?", yes: "Yes, unlatch", cancel: "Cancel",
    current_stay: "Current stay", next_stay: "Next stay", no_stay: "No upcoming stay",
    planned_arrival: "Planned arrival", real_arrival: "Actual arrival", departure: "Departure", nights: "night(s)",
    code: "Code", show_code: "Show code", hide_code: "Hide", copy_code: "Copy code", copied: "Code copied", code_hint: "Visible for 30 s, then masked again.", code_status: "Code status",
    accesses: "Accesses", keypad_codes: "Keypad codes", activity: "Recent activity", no_activity: "No recent activity",
    loading: "Loading…", err: { no_code: "No code for this stay", not_found: "Property not found" }, error: "Error", not_found: "Property or lock not found", not_yet: "not yet",
    door: "Door", lock_state: "Lock", optimistic: "confirming…", admin_only: "Administrators only",
    open_for: "open for {n} min", locked_open: "open while locked", doorsensor_critical: "door sensor battery",
    profiles: "Visitors & services", last_pass: "Last passage", no_pass: "no passage yet", suspend: "Suspend", resume: "Resume", map: "Map", no_profiles: "No access profile", every_day: "every day",
    pst: { active: "Active", pending: "Pending", scheduled: "Scheduled", waiting: "Waiting for the next event", between: "Suspended between events", suspended: "Suspended", expired: "Expired" },
    cal: { next: "Event", none: "no upcoming event", keep: "Same code between events", filter: "Title contains" },
    hh: {
      title: "Household", family: "Family", carers: "Carers", friends: "Friends", services: "Services", other: "Other",
      home_n: "{n} at home", nobody: "Nobody at home", unknown: "Presence unknown",
      on_site_done: "Seen", upcoming: "Upcoming", present: "At home", away: "Away", on_site: "On site (estimated)", off_site: "Not on site",
      last_visit: "Last passage", never: "never", visits: "Visits: {d} today · {w} in 7 d",
      slots: "Planned today", no_slot: "No slot today", missed: "Visit not seen", outside: "Passage outside the slot",
      last_opening: "Last opened by", suspend: "Suspend", resume: "Resume", extend: "Extend", until: "until",
      badge_primary: "Primary home", badge_rental: "Rental", today_plan: "Visits planned today", today_none: "No visit planned today", manage: "Manage", pending: "Existing access to attach to this home",
      empty: "No profile is attached to this home. Add a profile (integration options) or attach an existing access below.",
      note: "\"On site\" is an estimate from the last Keypad or fingerprint passage: Nuki does not report leaving.",
      details: "Profile and existing access details", existing: "Existing access", d: "d",
    },
    wm: {
      clean: "Cleaning code", clean_none: "None", clean_skip: "Skip", clean_unskip: "Restore", clean_regen: "Regenerate", clean_guard: "Nuki writes: {u}/{l} per hour",
      cst: { waiting: "waiting for departure", pending: "to create", scheduled: "scheduled", active: "active", ended: "ended", blocked: "blocked (limit)", skipped: "skipped", too_short: "slot too short", overlap: "overlapping stay" },
      cwin: "from {a} to {b}", welcome: "Welcome message", welcome_t: "Ready-made welcome message", welcome_d: "Nothing is sent to the guest: copy the message and send it yourself.",
      with_code: "Include the access code (administrator)", code_note: "The code only appears here, never in the notification or the logs.", make: "Prepare", copy: "Copy", copied: "Copied",
      unknown: "Unknown field(s): {n}", no_reveal: "Code display is disabled in the options.", notify: "Also as a persistent notification (without the code)",
      door_open: "Door open for {n} min", door_left: "Door left open", door_ack: "Got it", door_snooze: "Snooze {n} min", door_acked: "acknowledged", door_snoozed: "snoozed", door_strong: "Stronger alert",
      checkout: "Early checkout", checkout_q: "End the stay now? The guest code is deleted and will not be recreated.",
      reasons: { night: "night mode", away: "everyone is away", vacation: "vacation mode", vacant: "vacant rental" }, door_never: "never", door_last: "Last opening", reminders: "{n} reminder(s)",
    },
    kind: { stay_cleaning: "Cleaning code", cleaning: "Cleaning", doctor: "Doctor", nurse: "Nurse", guardian: "Caretaker", friends: "Friends", family: "Family", custom: "Custom", temp: "Temporary code" },
    wd: { mon: "Mon", tue: "Tue", wed: "Wed", thu: "Thu", fri: "Fri", sat: "Sat", sun: "Sun" },
    st: { planned: "Planned", active: "Active", deleted: "Deleted", pending: "Pending", none: "None" },
    ls: { uncalibrated: "Not calibrated", locked: "Locked", unlocking: "Unlocking…", unlocked: "Unlocked", locking: "Locking…", unlatched: "Door open", unlocked_lock_n_go: "Unlocked (lock'n'go)", unlatching: "Unlatching…", online: "Online", ring_to_open_active: "Ring to Open active", open: "Open", opening: "Opening…", untrained: "Untrained", boot_run: "Booting", error_wrong_code: "Wrong code", error_wrong_fingerprint: "Wrong fingerprint", motor_blocked: "Motor blocked", undefined: "Undefined", unknown: "Unknown" },
    ds: { unavailable: "Unavailable", deactivated: "Deactivated", closed: "Closed", opened: "Open", unknown: "Unknown", calibrating: "Calibrating", uncalibrated: "Not calibrated", removed: "Removed" },
    ev: { lock: "Locked", unlock: "Unlocked", unlatch: "Unlatched", lock_n_go: "Lock'n'Go", door_opened: "Door opened", door_closed: "Door closed", door_ajar: "Door left open", door_status_mismatch: "Door state mismatch", fob_used: "Fob", ring: "Doorbell", rto_activated: "Ring to Open on", rto_deactivated: "Ring to Open off", opener_open: "Opened (strike)", cm_activated: "Continuous mode on", cm_deactivated: "Continuous mode off" },
    op: { title: "Opener", rto: "Ring to Open", cm: "Continuous mode", until: "until {t}", last_ring: "Last ring", suppressed: "doorbell muted", none: "—", on: "On", off: "Off", rto_on: "Enable RTO", rto_off: "Disable RTO", cm_on: "Continuous mode", cm_off: "End continuous mode", strike: "Open", confirm_strike: "Fire the electric strike?", no_battery: "no battery (powered by the intercom)" },
    wh: { active: "Real time", registered: "Real time (waiting)", manual: "Real time (manual)", not_authorized: "Webhooks not authorized", no_url: "Webhooks: no URL", error: "Webhooks: error" },
    actor: { fingerprint: "fingerprint", profile_code: "access profile code", managed_code: "stay code", keypad_code: "Keypad code", app: "app", fob: "fob", keypad_nfc: "Keypad NFC", button: "button", unknown: "unknown", none: "" },
    by_type: { app: "App", bridge: "Bridge", fob: "Fob", keypad: "Keypad", keypad_nfc: "Keypad NFC", keypad_code: "Codes", z_key: "Z-Key", virtual: "Virtual" },
    tab_main: "Overview", tab_auth: "Authorizations",
    imp: {
      title: "Existing access (imported from Nuki)", badge: "Imported", note: "Codes (with their fingerprints), app accounts, fobs and NFC tags already at Nuki. Read-only: nothing is created, renamed or deleted, and rotation never touches them.",
      st: { active: "Active", disabled: "Disabled", scheduled: "Scheduled", expired: "Expired" },
      fingerprints: "fingerprint(s)", fp_names: "Fingerprints", passes: "passage(s) tracked", adopt: "Adopt", edit: "Edit", release: "Release",
      adopt_t: "Adopt this access", adopt_d: "Link \"{n}\" to a profile type and/or a Home Assistant person. Stored in Home Assistant only: nothing is sent to Nuki.",
      kind: "Profile type", no_kind: "— none —", person: "Person", no_person: "— none —", save: "Save",
    },
    au: {
      title: "All authorizations of the lock", total: "in total", loading: "Loading authorizations…",
      cat: { all: "All categories", app: "App accounts", keypad_code: "Keypad codes", fingerprint: "Fingerprints", fob: "Fobs", badge: "NFC tags", other: "Other" },
      cat1: { app: "App account", keypad_code: "Keypad code", fob: "Fob", badge: "NFC tag", other: "Other" },
      origin: { all: "All origins", managed: "Nuki Accès XA", existing: "Existing" },
      status: { all: "All states", active: "Active", disabled: "Disabled", scheduled: "Scheduled", expired: "Expired" },
      search: "Search a name…", last_use: "Last use", never: "never", created: "Created", remote: "Remote access",
      fingerprints: "fingerprint(s)", fp_note: "Fingerprints are only visible as a property of a Keypad code: the Nuki Web API has no \"fingerprint\" resource (no list, no individual delete).",
      fp_names: "Fingerprints", managed_note: "Managed automatically (stay or profile): no manual action here.", every_day: "every day",
      readonly: "Read-only for existing authorizations. To enable, disable or delete: integration options → \"Allow … existing authorizations\".",
      names_hidden: "Names are hidden (option \"Show authorization names\").",
      disable: "Disable", enable: "Enable", delete: "Delete", empty: "No authorization matches.",
      users: "Nuki Web account users", no_users: "No user visible (account scope missing from the token?).", linked: "linked accesses", company: "company",
      dlg_delete_t: "Delete this authorization?", dlg_delete: "\"{n}\" will be permanently removed from the lock. This cannot be undone and only concerns this single authorization.",
      dlg_disable_t: "Disable this authorization?", dlg_disable: "\"{n}\" will no longer be able to open the door until re-enabled (nothing is erased).",
      dlg_enable_t: "Re-enable this authorization?", dlg_enable: "\"{n}\" will be able to open the door again.",
      guest: "guest stay", dlg_confirm: "Confirm", from: "from", until: "until", between: "from", to: "to",
    },
    care: {
      children: "Children coming home", home_at: "Home at {t}", expected: "Expected around {t}", mark_home: "Mark as home", no_children: "No child selected (Options → Primary home features).",
      cs: { returned: "Home", waiting: "Expected", late: "Late", acked: "Alert seen", skipped: "No return expected", none: "No time set" },
      via: { code: "code", fingerprint: "fingerprint", fob: "fob", app: "app", presence: "presence", manual: "by hand", unknown: "" },
      autolock: "Automatic lock", autolock_on: "On", autolock_off: "Off", autolock_delay: "Delay: {n} min", autolock_note: "Never unlocks; does not lock when the door is open.",
      als: { off: "Off", unknown: "Presence unknown", occupied: "Someone is home", waiting: "Everyone left: waiting for the delay", door_open: "Door left open: not locking", visitor: "A visitor is estimated inside", idle: "Ready: locks at the next departure" },
      temp: "Temporary code", temp_create: "Create a temporary code", temp_none: "No active temporary code.", temp_note: "Deleted automatically at expiry. The code is only shown to administrators.",
      dur: { "30m": "30 min", "1h": "1 h", "2h": "2 h", "4h": "4 h", day: "1 day" }, duration: "Duration", label: "Label", label_ph: "Courier, Craftsman, Visit…",
      labels: { courier: "Courier", craftsman: "Craftsman", visit: "Visit" }, single: "Single use", single_note: "Nuki has no single-use code: short window (2 h at most), code deleted as soon as the first pass is detected.",
      make: "Create the code", made: "Code created", valid_until: "Valid until {t}", once_hint: "Note it or share it now: it disappears when you close this.", share: "Share", close: "Close",
      share_text: "Access code: {c} (valid until {t})", no_reveal: "Code not shown: code display is disabled in the options.",
      ts: { active: "Active", pending: "Pending", used: "Used", expired: "Expired", error: "Error: not created on Nuki" }, ts_err_d: "This code does not exist on the lock: it does not open the door.", retry: "Retry", del_t: "Delete this code?", del_d: "The code \"{n}\" will be removed from the lock right away.", del: "Delete",
      vac: "Vacation mode", vac_badge: "Vacation", vac_off: "Off", vac_active: "On", vac_scheduled: "Scheduled", vac_ending: "Ending",
      vs: { off: "Off", active: "On", scheduled: "Scheduled", ending: "Ending" }, vac_set: "Set up", vac_stop: "End", vac_start: "Start", vac_end: "End", vac_dates_hint: "Leave empty for manual control.",
      vac_family: "Also suspend the family's codes", vac_keep: "Access to keep", vac_keep_none: "No access to choose from.", vac_next: "Continue", vac_preview_t: "Confirm vacation mode", vac_confirm: "Turn on",
      vac_prev: "{p} profile code(s) and {a} adopted access(es) will be suspended (disabled, not deleted); {k} kept.", vac_guard: "Adopted accesses are limited to 5 changes per hour: allow about {h} h to suspend them all.",
      vac_skipped: "{n} adopted access(es) will not be touched: enable existing-access management in the options.", vac_end_t: "End vacation mode?", vac_end_d: "Accesses suspended by vacation mode will be restored exactly as before.",
      vac_sum: "{n} suspended · {k} kept", vac_wait: "{n} waiting for the hourly limit", vac_from_to: "from {a} to {b}", loading: "One moment…",
      watch: "Home watch", night: "Night mode", night_on: "On", night_off: "Off", night_win: "from {a} to {b}",
      night_in: "The night is on", night_out: "Outside the night", night_note: "Locks at the start of the night when the door is closed, alerts on entries and on a door left open for more than {n} min. Never unlocks.",
      photo: "Photo at each entry", photo_on: "On", photo_off: "Off", photo_days: "kept {n} d", photo_frigate: "Frigate detected",
      photo_note: "Optional. Private photos, short-lived signed links, deleted after the retention period (administrators only here).",
      photo_no_camera: "Photos are on but no camera is set: no snapshot will be taken.",
      photo_no_notify_target: "No notification target: the snapshot will not be sent.",
      photo_notify_not_mobile: "The notification target is not a companion app (e.g. SMS): the image cannot be displayed. Pick notify.mobile_app_iphone_papa.",
      entries_t: "Latest entries", entries_none: "No entry recorded yet.", entry_night: "Night", entry_outside: "Out of slot", entry_unknown: "Unidentified", entry_photo: "Entry photo",
      grp: { family: "Family", carers: "Carers", friends: "Friends", services: "Services", other: "Other", temp: "Temporary codes", unknown: "Unidentified" },
      report_t: "Weekly report", report_on: "Automatic", report_off: "Manual", report_at: "{d} at {t}", report_last: "Last sent: {t}", report_never: "Not sent yet",
      report_send: "Send the report now", report_ok: "Report sent.", rp_entries: "{n} entry(ies) in 7 days", rp_care: "Care visits: {d} done out of {p}, {m} missed",
      rp_flags: "Out of slot: {o} · At night: {n}", rp_temp: "Temporary codes: {c} created, {u} used",
      bat_t: "Battery forecast", bat_days: "≈ {n} d left", bat_date: "Replacement expected on {d}", bat_critical: "Battery critical",
      bat_keypad_crit: "Keypad: battery critical", bat_keypad_ok: "Keypad: flag only (Nuki gives no percentage)",
      bat_why: { no_data: "No reading yet", few_points: "Estimate in progress: too few readings", short_span: "Estimate in progress: not enough history", flat: "No measurable decrease", low: "Replacement level reached" },
      bat_swap: "Battery replaced: the trend restarted", error: "Error",
    },
    ed: { show_auth_tab: "Authorizations tab (administrators)", title: "Title", property: "Property", lock: "Lock", auto: "Automatic", show_buttons: "Control buttons", show_stay: "Stay", show_activity: "Activity log", show_profiles: "Visitors & services", show_care: "Primary home features (children, auto-lock, temporary code, vacation)", show_household: "Household view (family and visitors)", show_imported: "Existing Nuki access (imported profiles)", show_map: "Map section (collapsible)", show_battery: "Battery and status", activity_count: "Activity entries", accent_color: "Accent color", language: "Language" },
  },
  de: {
    title: "Nuki Accès XA",
    online: "Online",
    offline: "Offline",
    battery: "Batterie",
    keypad: "Keypad",
    keypad_critical: "Keypad-Batterie kritisch",
    battery_critical: "Batterie kritisch",
    charging: "Lädt",
    lock: "Verriegeln",
    unlock: "Entriegeln",
    unlatch: "Tür öffnen",
    lock_n_go: "Lock ’n’ Go",
    confirm_unlatch: "Falle zurückziehen?",
    yes: "Ja, zurückziehen",
    cancel: "Abbrechen",
    current_stay: "Aktueller Aufenthalt",
    next_stay: "Nächster Aufenthalt",
    no_stay: "Kein bevorstehender Aufenthalt",
    planned_arrival: "Geplante Anreise",
    real_arrival: "Tatsächliche Anreise",
    departure: "Abreise",
    nights: "Nacht/Nächte",
    code: "Code",
    show_code: "Code anzeigen",
    hide_code: "Ausblenden",
    copy_code: "Code kopieren",
    copied: "Code kopiert",
    code_hint: "30 s lang sichtbar, danach wieder verborgen.",
    code_status: "Codestatus",
    accesses: "Zugänge",
    keypad_codes: "Keypad-Codes",
    activity: "Letzte Aktivität",
    no_activity: "Keine letzte Aktivität",
    loading: "Wird geladen …",
    err: {
      no_code: "Kein Code für diesen Aufenthalt",
      not_found: "Unterkunft nicht gefunden"
    },
    error: "Fehler",
    not_found: "Unterkunft oder Schloss nicht gefunden",
    not_yet: "noch nicht",
    door: "Tür",
    lock_state: "Schloss",
    optimistic: "wird bestätigt …",
    admin_only: "Nur Administratoren",
    open_for: "seit {n} Min. offen",
    locked_open: "offen bei verriegeltem Schloss",
    doorsensor_critical: "Batterie des Türsensors",
    profiles: "Besucher & Dienste",
    last_pass: "Letzter Durchgang",
    no_pass: "noch kein Durchgang",
    suspend: "Pausieren",
    resume: "Fortsetzen",
    map: "Karte",
    no_profiles: "Kein Zugangsprofil",
    every_day: "täglich",
    pst: {
      active: "Aktiv",
      pending: "Ausstehend",
      scheduled: "Geplant",
      waiting: "Wartet auf das nächste Ereignis",
      between: "Zwischen den Ereignissen pausiert",
      suspended: "Pausiert",
      expired: "Abgelaufen"
    },
    cal: {
      next: "Ereignis",
      none: "kein bevorstehendes Ereignis",
      keep: "Derselbe Code zwischen den Ereignissen",
      filter: "Titel enthält"
    },
    hh: {
      title: "Haushalt",
      family: "Familie",
      carers: "Pflegekräfte",
      friends: "Freunde",
      services: "Dienste",
      other: "Sonstige",
      home_n: "{n} zu Hause",
      nobody: "Niemand zu Hause",
      unknown: "Anwesenheit unbekannt",
      on_site_done: "Gesehen",
      upcoming: "Bevorstehend",
      present: "Zu Hause",
      away: "Abwesend",
      on_site: "Vor Ort (geschätzt)",
      off_site: "Nicht vor Ort",
      last_visit: "Letzter Durchgang",
      never: "nie",
      visits: "Besuche: {d} heute · {w} in 7 T",
      slots: "Heute geplant",
      no_slot: "Heute kein Zeitfenster",
      missed: "Besuch nicht festgestellt",
      outside: "Durchgang außerhalb des Zeitfensters",
      last_opening: "Zuletzt geöffnet von",
      suspend: "Pausieren",
      resume: "Fortsetzen",
      extend: "Verlängern",
      until: "bis",
      badge_primary: "Hauptwohnsitz",
      badge_rental: "Vermietung",
      today_plan: "Heute geplante Besuche",
      today_none: "Heute kein Besuch geplant",
      manage: "Verwalten",
      pending: "Bestehender Zugang, der diesem Zuhause zugeordnet werden soll",
      empty: "Diesem Zuhause ist kein Profil zugeordnet. Füge ein Profil hinzu (Optionen der Integration) oder ordne unten einen bestehenden Zugang zu.",
      note: "„Vor Ort“ ist eine Schätzung anhand des letzten Durchgangs per Keypad oder Fingerabdruck: Nuki meldet das Verlassen nicht.",
      details: "Details zu Profilen und bestehenden Zugängen",
      existing: "Bestehender Zugang",
      d: "T"
    },
    wm: {
      clean: "Reinigungscode",
      clean_none: "Keiner",
      clean_skip: "Überspringen",
      clean_unskip: "Wiederherstellen",
      clean_regen: "Neu erzeugen",
      clean_guard: "Nuki-Schreibzugriffe: {u}/{l} pro Stunde",
      cst: {
        waiting: "wartet auf die Abreise",
        pending: "zu erstellen",
        scheduled: "geplant",
        active: "aktiv",
        ended: "beendet",
        blocked: "blockiert (Limit)",
        skipped: "übersprungen",
        too_short: "Zeitfenster zu kurz",
        overlap: "überlappender Aufenthalt"
      },
      cwin: "von {a} bis {b}",
      welcome: "Willkommensnachricht",
      welcome_t: "Fertige Willkommensnachricht",
      welcome_d: "Es wird nichts an den Gast gesendet: Kopiere die Nachricht und sende sie selbst.",
      with_code: "Zugangscode einschließen (Administrator)",
      code_note: "Der Code erscheint nur hier, nie in der Benachrichtigung oder in den Protokollen.",
      make: "Vorbereiten",
      copy: "Kopieren",
      copied: "Kopiert",
      unknown: "Unbekannte(s) Feld(er): {n}",
      no_reveal: "Die Anzeige von Codes ist in den Optionen deaktiviert.",
      notify: "Zusätzlich als dauerhafte Benachrichtigung (ohne den Code)",
      door_open: "Tür seit {n} Min. offen",
      door_left: "Tür offen gelassen",
      door_ack: "Verstanden",
      door_snooze: "{n} Min. später erinnern",
      door_acked: "bestätigt",
      door_snoozed: "zurückgestellt",
      door_strong: "Stärkerer Alarm",
      checkout: "Vorzeitige Abreise", checkout_q: "Aufenthalt jetzt beenden? Der Gastcode wird gelöscht und nicht neu erstellt.",
      reasons: {
        night: "Nachtmodus",
        away: "alle sind abwesend",
        vacation: "Urlaubsmodus",
        vacant: "leere Vermietung"
      },
      door_never: "nie",
      door_last: "Letztes Öffnen",
      reminders: "{n} Erinnerung(en)"
    },
    kind: {
      stay_cleaning: "Reinigungscode",
      cleaning: "Reinigung",
      doctor: "Arzt",
      nurse: "Pflegekraft",
      guardian: "Hausmeister",
      friends: "Freunde",
      family: "Familie",
      custom: "Benutzerdefiniert",
      temp: "Temporärer Code"
    },
    wd: {
      mon: "Mo",
      tue: "Di",
      wed: "Mi",
      thu: "Do",
      fri: "Fr",
      sat: "Sa",
      sun: "So"
    },
    st: {
      planned: "Geplant",
      active: "Aktiv",
      deleted: "Gelöscht",
      pending: "Ausstehend",
      none: "Keiner"
    },
    ls: {
      uncalibrated: "Nicht kalibriert",
      locked: "Verriegelt",
      unlocking: "Wird entriegelt …",
      unlocked: "Entriegelt",
      locking: "Wird verriegelt …",
      unlatched: "Tür offen",
      unlocked_lock_n_go: "Entriegelt (Lock ’n’ Go)",
      unlatching: "Falle wird zurückgezogen …",
      online: "Online",
      ring_to_open_active: "Ring to Open aktiv",
      open: "Offen",
      opening: "Wird geöffnet …",
      untrained: "Nicht angelernt",
      boot_run: "Startet",
      error_wrong_code: "Falscher Code",
      error_wrong_fingerprint: "Falscher Fingerabdruck",
      motor_blocked: "Motor blockiert",
      undefined: "Undefiniert",
      unknown: "Unbekannt"
    },
    ds: {
      unavailable: "Nicht verfügbar",
      deactivated: "Deaktiviert",
      closed: "Geschlossen",
      opened: "Offen",
      unknown: "Unbekannt",
      calibrating: "Wird kalibriert",
      uncalibrated: "Nicht kalibriert",
      removed: "Entfernt"
    },
    ev: {
      lock: "Verriegelt",
      unlock: "Entriegelt",
      unlatch: "Falle zurückgezogen",
      lock_n_go: "Lock ’n’ Go",
      door_opened: "Tür geöffnet",
      door_closed: "Tür geschlossen",
      door_ajar: "Tür offen gelassen",
      door_status_mismatch: "Abweichender Türzustand",
      fob_used: "Fob",
      ring: "Türklingel",
      rto_activated: "Ring to Open ein",
      rto_deactivated: "Ring to Open aus",
      opener_open: "Geöffnet (Türöffner)",
      cm_activated: "Dauermodus ein",
      cm_deactivated: "Dauermodus aus"
    },
    op: {
      title: "Opener",
      rto: "Ring to Open",
      cm: "Dauermodus",
      until: "bis {t}",
      last_ring: "Letztes Klingeln",
      suppressed: "Klingel stummgeschaltet",
      none: "—",
      on: "Ein",
      off: "Aus",
      rto_on: "RTO aktivieren",
      rto_off: "RTO deaktivieren",
      cm_on: "Dauermodus",
      cm_off: "Dauermodus beenden",
      strike: "Offen",
      confirm_strike: "Türöffner auslösen?",
      no_battery: "keine Batterie (über die Sprechanlage versorgt)"
    },
    wh: {
      active: "Echtzeit",
      registered: "Echtzeit (wartet)",
      manual: "Echtzeit (manuell)",
      not_authorized: "Webhooks nicht autorisiert",
      no_url: "Webhooks: keine URL",
      error: "Webhooks: Fehler"
    },
    actor: {
      fingerprint: "Fingerabdruck",
      profile_code: "Code eines Zugangsprofils",
      managed_code: "Aufenthaltscode",
      keypad_code: "Keypad-Code",
      app: "App",
      fob: "Fob",
      keypad_nfc: "Keypad NFC",
      button: "Taste",
      unknown: "unbekannt",
      none: ""
    },
    by_type: {
      app: "App",
      bridge: "Bridge",
      fob: "Fob",
      keypad: "Keypad",
      keypad_nfc: "Keypad NFC",
      keypad_code: "Codes",
      z_key: "Z-Key",
      virtual: "Virtuell"
    },
    tab_main: "Übersicht",
    tab_auth: "Berechtigungen",
    imp: {
      title: "Bestehender Zugang (von Nuki importiert)",
      badge: "Importiert",
      note: "Codes (mit ihren Fingerabdrücken), App-Konten, Fobs und NFC-Tags, die bereits bei Nuki vorhanden sind. Schreibgeschützt: Es wird nichts erstellt, umbenannt oder gelöscht, und die Rotation berührt sie nie.",
      st: {
        active: "Aktiv",
        disabled: "Deaktiviert",
        scheduled: "Geplant",
        expired: "Abgelaufen"
      },
      fingerprints: "Fingerabdruck/-abdrücke",
      fp_names: "Fingerabdrücke",
      passes: "Durchgang/Durchgänge erfasst",
      adopt: "Übernehmen",
      edit: "Bearbeiten",
      release: "Freigeben",
      adopt_t: "Diesen Zugang übernehmen",
      adopt_d: "Verknüpfe „{n}“ mit einem Profiltyp und/oder einer Home-Assistant-Person. Wird nur in Home Assistant gespeichert: Es wird nichts an Nuki gesendet.",
      kind: "Profiltyp",
      no_kind: "— keiner —",
      person: "Person",
      no_person: "— keiner —",
      save: "Speichern"
    },
    au: {
      title: "Alle Berechtigungen des Schlosses",
      total: "insgesamt",
      loading: "Berechtigungen werden geladen …",
      cat: {
        all: "Alle Kategorien",
        app: "App-Konten",
        keypad_code: "Keypad-Codes",
        fingerprint: "Fingerabdrücke",
        fob: "Fobs",
        badge: "NFC-Tags",
        other: "Sonstige"
      },
      cat1: {
        app: "App-Konto",
        keypad_code: "Keypad-Code",
        fob: "Fob",
        badge: "NFC-Tag",
        other: "Sonstige"
      },
      origin: {
        all: "Alle Herkünfte",
        managed: "Nuki Accès XA",
        existing: "Bestehend"
      },
      status: {
        all: "Alle Zustände",
        active: "Aktiv",
        disabled: "Deaktiviert",
        scheduled: "Geplant",
        expired: "Abgelaufen"
      },
      search: "Namen suchen …",
      last_use: "Letzte Nutzung",
      never: "nie",
      created: "Erstellt",
      remote: "Fernzugriff",
      fingerprints: "Fingerabdruck/-abdrücke",
      fp_note: "Fingerabdrücke sind nur als Eigenschaft eines Keypad-Codes sichtbar: Die Nuki-Web-API kennt keine Ressource „Fingerabdruck“ (keine Liste, kein einzelnes Löschen).",
      fp_names: "Fingerabdrücke",
      managed_note: "Automatisch verwaltet (Aufenthalt oder Profil): hier keine manuelle Aktion.",
      every_day: "täglich",
      readonly: "Schreibgeschützt für bestehende Berechtigungen. Zum Aktivieren, Deaktivieren oder Löschen: Optionen der Integration → „… bestehende Berechtigungen erlauben“.",
      names_hidden: "Namen sind ausgeblendet (Option „Namen der Berechtigungen anzeigen“).",
      disable: "Deaktivieren",
      enable: "Aktivieren",
      delete: "Löschen",
      empty: "Keine Berechtigung entspricht der Suche.",
      users: "Benutzer des Nuki-Web-Kontos",
      no_users: "Kein Benutzer sichtbar (fehlt dem Token der Konto-Scope?).",
      linked: "verknüpfte Zugänge",
      company: "Firma",
      dlg_delete_t: "Diese Berechtigung löschen?",
      dlg_delete: "„{n}“ wird dauerhaft vom Schloss entfernt. Das kann nicht rückgängig gemacht werden und betrifft nur diese einzelne Berechtigung.",
      dlg_disable_t: "Diese Berechtigung deaktivieren?",
      dlg_disable: "„{n}“ kann die Tür nicht mehr öffnen, bis sie wieder aktiviert wird (nichts wird gelöscht).",
      dlg_enable_t: "Diese Berechtigung wieder aktivieren?",
      dlg_enable: "„{n}“ kann die Tür wieder öffnen.",
      guest: "Gästeaufenthalt",
      dlg_confirm: "Bestätigen",
      from: "von",
      until: "bis",
      between: "von",
      to: "bis"
    },
    care: {
      children: "Kinder kommen nach Hause",
      home_at: "Zu Hause um {t}",
      expected: "Erwartet gegen {t}",
      mark_home: "Als zu Hause markieren",
      no_children: "Kein Kind ausgewählt (Optionen → Funktionen des Hauptwohnsitzes).",
      cs: {
        returned: "Zu Hause",
        waiting: "Erwartet",
        late: "Verspätet",
        acked: "Alarm gesehen",
        skipped: "Keine Rückkehr erwartet",
        none: "Keine Zeit festgelegt"
      },
      via: {
        code: "Code",
        fingerprint: "Fingerabdruck",
        fob: "Fob",
        app: "App",
        presence: "Anwesenheit",
        manual: "von Hand",
        unknown: ""
      },
      autolock: "Automatische Verriegelung",
      autolock_on: "Ein",
      autolock_off: "Aus",
      autolock_delay: "Verzögerung: {n} Min.",
      autolock_note: "Entriegelt nie; verriegelt nicht, wenn die Tür offen ist.",
      als: {
        off: "Aus",
        unknown: "Anwesenheit unbekannt",
        occupied: "Jemand ist zu Hause",
        waiting: "Alle sind gegangen: wartet auf die Verzögerung",
        door_open: "Tür offen gelassen: wird nicht verriegelt",
        visitor: "Ein Besucher befindet sich vermutlich im Haus",
        idle: "Bereit: verriegelt beim nächsten Verlassen"
      },
      temp: "Temporärer Code",
      temp_create: "Temporären Code erstellen",
      temp_none: "Kein aktiver temporärer Code.",
      temp_note: "Wird bei Ablauf automatisch gelöscht. Der Code wird nur Administratoren angezeigt.",
      dur: {
        "30m": "30 Min.",
        "1h": "1 Std.",
        "2h": "2 Std.",
        "4h": "4 Std.",
        day: "1 Tag"
      },
      duration: "Dauer",
      label: "Bezeichnung",
      label_ph: "Kurier, Handwerker, Besuch …",
      labels: {
        courier: "Kurier",
        craftsman: "Handwerker",
        visit: "Besuch"
      },
      single: "Einmalige Verwendung",
      single_note: "Nuki kennt keinen Einmalcode: kurzes Zeitfenster (höchstens 2 Std.), Code wird gelöscht, sobald der erste Durchgang erkannt wird.",
      make: "Code erstellen",
      made: "Code erstellt",
      valid_until: "Gültig bis {t}",
      once_hint: "Notiere ihn oder teile ihn jetzt: Er verschwindet, sobald du dies schließt.",
      share: "Teilen",
      close: "Schließen",
      share_text: "Zugangscode: {c} (gültig bis {t})",
      no_reveal: "Code nicht angezeigt: Die Anzeige von Codes ist in den Optionen deaktiviert.",
      ts: {
        active: "Aktiv",
        pending: "Ausstehend",
        used: "Verwendet",
        expired: "Abgelaufen",
        error: "Fehler: bei Nuki nicht erstellt"
      },
      ts_err_d: "Dieser Code existiert am Schloss nicht: Er öffnet die Tür nicht.",
      retry: "Erneut versuchen",
      del_t: "Diesen Code löschen?",
      del_d: "Der Code „{n}“ wird sofort vom Schloss entfernt.",
      del: "Löschen",
      vac: "Urlaubsmodus",
      vac_badge: "Urlaub",
      vac_off: "Aus",
      vac_active: "Ein",
      vac_scheduled: "Geplant",
      vac_ending: "Wird beendet",
      vs: {
        off: "Aus",
        active: "Ein",
        scheduled: "Geplant",
        ending: "Wird beendet"
      },
      vac_set: "Einrichten",
      vac_stop: "Beenden",
      vac_start: "Starten",
      vac_end: "Beenden",
      vac_dates_hint: "Leer lassen für manuelle Steuerung.",
      vac_family: "Auch die Codes der Familie pausieren",
      vac_keep: "Beizubehaltender Zugang",
      vac_keep_none: "Kein Zugang zur Auswahl.",
      vac_next: "Weiter",
      vac_preview_t: "Urlaubsmodus bestätigen",
      vac_confirm: "Einschalten",
      vac_prev: "{p} Profilcode(s) und {a} übernommene(r) Zugang/Zugänge werden pausiert (deaktiviert, nicht gelöscht); {k} bleiben erhalten.",
      vac_guard: "Übernommene Zugänge sind auf 5 Änderungen pro Stunde begrenzt: Plane etwa {h} Std. ein, um alle zu pausieren.",
      vac_skipped: "{n} übernommene(r) Zugang/Zugänge bleiben unberührt: Aktiviere in den Optionen die Verwaltung bestehender Zugänge.",
      vac_end_t: "Urlaubsmodus beenden?",
      vac_end_d: "Durch den Urlaubsmodus pausierte Zugänge werden exakt wie zuvor wiederhergestellt.",
      vac_sum: "{n} pausiert · {k} beibehalten",
      vac_wait: "{n} warten auf das Stundenlimit",
      vac_from_to: "von {a} bis {b}",
      loading: "Einen Moment …",
      watch: "Hausüberwachung",
      night: "Nachtmodus",
      night_on: "Ein",
      night_off: "Aus",
      night_win: "von {a} bis {b}",
      night_in: "Die Nacht ist aktiv",
      night_out: "Außerhalb der Nacht",
      night_note: "Verriegelt zu Beginn der Nacht, wenn die Tür geschlossen ist, und alarmiert bei Eintritten und bei einer Tür, die länger als {n} Min. offen bleibt. Entriegelt nie.",
      photo: "Foto bei jedem Eintritt",
      photo_on: "Ein",
      photo_off: "Aus",
      photo_days: "{n} T aufbewahrt",
      photo_frigate: "Frigate erkannt",
      photo_note: "Optional. Private Fotos, kurzlebige signierte Links, nach der Aufbewahrungsdauer gelöscht (hier nur für Administratoren).",
      photo_no_camera: "Fotos sind aktiviert, aber es ist keine Kamera festgelegt: Es wird kein Schnappschuss aufgenommen.",
      photo_no_notify_target: "Kein Benachrichtigungsziel: Der Schnappschuss wird nicht gesendet.",
      photo_notify_not_mobile: "Das Benachrichtigungsziel ist keine Companion-App (z. B. SMS): Das Bild kann nicht angezeigt werden. Wähle notify.mobile_app_iphone_papa.",
      entries_t: "Letzte Eintritte",
      entries_none: "Noch kein Eintritt erfasst.",
      entry_night: "Nacht",
      entry_outside: "Außerhalb des Zeitfensters",
      entry_unknown: "Nicht identifiziert",
      entry_photo: "Eintrittsfoto",
      grp: {
        family: "Familie",
        carers: "Pflegekräfte",
        friends: "Freunde",
        services: "Dienste",
        other: "Sonstige",
        temp: "Temporäre Codes",
        unknown: "Nicht identifiziert"
      },
      report_t: "Wochenbericht",
      report_on: "Automatisch",
      report_off: "Manuell",
      report_at: "{d} um {t}",
      report_last: "Zuletzt gesendet: {t}",
      report_never: "Noch nicht gesendet",
      report_send: "Bericht jetzt senden",
      report_ok: "Bericht gesendet.",
      rp_entries: "{n} Eintritt(e) in 7 Tagen",
      rp_care: "Pflegebesuche: {d} von {p} erledigt, {m} verpasst",
      rp_flags: "Außerhalb des Zeitfensters: {o} · Nachts: {n}",
      rp_temp: "Temporäre Codes: {c} erstellt, {u} verwendet",
      bat_t: "Batterieprognose",
      bat_days: "≈ {n} T verbleibend",
      bat_date: "Wechsel erwartet am {d}",
      bat_critical: "Batterie kritisch",
      bat_keypad_crit: "Keypad: Batterie kritisch",
      bat_keypad_ok: "Keypad: nur Flag (Nuki liefert keine Prozentangabe)",
      bat_why: {
        no_data: "Noch keine Messung",
        few_points: "Schätzung läuft: zu wenige Messwerte",
        short_span: "Schätzung läuft: nicht genug Verlauf",
        flat: "Keine messbare Abnahme",
        low: "Wechselstand erreicht"
      },
      bat_swap: "Batterie gewechselt: Der Trend wurde neu gestartet",
      error: "Fehler"
    },
    ed: {
      show_auth_tab: "Reiter „Berechtigungen“ (Administratoren)",
      title: "Titel",
      property: "Unterkunft",
      lock: "Verriegeln",
      auto: "Automatisch",
      show_buttons: "Bedienschaltflächen",
      show_stay: "Aufenthalt",
      show_activity: "Aktivitätsprotokoll",
      show_profiles: "Besucher & Dienste",
      show_care: "Funktionen des Hauptwohnsitzes (Kinder, Auto-Verriegelung, temporärer Code, Urlaub)",
      show_household: "Haushaltsansicht (Familie und Besucher)",
      show_imported: "Bestehende Nuki-Zugänge (importierte Profile)",
      show_map: "Kartenbereich (einklappbar)",
      show_battery: "Batterie und Status",
      activity_count: "Aktivitätseinträge",
      accent_color: "Akzentfarbe",
      language: "Sprache"
    }
  },
  it: {
    title: "Nuki Accès XA",
    online: "Online",
    offline: "Offline",
    battery: "Batteria",
    keypad: "Keypad",
    keypad_critical: "Batteria del Keypad critica",
    battery_critical: "Batteria critica",
    charging: "In carica",
    lock: "Blocca",
    unlock: "Sblocca",
    unlatch: "Apri la porta",
    lock_n_go: "Lock'n'Go",
    confirm_unlatch: "Ritirare lo scrocco?",
    yes: "Sì, ritira",
    cancel: "Annulla",
    current_stay: "Soggiorno in corso",
    next_stay: "Prossimo soggiorno",
    no_stay: "Nessun soggiorno in arrivo",
    planned_arrival: "Arrivo previsto",
    real_arrival: "Arrivo effettivo",
    departure: "Partenza",
    nights: "notte/i",
    code: "Codice",
    show_code: "Mostra il codice",
    hide_code: "Nascondi",
    copy_code: "Copia il codice",
    copied: "Codice copiato",
    code_hint: "Visibile per 30 s, poi di nuovo nascosto.",
    code_status: "Stato del codice",
    accesses: "Accessi",
    keypad_codes: "Codici Keypad",
    activity: "Attività recente",
    no_activity: "Nessuna attività recente",
    loading: "Caricamento…",
    err: {
      no_code: "Nessun codice per questo soggiorno",
      not_found: "Alloggio non trovato"
    },
    error: "Errore",
    not_found: "Alloggio o serratura non trovati",
    not_yet: "non ancora",
    door: "Porta",
    lock_state: "Serratura",
    optimistic: "conferma in corso…",
    admin_only: "Solo amministratori",
    open_for: "aperta da {n} min",
    locked_open: "aperta con serratura bloccata",
    doorsensor_critical: "batteria del sensore porta",
    profiles: "Visitatori e servizi",
    last_pass: "Ultimo passaggio",
    no_pass: "nessun passaggio finora",
    suspend: "Sospendi",
    resume: "Riprendi",
    map: "Mappa",
    no_profiles: "Nessun profilo di accesso",
    every_day: "ogni giorno",
    pst: {
      active: "Attivo",
      pending: "In attesa",
      scheduled: "Pianificato",
      waiting: "In attesa del prossimo evento",
      between: "Sospeso tra un evento e l'altro",
      suspended: "Sospeso",
      expired: "Scaduto"
    },
    cal: {
      next: "Evento",
      none: "nessun evento in arrivo",
      keep: "Stesso codice tra un evento e l'altro",
      filter: "Il titolo contiene"
    },
    hh: {
      title: "Nucleo familiare",
      family: "Famiglia",
      carers: "Assistenti",
      friends: "Amici",
      services: "Servizi",
      other: "Altri",
      home_n: "{n} in casa",
      nobody: "Nessuno in casa",
      unknown: "Presenza sconosciuta",
      on_site_done: "Visto",
      upcoming: "In arrivo",
      present: "In casa",
      away: "Fuori casa",
      on_site: "Sul posto (stima)",
      off_site: "Non sul posto",
      last_visit: "Ultimo passaggio",
      never: "mai",
      visits: "Visite: {d} oggi · {w} in 7 g",
      slots: "Previsto oggi",
      no_slot: "Nessuna fascia oraria oggi",
      missed: "Visita non rilevata",
      outside: "Passaggio fuori fascia oraria",
      last_opening: "Ultima apertura di",
      suspend: "Sospendi",
      resume: "Riprendi",
      extend: "Prolunga",
      until: "fino al",
      badge_primary: "Residenza principale",
      badge_rental: "Affitto",
      today_plan: "Visite previste oggi",
      today_none: "Nessuna visita prevista oggi",
      manage: "Gestisci",
      pending: "Accesso esistente da collegare a questa casa",
      empty: "Nessun profilo è collegato a questa casa. Aggiungi un profilo (opzioni dell'integrazione) o collega qui sotto un accesso esistente.",
      note: "«Sul posto» è una stima basata sull'ultimo passaggio con Keypad o impronta digitale: Nuki non segnala l'uscita.",
      details: "Dettagli dei profili e degli accessi esistenti",
      existing: "Accesso esistente",
      d: "g"
    },
    wm: {
      clean: "Codice di pulizia",
      clean_none: "Nessuno",
      clean_skip: "Salta",
      clean_unskip: "Ripristina",
      clean_regen: "Rigenera",
      clean_guard: "Scritture Nuki: {u}/{l} all'ora",
      cst: {
        waiting: "in attesa della partenza",
        pending: "da creare",
        scheduled: "pianificato",
        active: "attivo",
        ended: "terminato",
        blocked: "bloccato (limite)",
        skipped: "saltato",
        too_short: "fascia troppo breve",
        overlap: "soggiorno sovrapposto"
      },
      cwin: "dalle {a} alle {b}",
      welcome: "Messaggio di benvenuto",
      welcome_t: "Messaggio di benvenuto pronto",
      welcome_d: "Non viene inviato nulla all'ospite: copia il messaggio e invialo tu stesso.",
      with_code: "Includi il codice di accesso (amministratore)",
      code_note: "Il codice compare solo qui, mai nella notifica o nei log.",
      make: "Prepara",
      copy: "Copia",
      copied: "Copiato",
      unknown: "Campo/i sconosciuto/i: {n}",
      no_reveal: "La visualizzazione dei codici è disattivata nelle opzioni.",
      notify: "Anche come notifica persistente (senza il codice)",
      door_open: "Porta aperta da {n} min",
      door_left: "Porta lasciata aperta",
      door_ack: "Ricevuto",
      door_snooze: "Posticipa {n} min",
      door_acked: "confermato",
      door_snoozed: "posticipato",
      door_strong: "Allarme più forte",
      checkout: "Partenza anticipata", checkout_q: "Terminare ora il soggiorno? Il codice dell'ospite viene eliminato e non sarà ricreato.",
      reasons: {
        night: "modalità notte",
        away: "tutti sono fuori",
        vacation: "modalità vacanza",
        vacant: "affitto vuoto"
      },
      door_never: "mai",
      door_last: "Ultima apertura",
      reminders: "{n} promemoria"
    },
    kind: {
      stay_cleaning: "Codice di pulizia",
      cleaning: "Pulizia",
      doctor: "Medico",
      nurse: "Infermiere",
      guardian: "Custode",
      friends: "Amici",
      family: "Famiglia",
      custom: "Personalizzato",
      temp: "Codice temporaneo"
    },
    wd: {
      mon: "Lun",
      tue: "Mar",
      wed: "Mer",
      thu: "Gio",
      fri: "Ven",
      sat: "Sab",
      sun: "Dom"
    },
    st: {
      planned: "Pianificato",
      active: "Attivo",
      deleted: "Eliminato",
      pending: "In attesa",
      none: "Nessuno"
    },
    ls: {
      uncalibrated: "Non calibrata",
      locked: "Bloccata",
      unlocking: "Sblocco in corso…",
      unlocked: "Sbloccata",
      locking: "Blocco in corso…",
      unlatched: "Porta aperta",
      unlocked_lock_n_go: "Sbloccata (lock'n'go)",
      unlatching: "Ritiro dello scrocco in corso…",
      online: "Online",
      ring_to_open_active: "Ring to Open attivo",
      open: "Aperta",
      opening: "Apertura in corso…",
      untrained: "Non addestrata",
      boot_run: "Avvio",
      error_wrong_code: "Codice errato",
      error_wrong_fingerprint: "Impronta digitale errata",
      motor_blocked: "Motore bloccato",
      undefined: "Non definito",
      unknown: "Sconosciuto"
    },
    ds: {
      unavailable: "Non disponibile",
      deactivated: "Disattivato",
      closed: "Chiusa",
      opened: "Aperta",
      unknown: "Sconosciuto",
      calibrating: "Calibrazione in corso",
      uncalibrated: "Non calibrata",
      removed: "Rimosso"
    },
    ev: {
      lock: "Bloccata",
      unlock: "Sbloccata",
      unlatch: "Scrocco ritirato",
      lock_n_go: "Lock'n'Go",
      door_opened: "Porta aperta",
      door_closed: "Porta chiusa",
      door_ajar: "Porta lasciata aperta",
      door_status_mismatch: "Stato della porta non coerente",
      fob_used: "Fob",
      ring: "Campanello",
      rto_activated: "Ring to Open attivato",
      rto_deactivated: "Ring to Open disattivato",
      opener_open: "Aperto (serratura elettrica)",
      cm_activated: "Modalità continua attivata",
      cm_deactivated: "Modalità continua disattivata"
    },
    op: {
      title: "Opener",
      rto: "Ring to Open",
      cm: "Modalità continua",
      until: "fino alle {t}",
      last_ring: "Ultimo suono del campanello",
      suppressed: "campanello silenziato",
      none: "—",
      on: "Attivo",
      off: "Disattivato",
      rto_on: "Attiva RTO",
      rto_off: "Disattiva RTO",
      cm_on: "Modalità continua",
      cm_off: "Termina la modalità continua",
      strike: "Aperta",
      confirm_strike: "Azionare la serratura elettrica?",
      no_battery: "nessuna batteria (alimentato dal citofono)"
    },
    wh: {
      active: "Tempo reale",
      registered: "Tempo reale (in attesa)",
      manual: "Tempo reale (manuale)",
      not_authorized: "Webhook non autorizzati",
      no_url: "Webhook: nessun URL",
      error: "Webhook: errore"
    },
    actor: {
      fingerprint: "impronta digitale",
      profile_code: "codice di un profilo di accesso",
      managed_code: "codice del soggiorno",
      keypad_code: "codice Keypad",
      app: "app",
      fob: "fob",
      keypad_nfc: "Keypad NFC",
      button: "pulsante",
      unknown: "sconosciuto",
      none: ""
    },
    by_type: {
      app: "App",
      bridge: "Bridge",
      fob: "Fob",
      keypad: "Keypad",
      keypad_nfc: "Keypad NFC",
      keypad_code: "Codici",
      z_key: "Z-Key",
      virtual: "Virtuale"
    },
    tab_main: "Panoramica",
    tab_auth: "Autorizzazioni",
    imp: {
      title: "Accesso esistente (importato da Nuki)",
      badge: "Importato",
      note: "Codici (con le relative impronte digitali), account app, fob e tag NFC già presenti su Nuki. Sola lettura: non viene creato, rinominato né eliminato nulla, e la rotazione non li tocca mai.",
      st: {
        active: "Attivo",
        disabled: "Disattivato",
        scheduled: "Pianificato",
        expired: "Scaduto"
      },
      fingerprints: "impronta/e digitale/i",
      fp_names: "Impronte digitali",
      passes: "passaggio/i registrato/i",
      adopt: "Adotta",
      edit: "Modifica",
      release: "Rilascia",
      adopt_t: "Adotta questo accesso",
      adopt_d: "Collega «{n}» a un tipo di profilo e/o a una persona di Home Assistant. Memorizzato solo in Home Assistant: non viene inviato nulla a Nuki.",
      kind: "Tipo di profilo",
      no_kind: "— nessuno —",
      person: "Persona",
      no_person: "— nessuno —",
      save: "Salva"
    },
    au: {
      title: "Tutte le autorizzazioni della serratura",
      total: "in totale",
      loading: "Caricamento delle autorizzazioni…",
      cat: {
        all: "Tutte le categorie",
        app: "Account app",
        keypad_code: "Codici Keypad",
        fingerprint: "Impronte digitali",
        fob: "Fob",
        badge: "Tag NFC",
        other: "Altri"
      },
      cat1: {
        app: "Account app",
        keypad_code: "codice Keypad",
        fob: "Fob",
        badge: "Tag NFC",
        other: "Altri"
      },
      origin: {
        all: "Tutte le origini",
        managed: "Nuki Accès XA",
        existing: "Esistenti"
      },
      status: {
        all: "Tutti gli stati",
        active: "Attivo",
        disabled: "Disattivato",
        scheduled: "Pianificato",
        expired: "Scaduto"
      },
      search: "Cerca un nome…",
      last_use: "Ultimo utilizzo",
      never: "mai",
      created: "Creata",
      remote: "Accesso remoto",
      fingerprints: "impronta/e digitale/i",
      fp_note: "Le impronte digitali sono visibili solo come proprietà di un codice Keypad: l'API Web di Nuki non ha una risorsa «impronta digitale» (nessun elenco, nessuna eliminazione singola).",
      fp_names: "Impronte digitali",
      managed_note: "Gestita automaticamente (soggiorno o profilo): nessuna azione manuale qui.",
      every_day: "ogni giorno",
      readonly: "Sola lettura per le autorizzazioni esistenti. Per attivare, disattivare o eliminare: opzioni dell'integrazione → «Consenti … le autorizzazioni esistenti».",
      names_hidden: "I nomi sono nascosti (opzione «Mostra i nomi delle autorizzazioni»).",
      disable: "Disattiva",
      enable: "Attiva",
      delete: "Elimina",
      empty: "Nessuna autorizzazione corrisponde.",
      users: "Utenti dell'account Nuki Web",
      no_users: "Nessun utente visibile (manca lo scope dell'account nel token?).",
      linked: "accessi collegati",
      company: "azienda",
      dlg_delete_t: "Eliminare questa autorizzazione?",
      dlg_delete: "«{n}» verrà rimossa definitivamente dalla serratura. L'operazione non può essere annullata e riguarda solo questa singola autorizzazione.",
      dlg_disable_t: "Disattivare questa autorizzazione?",
      dlg_disable: "«{n}» non potrà più aprire la porta finché non verrà riattivata (nulla viene cancellato).",
      dlg_enable_t: "Riattivare questa autorizzazione?",
      dlg_enable: "«{n}» potrà di nuovo aprire la porta.",
      guest: "soggiorno di ospiti",
      dlg_confirm: "Conferma",
      from: "dal",
      until: "fino al",
      between: "dal",
      to: "al"
    },
    care: {
      children: "Bambini che rientrano a casa",
      home_at: "A casa alle {t}",
      expected: "Previsto verso le {t}",
      mark_home: "Segna come rientrato",
      no_children: "Nessun bambino selezionato (Opzioni → Funzioni della residenza principale).",
      cs: {
        returned: "A casa",
        waiting: "Previsto",
        late: "In ritardo",
        acked: "Allarme visto",
        skipped: "Nessun rientro previsto",
        none: "Nessun orario impostato"
      },
      via: {
        code: "codice",
        fingerprint: "impronta digitale",
        fob: "fob",
        app: "app",
        presence: "presenza",
        manual: "a mano",
        unknown: ""
      },
      autolock: "Blocco automatico",
      autolock_on: "Attivo",
      autolock_off: "Disattivato",
      autolock_delay: "Ritardo: {n} min",
      autolock_note: "Non sblocca mai; non blocca se la porta è aperta.",
      als: {
        off: "Disattivato",
        unknown: "Presenza sconosciuta",
        occupied: "Qualcuno è in casa",
        waiting: "Tutti sono usciti: in attesa del ritardo",
        door_open: "Porta lasciata aperta: nessun blocco",
        visitor: "Si stima che un visitatore sia all'interno",
        idle: "Pronto: blocca alla prossima uscita"
      },
      temp: "Codice temporaneo",
      temp_create: "Crea un codice temporaneo",
      temp_none: "Nessun codice temporaneo attivo.",
      temp_note: "Eliminato automaticamente alla scadenza. Il codice è mostrato solo agli amministratori.",
      dur: {
        "30m": "30 min",
        "1h": "1 h",
        "2h": "2 h",
        "4h": "4 h",
        day: "1 giorno"
      },
      duration: "Durata",
      label: "Etichetta",
      label_ph: "Corriere, Artigiano, Visita…",
      labels: {
        courier: "Corriere",
        craftsman: "Artigiano",
        visit: "Visita"
      },
      single: "Monouso",
      single_note: "Nuki non ha un codice monouso: finestra breve (al massimo 2 h), codice eliminato non appena viene rilevato il primo passaggio.",
      make: "Crea il codice",
      made: "Codice creato",
      valid_until: "Valido fino alle {t}",
      once_hint: "Annotalo o condividilo adesso: scompare quando chiudi questa finestra.",
      share: "Condividi",
      close: "Chiudi",
      share_text: "Codice di accesso: {c} (valido fino alle {t})",
      no_reveal: "Codice non mostrato: la visualizzazione dei codici è disattivata nelle opzioni.",
      ts: {
        active: "Attivo",
        pending: "In attesa",
        used: "Usato",
        expired: "Scaduto",
        error: "Errore: non creato su Nuki"
      },
      ts_err_d: "Questo codice non esiste sulla serratura: non apre la porta.",
      retry: "Riprova",
      del_t: "Eliminare questo codice?",
      del_d: "Il codice «{n}» verrà rimosso subito dalla serratura.",
      del: "Elimina",
      vac: "Modalità vacanza",
      vac_badge: "Vacanza",
      vac_off: "Disattivato",
      vac_active: "Attivo",
      vac_scheduled: "Pianificato",
      vac_ending: "In chiusura",
      vs: {
        off: "Disattivato",
        active: "Attivo",
        scheduled: "Pianificato",
        ending: "In chiusura"
      },
      vac_set: "Configura",
      vac_stop: "Termina",
      vac_start: "Avvia",
      vac_end: "Termina",
      vac_dates_hint: "Lascia vuoto per il controllo manuale.",
      vac_family: "Sospendi anche i codici della famiglia",
      vac_keep: "Accesso da mantenere",
      vac_keep_none: "Nessun accesso tra cui scegliere.",
      vac_next: "Continua",
      vac_preview_t: "Conferma la modalità vacanza",
      vac_confirm: "Attiva",
      vac_prev: "{p} codice/i profilo e {a} accesso/i adottato/i verranno sospesi (disattivati, non eliminati); {k} mantenuti.",
      vac_guard: "Gli accessi adottati sono limitati a 5 modifiche all'ora: prevedi circa {h} h per sospenderli tutti.",
      vac_skipped: "{n} accesso/i adottato/i non verrà/anno toccato/i: attiva la gestione degli accessi esistenti nelle opzioni.",
      vac_end_t: "Terminare la modalità vacanza?",
      vac_end_d: "Gli accessi sospesi dalla modalità vacanza verranno ripristinati esattamente come prima.",
      vac_sum: "{n} sospesi · {k} mantenuti",
      vac_wait: "{n} in attesa del limite orario",
      vac_from_to: "dalle {a} alle {b}",
      loading: "Un momento…",
      watch: "Sorveglianza della casa",
      night: "Modalità notte",
      night_on: "Attivo",
      night_off: "Disattivato",
      night_win: "dalle {a} alle {b}",
      night_in: "La notte è in corso",
      night_out: "Fuori dalla notte",
      night_note: "Blocca all'inizio della notte se la porta è chiusa, avvisa in caso di ingressi e di una porta rimasta aperta per più di {n} min. Non sblocca mai.",
      photo: "Foto a ogni ingresso",
      photo_on: "Attivo",
      photo_off: "Disattivato",
      photo_days: "conservata {n} g",
      photo_frigate: "Frigate rilevato",
      photo_note: "Facoltativo. Foto private, link firmati di breve durata, eliminate dopo il periodo di conservazione (qui solo per gli amministratori).",
      photo_no_camera: "Le foto sono attive ma non è impostata alcuna telecamera: non verrà scattata alcuna istantanea.",
      photo_no_notify_target: "Nessun destinatario di notifica: l'istantanea non verrà inviata.",
      photo_notify_not_mobile: "Il destinatario della notifica non è un'app Companion (ad es. SMS): l'immagine non può essere mostrata. Scegli notify.mobile_app_iphone_papa.",
      entries_t: "Ultimi ingressi",
      entries_none: "Nessun ingresso registrato finora.",
      entry_night: "Notte",
      entry_outside: "Fuori fascia",
      entry_unknown: "Non identificato",
      entry_photo: "Foto dell'ingresso",
      grp: {
        family: "Famiglia",
        carers: "Assistenti",
        friends: "Amici",
        services: "Servizi",
        other: "Altri",
        temp: "Codici temporanei",
        unknown: "Non identificato"
      },
      report_t: "Report settimanale",
      report_on: "Automatico",
      report_off: "Manuale",
      report_at: "{d} alle {t}",
      report_last: "Ultimo invio: {t}",
      report_never: "Non ancora inviato",
      report_send: "Invia il report ora",
      report_ok: "Report inviato.",
      rp_entries: "{n} ingresso/i in 7 giorni",
      rp_care: "Visite di assistenza: {d} effettuate su {p}, {m} mancate",
      rp_flags: "Fuori fascia: {o} · Di notte: {n}",
      rp_temp: "Codici temporanei: {c} creati, {u} usati",
      bat_t: "Previsione della batteria",
      bat_days: "≈ {n} g rimanenti",
      bat_date: "Sostituzione prevista il {d}",
      bat_critical: "Batteria critica",
      bat_keypad_crit: "Keypad: batteria critica",
      bat_keypad_ok: "Keypad: solo flag (Nuki non fornisce la percentuale)",
      bat_why: {
        no_data: "Nessuna lettura finora",
        few_points: "Stima in corso: troppe poche letture",
        short_span: "Stima in corso: storico insufficiente",
        flat: "Nessuna diminuzione misurabile",
        low: "Livello di sostituzione raggiunto"
      },
      bat_swap: "Batteria sostituita: la tendenza è ripartita",
      error: "Errore"
    },
    ed: {
      show_auth_tab: "Scheda Autorizzazioni (amministratori)",
      title: "Titolo",
      property: "Alloggio",
      lock: "Blocca",
      auto: "Automatico",
      show_buttons: "Pulsanti di controllo",
      show_stay: "Soggiorno",
      show_activity: "Registro attività",
      show_profiles: "Visitatori e servizi",
      show_care: "Funzioni della residenza principale (bambini, blocco automatico, codice temporaneo, vacanza)",
      show_household: "Vista del nucleo familiare (famiglia e visitatori)",
      show_imported: "Accessi Nuki esistenti (profili importati)",
      show_map: "Sezione mappa (comprimibile)",
      show_battery: "Batteria e stato",
      activity_count: "Voci di attività",
      accent_color: "Colore di risalto",
      language: "Lingua"
    }
  },
  nl: {
    title: "Nuki Accès XA",
    online: "Online",
    offline: "Offline",
    battery: "Batterij",
    keypad: "Keypad",
    keypad_critical: "Keypad-batterij kritiek",
    battery_critical: "Batterij kritiek",
    charging: "Laden",
    lock: "Vergrendelen",
    unlock: "Ontgrendelen",
    unlatch: "Deur openen",
    lock_n_go: "Lock'n'Go",
    confirm_unlatch: "Dagschoot intrekken?",
    yes: "Ja, intrekken",
    cancel: "Annuleren",
    current_stay: "Huidig verblijf",
    next_stay: "Volgend verblijf",
    no_stay: "Geen aankomend verblijf",
    planned_arrival: "Geplande aankomst",
    real_arrival: "Werkelijke aankomst",
    departure: "Vertrek",
    nights: "nacht(en)",
    code: "Code",
    show_code: "Code tonen",
    hide_code: "Verbergen",
    copy_code: "Code kopiëren",
    copied: "Code gekopieerd",
    code_hint: "30 s zichtbaar, daarna weer verborgen.",
    code_status: "Codestatus",
    accesses: "Toegangen",
    keypad_codes: "Keypad-codes",
    activity: "Recente activiteit",
    no_activity: "Geen recente activiteit",
    loading: "Laden…",
    err: {
      no_code: "Geen code voor dit verblijf",
      not_found: "Accommodatie niet gevonden"
    },
    error: "Fout",
    not_found: "Accommodatie of slot niet gevonden",
    not_yet: "nog niet",
    door: "Deur",
    lock_state: "Slot",
    optimistic: "bevestigen…",
    admin_only: "Alleen beheerders",
    open_for: "al {n} min open",
    locked_open: "open terwijl vergrendeld",
    doorsensor_critical: "batterij van de deursensor",
    profiles: "Bezoekers & diensten",
    last_pass: "Laatste doorgang",
    no_pass: "nog geen doorgang",
    suspend: "Onderbreken",
    resume: "Hervatten",
    map: "Kaart",
    no_profiles: "Geen toegangsprofiel",
    every_day: "elke dag",
    pst: {
      active: "Actief",
      pending: "In afwachting",
      scheduled: "Gepland",
      waiting: "Wacht op de volgende gebeurtenis",
      between: "Onderbroken tussen gebeurtenissen",
      suspended: "Onderbroken",
      expired: "Verlopen"
    },
    cal: {
      next: "Gebeurtenis",
      none: "geen aankomende gebeurtenis",
      keep: "Dezelfde code tussen gebeurtenissen",
      filter: "Titel bevat"
    },
    hh: {
      title: "Huishouden",
      family: "Familie",
      carers: "Zorgverleners",
      friends: "Vrienden",
      services: "Diensten",
      other: "Overig",
      home_n: "{n} thuis",
      nobody: "Niemand thuis",
      unknown: "Aanwezigheid onbekend",
      on_site_done: "Gezien",
      upcoming: "Aankomend",
      present: "Thuis",
      away: "Weg",
      on_site: "Ter plaatse (geschat)",
      off_site: "Niet ter plaatse",
      last_visit: "Laatste doorgang",
      never: "nooit",
      visits: "Bezoeken: {d} vandaag · {w} in 7 d",
      slots: "Vandaag gepland",
      no_slot: "Vandaag geen tijdvak",
      missed: "Bezoek niet gezien",
      outside: "Doorgang buiten het tijdvak",
      last_opening: "Laatst geopend door",
      suspend: "Onderbreken",
      resume: "Hervatten",
      extend: "Verlengen",
      until: "tot",
      badge_primary: "Hoofdwoning",
      badge_rental: "Verhuur",
      today_plan: "Vandaag geplande bezoeken",
      today_none: "Vandaag geen bezoek gepland",
      manage: "Beheren",
      pending: "Bestaande toegang om aan dit huis te koppelen",
      empty: "Er is geen profiel aan dit huis gekoppeld. Voeg een profiel toe (opties van de integratie) of koppel hieronder een bestaande toegang.",
      note: "«Ter plaatse» is een schatting op basis van de laatste doorgang met Keypad of vingerafdruk: Nuki meldt het vertrek niet.",
      details: "Details van profielen en bestaande toegang",
      existing: "Bestaande toegang",
      d: "d"
    },
    wm: {
      clean: "Schoonmaakcode",
      clean_none: "Geen",
      clean_skip: "Overslaan",
      clean_unskip: "Herstellen",
      clean_regen: "Opnieuw genereren",
      clean_guard: "Nuki-schrijfacties: {u}/{l} per uur",
      cst: {
        waiting: "wacht op vertrek",
        pending: "aan te maken",
        scheduled: "gepland",
        active: "actief",
        ended: "beëindigd",
        blocked: "geblokkeerd (limiet)",
        skipped: "overgeslagen",
        too_short: "tijdvak te kort",
        overlap: "overlappend verblijf"
      },
      cwin: "van {a} tot {b}",
      welcome: "Welkomstbericht",
      welcome_t: "Kant-en-klaar welkomstbericht",
      welcome_d: "Er wordt niets naar de gast gestuurd: kopieer het bericht en verstuur het zelf.",
      with_code: "Toegangscode opnemen (beheerder)",
      code_note: "De code verschijnt alleen hier, nooit in de melding of de logboeken.",
      make: "Voorbereiden",
      copy: "Kopiëren",
      copied: "Gekopieerd",
      unknown: "Onbekende veld(en): {n}",
      no_reveal: "De weergave van codes is uitgeschakeld in de opties.",
      notify: "Ook als permanente melding (zonder de code)",
      door_open: "Deur al {n} min open",
      door_left: "Deur open gelaten",
      door_ack: "Begrepen",
      door_snooze: "Sluimeren {n} min",
      door_acked: "bevestigd",
      door_snoozed: "gesluimerd",
      door_strong: "Sterkere melding",
      checkout: "Vroegtijdig vertrek", checkout_q: "Het verblijf nu beëindigen? De gastcode wordt verwijderd en niet opnieuw aangemaakt.",
      reasons: {
        night: "nachtmodus",
        away: "iedereen is weg",
        vacation: "vakantiemodus",
        vacant: "lege verhuur"
      },
      door_never: "nooit",
      door_last: "Laatste opening",
      reminders: "{n} herinnering(en)"
    },
    kind: {
      stay_cleaning: "Schoonmaakcode",
      cleaning: "Schoonmaak",
      doctor: "Arts",
      nurse: "Verpleegkundige",
      guardian: "Conciërge",
      friends: "Vrienden",
      family: "Familie",
      custom: "Aangepast",
      temp: "Tijdelijke code"
    },
    wd: {
      mon: "ma",
      tue: "di",
      wed: "wo",
      thu: "do",
      fri: "vr",
      sat: "za",
      sun: "zo"
    },
    st: {
      planned: "Gepland",
      active: "Actief",
      deleted: "Verwijderd",
      pending: "In afwachting",
      none: "Geen"
    },
    ls: {
      uncalibrated: "Niet gekalibreerd",
      locked: "Vergrendeld",
      unlocking: "Wordt ontgrendeld…",
      unlocked: "Ontgrendeld",
      locking: "Wordt vergrendeld…",
      unlatched: "Deur open",
      unlocked_lock_n_go: "Ontgrendeld (lock'n'go)",
      unlatching: "Dagschoot wordt ingetrokken…",
      online: "Online",
      ring_to_open_active: "Ring to Open actief",
      open: "Open",
      opening: "Wordt geopend…",
      untrained: "Niet getraind",
      boot_run: "Start op",
      error_wrong_code: "Verkeerde code",
      error_wrong_fingerprint: "Verkeerde vingerafdruk",
      motor_blocked: "Motor geblokkeerd",
      undefined: "Ongedefinieerd",
      unknown: "Onbekend"
    },
    ds: {
      unavailable: "Niet beschikbaar",
      deactivated: "Gedeactiveerd",
      closed: "Dicht",
      opened: "Open",
      unknown: "Onbekend",
      calibrating: "Wordt gekalibreerd",
      uncalibrated: "Niet gekalibreerd",
      removed: "Verwijderd"
    },
    ev: {
      lock: "Vergrendeld",
      unlock: "Ontgrendeld",
      unlatch: "Dagschoot ingetrokken",
      lock_n_go: "Lock'n'Go",
      door_opened: "Deur geopend",
      door_closed: "Deur gesloten",
      door_ajar: "Deur open gelaten",
      door_status_mismatch: "Afwijkende deurstatus",
      fob_used: "Fob",
      ring: "Deurbel",
      rto_activated: "Ring to Open aan",
      rto_deactivated: "Ring to Open uit",
      opener_open: "Geopend (deuropener)",
      cm_activated: "Continue modus aan",
      cm_deactivated: "Continue modus uit"
    },
    op: {
      title: "Opener",
      rto: "Ring to Open",
      cm: "Continue modus",
      until: "tot {t}",
      last_ring: "Laatste bel",
      suppressed: "deurbel gedempt",
      none: "—",
      on: "Aan",
      off: "Uit",
      rto_on: "RTO inschakelen",
      rto_off: "RTO uitschakelen",
      cm_on: "Continue modus",
      cm_off: "Continue modus beëindigen",
      strike: "Open",
      confirm_strike: "Elektrische deuropener activeren?",
      no_battery: "geen batterij (gevoed door de intercom)"
    },
    wh: {
      active: "Realtime",
      registered: "Realtime (wacht)",
      manual: "Realtime (handmatig)",
      not_authorized: "Webhooks niet geautoriseerd",
      no_url: "Webhooks: geen URL",
      error: "Webhooks: fout"
    },
    actor: {
      fingerprint: "vingerafdruk",
      profile_code: "code van een toegangsprofiel",
      managed_code: "verblijfscode",
      keypad_code: "Keypad-code",
      app: "app",
      fob: "fob",
      keypad_nfc: "Keypad NFC",
      button: "knop",
      unknown: "onbekend",
      none: ""
    },
    by_type: {
      app: "App",
      bridge: "Bridge",
      fob: "Fob",
      keypad: "Keypad",
      keypad_nfc: "Keypad NFC",
      keypad_code: "Codes",
      z_key: "Z-Key",
      virtual: "Virtueel"
    },
    tab_main: "Overzicht",
    tab_auth: "Autorisaties",
    imp: {
      title: "Bestaande toegang (geïmporteerd uit Nuki)",
      badge: "Geïmporteerd",
      note: "Codes (met hun vingerafdrukken), app-accounts, fobs en NFC-tags die al bij Nuki staan. Alleen-lezen: er wordt niets aangemaakt, hernoemd of verwijderd, en de rotatie raakt ze nooit aan.",
      st: {
        active: "Actief",
        disabled: "Uitgeschakeld",
        scheduled: "Gepland",
        expired: "Verlopen"
      },
      fingerprints: "vingerafdruk(ken)",
      fp_names: "Vingerafdrukken",
      passes: "doorgang(en) gevolgd",
      adopt: "Overnemen",
      edit: "Bewerken",
      release: "Vrijgeven",
      adopt_t: "Deze toegang overnemen",
      adopt_d: "Koppel «{n}» aan een profieltype en/of een Home Assistant-persoon. Alleen opgeslagen in Home Assistant: er wordt niets naar Nuki gestuurd.",
      kind: "Profieltype",
      no_kind: "— geen —",
      person: "Persoon",
      no_person: "— geen —",
      save: "Opslaan"
    },
    au: {
      title: "Alle autorisaties van het slot",
      total: "in totaal",
      loading: "Autorisaties laden…",
      cat: {
        all: "Alle categorieën",
        app: "App-accounts",
        keypad_code: "Keypad-codes",
        fingerprint: "Vingerafdrukken",
        fob: "Fobs",
        badge: "NFC-tags",
        other: "Overig"
      },
      cat1: {
        app: "App-account",
        keypad_code: "Keypad-code",
        fob: "Fob",
        badge: "NFC-tag",
        other: "Overig"
      },
      origin: {
        all: "Alle herkomsten",
        managed: "Nuki Accès XA",
        existing: "Bestaand"
      },
      status: {
        all: "Alle statussen",
        active: "Actief",
        disabled: "Uitgeschakeld",
        scheduled: "Gepland",
        expired: "Verlopen"
      },
      search: "Zoek een naam…",
      last_use: "Laatste gebruik",
      never: "nooit",
      created: "Aangemaakt",
      remote: "Toegang op afstand",
      fingerprints: "vingerafdruk(ken)",
      fp_note: "Vingerafdrukken zijn alleen zichtbaar als eigenschap van een Keypad-code: de Nuki Web API heeft geen resource «vingerafdruk» (geen lijst, geen individueel verwijderen).",
      fp_names: "Vingerafdrukken",
      managed_note: "Automatisch beheerd (verblijf of profiel): hier geen handmatige actie.",
      every_day: "elke dag",
      readonly: "Alleen-lezen voor bestaande autorisaties. Om in te schakelen, uit te schakelen of te verwijderen: opties van de integratie → «… bestaande autorisaties toestaan».",
      names_hidden: "Namen zijn verborgen (optie «Namen van autorisaties tonen»).",
      disable: "Uitschakelen",
      enable: "Inschakelen",
      delete: "Verwijderen",
      empty: "Geen autorisatie komt overeen.",
      users: "Gebruikers van het Nuki Web-account",
      no_users: "Geen gebruiker zichtbaar (ontbreekt de account-scope in het token?).",
      linked: "gekoppelde toegangen",
      company: "bedrijf",
      dlg_delete_t: "Deze autorisatie verwijderen?",
      dlg_delete: "«{n}» wordt definitief van het slot verwijderd. Dit kan niet ongedaan worden gemaakt en betreft alleen deze ene autorisatie.",
      dlg_disable_t: "Deze autorisatie uitschakelen?",
      dlg_disable: "«{n}» kan de deur niet meer openen tot deze weer wordt ingeschakeld (er wordt niets gewist).",
      dlg_enable_t: "Deze autorisatie weer inschakelen?",
      dlg_enable: "«{n}» kan de deur weer openen.",
      guest: "gastverblijf",
      dlg_confirm: "Bevestigen",
      from: "van",
      until: "tot",
      between: "van",
      to: "tot"
    },
    care: {
      children: "Kinderen komen thuis",
      home_at: "Thuis om {t}",
      expected: "Verwacht rond {t}",
      mark_home: "Als thuis markeren",
      no_children: "Geen kind geselecteerd (Opties → Functies van de hoofdwoning).",
      cs: {
        returned: "Thuis",
        waiting: "Verwacht",
        late: "Te laat",
        acked: "Melding gezien",
        skipped: "Geen thuiskomst verwacht",
        none: "Geen tijd ingesteld"
      },
      via: {
        code: "code",
        fingerprint: "vingerafdruk",
        fob: "fob",
        app: "app",
        presence: "aanwezigheid",
        manual: "met de hand",
        unknown: ""
      },
      autolock: "Automatisch vergrendelen",
      autolock_on: "Aan",
      autolock_off: "Uit",
      autolock_delay: "Vertraging: {n} min",
      autolock_note: "Ontgrendelt nooit; vergrendelt niet als de deur open staat.",
      als: {
        off: "Uit",
        unknown: "Aanwezigheid onbekend",
        occupied: "Er is iemand thuis",
        waiting: "Iedereen is weg: wacht op de vertraging",
        door_open: "Deur open gelaten: niet vergrendelen",
        visitor: "Een bezoeker is naar schatting binnen",
        idle: "Klaar: vergrendelt bij het volgende vertrek"
      },
      temp: "Tijdelijke code",
      temp_create: "Tijdelijke code aanmaken",
      temp_none: "Geen actieve tijdelijke code.",
      temp_note: "Wordt automatisch verwijderd bij het verlopen. De code wordt alleen aan beheerders getoond.",
      dur: {
        "30m": "30 min",
        "1h": "1 uur",
        "2h": "2 uur",
        "4h": "4 uur",
        day: "1 dag"
      },
      duration: "Duur",
      label: "Label",
      label_ph: "Koerier, Vakman, Bezoek…",
      labels: {
        courier: "Koerier",
        craftsman: "Vakman",
        visit: "Bezoek"
      },
      single: "Eenmalig gebruik",
      single_note: "Nuki kent geen eenmalige code: kort venster (hoogstens 2 uur), code wordt verwijderd zodra de eerste doorgang wordt gedetecteerd.",
      make: "Code aanmaken",
      made: "Code aangemaakt",
      valid_until: "Geldig tot {t}",
      once_hint: "Noteer of deel hem nu: hij verdwijnt wanneer je dit sluit.",
      share: "Delen",
      close: "Sluiten",
      share_text: "Toegangscode: {c} (geldig tot {t})",
      no_reveal: "Code niet getoond: de weergave van codes is uitgeschakeld in de opties.",
      ts: {
        active: "Actief",
        pending: "In afwachting",
        used: "Gebruikt",
        expired: "Verlopen",
        error: "Fout: niet aangemaakt bij Nuki"
      },
      ts_err_d: "Deze code bestaat niet op het slot: hij opent de deur niet.",
      retry: "Opnieuw proberen",
      del_t: "Deze code verwijderen?",
      del_d: "De code «{n}» wordt direct van het slot verwijderd.",
      del: "Verwijderen",
      vac: "Vakantiemodus",
      vac_badge: "Vakantie",
      vac_off: "Uit",
      vac_active: "Aan",
      vac_scheduled: "Gepland",
      vac_ending: "Wordt beëindigd",
      vs: {
        off: "Uit",
        active: "Aan",
        scheduled: "Gepland",
        ending: "Wordt beëindigd"
      },
      vac_set: "Instellen",
      vac_stop: "Beëindigen",
      vac_start: "Starten",
      vac_end: "Beëindigen",
      vac_dates_hint: "Leeg laten voor handmatige bediening.",
      vac_family: "Ook de codes van de familie onderbreken",
      vac_keep: "Te behouden toegang",
      vac_keep_none: "Geen toegang om uit te kiezen.",
      vac_next: "Doorgaan",
      vac_preview_t: "Vakantiemodus bevestigen",
      vac_confirm: "Inschakelen",
      vac_prev: "{p} profielcode(s) en {a} overgenomen toegang(en) worden onderbroken (uitgeschakeld, niet verwijderd); {k} behouden.",
      vac_guard: "Overgenomen toegangen zijn beperkt tot 5 wijzigingen per uur: reken op ongeveer {h} uur om ze allemaal te onderbreken.",
      vac_skipped: "{n} overgenomen toegang(en) worden niet aangeraakt: schakel het beheer van bestaande toegang in via de opties.",
      vac_end_t: "Vakantiemodus beëindigen?",
      vac_end_d: "Toegangen die door de vakantiemodus zijn onderbroken, worden precies zoals voorheen hersteld.",
      vac_sum: "{n} onderbroken · {k} behouden",
      vac_wait: "{n} wachten op de uurlimiet",
      vac_from_to: "van {a} tot {b}",
      loading: "Een ogenblik…",
      watch: "Huisbewaking",
      night: "Nachtmodus",
      night_on: "Aan",
      night_off: "Uit",
      night_win: "van {a} tot {b}",
      night_in: "De nacht is actief",
      night_out: "Buiten de nacht",
      night_note: "Vergrendelt aan het begin van de nacht als de deur dicht is, meldt binnenkomsten en een deur die langer dan {n} min open staat. Ontgrendelt nooit.",
      photo: "Foto bij elke binnenkomst",
      photo_on: "Aan",
      photo_off: "Uit",
      photo_days: "{n} d bewaard",
      photo_frigate: "Frigate gedetecteerd",
      photo_note: "Optioneel. Privéfoto's, kortlevende ondertekende links, verwijderd na de bewaarperiode (hier alleen voor beheerders).",
      photo_no_camera: "Foto's staan aan maar er is geen camera ingesteld: er wordt geen momentopname gemaakt.",
      photo_no_notify_target: "Geen meldingsdoel: de momentopname wordt niet verstuurd.",
      photo_notify_not_mobile: "Het meldingsdoel is geen Companion-app (bijv. sms): de afbeelding kan niet worden getoond. Kies notify.mobile_app_iphone_papa.",
      entries_t: "Laatste binnenkomsten",
      entries_none: "Nog geen binnenkomst vastgelegd.",
      entry_night: "Nacht",
      entry_outside: "Buiten tijdvak",
      entry_unknown: "Niet geïdentificeerd",
      entry_photo: "Foto van binnenkomst",
      grp: {
        family: "Familie",
        carers: "Zorgverleners",
        friends: "Vrienden",
        services: "Diensten",
        other: "Overig",
        temp: "Tijdelijke codes",
        unknown: "Niet geïdentificeerd"
      },
      report_t: "Weekrapport",
      report_on: "Automatisch",
      report_off: "Handmatig",
      report_at: "{d} om {t}",
      report_last: "Laatst verstuurd: {t}",
      report_never: "Nog niet verstuurd",
      report_send: "Rapport nu versturen",
      report_ok: "Rapport verstuurd.",
      rp_entries: "{n} binnenkomst(en) in 7 dagen",
      rp_care: "Zorgbezoeken: {d} uitgevoerd van {p}, {m} gemist",
      rp_flags: "Buiten tijdvak: {o} · 's Nachts: {n}",
      rp_temp: "Tijdelijke codes: {c} aangemaakt, {u} gebruikt",
      bat_t: "Batterijprognose",
      bat_days: "≈ {n} d resterend",
      bat_date: "Vervanging verwacht op {d}",
      bat_critical: "Batterij kritiek",
      bat_keypad_crit: "Keypad: batterij kritiek",
      bat_keypad_ok: "Keypad: alleen vlag (Nuki geeft geen percentage)",
      bat_why: {
        no_data: "Nog geen meting",
        few_points: "Schatting bezig: te weinig metingen",
        short_span: "Schatting bezig: niet genoeg geschiedenis",
        flat: "Geen meetbare daling",
        low: "Vervangingsniveau bereikt"
      },
      bat_swap: "Batterij vervangen: de trend is opnieuw gestart",
      error: "Fout"
    },
    ed: {
      show_auth_tab: "Tabblad Autorisaties (beheerders)",
      title: "Titel",
      property: "Accommodatie",
      lock: "Vergrendelen",
      auto: "Automatisch",
      show_buttons: "Bedieningsknoppen",
      show_stay: "Verblijf",
      show_activity: "Activiteitenlogboek",
      show_profiles: "Bezoekers & diensten",
      show_care: "Functies van de hoofdwoning (kinderen, automatisch vergrendelen, tijdelijke code, vakantie)",
      show_household: "Huishoudweergave (familie en bezoekers)",
      show_imported: "Bestaande Nuki-toegang (geïmporteerde profielen)",
      show_map: "Kaartgedeelte (inklapbaar)",
      show_battery: "Batterij en status",
      activity_count: "Activiteitsvermeldingen",
      accent_color: "Accentkleur",
      language: "Taal"
    }
  },
};
const NAC_ICON = {
  locked: "mdi:lock", unlocked: "mdi:lock-open-variant", unlatched: "mdi:lock-open", unlocking: "mdi:lock-clock",
  locking: "mdi:lock-clock", unlatching: "mdi:lock-clock", motor_blocked: "mdi:lock-alert", uncalibrated: "mdi:lock-alert",
};
const nacEsc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
function nacLang(hass, cfg) {
  const l = (cfg && cfg.language) || (hass && (hass.locale?.language || hass.language)) || "en";
  const s = String(l).toLowerCase().slice(0, 2);
  return s === "fr" || s === "de" || s === "it" || s === "nl" ? s : "en";
}

/* Format des dates : langue de l'interface Home Assistant (hass.locale.language, ex. « fr », « en-GB ») ou « language » de la carte,
 * et préférence 12 h / 24 h de l'utilisateur (hass.locale.time_format). Le dictionnaire de textes couvre fr / en / de / it / nl (repli : en). */
const nacLocale = (hass, cfg) => (cfg && cfg.language) || (hass && (hass.locale?.language || hass.language)) || "en";
const nacDt = (hass, o) => { const tf = hass && hass.locale && hass.locale.time_format; return tf === "12" ? { ...o, hourCycle: "h12" } : tf === "24" ? { ...o, hourCycle: "h23" } : o; };

class NukiAccesXaCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._data = null; this._error = null; this._timer = null; this._confirm = false;
    this._code = null; this._codeTimer = null; this._busy = false; this._lastFetch = 0; this._mapOpen = false; this._mapHandle = null;
    this._tab = "main"; this._care = { dlg: null }; this._auth = null; this._authLoading = false; this._dialog = null;
    this._flt = { cat: "all", origin: "all", status: "all", q: "" };
  }
  setConfig(config) {
    this._config = { show_auth_tab: true, show_buttons: true, show_stay: true, show_activity: true, show_battery: true, show_profiles: true, show_household: true, show_care: true, show_imported: true, show_map: true, activity_count: 5, ...config };
    this._render();
  }
  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first || Date.now() - this._lastFetch > 30000) this._load();
  }
  connectedCallback() { this._timer = setInterval(() => this._load(), 60000); }
  disconnectedCallback() { clearInterval(this._timer); clearTimeout(this._codeTimer); clearTimeout(this._careTimer); if (this._mapHandle) { this._mapHandle.destroy(); this._mapHandle = null; } }
  getCardSize() { return 6; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }
  static getConfigElement() { return document.createElement("nuki-accesxa-card-editor"); }
  static getStubConfig() { return { show_buttons: true, show_stay: true, show_activity: true, show_battery: true }; }

  async _load() {
    if (!this._hass || this._loading) return;
    this._loading = true;
    try {
      this._data = await this._hass.callWS({ type: "nuki_accesxa/overview" });
      this._error = null; this._lastFetch = Date.now();
    } catch (e) { this._error = e?.message || String(e); }
    this._loading = false;
    this._render();
    if (this._tab === "auth") this._loadAuth();
  }
  async _loadAuth() {
    if (!this._hass || this._authLoading) return;
    this._authLoading = true;
    const { lockId } = this._pick();
    try {
      this._auth = await this._hass.callWS({ type: "nuki_accesxa/authorizations", ...(lockId ? { lock_id: lockId } : {}) });
      this._error = null;
    } catch (e) { this._error = e?.message || String(e); }
    this._authLoading = false;
    this._render();
  }
  _pick() {
    const d = this._data; if (!d) return {};
    const c = this._config;
    const prop = d.properties.find((p) => p.id === c.property) || (c.property ? null : d.properties[0]) || null;
    const lockId = c.lock || (prop && prop.locks[0]) || Object.keys(d.locks)[0];
    return { prop, lockId, lock: d.locks[lockId] };
  }
  async _action(action) {
    const { lockId } = this._pick();
    if (!lockId || this._busy) return;
    this._busy = true; this._confirm = false; this._render();
    try {
      await this._hass.callService("nuki_accesxa", "lock_action", { smartlock_id: lockId, action });
      [4000, 9000, 16000].forEach((ms) => setTimeout(() => this._load(), ms));
    } catch (e) { this._error = e?.message || String(e); }
    this._busy = false; this._load();
  }
  async _openerAction(action) {
    const { lockId } = this._pick();
    if (!lockId || this._busy) return;
    this._busy = true; this._confirm = false; this._render();
    try {
      await this._hass.callService("nuki_accesxa", "opener_action", { smartlock_id: lockId, action });
      [4000, 9000, 16000].forEach((ms) => setTimeout(() => this._load(), ms));
    } catch (e) { this._error = e?.message || String(e); }
    this._busy = false; this._load();
  }
  _openerHtml(t, s, lock) {
    const ls = s.lock_state || "unknown";
    const rtoEnd = s.ring_to_open && s.ring_to_open_end ? `<span class="muted">${nacEsc(t.op.until.replace("{t}", this._fmt(s.ring_to_open_end)))}</span>` : "";
    const lastRing = s.last_ring || (lock.recent || []).find((e) => e.category === "ring")?.date;
    const ringEv = (lock.recent || []).find((e) => e.category === "ring");
    return `<div class="tiles">
      <div class="tile"><span class="lb">${t.op.title}</span><span class="vl"><ha-icon icon="mdi:${ls === "ring_to_open_active" ? "bell-ring" : ls === "open" || ls === "opening" ? "door-open" : "doorbell"}"></ha-icon>${nacEsc(t.ls[ls] || ls)}</span>${lock.optimistic ? `<span class="muted">${t.optimistic}</span>` : `<span class="muted">${t.op.no_battery}</span>`}</div>
      <div class="tile ${s.ring_to_open ? "warn" : ""}"><span class="lb">${t.op.rto}</span><span class="vl"><ha-icon icon="mdi:${s.ring_to_open ? "bell-ring-outline" : "bell-off-outline"}"></ha-icon>${s.ring_to_open ? t.op.on : t.op.off}</span>${rtoEnd}</div>
      <div class="tile ${s.continuous_mode ? "warn" : ""}"><span class="lb">${t.op.cm}</span><span class="vl"><ha-icon icon="mdi:door-sliding-${s.continuous_mode ? "open" : "lock"}"></ha-icon>${s.continuous_mode ? t.op.on : t.op.off}</span></div>
      <div class="tile"><span class="lb">${t.op.last_ring}</span><span class="vl"><ha-icon icon="mdi:bell-outline"></ha-icon>${lastRing ? nacEsc(this._fmt(lastRing)) : t.op.none}</span>${ringEv && ringEv.ring_suppressed ? `<span class="chip">${t.op.suppressed}</span>` : ""}</div>
    </div>`;
  }
  async _toggleProfile(propId, profileId, enable) {
    if (this._busy) return;
    this._busy = true; this._render();
    try {
      await this._hass.callService("nuki_accesxa", "set_profile_enabled", { property_id: propId, profile_id: profileId, enabled: enable });
      [1500, 6000, 18000].forEach((ms) => setTimeout(() => this._load(), ms));
    } catch (e) { this._error = e?.message || String(e); }
    this._busy = false; this._load();
  }
  _calendarLine(t, p) {
    const w = p.window;
    return `${t.cal.next} : ${w ? `${this._fmt(w[0])} → ${this._fmt(w[1])}` : t.cal.none}`;
  }
  _schedule(t, p) {
    const days = p.weekdays.length === 7 ? t.every_day : p.weekdays.map((d) => t.wd[d] || d).join(" ");
    const dates = p.date_from || p.date_to ? ` · ${p.date_from ? this._fmt(p.date_from, false) : "…"} → ${p.date_to ? this._fmt(p.date_to, false) : "…"}` : "";
    return `${days} · ${p.time_from}–${p.time_until}${dates}`;
  }
  async _extend(propId, profileId, days) {
    if (this._busy) return;
    this._busy = true; this._render();
    try {
      await this._hass.callService("nuki_accesxa", "extend_profile_access", { property_id: propId, profile_id: profileId, days });
      [1500, 6000, 18000].forEach((ms) => setTimeout(() => this._load(), ms));
    } catch (e) { this._error = e?.message || String(e); }
    this._busy = false; this._load();
  }
  _householdHtml(t, prop, admin) {
    const H = t.hh, hh = prop.household;
    if (!hh) return "";
    const icon = { cleaning: "mdi:broom", doctor: "mdi:stethoscope", nurse: "mdi:medical-bag", guardian: "mdi:shield-home", friends: "mdi:account-group", family: "mdi:human-family", custom: "mdi:account-key" };
    const fam = hh.family || { persons: [], count: 0, someone_home: null };
    let h = `<div class="sec-t">${H.title}</div><div class="hh-sum">`;
    h += fam.someone_home == null ? `<span class="chip"><ha-icon icon="mdi:home-account"></ha-icon>${H.unknown}</span>`
      : `<span class="chip ${fam.count ? "ok" : ""}"><ha-icon icon="mdi:home-account"></ha-icon>${fam.count ? nacEsc(H.home_n.replace("{n}", fam.count)) + (fam.names.length ? " · " + nacEsc(fam.names.join(", ")) : "") : H.nobody}</span>`;
    h += `</div>`;
    const lo = hh.last_opening;
    h += `<div class="row"><span>${H.last_opening}</span><span>${lo ? `<b>${nacEsc(lo.who)}</b> · ${nacEsc(this._fmt(lo.when))}` : H.never}</span></div>`;
    if (!hh.groups.length) return h + `<div class="muted">${H.empty}</div>`;
    const today = hh.groups.flatMap((g) => g.entries.flatMap((e) => (e.slots_today || []).map((x) => ({ ...x, e, g: g.id })))).sort((a, b) => a.from.localeCompare(b.from));
    h += `<div class="sec-t">${H.today_plan}</div>` + (today.length ? `<div class="tplan">${today.map((x) => `<div class="row"><span><ha-icon icon="${icon[x.e.kind] || icon.custom}"></ha-icon> <b>${nacEsc(x.from)}–${nacEsc(x.until)}</b> ${nacEsc(x.e.label)}</span><span class="chip ${x.e.missed ? "bad" : x.e.visits_today ? "ok" : ""}">${x.e.missed ? H.missed : x.e.visits_today ? H.on_site_done : H.upcoming}</span></div>`).join("")}</div>` : `<div class="muted">${H.today_none}</div>`);
    h += hh.groups.map((g) => `<div class="hgrp"><div class="gt"><ha-icon icon="${g.id === "family" ? "mdi:human-family" : g.id === "carers" ? "mdi:stethoscope" : g.id === "friends" ? "mdi:account-group" : g.id === "services" ? "mdi:broom" : "mdi:account-key"}"></ha-icon>${nacEsc(H[g.id] || g.id)} <span class="chip">${g.present}/${g.total}</span>${g.missed ? `<span class="chip bad">${g.missed} ${nacEsc(H.missed.toLowerCase())}</span>` : ""}</div>
      ${g.entries.map((e) => {
        const st = e.presence === "person" ? (e.present ? H.present : H.away) : (e.present ? H.on_site : H.off_site);
        const slots = e.slots_today.length ? e.slots_today.map((x) => `${x.from}–${x.until}`).join(", ") : H.no_slot;
        const canAct = admin && e.source === "profile";
        const pid = String(e.id).split(":")[0];
        return `<div class="hm ${e.present ? "" : "off"}"><div class="ph"><span class="pt"><ha-icon icon="${icon[e.kind] || icon.custom}"></ha-icon><b>${nacEsc(e.label)}</b> <span class="muted">${nacEsc(t.kind[e.kind] || e.kind)}</span></span>
          <span class="chip ${e.present ? "ok" : ""}">${nacEsc(st)}</span></div>
          <div class="muted">${H.last_visit} : ${e.last_visit ? nacEsc(this._fmt(e.last_visit)) : H.never} · ${nacEsc(H.visits.replace("{d}", e.visits_today).replace("{w}", e.visits_week))}</div>
          ${e.source !== "person" ? `<div class="muted">${H.slots} : ${nacEsc(slots)}${e.date_to ? " · " + H.until + " " + nacEsc(this._fmt(e.date_to, false)) : ""}</div>` : ""}
          ${e.missed || e.outside_today ? `<div class="chips">${e.missed ? `<span class="chip bad"><ha-icon icon="mdi:calendar-remove"></ha-icon>${H.missed}</span>` : ""}${e.outside_today ? `<span class="chip warn"><ha-icon icon="mdi:clock-alert-outline"></ha-icon>${H.outside}</span>` : ""}</div>` : ""}
          ${e.has_code && e.auth_id && this._canReveal(admin, this._data?.reveal_allowed) ? `<div class="row"><span>${t.code}</span>${this._eyeHtml(t, "auth", e.auth_id, "")}</div>` : ""}
          ${admin && e.source === "imported" ? `<div class="pbtn"><button class="sec" data-act="adopt" data-id="${nacEsc(e.auth_id)}" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:account-arrow-right"></ha-icon> ${t.imp.edit}</button><button class="sec" data-act="adopt_release" data-id="${nacEsc(e.auth_id)}" ${this._busy ? "disabled" : ""}>${t.imp.release}</button><button class="sec" data-act="tab" data-tab="auth"><ha-icon icon="mdi:account-key"></ha-icon> ${H.manage}</button></div>` : ""}
          ${canAct ? `<div class="pbtn"><button class="sec" data-act="profile" data-prop="${nacEsc(prop.id)}" data-pid="${nacEsc(pid)}" data-enable="${e.enabled ? "0" : "1"}" ${this._busy ? "disabled" : ""}><ha-icon icon="${e.enabled ? "mdi:pause-circle-outline" : "mdi:play-circle-outline"}"></ha-icon> ${e.enabled ? H.suspend : H.resume}</button>
            ${e.kind === "friends" || e.date_to ? [1, 7].map((n) => `<button class="sec" data-act="extend" data-prop="${nacEsc(prop.id)}" data-pid="${nacEsc(pid)}" data-days="${n}" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:calendar-plus"></ha-icon> ${H.extend} +${n} ${H.d}</button>`).join("") : ""}</div>` : ""}</div>`;
      }).join("")}</div>`).join("");
    return h + `<div class="muted">${H.note}</div>`;
  }
  _profilesHtml(t, prop, admin) {
    const list = prop.profiles || [];
    const imported = this._config.show_imported !== false ? (prop.imported || []) : [];
    let h = `<div class="sec-t">${t.profiles}</div>`;
    if (!list.length && !imported.length) return h + `<div class="muted">${t.no_profiles}</div>`;
    const icon = { cleaning: "mdi:broom", doctor: "mdi:stethoscope", nurse: "mdi:medical-bag", guardian: "mdi:shield-home", friends: "mdi:account-group", family: "mdi:human-family", custom: "mdi:account-key" };
    if (list.length) h += `<div class="plist">` + list.map((p) => {
      const cls = p.status === "active" ? "ok" : p.status === "pending" || p.status === "between" ? "warn" : p.status === "suspended" || p.status === "expired" ? "bad" : "";
      const who = (p.members || []).map((m) => `<span class="chip" title="${nacEsc(t.last_pass)}: ${m.last_pass ? nacEsc(this._fmt(m.last_pass)) : t.no_pass}">${nacEsc(m.name || m.entity)}</span>`).join("");
      return `<div class="prof"><div class="ph"><span class="pt"><ha-icon icon="${icon[p.kind] || icon.custom}"></ha-icon><b>${nacEsc(p.label)}</b> <span class="muted">${nacEsc(t.kind[p.kind] || p.kind)}</span></span>
        <span class="chip ${cls}">${nacEsc(t.pst[p.status] || p.status)}</span></div>
        <div class="muted">${nacEsc(p.calendar ? this._calendarLine(t, p) : this._schedule(t, p))}</div>
        <div class="muted">${t.last_pass} : ${p.last_pass ? nacEsc(this._fmt(p.last_pass)) : t.no_pass}</div>
        ${who ? `<div class="chips">${who}</div>` : ""}
        ${p.keep_code || p.title_filter ? `<div class="chips">${p.keep_code ? `<span class="chip"><ha-icon icon="mdi:key-chain-variant"></ha-icon>${nacEsc(t.cal.keep)}</span>` : ""}${p.title_filter ? `<span class="chip"><ha-icon icon="mdi:filter-outline"></ha-icon>${nacEsc(t.cal.filter)} « ${nacEsc(p.title_filter)} »</span>` : ""}</div>` : ""}
        ${admin ? `<button class="sec" data-act="profile" data-prop="${nacEsc(prop.id)}" data-pid="${nacEsc(p.id)}" data-enable="${p.enabled ? "0" : "1"}" ${this._busy ? "disabled" : ""}><ha-icon icon="${p.enabled ? "mdi:pause-circle-outline" : "mdi:play-circle-outline"}"></ha-icon> ${p.enabled ? t.suspend : t.resume}</button>` : ""}</div>`;
    }).join("") + `</div>`;
    if (imported.length) h += this._importedHtml(t, prop, imported, admin);
    return h;
  }
  _importedHtml(t, prop, imported, admin) {
    const I = t.imp;
    const ico = { keypad_code: "mdi:dialpad", app: "mdi:cellphone", fob: "mdi:remote", badge: "mdi:nfc-variant", other: "mdi:account-key" };
    const kicon = { cleaning: "mdi:broom", doctor: "mdi:stethoscope", nurse: "mdi:medical-bag", guardian: "mdi:shield-home", friends: "mdi:account-group", family: "mdi:human-family", custom: "mdi:account-key" };
    const fps = imported.reduce((n, r) => n + (r.fingerprints || 0), 0);
    let h = `<div class="sec-t imp-t">${I.title} <span class="chip">${imported.length}</span>${fps ? ` <span class="chip"><ha-icon icon="mdi:fingerprint"></ha-icon>${fps}</span>` : ""}</div><div class="muted">${I.note}</div>`;
    h += `<div class="plist">` + imported.map((r) => {
      const cls = r.status === "active" ? "ok" : r.status === "scheduled" ? "warn" : "bad";
      const cat = t.au.cat1[r.category] || r.category;
      const fp = r.fingerprints ? `<span class="chip" title="${nacEsc((r.fingerprint_names || []).join(", "))}"><ha-icon icon="mdi:fingerprint"></ha-icon>${r.fingerprints} ${I.fingerprints}</span>` : "";
      const kind = r.kind ? `<span class="chip"><ha-icon icon="${kicon[r.kind] || kicon.custom}"></ha-icon>${nacEsc(t.kind[r.kind] || r.kind)}</span>` : "";
      const who = r.person ? `<span class="chip"><ha-icon icon="mdi:account"></ha-icon>${nacEsc(r.person_name || r.person)}</span>` : "";
      const label = r.named ? r.label : (t.au.cat1[r.category] || r.label);
      return `<div class="prof imp"><div class="ph"><span class="pt"><ha-icon icon="${ico[r.category] || ico.other}"></ha-icon><b>${nacEsc(label)}</b> <span class="muted">${nacEsc(cat)}</span></span>
        <span class="chip ${cls}">${nacEsc(I.st[r.status] || r.status)}</span></div>
        <div class="muted">${nacEsc(this._schedule(t, r))}</div>
        ${r.fingerprint_names && r.fingerprint_names.length ? `<div class="muted">${I.fp_names} : ${nacEsc(r.fingerprint_names.join(", "))}</div>` : ""}
        <div class="muted">${t.last_pass} : ${r.last_pass ? nacEsc(this._fmt(r.last_pass)) : t.no_pass}${r.passes ? ` · ${r.passes} ${I.passes}` : ""}</div>
        <div class="chips"><span class="chip"><ha-icon icon="mdi:cloud-download-outline"></ha-icon>${I.badge}</span>${fp}${kind}${who}</div>
        ${r.has_code && this._canReveal(admin, this._data?.reveal_allowed) ? `<div class="row"><span>${t.code}</span>${this._eyeHtml(t, "auth", r.auth_id, "")}</div>` : ""}
        ${admin ? `<div class="pbtn"><button class="sec" data-act="adopt" data-id="${nacEsc(r.auth_id)}" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:account-arrow-right"></ha-icon> ${r.adopted ? I.edit : I.adopt}</button>${r.adopted ? `<button class="sec" data-act="adopt_release" data-id="${nacEsc(r.auth_id)}" ${this._busy ? "disabled" : ""}>${I.release}</button>` : ""}</div>` : ""}</div>`;
    }).join("") + `</div>`;
    h += this._adoptDialog(t, prop, imported, admin);
    return h;
  }
  _adoptDialog(t, prop, imported, admin) {
    const I = t.imp;
    if (!(admin && this._adopt)) return "";
    let h = "";
    {
      const r = [...(prop.imported || []), ...imported].find((x) => x.auth_id === this._adopt.id);
      if (r) {
        const persons = Object.keys(this._hass?.states || {}).filter((e) => e.startsWith("person.")).sort();
        const kinds = ["family", "cleaning", "friends", "doctor", "nurse", "guardian", "custom"];
        const name = r.named ? r.label : (t.au.cat1[r.category] || r.label);
        h += `<div class="overlay"><div class="dlg" role="dialog"><h3>${I.adopt_t}</h3><div>${nacEsc(I.adopt_d.replace("{n}", name))}</div>
          <label class="fld">${I.kind}<select data-adopt="kind"><option value="">${I.no_kind}</option>${kinds.map((k) => `<option value="${k}" ${this._adopt.kind === k ? "selected" : ""}>${nacEsc(t.kind[k] || k)}</option>`).join("")}</select></label>
          <label class="fld">${I.person}<select data-adopt="person"><option value="">${I.no_person}</option>${persons.map((e) => `<option value="${nacEsc(e)}" ${this._adopt.person === e ? "selected" : ""}>${nacEsc(this._hass.states[e]?.attributes?.friendly_name || e)}</option>`).join("")}</select></label>
          <div class="dbtn"><button class="sec" data-act="adopt_no">${t.cancel}</button><button data-act="adopt_yes" ${this._busy ? "disabled" : ""}>${I.save}</button></div></div></div>`;
      }
    }
    return h;
  }
  _askAdopt(authId) {
    const r = ((this._pick().prop || {}).imported || []).find((x) => x.auth_id === authId);
    this._adopt = { id: authId, kind: r?.kind || "", person: r?.person || "" };
    this._render();
  }
  async _doAdopt(authId, kind, person, propId) {
    if (this._busy) return;
    this._busy = true; this._render();
    try {
      await this._hass.callService("nuki_accesxa", "adopt_authorization", { auth_id: authId, kind: kind || "", person: person || "", ...(propId ? { property_id: propId } : {}) });
    } catch (e) { this._error = e?.message || String(e); }
    this._adopt = null; this._busy = false; this._load();
  }
  // ------------------------------------------------------------ maison principale : enfants, verrouillage auto, code temporaire, vacances
  async _careCall(service, data, response = false) {
    const r = await this._hass.callWS({ type: "call_service", domain: "nuki_accesxa", service, service_data: data, ...(response ? { return_response: true } : {}) });
    return response ? (r && r.response) || {} : r;
  }
  _careClose() { clearTimeout(this._careTimer); this._care = { dlg: null }; this._hideCode(); this._render(); }
  _fmtHM(iso) {
    const d = new Date(iso); if (isNaN(d)) return "—";
    return d.toLocaleTimeString(nacLocale(this._hass, this._config), nacDt(this._hass, { hour: "2-digit", minute: "2-digit" }));
  }
  _careVacationBadge(t, prop) {
    const v = prop && prop.care && prop.care.vacation;
    if (!v || v.state === "off") return "";
    return `<span class="chip warn" title="${nacEsc(t.care.vs[v.state] || v.state)}"><ha-icon icon="mdi:beach"></ha-icon>${nacEsc(t.care.vac_badge)}</span>`;
  }
  _careHtml(t, prop, admin) {
    const C = t.care, care = prop.care;
    if (!care) return "";
    let h = "";
    // 1) Retour des enfants
    const kids = care.children || [];
    h += `<div class="sec-t">${C.children}</div>`;
    if (!kids.length) h += `<div class="muted">${C.no_children}</div>`;
    else {
      const cls = { returned: "ok", late: "bad", waiting: "", acked: "warn", skipped: "", none: "" };
      h += `<div class="tplan">${kids.map((k) => {
        const via = C.via[k.method] || "";
        const detail = k.returned_today ? C.home_at.replace("{t}", this._fmtHM(k.returned_at)) + (via ? ` · ${via}` : "") : (k.expected ? C.expected.replace("{t}", nacEsc(k.expected)) : "");
        const mark = admin && !k.returned_today ? `<button class="sec" data-act="care_home" data-person="${nacEsc(k.entity)}" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:home-import-outline"></ha-icon> ${C.mark_home}</button>` : "";
        return `<div class="row"><span><ha-icon icon="mdi:school"></ha-icon> <b>${nacEsc(k.name)}</b> <span class="muted">${nacEsc(detail)}</span></span><span class="chips"><span class="chip ${cls[k.state] || ""}">${nacEsc(C.cs[k.state] || k.state)}</span>${mark}</span></div>`;
      }).join("")}</div>`;
    }
    // 2) Verrouillage automatique
    const al = care.autolock || {}, sw = care.entities && care.entities.auto_lock;
    h += `<div class="sec-t">${C.autolock}</div><div class="row"><span><ha-icon icon="mdi:lock-clock"></ha-icon> ${nacEsc(C.als[al.state] || al.state || "")}</span>
      <span class="chips"><span class="chip ${al.enabled ? "ok" : ""}">${al.enabled ? C.autolock_on : C.autolock_off}</span>${admin && sw ? `<button class="sec" data-act="care_autolock" data-entity="${nacEsc(sw)}" data-on="${al.enabled ? 0 : 1}" ${this._busy ? "disabled" : ""}>${al.enabled ? C.autolock_off : C.autolock_on}</button>` : ""}</span></div>
      <div class="muted">${nacEsc(C.autolock_delay.replace("{n}", al.delay ?? ""))} · ${C.autolock_note}</div>`;
    // 3) Code temporaire
    const codes = (care.temp_codes || []).filter((c) => c.status === "active" || c.status === "pending" || c.status === "error");
    h += `<div class="sec-t">${C.temp}</div>`;
    h += codes.length ? `<div class="tplan">${codes.map((c) => `<div class="prof"><div class="ph"><span class="pt"><ha-icon icon="mdi:key-clock"></ha-icon><b>${nacEsc(c.label || C.temp)}</b></span><span class="chip ${c.status === "active" ? "ok" : c.status === "error" ? "bad" : ""}">${nacEsc(C.ts[c.status] || c.status)}</span></div>
        <div class="muted">${nacEsc(C.valid_until.replace("{t}", this._fmt(c.valid_until)))}${c.single_use ? " · " + nacEsc(C.single) : ""}</div>
        ${c.status === "error" ? `<div class="muted bad">${nacEsc(C.ts_err_d)}</div>` : ""}
        <div class="pbtn">${c.status === "error" && admin ? `<button class="sec" data-act="care_temp_retry" data-key="${nacEsc(c.key)}" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:key-refresh"></ha-icon> ${nacEsc(C.retry)}</button>` : ""}${c.status !== "error" && this._canReveal(admin, this._data?.reveal_allowed) ? this._eyeHtml(t, "stay", c.key, prop.id) : ""}${admin ? `<button class="sec ico" data-act="care_del_ask" data-key="${nacEsc(c.key)}" title="${nacEsc(C.del)}" aria-label="${nacEsc(C.del)}"><ha-icon icon="mdi:delete-outline"></ha-icon></button>` : ""}</div></div>`).join("")}</div>`
      : `<div class="muted">${C.temp_none}</div>`;
    if (admin) h += `<div class="btns"><button data-act="care_temp" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:key-plus"></ha-icon> ${C.temp_create}</button></div><div class="muted">${C.temp_note}</div>`;
    // 4) Mode vacances
    const v = care.vacation || { state: "off" };
    h += `<div class="sec-t">${C.vac}</div><div class="row"><span><ha-icon icon="mdi:beach"></ha-icon> ${nacEsc(C.vs[v.state] || v.state)}${v.start || v.end ? ` <span class="muted">${nacEsc(C.vac_from_to.replace("{a}", v.start ? this._fmt(v.start, false) : "…").replace("{b}", v.end ? this._fmt(v.end, false) : "…"))}</span>` : ""}</span>
      <span class="chips"><span class="chip ${v.state === "active" ? "warn" : ""}">${nacEsc(C.vs[v.state] || v.state)}</span>${admin ? (v.state === "off" ? `<button class="sec" data-act="care_vac" ${this._busy ? "disabled" : ""}>${C.vac_set}</button>` : `<button class="sec" data-act="care_vac_stop" ${this._busy ? "disabled" : ""}>${C.vac_stop}</button>`) : ""}</span></div>`;
    if (v.state !== "off") h += `<div class="muted">${nacEsc(C.vac_sum.replace("{n}", v.suspended ?? 0).replace("{k}", v.keep ?? 0))}${v.waiting_guard ? " · " + nacEsc(C.vac_wait.replace("{n}", v.waiting_guard)) : ""}</div>`;
    return h + this._watchHtml(t, prop, admin) + this._careDialog(t, prop);
  }
  _watchHtml(t, prop, admin) {
    const C = t.care, care = prop.care;
    if (!care || !care.night) return "";
    const busy = this._busy ? "disabled" : "";
    const nt = care.night, sw = care.entities && care.entities.night_mode, ph = care.photo || {}, rp = care.report || {}, rv = rp.preview || {};
    let h = `<div class="sec-t">${C.watch}</div>`;
    // Sécurité de nuit
    h += `<div class="row"><span><ha-icon icon="mdi:weather-night"></ha-icon> ${C.night} <span class="muted">${nacEsc(C.night_win.replace("{a}", nt.start).replace("{b}", nt.end))}</span></span>
      <span class="chips"><span class="chip ${nt.enabled ? "ok" : ""}">${nt.enabled ? C.night_on : C.night_off}</span>${nt.enabled ? `<span class="chip">${nt.in_night ? C.night_in : C.night_out}</span>` : ""}${admin && sw ? `<button class="sec" data-act="care_night" data-entity="${nacEsc(sw)}" data-on="${nt.enabled ? 0 : 1}" ${busy}>${nt.enabled ? C.night_off : C.night_on}</button>` : ""}</span></div>
      <div class="muted">${nacEsc(C.night_note.replace("{n}", nt.door_open_minutes))}</div>`;
    // Photo à chaque entrée
    const photoWarn = (ph.warnings || []).map((w) => C[w] || w).filter(Boolean);
    h += `<div class="row"><span><ha-icon icon="mdi:camera-outline"></ha-icon> ${C.photo}</span><span class="chips"><span class="chip ${ph.enabled ? "ok" : ""}">${ph.enabled ? C.photo_on : C.photo_off}</span>${ph.enabled ? `<span class="chip">${nacEsc(C.photo_days.replace("{n}", ph.retention_days))}</span>` : ""}${ph.enabled && ph.frigate ? `<span class="chip">${C.photo_frigate}</span>` : ""}</span></div>
      <div class="muted">${C.photo_note}</div>${photoWarn.length ? `<div class="muted" style="color:var(--warning-color, #c6530a)">${photoWarn.map((t) => nacEsc(t)).join(" ")}</div>` : ""}`;
    // Dernières entrées (vignettes pour les administrateurs)
    const ents = (care.entries || []).slice(0, 6);
    h += `<div class="sec-t">${C.entries_t}</div>`;
    h += ents.length ? `<ul class="log">${ents.map((e) => {
      const who = e.who || C.entry_unknown, tags = [e.night ? C.entry_night : "", e.outside ? C.entry_outside : ""].filter(Boolean);
      return `<li><time>${this._fmt(e.at)}</time><span>${nacEsc(who)}${tags.length ? ` · <span class="chip warn">${nacEsc(tags.join(" · "))}</span>` : ""}</span>${e.photo_url ? `<img class="thumb" src="${nacEsc(e.photo_url)}" alt="${nacEsc(C.entry_photo)}" loading="lazy" referrerpolicy="no-referrer">` : ""}</li>`;
    }).join("")}</ul>` : `<div class="muted">${C.entries_none}</div>`;
    // Bilan de la semaine
    const day = (t.wd && t.wd[rp.day]) || rp.day || "";
    h += `<div class="sec-t">${C.report_t}</div><div class="row"><span><ha-icon icon="mdi:file-chart-outline"></ha-icon> ${rp.enabled ? nacEsc(C.report_at.replace("{d}", day).replace("{t}", rp.time || "")) : ""}</span>
      <span class="chips"><span class="chip ${rp.enabled ? "ok" : ""}">${rp.enabled ? C.report_on : C.report_off}</span>${admin ? `<button class="sec" data-act="care_report_send" ${busy}><ha-icon icon="mdi:send-outline"></ha-icon> ${C.report_send}</button>` : ""}</span></div>`;
    h += `<div class="muted">${rp.last_sent ? nacEsc(C.report_last.replace("{t}", this._fmt(rp.last_sent))) : C.report_never}${this._reportOk ? ` · ${C.report_ok}` : ""}</div>`;
    if (rv.groups) {
      const chips = Object.entries(rv.groups).filter(([, n]) => n > 0).map(([g, n]) => `<span class="chip">${nacEsc((C.grp && C.grp[g]) || g)}: ${n}</span>`).join("");
      h += `<div class="chips">${chips || ""}</div><div class="muted">${nacEsc(C.rp_entries.replace("{n}", rv.total ?? 0))}`;
      if (rv.care && rv.care.length) h += ` · ${nacEsc(C.rp_care.replace("{d}", rv.care_totals.done).replace("{p}", rv.care_totals.planned).replace("{m}", rv.care_totals.missed))}`;
      h += ` · ${nacEsc(C.rp_flags.replace("{o}", rv.outside ?? 0).replace("{n}", rv.night ?? 0))}`;
      if (rv.temp && (rv.temp.created || rv.temp.used)) h += ` · ${nacEsc(C.rp_temp.replace("{c}", rv.temp.created).replace("{u}", rv.temp.used))}`;
      h += `</div>`;
    }
    // Batterie anticipée (serrure : estimation ; Keypad : indicateur critique seulement)
    const locks = (prop.locks || []).map((id) => (this._data?.locks || {})[id]).filter((l) => l && l.battery && l.battery.pct != null);
    if (locks.length) {
      h += `<div class="sec-t">${C.bat_t}</div>`;
      h += locks.map((l) => {
        const b = l.battery, left = b.days != null ? C.bat_days.replace("{n}", Math.round(b.days)) : ((C.bat_why && C.bat_why[b.reason]) || "");
        const date = b.date && b.days != null ? ` · ${C.bat_date.replace("{d}", this._fmt(b.date, false))}` : "";
        const kp = b.keypad ? (b.keypad_critical ? `<span class="chip bad">${C.bat_keypad_crit}</span>` : `<span class="muted">${C.bat_keypad_ok}</span>`) : "";
        return `<div class="row"><span><ha-icon icon="mdi:battery-clock-outline"></ha-icon> …${nacEsc(b.lock)} <b>${b.pct} %</b> <span class="muted">${nacEsc(left)}${nacEsc(date)}${b.swap ? " · " + nacEsc(C.bat_swap) : ""}</span></span>
          <span class="chips">${b.critical ? `<span class="chip bad">${C.bat_critical}</span>` : ""}${kp}</span></div>`;
      }).join("");
    }
    return h;
  }
  _careDialog(t, prop) {
    const C = t.care, d = this._care || {}, care = prop.care || {};
    if (!d.dlg) return "";
    const err = d.err ? `<div class="err">${nacEsc(d.err)}</div>` : "";
    const busy = d.busy || this._busy ? "disabled" : "";
    const wrap = (inner) => `<div class="overlay"><div class="dlg" role="dialog">${inner}</div></div>`;
    if (d.dlg === "temp") {
      const durs = care.temp_durations || ["30m", "1h", "2h", "4h", "day"];
      const quick = [["courier", C.labels.courier], ["craftsman", C.labels.craftsman], ["visit", C.labels.visit]];
      return wrap(`<h3>${C.temp_create}</h3>
        <label class="fld">${C.duration}<select data-care="duration">${durs.map((x) => `<option value="${nacEsc(x)}" ${d.duration === x ? "selected" : ""}>${nacEsc(C.dur[x] || x)}</option>`).join("")}</select></label>
        <label class="fld">${C.label}<input type="text" maxlength="40" data-care="label" value="${nacEsc(d.label || "")}" placeholder="${nacEsc(C.label_ph)}"></label>
        <div class="chips">${quick.map(([k, lb]) => `<button class="sec" data-act="care_label" data-label="${nacEsc(lb)}">${nacEsc(lb)}</button>`).join("")}</div>
        <label class="fld"><span><input type="checkbox" data-care="single" ${d.single ? "checked" : ""}> ${C.single}</span></label><div class="muted">${C.single_note}</div>${err}
        <div class="dbtn"><button class="sec" data-act="care_close">${t.cancel}</button><button data-act="care_temp_go" ${busy}>${d.busy ? C.loading : C.make}</button></div>`);
    }
    if (d.dlg === "temp_done") {
      const r = d.result || {};
      const until = this._fmtHM(r.valid_until);
      const share = r.code && navigator.share ? `<button class="sec" data-act="care_share"><ha-icon icon="mdi:share-variant"></ha-icon> ${C.share}</button>` : "";
      return wrap(`<h3>${C.made}${r.label ? " · " + nacEsc(r.label) : ""}</h3>
        ${r.code ? `<div class="bigcode" aria-live="polite">${nacEsc(r.code)}</div><div class="muted">${nacEsc(C.valid_until.replace("{t}", until))}${r.single_use ? " · " + nacEsc(C.single) : ""}</div><div class="muted">${C.once_hint}</div>`
          : `<div class="muted">${nacEsc(C.valid_until.replace("{t}", until))}</div><div class="note">${C.no_reveal}</div>`}
        <div class="dbtn">${r.code ? `<button class="sec" data-act="care_copy"><ha-icon icon="${d.copied ? "mdi:check" : "mdi:content-copy"}"></ha-icon> ${d.copied ? t.copied : t.copy_code}</button>${share}` : ""}<button data-act="care_close">${C.close}</button></div>`);
    }
    if (d.dlg === "del") {
      const c = (care.temp_codes || []).find((x) => x.key === d.key);
      return wrap(`<h3>${C.del_t}</h3><div>${nacEsc(C.del_d.replace("{n}", (c && c.label) || C.temp))}</div>${err}
        <div class="dbtn"><button class="sec" data-act="care_close">${t.cancel}</button><button class="danger" data-act="care_del_go" ${busy}>${C.del}</button></div>`);
    }
    if (d.dlg === "vac") {
      const opts = (care.vacation && care.vacation.keep_options) || [];
      return wrap(`<h3>${C.vac}</h3>
        <label class="fld">${C.vac_start}<input type="date" data-care="start" value="${nacEsc(d.start || "")}"></label>
        <label class="fld">${C.vac_end}<input type="date" data-care="end" value="${nacEsc(d.end || "")}"></label><div class="muted">${C.vac_dates_hint}</div>
        <label class="fld"><span><input type="checkbox" data-care="family" ${d.family ? "checked" : ""}> ${C.vac_family}</span></label>
        <div class="fld">${C.vac_keep}</div>${opts.length ? opts.map((o) => `<label class="fld"><span><input type="checkbox" data-keep="${nacEsc(o.id)}" ${(d.keep || []).includes(o.id) ? "checked" : ""}> ${nacEsc(o.label)}</span></label>`).join("") : `<div class="muted">${C.vac_keep_none}</div>`}${err}
        <div class="dbtn"><button class="sec" data-act="care_close">${t.cancel}</button><button data-act="care_vac_next" ${busy}>${d.busy ? C.loading : C.vac_next}</button></div>`);
    }
    if (d.dlg === "vac_confirm") {
      const pv = d.preview || {};
      return wrap(`<h3>${C.vac_preview_t}</h3><div>${nacEsc(C.vac_prev.replace("{p}", pv.profiles ?? 0).replace("{a}", pv.adopted ?? 0).replace("{k}", pv.kept ?? 0))}</div>
        ${pv.guard_hours ? `<div class="note">${nacEsc(C.vac_guard.replace("{h}", pv.guard_hours))}</div>` : ""}
        ${pv.adopted_skipped_option ? `<div class="note">${nacEsc(C.vac_skipped.replace("{n}", pv.adopted_skipped_option))}</div>` : ""}${err}
        <div class="dbtn"><button class="sec" data-act="care_close">${t.cancel}</button><button data-act="care_vac_go" ${busy}>${d.busy ? C.loading : C.vac_confirm}</button></div>`);
    }
    if (d.dlg === "vac_stop") {
      return wrap(`<h3>${C.vac_end_t}</h3><div>${C.vac_end_d}</div>${err}
        <div class="dbtn"><button class="sec" data-act="care_close">${t.cancel}</button><button data-act="care_vac_stop_go" ${busy}>${C.vac_stop}</button></div>`);
    }
    return "";
  }
  _careForm(el) {
    const d = this._care; if (!d) return;
    const k = el.dataset.care;
    if (el.type === "checkbox") d[k] = el.checked; else d[k] = el.value;
  }
  async _careRun(fn) {
    const d = this._care; d.busy = true; d.err = null; this._render();
    try { await fn(); } catch (e) { d.err = e?.message || String(e); d.busy = false; this._render(); return false; }
    d.busy = false; return true;
  }
  async _careAct(a, b) {
    const { prop } = this._pick(); if (!prop) return;
    const d = this._care;
    const t = NAC_I18N[nacLang(this._hass, this._config)];
    const later = () => [1500, 6000, 18000].forEach((ms) => setTimeout(() => this._load(), ms));
    if (a === "door_ack" || a === "door_snooze") {
      if (this._busy) return;
      this._busy = true; this._render();
      try { await this._careCall("acknowledge_door_open", { property_id: prop.id, ...(a === "door_snooze" ? { snooze_minutes: Number(b.dataset.min) || 30 } : {}) }); } catch (e) { this._error = e?.message || String(e); }
      this._busy = false; this._load(); later();
    } else if (a === "clean_skip" || a === "clean_regen") {
      if (this._busy) return;
      this._busy = true; this._render();
      try {
        if (a === "clean_skip") await this._careCall("skip_cleaner_code", { property_id: prop.id, reservation_key: b.dataset.key, skip: b.dataset.skip === "1" });
        else await this._careCall("regenerate_cleaner_code", { property_id: prop.id, reservation_key: b.dataset.key });
      } catch (e) { this._error = e?.message || String(e); }
      this._busy = false; this._load(); later();
    } else if (a === "care_checkout" || a === "care_checkout_no") {
      this._checkout = a === "care_checkout" ? b.dataset.key : null; this._render();
    } else if (a === "care_checkout_yes") {
      if (this._busy) return;
      this._busy = true; this._checkout = null; this._render();
      try { await this._careCall("early_checkout", { property_id: prop.id, reservation_key: b.dataset.key }); } catch (e) { this._error = e?.message || String(e); }
      this._busy = false; this._load(); later();
    } else if (a === "care_welcome") this._care = { dlg: "welcome", key: b.dataset.key, include_code: false, notify: false }, this._render();
    else if (a === "care_wgo") {
      if (await this._careRun(() => this._careCall("render_welcome_message", { property_id: prop.id, reservation_key: d.key, include_code: !!d.include_code, notify: !!d.notify }, true).then((r) => { d.result = r; }))) { if (d.result && d.result.code_included) { clearTimeout(this._careTimer); this._careTimer = setTimeout(() => this._careClose(), 60000); } this._render(); }
    } else if (a === "care_wcopy") {
      try { await navigator.clipboard.writeText(d.result?.message || ""); d.copied = true; } catch (e) { d.copied = false; }
      this._render(); setTimeout(() => { if (this._care === d) { d.copied = false; this._render(); } }, 2000);
    } else if (a === "care_close") this._careClose();
    else if (a === "care_home") {
      if (this._busy) return;
      this._busy = true; this._render();
      try { await this._careCall("mark_child_home", { property_id: prop.id, person: b.dataset.person }); } catch (e) { this._error = e?.message || String(e); }
      this._busy = false; this._load();
    } else if (a === "care_report_send") {
      if (this._busy) return;
      this._busy = true; this._reportOk = false; this._render();
      try { await this._careCall("send_weekly_report", { property_id: prop.id }, true); this._reportOk = true; } catch (e) { this._error = e?.message || String(e); }
      this._busy = false; this._load();
    } else if (a === "care_autolock" || a === "care_night") {
      if (this._busy) return;
      this._busy = true; this._render();
      try { await this._hass.callService("switch", b.dataset.on === "1" ? "turn_on" : "turn_off", { entity_id: b.dataset.entity }); later(); } catch (e) { this._error = e?.message || String(e); }
      this._busy = false; this._load();
    } else if (a === "care_temp") { this._care = { dlg: "temp", duration: "2h", label: "", single: false }; this._render(); }
    else if (a === "care_label") { d.label = b.dataset.label; this._render(); }
    else if (a === "care_temp_retry") {
      if (this._busy) return;
      this._busy = true; this._render();
      let r = null;
      try { r = await this._careCall("retry_temporary_code", { property_id: prop.id, key: b.dataset.key }, true); } catch (e) { this._error = e?.message || String(e); }
      this._busy = false;
      if (r) {
        this._care = { dlg: "temp_done", result: { code: r.code ? String(r.code) : null, valid_until: r.valid_until, label: r.label, single_use: r.single_use } };
        clearTimeout(this._careTimer); this._careTimer = setTimeout(() => this._careClose(), 120000);
      }
      this._render(); this._load(); later();
    } else if (a === "care_temp_go") {
      const ok = await this._careRun(async () => {
        const r = await this._careCall("create_temporary_code", { property_id: prop.id, duration: d.duration || "2h", label: d.label || "", single_use: !!d.single }, true);
        d.result = { code: r.code ? String(r.code) : null, valid_until: r.valid_until, label: r.label, single_use: r.single_use };
      });
      if (ok) {
        d.dlg = "temp_done"; this._render(); later();
        clearTimeout(this._careTimer); this._careTimer = setTimeout(() => this._careClose(), 120000);  // le code n'est jamais gardé plus de 2 min
      }
    } else if (a === "care_copy") {
      const v = d.result && d.result.code; if (!v) return;
      try { await navigator.clipboard.writeText(v); } catch (e) {
        const ta = document.createElement("textarea"); ta.value = v; ta.style.position = "fixed"; ta.style.opacity = "0";
        document.body.appendChild(ta); ta.select(); try { document.execCommand("copy"); } catch (e2) { /* copie impossible */ } ta.remove();
      }
      d.copied = true; this._render();
    } else if (a === "care_share") {
      const r = d.result || {};
      try { await navigator.share({ text: t.care.share_text.replace("{c}", r.code).replace("{t}", this._fmtHM(r.valid_until)) }); } catch (e) { /* partage annulé */ }
    } else if (a === "care_del_ask") { this._care = { dlg: "del", key: b.dataset.key }; this._render(); }
    else if (a === "care_del_go") {
      if (await this._careRun(() => this._careCall("delete_temporary_code", { property_id: prop.id, key: d.key }))) { this._care = { dlg: null }; this._load(); later(); }
    } else if (a === "care_vac") {
      const v = (prop.care && prop.care.vacation) || {};
      this._care = { dlg: "vac", start: "", end: "", family: !!v.include_family, keep: [...(v.keep_ids || [])] }; this._render();
    } else if (a === "care_vac_next") {
      const ok = await this._careRun(async () => {
        d.preview = await this._careCall("set_vacation_mode", { property_id: prop.id, enabled: true, ...(d.start ? { start: d.start } : {}), ...(d.end ? { end: d.end } : {}), include_family: !!d.family, keep: d.keep || [], dry_run: true }, true);
      });
      if (ok) { d.dlg = "vac_confirm"; this._render(); }
    } else if (a === "care_vac_go") {
      if (await this._careRun(() => this._careCall("set_vacation_mode", { property_id: prop.id, enabled: true, ...(d.start ? { start: d.start } : {}), ...(d.end ? { end: d.end } : {}), include_family: !!d.family, keep: d.keep || [] }))) { this._care = { dlg: null }; this._load(); later(); }
    } else if (a === "care_vac_stop") { this._care = { dlg: "vac_stop" }; this._render(); }
    else if (a === "care_vac_stop_go") {
      if (await this._careRun(() => this._careCall("set_vacation_mode", { property_id: prop.id, enabled: false }))) { this._care = { dlg: null }; this._load(); later(); }
    }
  }
  _mapHtml(t, prop) {
    const M = window.NukiAccesXaMap;
    if (!M || !prop) return "";
    const pts = M.points(this._data, this._hass, { properties: [prop.id] });
    if (!pts.length) return "";
    return `<details class="mapsec" ${this._mapOpen ? "open" : ""}><summary>${t.map}</summary><div id="nac-map"></div></details>`;
  }
  _mountMap() {
    const M = window.NukiAccesXaMap, el = this.shadowRoot.getElementById("nac-map");
    if (this._mapHandle) { this._mapHandle.destroy(); this._mapHandle = null; }
    this.shadowRoot.querySelectorAll(".nac-links").forEach((n) => n.remove());
    if (!M || !el || !this._mapOpen) return;
    const { prop } = this._pick();
    const t = M.i18n[M.lang(this._hass, this._config)];
    const pts = M.points(this._data, this._hass, { properties: [prop.id] });
    M.mount(el, pts, { zoom: 15, height: 220, dark: !!this._hass?.themes?.darkMode, t }).then((h) => { this._mapHandle = h; });
    el.insertAdjacentHTML("afterend", pts.filter((p) => p.kind === "property" && p.links && p.links.google_maps).map((p) => `<div class="mlinks nac-links">${M.linksHtml(p.links, t)}</div>`).join(""));
  }
  /* Révélation à la demande (administrateurs) : le code n'est jamais dans les états ni les attributs ; il vit 30 s dans cette carte. */
  _hideCode() { this._code = null; this._copied = false; clearTimeout(this._codeTimer); }
  async _reveal(kind, id, prop) {
    if (this._code && this._code.key === `${kind}:${id}`) { this._hideCode(); this._render(); return; }
    try {
      let value;
      if (kind === "stay") value = (await this._hass.callWS({ type: "nuki_accesxa/get_code", property_id: prop, reservation_key: id })).code;
      else value = (await this._hass.callWS({ type: "call_service", domain: "nuki_accesxa", service: "reveal_code", service_data: { auth_id: id }, return_response: true })).response.code;
      this._hideCode();
      this._code = { key: `${kind}:${id}`, value: String(value) };
      this._codeTimer = setTimeout(() => { this._hideCode(); this._render(); }, 30000);
    } catch (e) { this._error = NAC_I18N[nacLang(this._hass, this._config)].err[e?.code] || e?.message || String(e); }
    this._render();
  }
  async _copyCode() {
    if (!this._code) return;
    const v = this._code.value;
    try { await navigator.clipboard.writeText(v); } catch (e) {
      const ta = document.createElement("textarea"); ta.value = v; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select(); try { document.execCommand("copy"); } catch (e2) { /* copie impossible */ } ta.remove();
    }
    this._copied = true; this._render();
    setTimeout(() => { this._copied = false; if (this._code) this._render(); }, 2000);
  }
  _canReveal(admin, flag) { return !!admin && flag !== false; }
  _eyeHtml(t, kind, id, prop) {
    const showing = this._code && this._code.key === `${kind}:${id}`;
    const attrs = `data-kind="${nacEsc(kind)}" data-id="${nacEsc(id)}" data-prop="${nacEsc(prop || "")}"`;
    if (!showing) return `<span class="codebox"><span class="code" aria-label="${nacEsc(t.code)}">••••••</span><button class="sec ico" data-act="reveal" ${attrs} title="${nacEsc(t.show_code)}" aria-label="${nacEsc(t.show_code)}"><ha-icon icon="mdi:eye"></ha-icon></button></span>`;
    return `<span class="codebox"><span class="code on" aria-live="polite">${nacEsc(this._code.value)}</span>
      <button class="sec ico" data-act="copy" title="${nacEsc(t.copy_code)}" aria-label="${nacEsc(t.copy_code)}"><ha-icon icon="${this._copied ? "mdi:check" : "mdi:content-copy"}"></ha-icon></button>
      <button class="sec ico" data-act="reveal" ${attrs} title="${nacEsc(t.hide_code)}" aria-label="${nacEsc(t.hide_code)}"><ha-icon icon="mdi:eye-off"></ha-icon></button>
      <span class="muted">${this._copied ? nacEsc(t.copied) : nacEsc(t.code_hint)}</span></span>`;
  }
  _fmt(iso, withTime = true) {
    if (!iso) return "—";
    const d = new Date(iso); if (isNaN(d)) return "—";
    const loc = nacLocale(this._hass, this._config);
    return d.toLocaleString(loc, withTime ? nacDt(this._hass, { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }) : { day: "2-digit", month: "short" });
  }
  _render() {
    if (!this._config) return;
    const t = NAC_I18N[nacLang(this._hass, this._config)];
    const _p = this._data ? this._pick().prop : null;
    const typeColor = _p && _p.residence_type === "primary" ? "#2e7d32" : "#ef6c00";
    const accent = nacEsc(this._config.accent_color || (_p ? typeColor : "var(--primary-color)"));
    const style = `<style>
      :host{display:block}
      ha-card{padding:16px;--nac-accent:${accent}}
      .hd{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:12px}
      .hd h2{margin:0;font-size:1.15rem;font-weight:500}
      .chip{display:inline-flex;align-items:center;gap:4px;padding:2px 10px;border-radius:12px;font-size:.78rem;background:var(--secondary-background-color);color:var(--primary-text-color)}
      .chip.ok{background:color-mix(in srgb,var(--success-color,#43a047) 20%,transparent);color:var(--success-color,#43a047)}
      .chip.bad{background:color-mix(in srgb,var(--error-color,#db4437) 20%,transparent);color:var(--error-color,#db4437)}
      .chip.warn{background:color-mix(in srgb,var(--warning-color,#ffa600) 22%,transparent);color:var(--warning-color,#ffa600)}
      .tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin-bottom:12px}
      .tile{background:var(--secondary-background-color);border-radius:12px;padding:10px;display:flex;flex-direction:column;gap:2px;min-width:0}
      .tile.warn{outline:1px solid color-mix(in srgb,var(--warning-color,#ffa600) 55%,transparent)}
      .tile.alert{outline:1px solid color-mix(in srgb,var(--error-color,#db4437) 70%,transparent)}
      .tile.warn .vl{color:var(--warning-color,#ffa600)}
      .tile.alert .vl{color:var(--error-color,#db4437)}
      .tile .lb{font-size:.72rem;color:var(--secondary-text-color);text-transform:uppercase;letter-spacing:.04em}
      .tile .vl{display:flex;align-items:center;gap:6px;font-size:1rem;font-weight:500}
      .bar{height:6px;border-radius:3px;background:var(--divider-color);overflow:hidden;margin-top:4px}
      .bar>i{display:block;height:100%;background:var(--nac-accent)}
      .btns{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:8px;margin-bottom:12px}
      button{font:inherit;cursor:pointer;border:0;border-radius:10px;padding:10px;background:var(--nac-accent);color:var(--text-primary-color,#fff)}
      button.sec{background:var(--secondary-background-color);color:var(--primary-text-color)}
      button:disabled{opacity:.5;cursor:default}
      .confirm{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:10px;border-radius:10px;background:color-mix(in srgb,var(--warning-color,#ffa600) 18%,transparent);margin-bottom:12px}
      .sec-t{font-size:.8rem;font-weight:600;color:var(--secondary-text-color);text-transform:uppercase;letter-spacing:.04em;margin:12px 0 6px}
      .stay{background:var(--secondary-background-color);border-radius:12px;padding:10px}
      .row{display:flex;justify-content:space-between;gap:8px;padding:2px 0;font-size:.9rem}
      .row span:first-child{color:var(--secondary-text-color)}
      .code{font-family:var(--code-font-family,monospace);letter-spacing:.15em;font-size:1.05rem}
      .code.on{font-weight:600;user-select:all}
      .codebox{display:inline-flex;align-items:center;gap:6px;flex-wrap:wrap}
      button.ico{padding:4px 8px;min-width:0;line-height:1}
      .chips{display:flex;flex-wrap:wrap;gap:6px}
      ul.log{list-style:none;margin:0;padding:0}
      ul.log li{display:flex;gap:8px;align-items:center;padding:4px 0;border-bottom:1px solid var(--divider-color);font-size:.85rem}
      ul.log li:last-child{border-bottom:0}
      ul.log time{color:var(--secondary-text-color);min-width:92px}
      ul.log .thumb{margin-left:auto;width:40px;height:40px;border-radius:8px;object-fit:cover;border:1px solid var(--divider-color)}
      .plist{display:flex;flex-direction:column;gap:8px}
      .prof{background:var(--secondary-background-color);border-radius:12px;padding:10px;display:flex;flex-direction:column;gap:4px}
      .ph{display:flex;justify-content:space-between;align-items:center;gap:8px}
      .pt{display:flex;align-items:center;gap:6px;min-width:0}
      .prof button{align-self:flex-start;margin-top:4px;padding:6px 12px;font-size:.85rem}
      .pbtn{display:flex;gap:8px;flex-wrap:wrap}
      .hh-sum{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px}
      .hgrp{margin-top:10px}.hgrp>.gt{display:flex;align-items:center;gap:6px;font-weight:600;margin-bottom:6px}
      .hm{background:var(--secondary-background-color);border-radius:12px;padding:10px;display:flex;flex-direction:column;gap:4px;margin-bottom:8px}
      .hm.off{opacity:.75}
      details.hdet{margin-top:12px}details.hdet>summary{cursor:pointer;color:var(--secondary-text-color);font-size:.9rem}
      .imp-t{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
      .fld{display:flex;flex-direction:column;gap:4px;margin-top:12px;font-size:.85rem}
      .fld select{padding:8px;border-radius:8px;border:1px solid var(--divider-color);background:var(--secondary-background-color);color:var(--primary-text-color);font:inherit}
      details.mapsec{margin-top:12px;background:var(--secondary-background-color);border-radius:12px;padding:8px 10px}
      details.mapsec summary{cursor:pointer;font-weight:600;font-size:.8rem;color:var(--secondary-text-color);text-transform:uppercase;letter-spacing:.04em}
      details.mapsec #nac-map{margin-top:8px}
      ${window.NukiAccesXaMap ? window.NukiAccesXaMap.css : ""}
      .tabs{display:flex;gap:4px;margin-bottom:12px;border-bottom:1px solid var(--divider-color)}
      .tabs button{background:transparent;color:var(--secondary-text-color);border-radius:8px 8px 0 0;padding:8px 14px;border-bottom:2px solid transparent}
      .tabs button.on{color:var(--nac-accent);border-bottom-color:var(--nac-accent);font-weight:600}
      .flt{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
      .flt select,.flt input{font:inherit;padding:6px 8px;border-radius:8px;border:1px solid var(--divider-color);background:var(--card-background-color,#fff);color:var(--primary-text-color);min-width:0}
      .flt input{flex:1 1 140px}
      .alist{display:flex;flex-direction:column;gap:8px}
      .au{background:var(--secondary-background-color);border-radius:12px;padding:10px;display:flex;flex-direction:column;gap:4px}
      .au .ah{display:flex;justify-content:space-between;align-items:center;gap:8px}
      .au .an{display:flex;align-items:center;gap:8px;min-width:0;font-weight:500}
      .au .an b{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
      .au .acts{display:flex;gap:6px;margin-top:4px}
      .au .acts button{padding:6px 12px;font-size:.85rem}
      button.danger{background:var(--error-color,#db4437);color:#fff}
      .tbadge{color:#fff;font-weight:600}.tbadge.tp{background:#2e7d32}.tbadge.tr{background:#ef6c00}
      ha-card{border-top:4px solid var(--nac-accent)}
      .note{font-size:.8rem;color:var(--secondary-text-color);padding:6px 0}
      .wmsg{width:100%;box-sizing:border-box;font:inherit;padding:8px;border-radius:8px;border:1px solid var(--divider-color);background:var(--secondary-background-color);color:var(--primary-text-color);resize:vertical}
      .doorw{margin-top:8px}
      .overlay{position:fixed;inset:0;background:rgba(0,0,0,.5);display:flex;align-items:center;justify-content:center;z-index:9;padding:16px}
      .dlg{background:var(--card-background-color,#fff);color:var(--primary-text-color);border-radius:16px;padding:20px;max-width:420px;width:100%;box-shadow:0 8px 32px rgba(0,0,0,.4)}
      .dlg h3{margin:0 0 8px;font-size:1.1rem}
      .dlg .dbtn{display:flex;gap:8px;justify-content:flex-end;margin-top:16px}
      .bigcode{font-size:2rem;font-weight:700;letter-spacing:.25em;text-align:center;padding:12px 0;font-variant-numeric:tabular-nums}
      .dlg input[type=text],.dlg input[type=date]{font:inherit;padding:8px;border-radius:8px;border:1px solid var(--divider-color);background:var(--secondary-background-color);color:var(--primary-text-color)}
      .dlg .fld{margin-top:8px}
      .err{color:var(--error-color,#db4437);font-size:.85rem;padding:6px 0}
      .muted{color:var(--secondary-text-color);font-size:.9rem}
    </style>`;
    let body;
    if (!this._data && !this._error) body = `<div class="muted">${t.loading}</div>`;
    else if (!this._data) body = `<div class="err">${t.error}: ${nacEsc(this._error)}</div>`;
    else {
      const { prop, lockId, lock } = this._pick();
      if (!lock) body = `<div class="muted">${t.not_found}</div>`;
      else {
        const tabs = this._data.is_admin && this._config.show_auth_tab !== false;
        if (!tabs && this._tab === "auth") this._tab = "main";
        body = (tabs ? `<div class="tabs"><button data-act="tab" data-tab="main" class="${this._tab === "main" ? "on" : ""}">${t.tab_main}</button><button data-act="tab" data-tab="auth" class="${this._tab === "auth" ? "on" : ""}"><ha-icon icon="mdi:account-key"></ha-icon> ${t.tab_auth}</button></div>` : "")
          + (this._tab === "auth" ? this._authHtml(t, lockId) : this._body(t, prop, lockId, lock));
      }
    }
    const title = this._config.title ?? ((this._pick().prop && this._pick().prop.name) || t.title);
    const focus = this.shadowRoot.activeElement && this.shadowRoot.activeElement.id === "au-q" ? this.shadowRoot.activeElement.selectionStart : null;
    this.shadowRoot.innerHTML = `${style}<ha-card><div class="hd"><h2>${nacEsc(title)}</h2>${this._head(t)}</div>${body}${this._error && this._data ? `<div class="err">${nacEsc(this._error)}</div>` : ""}</ha-card>`;
    this._bind();
    if (focus !== null) { const q = this.shadowRoot.getElementById("au-q"); if (q) { q.focus(); q.setSelectionRange(focus, focus); } }
  }
  _head(t) {
    const { lock } = this._pick(); if (!lock) return "";
    const online = lock.snapshot?.online;
    const wh = this._data?.webhook, ws = wh?.status;
    const whChip = ws && ws !== "disabled" && t.wh[ws] ? `<span class="chip ${ws === "active" || ws === "manual" ? "ok" : ws === "registered" ? "" : "warn"}" title="${nacEsc(wh.last_event ? this._fmt(wh.last_event) : "")}"><ha-icon icon="mdi:${ws === "active" || ws === "manual" ? "lightning-bolt" : "webhook"}"></ha-icon>${t.wh[ws]}</span>` : "";
    const _pr = this._pick().prop, prim = _pr && _pr.residence_type === "primary";
    const badge = _pr ? `<span class="chip tbadge ${prim ? "tp" : "tr"}" title="${nacEsc(prim ? t.hh.badge_primary : t.hh.badge_rental)}"><ha-icon icon="${prim ? "mdi:home-heart" : "mdi:bag-suitcase"}"></ha-icon>${nacEsc(prim ? t.hh.badge_primary : t.hh.badge_rental)}</span>` : "";
    return `${badge}${this._careVacationBadge(t, _pr)}${whChip}<span class="chip ${online ? "ok" : "bad"}"><ha-icon icon="mdi:${online ? "cloud-check-outline" : "cloud-off-outline"}"></ha-icon>${online ? t.online : t.offline}</span>`;
  }
  _doorHtml(t, prop, admin) {
    const d = prop && prop.door, W = t.wm; if (!d || !d.watched || !d.open) return "";
    const chips = [`<span class="chip ${d.left_open ? (d.strong ? "bad" : "warn") : ""}"><ha-icon icon="mdi:door-open"></ha-icon>${nacEsc(d.left_open ? W.door_left : W.door_open.replace("{n}", d.open_minutes))}${d.left_open ? " · " + nacEsc(W.door_open.replace("{n}", d.open_minutes)) : ""}</span>`];
    if (d.left_open && d.strong) chips.push(`<span class="chip bad">${nacEsc(W.door_strong)}</span>`);
    for (const r of d.reasons || []) chips.push(`<span class="chip warn">${nacEsc(W.reasons[r] || r)}</span>`);
    if (d.reminders) chips.push(`<span class="chip">${nacEsc(W.reminders.replace("{n}", d.reminders))}</span>`);
    if (d.acknowledged) chips.push(`<span class="chip ok">${nacEsc(W.door_acked)}</span>`); else if (d.snoozed) chips.push(`<span class="chip ok">${nacEsc(W.door_snoozed)}</span>`);
    const min = Number(d.snooze_minutes) || 30, off = this._busy ? "disabled" : "";
    const btns = d.left_open && !d.acknowledged ? `<div class="pbtn"><button class="sec" data-act="door_ack" ${off}><ha-icon icon="mdi:bell-check"></ha-icon> ${nacEsc(W.door_ack)}</button><button class="sec" data-act="door_snooze" data-min="${min}" ${off}><ha-icon icon="mdi:bell-sleep"></ha-icon> ${nacEsc(W.door_snooze.replace("{n}", min))}</button></div>` : "";
    return `<div class="chips doorw">${chips.join("")}</div>${btns}`;
  }
  _cleanerRow(t, prop, st, admin) {
    const W = t.wm, c = prop.cleaner, v = st && st.cleaner; if (!c || !c.enabled) return "";
    const state = v ? v.state : null;
    const chip = state ? `<span class="chip ${state === "active" ? "ok" : state === "blocked" ? "warn" : ""}">${nacEsc(W.cst[state] || state)}</span>` : `<span class="muted">${nacEsc(W.clean_none)}</span>`;
    const win = v && v.from && v.until ? `<div class="muted">${nacEsc(W.cwin.replace("{a}", this._fmt(v.from)).replace("{b}", this._fmt(v.until)))}</div>` : "";
    const off = this._busy ? "disabled" : "";
    const acts = admin && st ? `<div class="pbtn"><button class="sec" data-act="clean_skip" data-key="${nacEsc(st.key)}" data-skip="${v && v.skipped ? "0" : "1"}" ${off}><ha-icon icon="mdi:cancel"></ha-icon> ${nacEsc(v && v.skipped ? W.clean_unskip : W.clean_skip)}</button>${v && state && !["skipped", "too_short", "overlap"].includes(state) ? `<button class="sec" data-act="clean_regen" data-key="${nacEsc(st.key)}" ${off}><ha-icon icon="mdi:refresh"></ha-icon> ${nacEsc(W.clean_regen)}</button>` : ""}</div>` : "";
    return `<div class="row"><span>${nacEsc(W.clean)}</span><span>${chip}</span></div>${win}${acts}`;
  }
  _welcomeDialog(t, prop) {
    const d = this._care || {}; if (d.dlg !== "welcome") return "";
    const W = t.wm, busy = d.busy || this._busy ? "disabled" : "";
    const err = d.err ? `<div class="err">${nacEsc(d.err)}</div>` : "";
    const canCode = this._data && this._data.is_admin && this._data.reveal_allowed;
    const r = d.result;
    const body = r
      ? `<textarea class="wmsg" readonly rows="10">${nacEsc(r.message)}</textarea>${r.unknown_placeholders && r.unknown_placeholders.length ? `<div class="note">${nacEsc(W.unknown.replace("{n}", r.unknown_placeholders.join(", ")))}</div>` : ""}
         <div class="dbtn"><button class="sec" data-act="care_wcopy"><ha-icon icon="${d.copied ? "mdi:check" : "mdi:content-copy"}"></ha-icon> ${nacEsc(d.copied ? W.copied : W.copy)}</button><button data-act="care_close">${nacEsc(t.care.close)}</button></div>`
      : `<div class="muted">${nacEsc(W.welcome_d)}</div>
         ${canCode ? `<label class="fld"><span><input type="checkbox" data-care="include_code" ${d.include_code ? "checked" : ""}> ${nacEsc(W.with_code)}</span></label><div class="muted">${nacEsc(W.code_note)}</div>` : `<div class="muted">${nacEsc(this._data && this._data.reveal_allowed === false ? W.no_reveal : "")}</div>`}
         <label class="fld"><span><input type="checkbox" data-care="notify" ${d.notify ? "checked" : ""}> ${nacEsc(W.notify)}</span></label>${err}
         <div class="dbtn"><button class="sec" data-act="care_close">${nacEsc(t.cancel)}</button><button data-act="care_wgo" ${busy}>${nacEsc(d.busy ? t.care.loading : W.make)}</button></div>`;
    return `<div class="overlay"><div class="dlg" role="dialog"><h3>${nacEsc(W.welcome_t)}</h3>${body}</div></div>`;
  }
  _body(t, prop, lockId, lock) {
    const c = this._config, s = lock.snapshot || {}, admin = this._data.is_admin;
    const ls = s.lock_state || "unknown";
    let h = "";
    if (c.show_battery && s.is_opener) h += this._openerHtml(t, s, lock);
    else if (c.show_battery) {
      const pct = s.battery_pct, crit = s.battery_critical;
      h += `<div class="tiles">
        <div class="tile"><span class="lb">${t.lock_state}</span><span class="vl"><ha-icon icon="${NAC_ICON[ls] || "mdi:lock-question"}"></ha-icon>${nacEsc(t.ls[ls] || ls)}</span>${lock.optimistic ? `<span class="muted">${t.optimistic}</span>` : ""}</div>
        <div class="tile ${s.door_state === "opened" && s.lock_state === "locked" ? "alert" : s.door_state === "opened" ? "warn" : ""}"><span class="lb">${t.door}</span><span class="vl"><ha-icon icon="mdi:${!s.door_sensor_paired ? "door-closed-lock" : s.door_state === "opened" ? "door-open" : s.door_state === "closed" ? "door-closed" : "door"}"></ha-icon>${nacEsc(s.door_sensor_paired === false ? (t.ds.unavailable) : (t.ds[s.door_state] || s.door_state || "—"))}</span>${s.door_state === "opened" && lock.door_open_minutes != null ? `<span class="muted">${nacEsc((t.open_for || "").replace("{n}", String(lock.door_open_minutes)))}</span>` : ""}${s.door_state === "opened" && s.lock_state === "locked" ? `<span class="chip bad">${t.locked_open}</span>` : ""}${s.doorsensor_battery_critical ? `<span class="chip bad">${t.doorsensor_critical}</span>` : ""}</div>
        <div class="tile"><span class="lb">${t.battery}</span><span class="vl">${pct ?? "—"}${pct != null ? " %" : ""}</span>${pct != null ? `<div class="bar"><i style="width:${Math.max(0, Math.min(100, pct))}%"></i></div>` : ""}
          <span class="chips">${crit ? `<span class="chip bad">${t.battery_critical}</span>` : ""}${s.battery_charging ? `<span class="chip ok">${t.charging}</span>` : ""}${s.keypad_paired && s.keypad_battery_critical ? `<span class="chip bad">${t.keypad_critical}</span>` : ""}</span></div>
      </div>`;
    }
    h += this._doorHtml(t, prop, admin);
    if (c.show_buttons && admin && s.is_opener && lock.opener_actions_enabled) {
      h += this._confirm
        ? `<div class="confirm"><span>${t.op.confirm_strike}</span><button data-act="op_strike_yes">${t.yes}</button><button class="sec" data-act="cancel">${t.cancel}</button></div>`
        : `<div class="btns">
            <button data-act="op" data-op="${s.ring_to_open ? "deactivate_rto" : "activate_rto"}" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:bell-ring-outline"></ha-icon> ${s.ring_to_open ? t.op.rto_off : t.op.rto_on}</button>
            <button class="sec" data-act="op" data-op="${s.continuous_mode ? "deactivate_cm" : "activate_cm"}" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:door-sliding-open"></ha-icon> ${s.continuous_mode ? t.op.cm_off : t.op.cm_on}</button>
            <button class="sec" data-act="op_strike" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:door-open"></ha-icon> ${t.op.strike}</button>
          </div>`;
    }
    if (c.show_buttons && admin && !s.is_opener) {
      h += this._confirm
        ? `<div class="confirm"><span>${t.confirm_unlatch}</span><button data-act="unlatch_yes">${t.yes}</button><button class="sec" data-act="cancel">${t.cancel}</button></div>`
        : `<div class="btns">
            <button data-act="lock" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:lock"></ha-icon> ${t.lock}</button>
            <button data-act="unlock" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:lock-open-variant"></ha-icon> ${t.unlock}</button>
            <button class="sec" data-act="unlatch" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:door-open"></ha-icon> ${t.unlatch}</button>
            <button class="sec" data-act="lock_n_go" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:lock-clock"></ha-icon> ${t.lock_n_go}</button>
          </div>`;
    }
    if (c.show_stay && prop && prop.residence_type !== "primary") {
      const st = prop.current || prop.next;
      h += `<div class="sec-t">${prop.current ? t.current_stay : t.next_stay}</div>`;
      if (!st) h += `<div class="muted">${t.no_stay}</div>`;
      else {
        h += `<div class="stay">
          <div class="row"><span>${t.planned_arrival}</span><span>${this._fmt(st.start)}</span></div>
          <div class="row"><span>${t.real_arrival}</span><span>${st.actual_arrival ? this._fmt(st.actual_arrival) : t.not_yet}</span></div>
          <div class="row"><span>${t.departure}</span><span>${this._fmt(st.end)}</span></div>
          <div class="row"><span>${t.nights}</span><span>${st.nights}</span></div>
          <div class="row"><span>${t.code_status}</span><span class="chip ${st.code_status === "active" ? "ok" : st.code_status === "pending" ? "warn" : ""}">${nacEsc(t.st[st.code_status] || st.code_status)}</span></div>
          ${this._canReveal(admin, this._data?.reveal_allowed) ? `<div class="row"><span>${t.code}</span>${this._eyeHtml(t, "stay", st.key, prop.id)}</div>` : ""}
          ${this._cleanerRow(t, prop, st, admin)}
          ${admin ? `<div class="pbtn"><button class="sec" data-act="care_welcome" data-key="${nacEsc(st.key)}"><ha-icon icon="mdi:message-text-outline"></ha-icon> ${nacEsc(t.wm.welcome)}</button>${prop.current ? `<button class="sec" data-act="care_checkout" data-key="${nacEsc(st.key)}" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:exit-run"></ha-icon> ${nacEsc(t.wm.checkout)}</button>` : ""}</div>` : ""}
          ${admin && prop.current && this._checkout === st.key ? `<div class="confirm"><span>${nacEsc(t.wm.checkout_q)}</span><button data-act="care_checkout_yes" data-key="${nacEsc(st.key)}">${t.yes}</button><button class="sec" data-act="care_checkout_no">${t.cancel}</button></div>` : ""}
        </div>${this._welcomeDialog(t, prop)}`;
      }
    }
    const household = prop && prop.residence_type === "primary" && prop.household && c.show_household !== false;
    if (household) h += this._householdHtml(t, prop, admin);
    if (household && prop.care && c.show_care !== false) h += this._careHtml(t, prop, admin);
    if (household) {
      // Maison principale : les profils créés et les accès adoptés sont dans leurs groupes ; seuls les accès à rattacher restent, repliés.
      const here = new Set((prop.household.groups || []).flatMap((g) => g.entries.map((e) => e.auth_id).filter(Boolean)));
      const pending = c.show_imported !== false ? (prop.imported || []).filter((r) => !(r.adopted && here.has(r.auth_id))) : [];
      h += pending.length ? `<details class="hdet"><summary>${t.hh.pending} (${pending.length})</summary>${this._importedHtml(t, prop, pending, admin)}</details>` : this._adoptDialog(t, prop, [], admin);
    } else if (c.show_profiles !== false && prop && (prop.profiles?.length || (c.show_imported !== false && prop.imported?.length) || prop.residence_type === "primary")) {
      h += this._profilesHtml(t, prop, admin);
    }
    if (c.show_map !== false) h += this._mapHtml(t, prop);
    if (lock.auths) {
      const a = lock.auths;
      h += `<div class="sec-t">${t.accesses}</div><div class="chips">
        <span class="chip ${a.keypad_codes >= a.limit - 10 ? "warn" : ""}">${t.keypad_codes}: ${a.keypad_codes}/${a.limit}</span>
        ${a.by_category ? Object.entries(a.by_category).filter(([k, n]) => k !== "keypad_code" && n > 0).map(([k, n]) => `<span class="chip">${nacEsc(t.au.cat[k] || k)}: ${n}</span>`).join("")
          : Object.entries(a.by_type).filter(([k]) => k !== "keypad_code").map(([k, n]) => `<span class="chip">${nacEsc(t.by_type[k] || k)}: ${n}</span>`).join("")}</div>`;
    }
    if (c.show_activity) {
      const items = (lock.recent || []).slice(0, Number(c.activity_count) || 5);
      h += `<div class="sec-t">${t.activity}</div>`;
      const EV_ICON = { door_opened: "mdi:door-open", door_closed: "mdi:door-closed", door_ajar: "mdi:door-open", door_status_mismatch: "mdi:door", fob: "mdi:remote", fob_used: "mdi:remote", ring: "mdi:bell-ring", rto_activated: "mdi:bell-ring-outline", rto_deactivated: "mdi:bell-off-outline", opener_open: "mdi:door-open", cm_activated: "mdi:door-sliding-open", cm_deactivated: "mdi:door-sliding-lock", button: "mdi:gesture-tap-button" };
      h += items.length ? `<ul class="log">${items.map((e) => {
        const lbl = t.ev[e.action] || e.action;
        const who = (e.actor_name ? e.actor_name : "") || (t.actor[e.actor_type] ?? "");
        const ico = EV_ICON[e.action] || EV_ICON[e.actor_type] || (e.category === "door" ? "mdi:door" : "");
        return `<li><time>${this._fmt(e.date)}</time><span>${ico ? `<ha-icon icon="${ico}"></ha-icon> ` : ""}${nacEsc(lbl)}${who ? ` · ${nacEsc(who)}` : ""}${e.source === "fingerprint" ? " · 🖐" : ""}${e.success === false ? " ⚠" : ""}</span>${e.photo_url ? `<img class="thumb" src="${nacEsc(e.photo_url)}" alt="${nacEsc(t.care.entry_photo)}" loading="lazy" referrerpolicy="no-referrer">` : ""}</li>`;
      }).join("")}</ul>` : `<div class="muted">${t.no_activity}</div>`;
    }
    return h;
  }
  // ------------------------------------------------------------ onglet Autorisations
  _authLock(lockId) { return this._auth?.locks?.[lockId] || Object.values(this._auth?.locks || {})[0] || null; }
  _authName(t, it) {
    if (it.managed) return `${t.au.origin.managed} · ${it.kind === "guest" ? t.au.guest : (t.kind[it.kind] || it.kind)}`;
    return it.name || `${t.au.cat1[it.category] || it.category}`;
  }
  _authSchedule(t, it) {
    const bits = [];
    if (it.weekdays) bits.push(it.weekdays.map((d) => t.wd[d] || d).join(" "));
    if (it.time_from && it.time_until) bits.push(`${t.au.between} ${it.time_from} ${t.au.to} ${it.time_until}`);
    if (it.allowed_from) bits.push(`${t.au.from} ${this._fmt(it.allowed_from)}`);
    if (it.allowed_until) bits.push(`${t.au.until} ${this._fmt(it.allowed_until)}`);
    return bits.length ? bits.join(" · ") : t.au.every_day;
  }
  _authFiltered(L) {
    const f = this._flt, q = (f.q || "").trim().toLowerCase();
    return (L.items || []).filter((it) => {
      if (f.cat === "fingerprint" ? !it.fingerprints : (f.cat !== "all" && it.category !== f.cat)) return false;
      if (f.origin !== "all" && it.origin !== f.origin) return false;
      if (f.status !== "all" && it.status !== f.status) return false;
      if (q && !String(it.name || "").toLowerCase().includes(q) && !(it.fingerprint_names || []).some((n) => String(n).toLowerCase().includes(q))) return false;
      return true;
    });
  }
  _authRow(t, it, lockId, canManage) {
    const ICON = { app: "mdi:cellphone-key", keypad_code: "mdi:dialpad", fob: "mdi:remote", badge: "mdi:nfc-variant", other: "mdi:help-circle-outline" };
    const scls = it.status === "active" ? "ok" : it.status === "disabled" || it.status === "expired" ? "bad" : "warn";
    const fp = it.fingerprints ? `<span class="chip" title="${nacEsc((it.fingerprint_names || []).join(", "))}"><ha-icon icon="mdi:fingerprint"></ha-icon>${it.fingerprints} ${t.au.fingerprints}</span>` : "";
    const names = it.fingerprint_names && it.fingerprint_names.length ? `<div class="muted">${t.au.fp_names} : ${nacEsc(it.fingerprint_names.join(", "))}</div>` : "";
    const busy = this._busy ? "disabled" : "";
    let acts = "";
    if (it.managed) acts = `<div class="note">${t.au.managed_note}</div>`;
    else if (canManage) acts = `<div class="acts">
        <button class="sec" data-act="au_ask" data-kind="${it.enabled ? "disable" : "enable"}" data-id="${nacEsc(it.id)}" ${busy}><ha-icon icon="${it.enabled ? "mdi:pause-circle-outline" : "mdi:play-circle-outline"}"></ha-icon> ${it.enabled ? t.au.disable : t.au.enable}</button>
        <button class="danger" data-act="au_ask" data-kind="delete" data-id="${nacEsc(it.id)}" ${busy}><ha-icon icon="mdi:delete-outline"></ha-icon> ${t.au.delete}</button></div>`;
    return `<div class="au"><div class="ah"><span class="an"><ha-icon icon="${ICON[it.category] || ICON.other}"></ha-icon><b>${nacEsc(this._authName(t, it))}</b></span>
      <span class="chips"><span class="chip ${it.managed ? "" : "warn"}">${nacEsc(t.au.origin[it.origin])}</span><span class="chip ${scls}">${nacEsc(t.au.status[it.status] || it.status)}</span></span></div>
      <div class="chips"><span class="chip">${nacEsc(t.au.cat1[it.category] || it.category)}</span>${fp}${it.profile_label ? `<span class="chip"><ha-icon icon="mdi:account-key"></ha-icon>${nacEsc(it.profile_label)}</span>` : ""}${it.remote_allowed ? `<span class="chip"><ha-icon icon="mdi:cloud-outline"></ha-icon>${t.au.remote}</span>` : ""}</div>
      ${names}
      ${it.has_code && this._canReveal(true, this._auth?.reveal_allowed) ? `<div class="row"><span>${t.code}</span>${this._eyeHtml(t, "auth", it.id, "")}</div>` : ""}
      <div class="muted">${t.au.last_use} : ${it.last_active ? nacEsc(this._fmt(it.last_active)) : t.au.never} · ${nacEsc(this._authSchedule(t, it))}</div>
      ${acts}</div>`;
  }
  _authListHtml(t, lockId) {
    const L = this._authLock(lockId); if (!L) return "";
    const rows = this._authFiltered(L);
    const canManage = !!this._auth.can_manage_existing;
    return rows.length ? rows.map((it) => this._authRow(t, it, lockId, canManage)).join("") : `<div class="muted">${t.au.empty}</div>`;
  }
  _paintAuthList() {
    const el = this.shadowRoot.getElementById("au-list"); if (!el) return;
    el.innerHTML = this._authListHtml(NAC_I18N[nacLang(this._hass, this._config)], this._pick().lockId);
    this.shadowRoot.querySelectorAll("#au-list button[data-act]").forEach((b) => b.addEventListener("click", () => this._onAct(b)));
  }
  _authHtml(t, lockId) {
    if (!this._auth) return `<div class="muted">${t.au.loading}</div>`;
    const L = this._authLock(lockId);
    if (!L) return `<div class="muted">${t.au.empty}</div>`;
    const c = L.by_category, f = this._flt;
    const opts = (obj, cur) => Object.entries(obj).map(([k, v]) => `<option value="${nacEsc(k)}" ${k === cur ? "selected" : ""}>${nacEsc(v)}</option>`).join("");
    let h = `<div class="sec-t">${t.au.title}</div>
      <div class="chips"><span class="chip"><b>${L.total}</b>&nbsp;${t.au.total}</span>
        <span class="chip"><ha-icon icon="mdi:cellphone-key"></ha-icon>${c.app} ${t.au.cat.app.toLowerCase()}</span>
        <span class="chip ${L.by_category.keypad_code >= L.limit - 10 ? "warn" : ""}"><ha-icon icon="mdi:dialpad"></ha-icon>${c.keypad_code}/${L.limit} ${t.au.cat.keypad_code.toLowerCase()}</span>
        <span class="chip"><ha-icon icon="mdi:fingerprint"></ha-icon>${c.fingerprint} ${t.au.cat.fingerprint.toLowerCase()}</span>
        <span class="chip"><ha-icon icon="mdi:remote"></ha-icon>${c.fob || 0} ${t.au.cat.fob.toLowerCase()}</span>
        <span class="chip"><ha-icon icon="mdi:nfc-variant"></ha-icon>${c.badge || 0} ${t.au.cat.badge.toLowerCase()}</span>
        ${c.other ? `<span class="chip">${c.other} ${t.au.cat.other.toLowerCase()}</span>` : ""}</div>
      <div class="note">${t.au.fp_note}</div>
      ${this._auth.can_manage_existing ? "" : `<div class="note">${t.au.readonly}</div>`}
      ${this._auth.names_visible ? "" : `<div class="note">${t.au.names_hidden}</div>`}
      <div class="flt">
        <select data-flt="cat">${opts(t.au.cat, f.cat)}</select>
        <select data-flt="origin">${opts(t.au.origin, f.origin)}</select>
        <select data-flt="status">${opts(t.au.status, f.status)}</select>
        <input id="au-q" data-flt="q" type="search" placeholder="${nacEsc(t.au.search)}" value="${nacEsc(f.q)}">
      </div>
      <div class="alist" id="au-list">${this._authListHtml(t, lockId)}</div>`;
    h += `<div class="sec-t">${t.au.users}</div>`;
    h += (L.users && L.users.length) ? `<div class="alist">${L.users.map((u) => `<div class="au"><div class="ah"><span class="an"><ha-icon icon="mdi:account"></ha-icon><b>${nacEsc(u.name)}</b></span>
        <span class="chips">${u.kind === "company" ? `<span class="chip">${t.au.company}</span>` : ""}<span class="chip">${u.auths} ${t.au.linked}</span></span></div>
        ${u.email_masked ? `<div class="muted">${nacEsc(u.email_masked)}</div>` : ""}</div>`).join("")}</div>` : `<div class="muted">${t.au.no_users}</div>`;
    if (this._dialog) {
      const it = (L.items || []).find((x) => String(x.id) === this._dialog.id);
      if (it) {
        const k = this._dialog.kind, n = this._authName(t, it);
        const title = t.au[`dlg_${k}_t`], text = t.au[`dlg_${k}`].replace("{n}", nacEsc(n));
        h += `<div class="overlay"><div class="dlg" role="alertdialog"><h3>${title}</h3><div>${text}</div>
          <div class="dbtn"><button class="sec" data-act="au_no">${t.cancel}</button><button class="${k === "delete" ? "danger" : ""}" data-act="au_yes" ${this._busy ? "disabled" : ""}>${k === "delete" ? t.au.delete : t.au.dlg_confirm}</button></div></div></div>`;
      }
    }
    return h;
  }
  _askAuth(kind, id) { this._dialog = { kind, id }; this._render(); }
  async _doAuth() {
    const d = this._dialog, { lockId } = this._pick();
    if (!d || !lockId || this._busy) return;
    this._busy = true; this._render();
    try {
      // Une seule autorisation à la fois, jamais en lot ; « confirm_unmanaged » = la boîte de dialogue vient d'être confirmée.
      if (d.kind === "delete") await this._hass.callService("nuki_accesxa", "delete_authorization", { smartlock_id: lockId, auth_id: d.id, confirm_unmanaged: true });
      else await this._hass.callService("nuki_accesxa", "update_authorization", { smartlock_id: lockId, auth_id: d.id, enabled: d.kind === "enable", confirm_unmanaged: true });
      [3000, 20000].forEach((ms) => setTimeout(() => this._loadAuth(), ms));
    } catch (e) { this._error = e?.message || String(e); }
    this._dialog = null; this._busy = false; this._loadAuth();
  }
  _bind() {
    this.shadowRoot.querySelectorAll("img.thumb").forEach((img) => img.addEventListener("error", () => { img.style.display = "none"; }));  // lien signé expiré ou photo purgée
    this.shadowRoot.querySelectorAll("button[data-act]").forEach((b) => b.addEventListener("click", () => this._onAct(b)));
    this.shadowRoot.querySelectorAll("select[data-adopt]").forEach((el) => el.addEventListener("change", () => { if (this._adopt) this._adopt[el.dataset.adopt] = el.value; }));
    this.shadowRoot.querySelectorAll("[data-care]").forEach((el) => el.addEventListener(el.type === "text" || el.type === "date" ? "input" : "change", () => this._careForm(el)));
    this.shadowRoot.querySelectorAll("input[data-keep]").forEach((el) => el.addEventListener("change", () => {
      const k = this._care.keep || (this._care.keep = []); const id = el.dataset.keep;
      this._care.keep = el.checked ? [...new Set([...k, id])] : k.filter((x) => x !== id);
    }));
    this._bindRest();
  }
  _onAct(b) {
    {
      const a = b.dataset.act;
      if (a === "tab") { this._hideCode(); this._tab = b.dataset.tab; this._dialog = null; this._render(); if (this._tab === "auth") this._loadAuth(); }
      else if (a === "au_ask") this._askAuth(b.dataset.kind, b.dataset.id);
      else if (a === "au_no") { this._dialog = null; this._render(); }
      else if (a === "au_yes") this._doAuth();
      else if (a === "unlatch") { this._confirm = true; this._render(); }
      else if (a === "cancel") { this._confirm = false; this._render(); }
      else if (a === "unlatch_yes") this._action("unlatch");
      else if (a === "op") this._openerAction(b.dataset.op);
      else if (a === "op_strike") { this._confirm = true; this._render(); }
      else if (a === "op_strike_yes") this._openerAction("electric_strike");
      else if (a === "reveal") this._reveal(b.dataset.kind, b.dataset.id, b.dataset.prop);
      else if (a === "copy") this._copyCode();
      else if (a.startsWith("care_")) this._careAct(a, b);
      else if (a === "adopt") this._askAdopt(b.dataset.id);
      else if (a === "adopt_no") { this._adopt = null; this._render(); }
      else if (a === "adopt_release") this._doAdopt(b.dataset.id, "", "", null);
      else if (a === "adopt_yes") this._doAdopt(this._adopt.id, this._adopt.kind, this._adopt.person, this._pick().prop?.id);
      else if (a === "profile") this._toggleProfile(b.dataset.prop, b.dataset.pid, b.dataset.enable === "1");
      else if (a === "extend") this._extend(b.dataset.prop, b.dataset.pid, Number(b.dataset.days));
      else this._action(a);
    }
  }
  _bindRest() {
    this.shadowRoot.querySelectorAll("[data-flt]").forEach((el) => {
      const k = el.dataset.flt;
      el.addEventListener(k === "q" ? "input" : "change", () => { this._flt[k] = el.value; this._paintAuthList(); });
    });
    const det = this.shadowRoot.querySelector("details.mapsec");
    if (det) det.addEventListener("toggle", () => { this._mapOpen = det.open; this._mountMap(); });
    this._mountMap();
  }
}

class NukiAccesXaCardEditor extends HTMLElement {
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
    const t = NAC_I18N[nacLang(this._hass, this._config)].ed;
    const props = (this._overview?.properties || []).map((p) => ({ value: p.id, label: p.name }));
    const locks = Object.keys(this._overview?.locks || {}).map((id) => ({ value: id, label: `…${id.slice(-4)}` }));
    const schema = [
      { name: "title", selector: { text: {} } },
      { name: "property", selector: { select: { options: [{ value: "", label: t.auto }, ...props], mode: "dropdown" } } },
      { name: "lock", selector: { select: { options: [{ value: "", label: t.auto }, ...locks], mode: "dropdown" } } },
      { type: "grid", name: "", schema: [
        { name: "show_battery", selector: { boolean: {} } }, { name: "show_buttons", selector: { boolean: {} } },
        { name: "show_stay", selector: { boolean: {} } }, { name: "show_activity", selector: { boolean: {} } },
        { name: "show_profiles", selector: { boolean: {} } }, { name: "show_household", selector: { boolean: {} } }, { name: "show_care", selector: { boolean: {} } }, { name: "show_imported", selector: { boolean: {} } }, { name: "show_map", selector: { boolean: {} } },
        { name: "show_auth_tab", selector: { boolean: {} } } ] },
      { name: "activity_count", selector: { number: { min: 1, max: 15, mode: "box" } } },
      { name: "accent_color", selector: { text: {} } },
      { name: "language", selector: { select: { options: [{ value: "", label: t.auto }, { value: "fr", label: "Français" }, { value: "en", label: "English" }, { value: "de", label: "Deutsch" }, { value: "it", label: "Italiano" }, { value: "nl", label: "Nederlands" }], mode: "dropdown" } } },
    ];
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => t[s.name] || s.name;
      this._form.addEventListener("value-changed", (ev) => {
        const v = { ...ev.detail.value };
        ["property", "lock", "language", "title", "accent_color"].forEach((k) => { if (v[k] === "" || v[k] == null) delete v[k]; });
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: { ...this._config, ...v } }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.computeLabel = (s) => t[s.name] || s.name;
    this._form.schema = schema;
    this._form.data = { show_auth_tab: true, show_battery: true, show_buttons: true, show_stay: true, show_activity: true, show_profiles: true, show_household: true, show_care: true, show_imported: true, show_map: true, activity_count: 5, property: "", lock: "", language: "", ...this._config };
  }
}

customElements.get("nuki-accesxa-card") || customElements.define("nuki-accesxa-card", NukiAccesXaCard);
customElements.get("nuki-accesxa-card-editor") || customElements.define("nuki-accesxa-card-editor", NukiAccesXaCardEditor);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "nuki-accesxa-card")) {
  window.customCards.push({ type: "nuki-accesxa-card", name: "Nuki Accès XA", preview: true, documentationURL: "https://github.com/XAV59213/nuki_accesxa",
    description: "Nuki lock: status, battery, controls, stay, visitors, map, access and activity. / Serrure Nuki : état, batterie, commandes, séjour, intervenants, carte, accès et activité." });
}
console.info(`%c NUKI-ACCESXA-CARD %c ${NAC_VERSION} `, "color:#fff;background:#2196f3;font-weight:700", "color:#2196f3;background:#fff");
