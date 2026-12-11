"""Textes du message d'accueil (jours, mois, modèles par défaut, mentions neutres, mots génériques) — dictionnaires de textes."""

from __future__ import annotations

DAYS = {
    "fr": ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"),
    "en": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
    "de": ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"),
    "it": ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"),
    "nl": ("maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"),
}
MONTHS = {
    "fr": ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"),
    "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"),
    "de": ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"),
    "it": ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"),
    "nl": ("januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december"),
}
FALLBACK_NAME = {"fr": "voyageur", "en": "guest", "de": "Gast", "it": "ospite", "nl": "gast"}
CODE_MASK = {"fr": "[code non inclus]", "en": "[code not included]", "de": "[Code nicht enthalten]", "it": "[codice non incluso]",
              "nl": "[code niet inbegrepen]"}
CODE_MISSING = {"fr": "[code pas encore créé]", "en": "[code not created yet]", "de": "[Code noch nicht erstellt]",
                "it": "[codice non ancora creato]",
                "nl": "[code nog niet aangemaakt]"}

DEFAULT_TEMPLATES = {
    "fr": (
        "Bonjour {prenom},\n\n"
        "Bienvenue ! Votre arrivée est prévue le {arrivee_date} à partir de {arrivee_heure} et votre départ le {depart_date} "
        "avant {depart_heure}.\n\n"
        "Adresse : {adresse}\n{instructions}\n\n"
        "Votre code d'accès (clavier de la porte) : {code}\n\n"
        "Wi-Fi : {wifi}\n\n"
        "Excellent séjour !"),
    "en": (
        "Hello {prenom},\n\n"
        "Welcome! You are expected on {arrivee_date} from {arrivee_heure} and your departure is on {depart_date} "
        "before {depart_heure}.\n\n"
        "Address: {adresse}\n{instructions}\n\n"
        "Your access code (door keypad): {code}\n\n"
        "Wi-Fi: {wifi}\n\n"
        "Enjoy your stay!"),
    "de": (
        "Hallo {prenom},\n\n"
        "Herzlich willkommen! Ihre Anreise ist am {arrivee_date} ab {arrivee_heure} geplant, die Abreise am {depart_date} "
        "vor {depart_heure}.\n\n"
        "Adresse: {adresse}\n{instructions}\n\n"
        "Ihr Zugangscode (Keypad an der Tür): {code}\n\n"
        "WLAN: {wifi}\n\n"
        "Einen schönen Aufenthalt!"),
    "it": (
        "Ciao {prenom},\n\n"
        "Benvenuto! Il tuo arrivo è previsto il {arrivee_date} a partire dalle {arrivee_heure} e la partenza il {depart_date} "
        "entro le {depart_heure}.\n\n"
        "Indirizzo: {adresse}\n{instructions}\n\n"
        "Il tuo codice di accesso (tastierino della porta): {code}\n\n"
        "Wi-Fi: {wifi}\n\n"
        "Buon soggiorno!"),
    "nl": (
        "Beste {prenom},\n\n"
        "Welkom! Uw aankomst is gepland op {arrivee_date} vanaf {arrivee_heure} en uw vertrek op {depart_date} "
        "vóór {depart_heure}.\n\n"
        "Adres: {adresse}\n{instructions}\n\n"
        "Uw toegangscode (toetsenbord van de deur): {code}\n\n"
        "Wi-Fi: {wifi}\n\n"
        "Een prettig verblijf!"),
}
GENERIC = frozenset({
    "reserved", "reservation", "réservation", "réservé", "reserve", "airbnb", "booking", "booking.com", "vrbo", "blocked", "bloqué",
    "bloque", "closed", "fermé", "not", "available", "unavailable", "indisponible", "owner", "propriétaire", "guest", "voyageur",
    "hôte", "host", "stay", "séjour", "sejour", "block", "calendar", "calendrier", "tentative",
    "reserviert", "belegt", "gesperrt", "blockiert", "nicht", "verfügbar", "nichtverfügbar", "eigentümer", "vermieter", "gast",
    "aufenthalt", "kalender", "prenotato", "prenotazione", "riservato", "bloccato", "chiuso", "non", "disponibile",
    "indisponibile", "proprietario", "ospite", "soggiorno", "calendario",
    "gereserveerd", "reservering", "geblokkeerd", "gesloten", "niet", "beschikbaar", "onbeschikbaar", "eigenaar", "gast",
    "verblijf", "kalender",
})
