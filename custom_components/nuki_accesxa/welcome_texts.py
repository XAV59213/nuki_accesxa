"""Textes du message d'accueil (jours, mois, modèles par défaut, mentions neutres, mots génériques) — dictionnaires de textes."""

from __future__ import annotations

DAYS = {
    "fr": ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"),
    "en": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
}
MONTHS = {
    "fr": ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"),
    "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"),
}
FALLBACK_NAME = {"fr": "voyageur", "en": "guest"}
CODE_MASK = {"fr": "[code non inclus]", "en": "[code not included]"}
CODE_MISSING = {"fr": "[code pas encore créé]", "en": "[code not created yet]"}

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
}
GENERIC = frozenset({
    "reserved", "reservation", "réservation", "réservé", "reserve", "airbnb", "booking", "booking.com", "vrbo", "blocked", "bloqué",
    "bloque", "closed", "fermé", "not", "available", "unavailable", "indisponible", "owner", "propriétaire", "guest", "voyageur",
    "hôte", "host", "stay", "séjour", "sejour", "block", "calendar", "calendrier", "tentative",
})
