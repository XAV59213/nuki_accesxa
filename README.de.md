[🇫🇷 Français](README.md) · [🇬🇧 English](README.en.md) · **🇩🇪 Deutsch** · [🇮🇹 Italiano](README.it.md) · [🇳🇱 Nederlands](README.nl.md)

![Nuki Accès XA — Banner](docs/images/banner.jpg)

[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://hacs.xyz) [![Quality Scale Selbsteinschätzung](https://img.shields.io/badge/Quality%20Scale%20(Selbsteinsch%C3%A4tzung)-48%20done%20%2F%200%20todo%20%2F%206%20exempt-blue)](custom_components/nuki_accesxa/quality_scale.yaml) [![Release](https://img.shields.io/github/v/release/XAV59213/nuki_accesxa?label=release)](https://github.com/XAV59213/nuki_accesxa/releases/latest) [![Downloads](https://img.shields.io/github/downloads/XAV59213/nuki_accesxa/total)](https://github.com/XAV59213/nuki_accesxa/releases) [![Hassfest](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/hassfest.yaml?branch=main&label=Hassfest&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/hassfest.yaml) [![HACS validation](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/validate.yaml?branch=main&label=HACS%20validation&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/validate.yaml) [![Tests](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/tests.yaml?branch=main&label=Tests&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/tests.yaml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Version](https://img.shields.io/badge/VERSION-0.16.4-blue)](CHANGELOG.md) [![Home Assistant](https://img.shields.io/badge/HOME%20ASSISTANT-%3E%3D2026.8.0-41BDF5.svg)](https://www.home-assistant.io) [![Entdecke meine Vitrine](docs/badges/vitrine-badge-40.svg)](https://xav59213.github.io/) [![Auf Forum Domotique diskutieren](docs/badges/forum-domotique-badge-40.svg)](https://forumdomotique.com/forums/topic/4117-nuki-acc%C3%A8s-xa-le-keypad-enfin-g%C3%A9r%C3%A9-par-home-assistant/) [![GitHub Stars](https://img.shields.io/github/stars/XAV59213/nuki_accesxa?style=social)](https://github.com/XAV59213/nuki_accesxa/stargazers)

[![Auf Forum Domotique diskutieren](docs/badges/forum-domotique-badge-40.svg)](https://forumdomotique.com/forums/topic/4117-nuki-acc%C3%A8s-xa-le-keypad-enfin-g%C3%A9r%C3%A9-par-home-assistant/)

[![Buy Me A Coffee](https://img.buymeacoffee.com/button-api/?text=xav59213&emoji=&slug=xav59213&button_colour=5F7FFF&font_colour=ffffff&font_family=Cookie&outline_colour=000000&coffee_colour=FFDD00)](https://www.buymeacoffee.com/xav59213)

<!-- ha-marketplace:exclude-start -->
## Über HACS (empfohlen)

> [!NOTE]
> Die Integration ist in der **Standardliste von HACS** verfügbar. Es handelt sich um eine Community-Integration: Sie gehört nicht zu den offiziellen Integrationen von Home Assistant (Marketplace / Core).

1. **HACS** öffnen und nach **Nuki Accès XA** suchen.
2. **Herunterladen**, dann Home Assistant neu starten.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Nuki Accès XA**.

[![Repository in HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=XAV59213&repository=nuki_accesxa&category=integration)

[![Integration einrichten](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=nuki_accesxa)

**Manuelle Installation**: `custom_components/nuki_accesxa` nach `config/custom_components/` kopieren und neu starten.
<!-- ha-marketplace:exclude-end -->

# Nuki Accès XA

<img src="docs/images/logo.png" alt="Logo von Nuki Accès XA" height="72">

**Home Assistant**-Integration zur Verwaltung der **Nuki-Keypad-Codes** eines **Hauptwohnsitzes** und von **vermieteten
Unterkünften**, mit einem **Nuki Smart Lock Pro (5. Generation)** und einem **Keypad 2 NFC**, über die Nuki Web API.

**Aktuelle Version:** 0.16.4 · Home Assistant **2026.8.0+** · MIT-Lizenz

> Unabhängiges Projekt, nicht mit Nuki Home Solutions verbunden. „Nuki“ ist eine Marke ihres Inhabers.
> Wird an einem echten Smart Lock Pro eingesetzt. Die automatischen Tests des Repositorys laufen weiterhin in der Simulation: siehe [Stand der Überprüfung](#stand-der-überprüfung).

## Kompatible Hardware

| Nuki Smart Lock Pro (5. Generation) | Nuki Keypad 2 NFC |
|:---:|:---:|
| <img src="docs/images/smart-lock-pro.png" alt="Nuki Smart Lock Pro 5. Generation" width="260"> | <img src="docs/images/keypad-2-nfc.png" alt="Nuki Keypad 2 NFC" width="260"> |
| [Produktseite](https://nuki.io/en/products/smart-lock-pro-5th-gen) | [Produktseite](https://nuki.io/en/products/keypad-2-nfc) |

*Bilder © Nuki Home Solutions.* Das Smart Lock Pro hat integriertes WLAN: Für die Nuki Web API ist keine Bridge nötig.
Die anderen Geräte des Kontos werden ebenfalls unterstützt: Smart Lock 1/2/3/4/5, Smart Door und **Nuki Opener**
(Gegensprechanlage: Ring to Open, Dauermodus, Klingel, Keypad-Codes). Erstellt und gelöscht werden nur **Keypad-Codes**.

## Funktionen

| Bereich | Was er macht |
|---|---|
| Zwei Unterkunftstypen | **Hauptwohnsitz** (Familie, Pflegekräfte, Freunde, Dienstleister: Anwesenheit, letztes Öffnen, Zugangsplan) oder **Vermietung** (Aufenthalte + Profile), pro Unterkunft gewählt, später ohne verwaiste Entitäten änderbar |
| Gästecodes | Ein 6-stelliger Keypad-Code pro Aufenthalt, einige Tage vorher erstellt, gültig von der Anreise bis zur Abreise (mit Puffern), danach gelöscht |
| Zugangsprofile | Reinigung, Arzt, Pflegekraft, Hausmeister, Freunde, Familie, benutzerdefiniert: Tage, Zeitfenster, Daten, HA-Kalender (mit **festem Code** zwischen den Terminen und **Filter auf den Termintitel**) |
| Familie | Ein Code **pro Mitglied** (`person`-Entitäten), **nur lokal** zugeordnet, optionale mobile Benachrichtigung |
| Pausieren | Ein Profil über die Optionen, einen Dienst, einen Schalter oder die Karte aktivieren/pausieren/löschen |
| Durchgänge | Wer wann hereingekommen ist (Profile); **tatsächliche Anreise** eines Gastes beim ersten Öffnen; lokaler Verlauf |
| Adresse und Karte | Adresse + Koordinaten pro Unterkunft (standardmäßig `zone.home`), Links zu Google Maps / Waze / Apple Karten, Leaflet-Karte |
| Schloss | Zustand, Tür (gekoppelter Sensor), Batterie, Keypad, Fernbedienungen, Modus, Verbindung, Firmware, Aktivitätsprotokoll; **optionale** `lock`-Entität |
| Nuki Web API | Vollständige Abdeckung über Dienste: siehe [docs/API_COVERAGE.en.md](docs/API_COVERAGE.en.md) |
| Alle Berechtigungen | App-Konten, Keypad-Codes, **Fingerabdrücke** (als Eigenschaft eines Keypad-Codes), **Fernbedienungen (Fob)** und NFC-Tags, Benutzer des Nuki-Web-Kontos, standardmäßig **nur lesend** aufgelistet (Registerkarte *Berechtigungen* der Karte) |
| Français / English / Deutsch / Italiano / Nederlands | Oberfläche, Karten und Benachrichtigungen in **fünf Sprachen** (Sprache von Home Assistant), Blueprints zweisprachig Französisch / Englisch sowie auf Deutsch, Italienisch und Niederländisch; Dokumentation: [README.en.md](README.en.md) (Englisch) · [README.md](README.md) (Französisch) |
| Lovelace-Karten | Fünf Karten mit visuellem Editor: Hauptkarte (Registerkarte *Berechtigungen*), Kalender, geografische Karte, Verlauf der Durchgänge, Übersicht (Statusseite) |
| Reinigung zwischen Aufenthalten | Der Code des Reinigungsprofils wird automatisch **von der Abreise (+ Verzögerung) bis zur nächsten Anreise** geplant, mit spätester Endzeit, Höchstdauer und dem Fall „kein nächster Aufenthalt“ |
| Nuki Opener | Zustände (online, Ring to Open, Dauermodus), **Klingel** (mit Klingelunterdrückung) aus dem Protokoll, Aktionen RTO / Dauermodus / Türöffner **hinter einer Option**, Keypad-Codes der Profile auf dem Opener |
| Echtzeit (Option) | Empfänger signierter **Nuki-Webhooks** (Nabu Casa oder externe URL), längeres Abfrageintervall, solange sie eintreffen; erfordert eine **Nuki Advanced API**-Integration — siehe [Echtzeit](#echtzeit-nuki-webhooks) |
| Blueprints | Schwache Batterie, Willkommensnachricht (und **Reinigungskraft** zwischen zwei Aufenthalten), Erinnerung an das Ende eines Zugangs, abgelehnte Keypad-Versuche, neue Berechtigung außerhalb der Integration, Tür offen gelassen, Tür offen bei verriegeltem Schloss, Fernbedienung benutzt, **Opener-Klingel** |
| Überwachung des Zuhauses | **Foto bei jedem Eintritt** (beliebige Kamera, Frigate optional, privater Speicher), **Nachtsicherheit**, **Wochenbericht**, **Batterieprognose** (Hauptwohnsitz) — siehe [Überwachung des Hauptwohnsitzes](#überwachung-des-hauptwohnsitzes) |
| Assist | Ein Sensor „Zusammenfassung (Assist)“ mit einem fertigen Satz zum Vorlesen |
| Sicherheit | Token nie protokolliert, kein Personenname an Nuki gesendet, maskierte Diagnosen, PIN nur von einem Administrator lesbar |

## Voraussetzungen

- Ein **Nuki Web**-Konto und ein **API-Token** (web.nuki.io → API → API-Tokens). Berechtigungen: `smartlock`, `smartlock.auth`,
  `smartlock.log`. **`smartlock.action`** nur, wenn du die `lock`-Entität oder den Dienst `lock_action` aktivierst.
- Ein Smart Lock Pro 5 (oder ein kompatibles Schloss) mit gekoppeltem **Keypad 2 NFC**.
- Für eine Vermietung: ein **Home-Assistant-Kalender** (Airbnb, Booking, Google Kalender, CalDAV…) oder eine iCal-URL.

## Einrichtung

1. Token einfügen. Die Integration listet deine Schlösser auf.
2. **Unterkunftstyp**: *Hauptwohnsitz* oder *Vermietung*. Einen Namen vergeben, das Schloss bzw. die Schlösser wählen, dann (bei Vermietung) den
   Quellkalender. Adresse und Standort sind optional.
3. Weitere Unterkünfte oder Zugangsprofile hinzufügen, dann fertigstellen.

Der Typ wird **pro Unterkunft** festgelegt. Für unterschiedliche Typen je nach Schloss (zum Beispiel die Haustür als
Hauptwohnsitz und die Tür des Ferienhauses als Vermietung) lege **eine Unterkunft pro Schloss** an.

### Mehrere Unterkünfte an einem Schloss

Das wird **unterstützt**: Jede Unterkunft behält ihre eigenen Aufenthalte, Profile und Codes (unterschiedliche `NA-…`-Namen), und das Limit von
190 Codes gilt für das ganze Schloss. Zwei einfache Regeln:

- **niemals denselben Kalender** in zwei Unterkünften desselben Schlosses angeben (der Aufenthalt bekäme zwei Codes);
- für ein ganzjährig bewohntes Haus reicht eine einzige Unterkunft: keine „Test“-Unterkunft an derselben Tür hinzufügen.

Wenn du ein Schloss wählst, das bereits von einer anderen Unterkunft genutzt wird, **warnt** das Formular **einmal**; zum Bestätigen erneut absenden. Die Entitäten
einer aus der Konfiguration entfernten Unterkunft oder eines entfernten Schlosses werden beim Neuladen **automatisch aus dem Register entfernt** (keine
verwaisten „nicht verfügbar“-Entitäten mehr).

### Kalender nicht erreichbar: geführte Reparatur

Wenn die Buchungsquelle einer Unterkunft nicht mehr antwortet, wird kein Code angefasst und eine **Reparatur** erscheint
(*Einstellungen → System → Reparaturen*). Die Schaltfläche **Beheben** öffnet einen Assistenten, in dem du einen anderen Home-Assistant-Kalender oder
eine andere iCal-URL für diese Unterkunft wählen kannst; danach lädt sich die Integration von selbst neu.

### Einen Kalender oder eine iCal-URL verknüpfen (geführter Import)

*Optionen → Kalender / iCal-URL verknüpfen*: eine vermietete Unterkunft wählen, dann den Home-Assistant-Kalender und/oder die iCal-URL, die
hinzugefügt werden soll. Die Quelle wird **einmal, nur lesend** gelesen, bevor sich etwas ändert; der Assistent zeigt dann eine **Vorschau** (Anzahl der
Aufenthalte, Daten und Nächte der nächsten) und lässt dich *Diese Quelle verknüpfen* oder sie ändern. Eine unlesbare oder bereits verknüpfte
Quelle wird mit einer klaren Meldung abgelehnt. Die Vorschau zeigt **niemals** einen Gästenamen oder einen Termintitel, und während des Assistenten wird
bei Nuki nichts geschrieben.

### Sprachen

**Unterstützte Sprachen: Français, English, Deutsch, Italiano, Nederlands.** Der Einrichtungsassistent, die Entitäten, Zustände, Reparaturen, Aktionen, Lovelace-
Karten und Benachrichtigungen sind in diesen fünf Sprachen verfügbar; die Blueprints gibt es zweisprachig Französisch / Englisch und, in eigenen Dateien, auf Deutsch, Italienisch und Niederländisch. Die Sprache
folgt der von Home Assistant (andere Sprachen fallen auf Englisch zurück); die Datumsangaben der Karten
folgen deiner Region und dem 12-/24-Stunden-Format deines Profils. Die von der Integration gesendeten Benachrichtigungen verwenden die Sprache von Home Assistant;
jeder Blueprint bietet eine Eingabe *Sprache der Nachricht* (standardmäßig Französisch). Die englische Dokumentation ist
[README.en.md](README.en.md), die französische [README.md](README.md).

### Die Buchungsquelle wählen

Home Assistant kann Kalender lesen, daher übernimmt die Integration den Kalender deiner Wahl:

- Airbnb, Booking, VRBO… exportieren einen **iCal**-Link: Füge ihn mit der Integration **Remote Calendar** zu Home Assistant hinzu und
  wähle dann die `calendar.*`-Entität, die sie anlegt.
- Google Kalender, CalDAV, Microsoft 365…: die `calendar.*`-Entität direkt wählen.
- Andernfalls eine iCal-URL in die Integration einfügen.

Termine mit dem Namen „Not available“, „Blocked“, „Indisponible“ oder „Bloqué“ werden ignoriert (gesperrte Tage, keine Aufenthalte).

## Szenario 1 — Hauptwohnsitz

Du wohnst in der Unterkunft, keine Buchungen: Es werden nur **Profile** verwendet.

1. Die Unterkunft als *Hauptwohnsitz* hinzufügen (der Standort ist `zone.home`).
2. Profile anlegen (Optionen → *Zugangsprofil hinzufügen*):
   - **Reinigung**: Dienstag und Freitag, 09:00–12:00;
   - **Pflegekraft**: jeden Tag, 07:00–08:00;
   - **Familie**: die betreffenden `person`-Entitäten auswählen, jede bekommt ihren eigenen Code.
3. Der Code ist nur innerhalb seines Zeitfensters aktiv. Ein Durchgang wird gemeldet und im Verlauf aufgezeichnet.
4. Im Urlaub? Ein Schalter *pausiert* das Profil, ohne seinen Code zu verlieren; mit einem Klick ist es wieder da.

## Szenario 2 — Vermietung

1. Die Unterkunft als *Vermietung* mit ihrem Kalender hinzufügen, mit den Standardzeiten für An- und Abreise (16:00 / 10:00), den
   Puffern (30 min vorher/nachher) und der Anzahl der Tage vor der Anreise, zu denen der Code erstellt wird (2).
   Zwischen zwei aufeinanderfolgenden Aufenthalten werden die Puffer begrenzt: Überschneiden sie sich, wird die Zeit zwischen Abreise und
   Anreise in der Mitte geteilt, damit alter und neuer Code nie gleichzeitig gültig sind.
2. **Adresse** und **Koordinaten** der Unterkunft für die Willkommensnachricht eintragen.
3. Jeder Aufenthalt erzeugt einen Code; bei der Anreise wird das Ereignis `nuki_accesxa_arrival` ausgelöst, beim ersten Öffnen mit dem Code
   `nuki_accesxa_guest_arrived` (tatsächliche Anreise), bei der Abreise `nuki_accesxa_departure`, und der Code wird gelöscht.
4. Ein **Reinigungsprofil** hinzufügen, das *von einem Kalender gesteuert* wird: Es ist nur während der Termine dieses Kalenders aktiv (zum Beispiel
   das Reinigungsfenster zwischen zwei Aufenthalten).

## Hauptwohnsitz: Familie, Pflegekräfte, Freunde und Dienstleister

Ein **Hauptwohnsitz** hat keine Aufenthalte, Gäste oder Buchungen. Stattdessen zeigt die Integration, **wer zu Hause ist**, **wer vorbeigekommen ist** und **was
heute geplant ist**, für die mit diesem Zuhause verknüpften Profile: **Familie**, **Pflegekräfte** (Arzt, Pflegekraft), **Freunde**, **Dienstleister** (Reinigung,
Hausmeister) und **Andere** (benutzerdefiniert). Die beiden Typen sind klar unterschieden:

| | 🏠 Hauptwohnsitz | 🧳 Vermietung |
|---|---|---|
| Kartenabzeichen, Gerätemodell | Haus mit Herz, grün, „Hauptwohnsitz“ | Koffer, orange, „Vermietung“ |
| Entitäten der Unterkunft | Personen zu Hause, Jemand zu Hause, Zuletzt geöffnet von / Letztes Öffnen, eine Anwesenheit pro Mitglied, Zugangsplan | Belegung, Nächste Anreise, Tatsächliche Anreise, Aktueller Aufenthalt, Aufenthaltsstatus, Belegt, Reservierungen |
| Hauptkarte | Gruppen (Familie, Pflegekräfte, Freunde, Dienstleister), heute geplante Besuche, zu verknüpfende bestehende Zugänge | aktueller oder nächster Aufenthalt, Code des Aufenthalts |
| Kalender | **Zugangsplan** (Monat und Woche) | **Aufenthalte** als Bänder |
| Optionale Benachrichtigungen | Mitglied kommt / geht, Durchgang außerhalb des Zeitfensters, verpasster Besuch | Anreisen, Abreisen, Reinigung |
| Blueprints | Kennzeichnung *Hauptwohnsitz* | Kennzeichnung *Vermietung*; *Alle Typen* für die übrigen |

![Hauptwohnsitz — Demonstrationsdaten](docs/images/maison-principale-light.png)

**Wer als „zu Hause“ zählt.** Ein mit einer `person`-Entität verknüpftes Familienmitglied ist zu Hause, wenn diese Entität `home` ist. Bei den anderen (Pflegekraft,
Reinigung, Freunde…) meldet Nuki das Gehen nicht: „vor Ort“ ist eine **Schätzung** anhand des letzten Durchgangs mit Keypad oder Fingerabdruck, begrenzt durch
das Ende des Zeitfensters. Es erscheint nie ein Code oder ein Nuki-Name.

**Was die Karte verfolgt.** Sie richtet sich nach den Profilen, die **mit dem gewählten Zuhause verknüpft** sind: hier angelegte Profile und bestehende Zugänge,
die **übernommen** wurden (siehe *Bestehende Zugänge als Profile importiert*), nicht nach denen eines anderen Zuhauses, das sich das Schloss teilt. Eine leere Gruppe wird
ausgeblendet; das Hinzufügen, Entfernen oder Verknüpfen eines Profils aktualisiert die Karte ohne Neuladen. Jedes Profil zeigt seine Anwesenheit, den letzten Durchgang,
die heutigen Zeitfenster, die Besuche der Woche, das Code-Auge (Administrator, Option aktiviert) und Schnellaktionen: Code pausieren / fortsetzen, einen
Zugang um 1 oder 7 Tage verlängern (`extend_profile_access`). Noch nicht verknüpfte bestehende Zugänge bleiben in einer eingeklappten Liste „zu verknüpfen“.

### Den Typ einer Unterkunft ändern

*Einstellungen → Geräte & Dienste → Nuki Accès XA → Konfigurieren → **Typ einer Unterkunft ändern (Vermietung ↔ Hauptwohnsitz)***, die Unterkunft wählen,
dann **Hauptwohnsitz** (oder **Vermietung**) und bestätigen. Beim Anlegen einer Unterkunft wird der Typ **zuerst** abgefragt, mit einer Erklärung zu jeder
Wahl.

Der **aktuelle Typ ist vorausgewählt**: Bestätigen ohne Änderung hat keine Wirkung (eine Meldung weist darauf hin). In der Geräteliste erscheint „Hauptwohnsitz“ /
„Vermietung“ nur bei **Unterkünften**; das Konto heißt „Nuki-Web-Konto“ und das Schloss zeigt sein echtes Modell (z. B. „Smart Lock Pro (5th gen)“).

- Entitäten, die zum alten Typ gehören, werden **aus dem Register entfernt** (keine Waisen); die des neuen Typs werden angelegt.
- Vermietung → Hauptwohnsitz: Buchungen werden nicht mehr gelesen; von der Integration verwaltete Gästecodes werden im nächsten Zyklus gelöscht (die
  Bestätigung weist darauf hin). Kalender und Zeiten bleiben erhalten, falls du wieder auf *Vermietung* wechselst.
- Hauptwohnsitz → Vermietung: Die Profile bleiben bestehen; anschließend einen Kalender oder eine iCal-URL festlegen.

Das Feld **Familienmitglieder ohne Keypad-Code** (`person`-Entitäten) liefert die Anwesenheit; **Benachrichtigungen für das Zuhause** aktiviert optional Ankunft / Weggang eines Mitglieds,
Durchgang außerhalb des Zeitfensters und verpassten Besuch (alles ist **standardmäßig deaktiviert**). Jedes Profil behält seine eigene Option für Durchgangsbenachrichtigungen.

### Zugangsplan

Für einen Hauptwohnsitz zeigt die Kalenderkarte statt der Aufenthalte den **Zugangsplan**: wiederkehrende Zeitfenster der verknüpften Profile (nach
Gruppe eingefärbt), **tatsächliche Durchgänge** aus dem Protokoll, **verpasste** Besuche (✗) und Durchgänge **außerhalb des Zeitfensters** (⚠). Ansichten **Monat** und **Woche**;
`mode: auto` (Standard), `stays` oder `plan`. Die `calendar`-Entität *Zugangsplan* stellt Home Assistant dieselben Zeitfenster zur Verfügung. Nuki setzt
die Zeitfenster serverseitig durch, ein Durchgang außerhalb des Zeitfensters ist daher selten (z. B. ein schlecht konfigurierter übernommener Zugang).

![Zugangsplan — Demonstrationsdaten](docs/images/planning-acces-light.png)

## Funktionen des Hauptwohnsitzes

Vier ergänzende Funktionen, reserviert für **Hauptwohnsitze** (Optionen → *Funktionen des Hauptwohnsitzes*: das Zuhause wählen, dann die Funktion). Sie stützen sich auf die
Nuki Web API und die Anwesenheit der `person`-Entitäten; in Zuständen, Attributen, Protokollen, Ereignissen, Benachrichtigungen oder Diagnosen erscheint nie ein Code oder ein Name.

![Hauptwohnsitz: Kinder, Auto-Verriegelung, temporärer Code, Urlaub — fiktive Daten](docs/images/maison-fonctions-light.png)

### Rückkehr der Kinder

Wähle die **Kinder** (`person`-Entitäten, bereits Familienmitglieder) und die **erwartete Rückkehrzeit pro Wochentag** (z. B. Mo, Di, Do, Fr 17:30,
Mi 12:30) mit einer **Toleranz**. Eine Rückkehr wird am **Keypad-Code**, **Fingerabdruck**, **Fob** oder an der **App** des Kindes erkannt (mit der Person verknüpfter Zugang),
sonst an der **ankommenden Anwesenheit** zu Hause; ein Durchgang am Morgen ist keine Rückkehr. Jede Rückkehr löst das Ereignis `nuki_accesxa_child_home` und eine Benachrichtigung aus. Ist die
erwartete Zeit plus Toleranz ohne Rückkehr verstrichen: Ereignis `nuki_accesxa_child_late` und ein Alarm (einmal pro Tag, nie verspätet nach einem Neustart). Du kannst eine Entität wählen, die den
Tag **überspringt** (Schulferien, freier Tag, ein Kalender), oder eine „Arbeitstag“-Entität; die Benachrichtigungsdienste sind einstellbar (Schaltflächen
**Als zu Hause markieren** und **OK** in der mobilen App).
Entitäten: ein `binary_sensor` *heute zu Hause* und ein `sensor` *letzte Rückkehr* pro Kind. Der Dienst `mark_child_home` meldet eine Rückkehr von Hand.

### Verriegeln, wenn alle gegangen sind

Wenn die Anwesenheit der Familie für die gewählte Dauer (standardmäßig 5 min) auf **null** fällt und das Schloss **entriegelt** ist, wird es
**verriegelt** (Nuki-Aktion „lock“, niemals „unlock“), und du wirst benachrichtigt. Meldet der Türsensor die **Tür offen**, wird nichts verriegelt:
Stattdessen geht ein Alarm „Tür offen gelassen“ raus (mit einer Schaltfläche **Jetzt verriegeln**). Option: nicht verriegeln, wenn sich ein **Besucher** (Pflegekraft, Reinigungskraft…)
**geschätzt** im Haus befindet. Ein **Schalter pro Zuhause** (*Auto-Verriegelung, wenn alle abwesend sind*, standardmäßig aus) aktiviert die Funktion; eine unbekannte Anwesenheit führt nie
zu einer Verriegelung. Die Integration **entriegelt niemals** automatisch; ein Opener ist nicht betroffen.

### Temporärer Code mit einem Klick

Der Dienst `create_temporary_code` (oder die Schaltfläche der Karte) erstellt einen Code **`NA-TMP-…`** für **30 min, 1 h, 2 h, 4 h oder 1 Tag**, mit einer lokalen **Bezeichnung** (Kurier, Handwerker, Besuch…), die nie
an Nuki gesendet wird. Der **Code wird nur an einen Administrator zurückgegeben** (Dienstantwort, wenn die Code-Anzeige aktiviert ist): Die Karte zeigt ihn **einmal** in einem Dialog mit **Kopieren** und **Teilen**, dann löscht sie ihn
(höchstens 2 min). Der Code wird bei Ablauf **automatisch gelöscht** (+ 2 min), die Option **einmalige Nutzung** begrenzt das Zeitfenster auf 2 h und löscht den Code beim **ersten erkannten Durchgang** (siehe Einschränkungen unten), und eine
Benachrichtigung informiert dich über die erste Nutzung. Der Blueprint *Klingeln an der Tür* kann eine Schaltfläche **2-h-Code erstellen** anbieten (aktionsfähige Benachrichtigung): Der Code steht nie in der Benachrichtigung, du liest ihn in der Karte. Die
weiche Obergrenze von **190 Keypad-Codes** pro Schloss wird eingehalten. Entität: ein `sensor` *Temporäre Codes* (Anzahl).

**Niemals „Aktiv“ ohne echten Code bei Nuki (0.13.0).** Ein Code zeigt nur dann *Aktiv* an, wenn seine Berechtigung wirklich auf dem Schloss existiert: Die Erstellung wird **mit einer klaren
Fehlermeldung abgebrochen**, wenn kein Schloss konfiguriert ist oder die Berechtigung nicht rechtzeitig erscheint (Warnung im Protokoll, ohne den Code); der Zustand wird in jedem Zyklus mit den Berechtigungen
von Nuki abgeglichen (*Ausstehend* während der Synchronisierung, sonst *Fehler: nicht bei Nuki erstellt*). Ein Geistercode löst eine **Reparatur**, eine Benachrichtigung (ohne Code) und das Ereignis `missing` aus; die Karte bietet
**Erneut versuchen** (Aktion `retry_temporary_code`) oder **Löschen** an.

![Temporärer Code im Fehlerzustand: nicht bei Nuki erstellt — Demodaten](docs/images/code-temporaire-erreur-light.png)

![Einmal angezeigter temporärer Code — fiktiver Code](docs/images/code-temporaire-light.png)

### Urlaubsmodus

Ein **Schalter pro Zuhause** (*Urlaubsmodus*) oder der Dienst `set_vacation_mode` **pausiert** (deaktiviert, löscht nie) die Codes der Profile außerhalb der Familie und die **übernommenen** Keypad-Codes, außer einer **Behaltensliste** (Hausmeister, Nachbar);
Familiencodes können optional einbezogen werden. Start- und Enddatum sind optional: ohne Daten ist er manuell. Die Karte fragt nach einer **Bestätigung** mit Vorschau (`dry_run`), zeigt ein **Abzeichen** (Karte und Übersicht) und
**stellt am Ende genau den vorherigen Zustand wieder her** (was bereits pausiert war, bleibt es). Der Zustand **übersteht Neustarts**. Nicht übernommene Nuki-Zugänge werden **niemals angefasst**; übernommene Zugänge werden nur geändert, wenn die Option
*… bestehende Berechtigungen erlauben* aktiviert ist, und folgen der **Grenze von 5 Änderungen pro Stunde**: Eine große Menge wird **in Paketen** über mehrere Stunden abgearbeitet (die Karte zeigt die geschätzte Verzögerung), ohne das Limit jemals stillschweigend zu überschreiten.

![Bestätigung des Urlaubsmodus mit Vorschau — fiktive Daten](docs/images/mode-vacances-light.png)

**Wissenswerte Einschränkungen.** Nuki hat **keinen Einmalcode**: „einmalige Nutzung“ = kurzes Zeitfenster + Löschung beim ersten aus dem Protokoll gelesenen Durchgang (im Takt der Abfrage, nahezu in Echtzeit mit Webhooks). Die Anwesenheit eines Besuchers ist eine **Schätzung**. Die Rückkehrzeiten gelten **gemeinsam** für die Kinder eines Zuhauses.

## Überwachung des Hauptwohnsitzes

Vier Überwachungsfunktionen, reserviert für **Hauptwohnsitze** (Optionen → *Funktionen des Hauptwohnsitzes*: *Foto bei jedem Eintritt*, *Nachtsicherheit*,
*Wochenbericht*, *Batterieprognose*). Alles ist **standardmäßig deaktiviert** (außer der passiven Batterieschätzung). Kein Code, kein Gästename und kein Nuki-Name
erscheint in Zuständen, Attributen, Protokollen, Ereignissen, Benachrichtigungen oder Diagnosen: Es werden nur **Profilbezeichnungen** (Familie, Pflegekraft…) verwendet.

![Fotos, Nachtsicherheit, Wochenbericht und Batterieprognose — fiktive Daten](docs/images/veille-photos-nuit-bilan-light.png)

### Foto bei jedem Eintritt

Wähle pro Zuhause **eine Kamera** (eine beliebige `camera`-Entität von Home Assistant: Frigate, Reolink, ONVIF…; Frigate ist nicht erforderlich) und eine **Verzögerung** (standardmäßig 2 s, damit die Person im Bild ist).
Bei jedem **identifizierten Eintritt** (Code oder Fingerabdruck eines Profils, Familienmitglied, temporärer Code, übernommener Zugang oder verknüpfter Fob) nimmt die Integration ein Foto auf, speichert es in einem **privaten Ordner** und:

- hängt das Foto an die **Benachrichtigung** an (mobile App: `data.image` + Anhang); eine Benachrichtigung pro Eintritt (Foto und Nachtalarm werden zusammengefasst);
- zeigt eine **Miniaturansicht** in der Karte *Verlauf* und in der Aktivität der Hauptkarte (nur Administratoren);
- verwendet, wenn die Integration **Frigate** vorhanden ist und *Quelle: Frigate* gewählt wurde, das aktuelle Foto der Frigate-`image`-Entität der Kamera (zuerst `person`),
  **sonst** greift sie auf `camera.snapshot` zurück. Der **Frigate-Videoclip wird nicht unterstützt** (nur Foto).

Einstellungen: aktivieren (**standardmäßig aus**), Kamera, Verzögerung, **Aufbewahrung** (1, 3, 7, 14, 30, 60 oder 90 Tage; standardmäßig 7), Quelle, Speicherort, auch die Familie fotografieren, Benachrichtigung mit Foto.
Eintritte eines **unbekannten** Zugangs (kein Profil, temporärer Code oder übernommener Zugang) werden **nur nachts** fotografiert. Aufenthalte von Gästen einer Vermietung werden nicht erfasst.

**Datenschutz der Fotos.**

- **Privater** Speicher: `<config>/nuki_accesxa_photos/` (niemals `/config/www`, also nie ohne Authentifizierung ausgeliefert) oder optional `<media>/nuki_accesxa_photos/` — in diesem Fall sind die
  Dateien für die Benutzer im **Medienbrowser von Home Assistant sichtbar**.
- Die Dateien werden mit einer **zufälligen 80-Bit-Kennung** benannt; die Adresse `/api/nuki_accesxa/photo/<id>` **erfordert eine Authentifizierung bei Home Assistant** oder einen kurzlebigen **signierten Link**
  (24 h in Benachrichtigungen, 60 min in den Karten, nur Administratoren). Kein Foto ist ohne Token unter einer öffentlichen Adresse erreichbar.
- **Automatische Bereinigung** gemäß der Aufbewahrungsdauer (Durchlauf alle 30 min: abgelaufene Fotos und verwaiste Dateien); Dienst `delete_entry_photos`, um alles zu löschen;
  die Fotos werden beim Entfernen der Integration **gelöscht**. Die Diagnosen zeigen nur **Anzahlen**.
- Denk daran, die betroffenen Personen zu informieren (Hinweisschild, DSGVO): Das liegt bei dir.

### Nachtsicherheit

Ein **Schalter pro Zuhause** (*Nachtmodus*, **standardmäßig aus**) und ein **Nachtfenster** (standardmäßig 23:00 → 06:00, über Mitternacht hinweg). Zu **Beginn der Nacht**, einmal pro Nacht:

- Schloss **entriegelt** und Tür **geschlossen** (oder kein Türsensor) → die Integration **verriegelt** (nur die Aktion *lock* wird gesendet); Fehlschlag → Alarm;
- Tür **offen** → Alarm „Tür offen“ (das Schloss wird nicht angefasst);
- **niemals eine automatische Entriegelung**.

Während der Nacht: Alarm bei **jedem Eintritt** (wer, wann, Foto falls aktiviert); die **Familie** ist optional und kann **Person für Person stummgeschaltet** werden. Ein **kritischer** Alarm
(iOS: Unterbrechungsstufe *critical*; Android: Kanal `alarm_stream`) wird gesendet, wenn die Tür länger als **N Minuten** offen bleibt (standardmäßig 10), **einmal pro Öffnung** — dafür ist ein Nuki-**Türsensor** nötig.
Ereignis `nuki_accesxa_night` (`entry`, `start_locked`, `start_door_open`, `start_lock_failed`, `door_open_critical`) und ein Blueprint 🏠 *Nachtsicherheit* (Licht, Sirene, Kamera, Nachricht…).

### Wochenbericht

Tag und Uhrzeit einstellbar (standardmäßig **Sonntag 19:00**, **standardmäßig aus**); Nachholen am selben Tag, falls Home Assistant ausgefallen war. Der Bericht umfasst die letzten 7 Tage: Eintritte pro **Gruppe**
(Familie, Pflegekräfte, Freunde, unbekannt…) und pro Profil, Pflegebesuche **erledigt / geplant / verpasst** (ein Zeitfenster zählt erst, wenn es beendet ist, +30 min Toleranz), Eintritte **außerhalb der Zeiten**, **nächtliche** Eintritte, temporäre Codes **erstellt**
und **benutzt**, **Batterie**zustand. Er wird als Benachrichtigung gesendet (optional auch als **dauerhafte Benachrichtigung**), über das Ereignis `nuki_accesxa_weekly_report` veröffentlicht, von den Sensoren *Wochenbericht* (Sendedatum, Attribut `report`)
und *Eintritte (7 Tage)* zusammengefasst und in der Hauptkarte angezeigt (Vorschau + Schaltfläche *Jetzt senden*). Dienst `send_weekly_report` (Administrator; optional `property_id`), der den Bericht zurückgibt. **Nur Profilbezeichnungen und Zähler.**

### Batterieprognose

Die Integration speichert den Verlauf des **Batterieprozentsatzes des Schlosses** (bis zu 120 Tage; keine Messung während des Ladens) und schätzt per **linearer Regression** (Fenster von 30 bis 90 Tagen einstellbar, standardmäßig 60),
wann die **Austauschschwelle (15 %)** erreicht wird. (Diagnose-)Sensoren *Verbleibende Batterietage (geschätzt)* und *Batteriewechsel (geschätzt)* (Datum). Ein **Batteriewechsel** (ein Sprung von mindestens 10 Punkten) **setzt den Trend zurück**;
bei **weniger als 5 Messungen oder weniger als 3 Tagen** Verlauf oder ohne messbaren Rückgang ist der Zustand **unbekannt** (Attribut `reason`). Eine **Erinnerung** N Tage vorher (standardmäßig 7, höchstens alle 3 Tage, Ereignis `nuki_accesxa_battery_forecast`) und eine **Reparatur**
in Home Assistant, wenn die Batterie kritisch ist. Die Einstellungen stammen vom ersten Hauptwohnsitz des Schlosses.

**Grenze des Keypads.** Die Nuki API liefert **keinen Prozentsatz für das Keypad**, nur das Kennzeichen *kritisch*: Es gibt daher **keine Schätzung für das Keypad**, nur den Alarm (Benachrichtigung, Reparatur, Chip), wenn es kritisch wird.

## Zugangsprofile

| Typ | Nuki-Präfix | Typische Verwendung |
|---|---|---|
| Reinigung | `NA-MEN-` | wöchentliche Zeitfenster |
| Arzt | `NA-MED-` | einzelne Besuche |
| Pflegekraft | `NA-INF-` | jeden Tag, kurzes Zeitfenster |
| Hausmeister | `NA-GAR-` | längerer Zugang, Aufsicht |
| Freunde | `NA-AMI-` | bestimmter Zeitraum |
| Familie | `NA-FAM-` | ein Code pro Person |
| Benutzerdefiniert | `NA-PER-` | alles andere |
| *(Gast)* | `NA-VOY-` | ein Aufenthalt in einer Vermietung |

Der an Nuki gesendete Name ist `NA-<TYP>-<8 hexadezimale Zeichen>`: **Keine Bezeichnung, kein Name und keine Adresse verlässt jemals Home Assistant**.

- **Zeitplanung**: Wochentage, Zeitfenster, optionale Start-/Enddaten oder Termine eines HA-Kalenders
  (siehe [Vom Kalender gesteuertes Profil](#vom-kalender-gesteuertes-profil-fester-code-für-nachbarn-eine-tierbetreuung-besucher)).
- **Pausieren**: Der Code wird bei Nuki deaktiviert, aber behalten; ein pausiertes Profil ohne Code wird nicht erstellt.
- **Löschen**: Der Code wird bei Nuki gelöscht. Ein entferntes Datum löst einen Neuaufbau aus (löschen, dann neu erstellen, gleicher Code), weil die
  API ein Datum nicht löschen kann.
- **Verlauf**: Jeder erfolgreiche Durchgang wird lokal aufgezeichnet (die letzten 200) und löst `nuki_accesxa_profile_access` aus.
- **Limit**: höchstens 190 Keypad-Codes (die Hardware akzeptiert 200); darüber werden Erstellungen zurückgestellt und eine Reparatur
  ausgelöst.
- **Geräte**: Pro Unterkunft wählst du, welche Schlösser / Opener die Profilcodes erhalten (*Optionen → Reinigung zwischen Aufenthalten &
  Geräte*). Standardmäßig alle Geräte der Unterkunft; Profilcodes werden von nicht angehakten Geräten entfernt.

### Vom Kalender gesteuertes Profil: fester Code für Nachbarn, eine Tierbetreuung, Besucher

*Optionen → Zugangsprofil hinzufügen* (oder *Profil bearbeiten / pausieren*), Feld **Zeitplan aus einem Kalender**: Das Profil folgt einem Home-Assistant-Kalender
(lokaler Kalender, Google Kalender, CalDAV, entfernter iCal…). Der Code wird einige Tage vor dem aktuellen oder nächsten Termin erstellt („Code N Tage vorher erstellen“,
standardmäßig 2), ist vom Beginn bis zum Ende des Termins gültig (ein ganztägiger Termin umfasst die ganzen Tage), und danach wird er **standardmäßig gelöscht**: Jeder Termin
bekommt einen **neuen Code**. Zwei Optionen (beide benötigen einen Kalender):

| Option | Wirkung |
|---|---|
| **Denselben Code zwischen Terminen behalten** (`keep_code`) | Ohne Termin wird der Code **bei Nuki deaktiviert, niemals gelöscht**, und in Home Assistant behalten. Beim nächsten Termin (innerhalb des Erstellungsfensters) wird er **mit demselben Code** und den Daten dieses Termins **wieder aktiviert**. Ideal für Nachbarn oder regelmäßige Besucher. |
| **Filter auf den Termintitel** (`title_filter`) | Nur Termine, deren **Titel** dieses Wort oder diesen Text **enthält** (Groß-/Kleinschreibung egal), zählen für dieses Profil, sodass ein gemeinsamer Kalender mehreren Profilen dienen kann. Leer = alle Termine. Der Titel bleibt in Home Assistant: Er wird nie an Nuki gesendet. |

- **Angezeigter Status** (Karte, Sensor *Zugang …*) für einen festen Code: **Wartet auf den nächsten Termin** (kein Code bei Nuki, oder der Termin ist nah, hat aber noch nicht begonnen), **Aktiv** während des Termins,
  **Zwischen Terminen pausiert** (der Code existiert, ist aber deaktiviert). Der Sensor stellt außerdem `keep_code`, `title_filter` und das Zeitfenster bereit.
- **Berechtigung außerhalb der Integration gelöscht** (über die Nuki-App): Sie wird beim nächsten Termin **mit demselben Code** neu erstellt (nie zwischen zwei Terminen).
  Wurde dieser Code inzwischen von einer anderen Berechtigung belegt oder von Nuki abgelehnt, wird ein **neuer Code** erzeugt und eine Warnung protokolliert (ohne den Code).
- **Urlaubsmodus**: Das Profil wird wie die anderen pausiert (außer es steht auf der Liste „aktiv behalten“). Am Ende des Urlaubs **entscheidet der Kalender**:
  Ein fester Code wird nie außerhalb seiner Termine wieder aktiviert.
- **Kalender nicht erreichbar**: Ein fester Code wird nicht „vorsichtshalber“ deaktiviert oder gelöscht; das zuletzt bekannte Zeitfenster bleibt bis zu seinem Ende erhalten.
- **Einschränkungen**: Ein behaltener Code zählt zu den 200 Codes des Keypads (Software-Schwelle 190). Der Kalender wird 60 Tage im Voraus gelesen; ein Termin (aktueller oder nächster) gleichzeitig pro Profil.
  Um einen festen Code zu **ändern** (Weitergabe, ein Nachbar zieht aus), lösche das Profil und lege es neu an: Es bekommt einen neuen Code.

![Vom Kalender gesteuerte Profile — fiktive Daten](docs/images/code-fixe-calendrier-light.png)
*Hauptkarte (fiktive Daten): ein Profil mit festem Code „zwischen Terminen pausiert“, eine aktive Tierbetreuung, geplante Besucher, ein fester Code, der auf seinen ersten Termin wartet.*

## Bestehende Zugänge als Profile importiert

Deine **bereits bei Nuki angelegten** Codes, Fingerabdrücke, App-Konten, Fernbedienungen und NFC-Tags (App oder Nuki Web) erscheinen als
„importierte“ Profile, ohne dass etwas neu eingerichtet werden muss:

- **Hauptkarte**: Abschnitt *Bestehende Zugänge (aus Nuki importiert)* unter den Besuchern, mit dem Namen (Administratoren;
  Option *Namen der Berechtigungen anzeigen*, standardmäßig aktiv), dem Typ, den **Fingerabdrücken** eines Keypad-Codes (Anzahl und Namen),
  dem Zeitplan, dem Zustand (aktiv, deaktiviert, geplant, abgelaufen) und dem letzten Durchgang.
- **Sensoren**: ein Sensor *Bestehender Zugang \<Bezeichnung\>* pro Keypad-Code, App-Konto oder NFC-Tag (Fernbedienungen behalten ihren
  Sensor *Fernbedienung*); Zustand = Zustand des Zugangs, Attribute = Typ, Fingerabdrücke, Zeitplan, letzter Durchgang, Anzahl der verfolgten
  Durchgänge, übernommener Profiltyp und Person. **Niemals der Code.**
- **Verlauf**: Jede Nutzung wird dem Zugang zugeordnet (Nuki-Protokolleintrag mit seiner `authId`, oder fortschreitendes `lastActiveDate`)
  und ist in der Karte *Verlauf* für Administratoren sichtbar.
- **Übernehmen** (Administratoren): Schaltfläche *Übernehmen* eines Zugangs oder Dienst `adopt_authorization`; er wird einem
  **Profiltyp** (Familie, Reinigung, Freunde…) und/oder einer Home-Assistant-**Person** zugeordnet. Die Übernahme wird nur in Home
  Assistant gespeichert: Bei Nuki wird nichts umbenannt, neu erstellt oder gesendet. *Freigeben* entfernt die Übernahme.
- **Sicherheit**: Ein importierter Zugang wird **von der Rotation niemals gelöscht** (nur Codes mit dem Präfix `NA-` werden gelöscht, und jeder übernommene
  Zugang ist von jedem Löschplan ausgeschlossen). Das Aktivieren, Deaktivieren oder Löschen eines bestehenden Zugangs bleibt der
  Option *… bestehende Berechtigungen erlauben* (standardmäßig aus) und einer Bestätigung unterworfen.
- **Option**: *Bestehende Nuki-Zugänge als Profile anzeigen* (standardmäßig aktiv; Karte: `show_imported: false`, um den Abschnitt auszublenden).

![Importierte bestehende Zugänge — fiktive Daten](docs/images/profils-importes-light.png)
*Abschnitt „Bestehende Zugänge“ (fiktive Daten): Codes mit Fingerabdrücken, Tag, Fernbedienung, App-Konten, Übernahme.*

![Einen bestehenden Zugang übernehmen — fiktive Daten](docs/images/profils-importes-adopter.png)

## Reinigung zwischen Aufenthalten

Für eine **vermietete Unterkunft** verknüpft *Optionen → Reinigung zwischen Aufenthalten & Geräte* ein Profil (meist *Reinigung*,
`NA-MEN-…`) mit den Buchungen:

| Einstellung | Wirkung |
|---|---|
| Aktivieren | das Profil folgt nicht mehr seinem Wochenplan: Sein Code ist **zwischen zwei Aufenthalten** gültig |
| Verzögerung nach der Abreise | Beginn des Zeitfensters = Abreisezeit + Verzögerung (standardmäßig 0) |
| Späteste Endzeit | beendet das Zeitfenster (am selben Tag oder am nächsten, wenn diese Uhrzeit bereits vorbei ist) |
| Höchstdauer | standardmäßig 12 h |
| Kein nächster Aufenthalt | nichts tun (Standard) oder ein Zeitfenster fester Länge öffnen (standardmäßig 4 h) |

Dieselben Schutzmaßnahmen wie bei den anderen Profilen: 6-stelliger Code bleibt erhalten, einige Tage vorher erstellt, Limit von 190 Codes, Löschung nach dem
Zeitfenster. Die Zeitfenster erscheinen **grün** in der Kalenderkarte (🧹), die Durchgänge in der Verlaufskarte („Reinigung zwischen Aufenthalten“). Das
Ereignis `nuki_accesxa_code_created` enthält `turnover: true`: Der Blueprint **Willkommensnachricht**, eingestellt auf *Reinigung zwischen
Aufenthalten*, benachrichtigt die Reinigungskraft (Code, Adresse, Zeitfenster).

## Tür offen gelassen

Für **jede Unterkunft** (Vermietung *und* Hauptwohnsitz) stellt *Optionen → Tür offen gelassen* die Türüberwachung ein. Sie nutzt den bereits vom Schloss gelesenen Türzustand
(*Nuki Door Sensor* oder der eingebaute Sensor des Smart Lock Pro): kein zusätzlicher Nuki-Aufruf.

| Einstellung | Wirkung |
|---|---|
| Verzögerung vor dem Alarm | standardmäßig die allgemeine Einstellung *Tür offen*; der Binärsensor **Tür offen gelassen** schaltet danach ein |
| Erinnerungen (Intervall, Maximum) | eine Erinnerung alle N Minuten bis zum gewählten Maximum; 0 = keine Erinnerungen |
| Pausieren | Dauer von **Pausieren** (standardmäßig 30 min) |
| Starker Alarm | kürzere Verzögerung (nie länger als die normale), doppelt so häufige Erinnerungen, **kritische** Benachrichtigung |
| Benachrichtigungen | über die Benachrichtigungsziele der Unterkunft (oder den allgemeinen Dienst); der Text enthält weder Code noch Namen |

Der Alarm ist **stärker**, wenn der **Nachtmodus** aktiv ist, wenn **alle abwesend** sind (Hauptwohnsitz), im **Urlaubsmodus** oder wenn eine **Vermietung leer steht** (kein Aufenthalt und
keine laufende Reinigung). **Bestätigen** stoppt die Erinnerungen, bis die Tür geschlossen ist; **Pausieren** unterbricht sie. Die Integration **verriegelt** die Tür **niemals** von selbst.
Entitäten: `binary_sensor` *Tür offen gelassen*, `sensor` *Letztes Öffnen der Tür*, `button` *Bestätigen* und *Pausieren*; Ereignis `nuki_accesxa_door_left_open` (`type`: `alert`,
`escalation`, `reminder`); Aktion `acknowledge_door_open`. Der Abschnitt **Tür** der Haupt- und der Übersichtskarte zeigt Zustand, Dauer, Gründe und Schaltflächen. Blueprint: *Tür offen gelassen*.

![Tür offen gelassen — starker Alarm (Demodaten)](docs/images/porte-ouverte-light.png)

## Automatischer Reinigungscode

Für eine **Vermietung** erstellt *Optionen → Reinigungscode pro Aufenthalt* (standardmäßig aus) **nach jeder Abreise** einen Keypad-Code namens **`NA-MSJ-…`** für die Reinigungskraft. Er ist gültig
von **Abreise + Versatz** (standardmäßig 30 min) bis **nächste Anreise − Puffer** (standardmäßig 60 min), begrenzt auf die Höchstdauer (standardmäßig 12 h, 1–48 h); ohne nächsten
Aufenthalt dauert er die **Standarddauer** (4 h), dann wird er **gelöscht**.

- Schutzmaßnahmen: weiches Limit von **190 Codes** pro Schloss, höchstens **5 Nuki-Schreibvorgänge pro Stunde** (der Rest wartet auf den nächsten Zyklus), kein Massenlöschen, und Reinigungscodes einer anderen
  Unterkunft, die sich das Schloss teilt, werden nie angefasst. Schließt sich mit dem Profil *Reinigung zwischen Aufenthalten* gegenseitig aus (eines pro Unterkunft).
- Synchronisiert im **Hintergrund** (wie die anderen Codes): Der Start wartet nie darauf.
- Angezeigt in der **Zugangsplanung**, im Kalender und in der Übersichtskarte (Zeitfenster, *aktiv / bevorstehend / übersprungen*). Entitäten: `binary_sensor` *Reinigungscode aktiv*,
  `sensor` *Nächste Reinigung*. Aktionen: `skip_cleaner_code` (ein Zeitfenster überspringen oder wiederherstellen), `regenerate_cleaner_code` (neuer Code). Ereignis `nuki_accesxa_cleaner_code`
  (`created`, `deleted`, `skipped`, `restored`, `regenerated`), **niemals der Code**. Blueprint: *Reinigungscode*.

![Reinigungscode im Kalender — Demodaten](docs/images/menage-code-light.png)

## Fertige Willkommensnachricht

Für eine **Vermietung** legt *Optionen → Willkommensnachricht* eine **Vorlage** fest (standardmäßig Französisch) mit den Platzhaltern `{prenom}`/`{first_name}`, `{logement}`/`{property}`,
`{arrivee_date}`, `{arrivee_heure}`, `{depart_date}`, `{depart_heure}`, `{nuits}`, `{adresse}`, `{instructions}`, `{wifi}` und `{code}`. Das Ersetzen ist **sicher** (kein Jinja).
Die Schaltfläche **Willkommensnachricht vorbereiten** und die Aktion `render_welcome_message` erzeugen den Text für einen Aufenthalt (standardmäßig den nächsten): eine Dienstantwort für
Automationen, eine dauerhafte Benachrichtigung für den Administrator.

- Der **Code** wird nur eingefügt, wenn ein **Administrator** dies ausdrücklich verlangt (`include_code`) **und** die Option zur Code-Anzeige aktiviert ist. Die dauerhafte Benachrichtigung, die für jeden
  Home-Assistant-Benutzer sichtbar ist, enthält den Code **niemals** (`[Code nicht enthalten]`).
- Die erzeugte Nachricht wird **niemals gespeichert, protokolliert oder in ein Attribut geschrieben**; WLAN und Anweisungen sind in den Diagnosen maskiert.
- **Nichts wird automatisch an den Gast gesendet**: Du kopierst oder leitest die Nachricht selbst weiter.

![Fertige Willkommensnachricht — Demodaten](docs/images/message-accueil-light.png)

## Nuki Opener

Ein Opener (Typ 2) erscheint wie die Schlösser, in der Konfiguration mit „(Opener)“ gekennzeichnet.

- `binary_sensor`s **Ring to Open** und **Dauermodus**; detaillierter Zustand (`online`, `ring_to_open_active`, `open`…). Der
  Opener wird von der Gegensprechanlage versorgt: **keine Batterie** (leerer Sensor).
- Protokoll: **Klingel** (Aktion 224) mit *Klingelunterdrückung* (`openerLog.flagDoorbellSuppression`) und der Quelle;
  Ereignis `nuki_accesxa_ring` (nach dem ersten Zyklus), lokaler Verlauf, Blueprint *Klingel*.
- Aktionen **standardmäßig deaktiviert** (Option *Opener-Aktionen erlauben*): Schalter Ring to Open und Dauermodus, Schaltfläche *Öffnen
  (Türöffner)*, Dienst `opener_action`, Schaltflächen in der Karte (Administratoren). Die `lock`-Entität und der
  Dienst `lock_action` lehnen einen Opener ab (die Aktionscodes bedeuten nicht dasselbe).
- Keypad-Codes (Typ 13): Ein mit dem Opener gekoppeltes Keypad erhält die Profilcodes wie ein Schloss; ein Gast, der mit
  dem Keypad öffnet, zählt als **tatsächliche Anreise**.

## Echtzeit (Nuki-Webhooks)

**Was möglich ist.** Nuki bietet *dezentralisierte Webhooks* (`/api/decentralWebhook`): Bei jeder Zustandsänderung, jedem neuen Protokolleintrag,
jeder Änderung an Berechtigungen oder an der Konfiguration sendet Nuki einen signierten POST (`X-Nuki-Signature-SHA256`, HMAC-SHA256 des Inhalts mit
dem bei der Registrierung erhaltenen Geheimnis).

**Was mit einem einfachen Token nicht möglich ist.** Die Registrierung erfordert den OAuth-Bereich `webhook.decentral`, der **Nuki Advanced API**-
Integrationen vorbehalten ist, die von Nuki validiert wurden (OAuth2-*Code*-Flow). Ein in Nuki Web erstelltes API-Token hat ihn nicht:
Nuki antwortet mit **401**. In diesem Fall zeigt die Integration *Nicht autorisiert (Advanced API erforderlich)* an, öffnet eine Reparatur und
**arbeitet weiter per Abfrage** — sonst ändert sich nichts.

Wenn die Option aktiviert ist (*Optionen → Allgemeine Einstellungen*, standardmäßig aus):

1. wird ein Home-Assistant-Webhook erstellt (zufällige ID, nur POST);
2. ist seine öffentliche Adresse ein **Nabu-Casa-Cloudhook**, wenn ein Abonnement aktiv ist, sonst die **externe
   HTTPS**-URL von Home Assistant;
3. versucht die Integration, ihn bei Nuki zu registrieren (`DEVICE_STATUS`, `DEVICE_CONFIG`, `DEVICE_LOGS`, `DEVICE_AUTHS`);
4. wird jede Nachricht vor jeder Verarbeitung **geprüft** (sonst 401): Ein `DEVICE_STATUS` aktualisiert den Zustand ohne
   API-Aufruf, die anderen lösen ein gezieltes Neulesen aus;
5. solange Nachrichten eintreffen (oder weniger als 26 h nach der Registrierung), geht die Abfrage im Hintergrund auf 30 min; sie wird
   **nie entfernt** (Nuki leitet Änderungen aus der App erst bei der täglichen Synchronisierung weiter).

*Manueller Modus*: Wenn du den Webhook selbst registriert hast (OAuth-Werkzeug einer Advanced-API-Integration), füge das Geheimnis in den
Optionen ein: Die Integration empfängt und prüft dann einfach. Der Webhook wird entfernt, wenn die Option deaktiviert oder die
Integration gelöscht wird. Der Diagnosesensor **Nuki-Webhooks** zeigt den Zustand, die letzte Nachricht, die Anzahl empfangener/abgelehnter
Nachrichten — niemals die URL oder das Geheimnis.

## Familie und Karte

Ein Profil **Familie** gilt für `person`-Entitäten: **Jedes Mitglied hat seinen eigenen Code**, der **lokal** zugeordnet und angezeigt wird.
Wenn du die Benachrichtigung aktivierst, erhält das Mitglied bei jedem Durchgang eine Nachricht auf seinem Telefon (`notify.mobile_app_*`).

Die **Karte** (Leaflet + OpenStreetMap, in die Integration eingebettet, kein CDN, bei Bedarf geladen) zeigt die Unterkünfte und die
Position der verknüpften Mitglieder. Offline bleiben die Koordinatenliste und die Links verfügbar.
Der Kartenabschnitt der Hauptkarte ist einklappbar; die eigene Karte hat ihren eigenen visuellen Editor.

## Lovelace-Karten

Die Karten werden automatisch registriert (Dateien unter `/nuki_accesxa_static/…` bereitgestellt), ohne manuell eine Ressource hinzufügen zu müssen.

```yaml
# Hauptkarte: Schloss, Aufenthalt, Besucher, einklappbare Karte, Protokoll
type: custom:nuki-accesxa-card
property: ma_maison          # optional: property id
show_map: true
show_profiles: true
activity_count: 5
```

```yaml
# Kalender: Aufenthalte als Bänder (Vermietung) oder Zugangsplan (Hauptwohnsitz)
type: custom:nuki-accesxa-calendar-card
mode: auto                    # auto | stays | plan
property: ma_maison           # primary home: which one to show (optional)
entities:
  - calendar.reservations_exemple   # rental: the property's calendar entity
show_profiles: true
show_occupancy: true
```

```yaml
# Karte: Unterkünfte und Familie
type: custom:nuki-accesxa-map-card
properties: [ma_maison]       # empty = all
show_persons: true
show_links: true
zoom: 15
height: 280
```

```yaml
# Verlauf der Durchgänge eines Profils (oder aller)
type: custom:nuki-accesxa-history-card
property: ma_maison          # optional
profile: all                 # or a profile id
limit: 50
```

## Übersicht und Statusseite

```yaml
# Alle Unterkünfte auf einen Blick + Registerkarte Status
type: custom:nuki-accesxa-overview-card
view: homes        # or status
days: 14           # 7- or 14-day timeline
show_locks: true
accent: "#03a9f4"  # optional
```

Die Registerkarte **Unterkünfte** fasst jede Unterkunft zusammen: belegt oder frei, nächste Anreise und Abreise, Reinigungsfenster, eine **Zeitleiste über 7 oder
14 Tage** (Aufenthalte, Anreisen, Abreisen, Reinigung), Zustand von Schloss und Tür, Batterie und die Anzahl der Keypad-Codes im Verhältnis zum
Limit. Kein Code und kein Gästename. Die Registerkarte **Status** zeigt die letzte Synchronisierung und ihren Takt, die Nutzung der Nuki API (pro
Minute und pro Stunde, 429-Ablehnungen), Codes im Verhältnis zum Limit (Warnung bei 180, weiche Sperre bei 190, Nuki-Limit 200), den Webhook-Zustand,
laufende Rotationen, Fehler und ausstehende Reparaturen, mit einer Schaltfläche **Jetzt synchronisieren** (Administratoren: Sie ruft nur die
Aktion `refresh` auf). Visueller Editor, Französisch / Englisch, helle und dunkle Designs.

![Übersicht — Demodaten](docs/images/vue-ensemble-light.png)

![Statusseite — Demodaten](docs/images/statut-light.png)

## Alle Berechtigungen des Schlosses sehen (und verwalten)

Standardmäßig **fasst** die Integration nur die `NA-…`-Codes **an**, die sie erstellt, aber sie **zeigt** alles, was die Nuki Web API
für das Schloss bereitstellt:

| Kategorie | API-Quelle | Sichtbare Details |
|---|---|---|
| App-Konten (Typ 0) | `GET /smartlock/{id}/auth` | Name, aktiv oder nicht, Fernzugriff, Anzahl der Nutzungen, letzte Nutzung, Tage und Uhrzeiten |
| Keypad-Codes (Typ 13) | dieselbe | Name, aktiv, Daten und Uhrzeiten, letzte Nutzung; **der Code selbst wird nie angezeigt** |
| Fingerabdrücke des Keypad 2 | Eigenschaft `fingerprints` eines Keypad-Codes | Anzahl und Namen (lokal); siehe FAQ |
| Fob-Fernbedienungen (Typ 2) | dieselbe | Name, aktiv, letzte Nutzung, Fob-Aktionen; **keine Batterie** in der API; Kopplung nur **am Schloss** |
| NFC-Tags (Typ 5) | dieselbe | Name, aktiv, letzte Nutzung |
| Benutzer des Nuki-Web-Kontos | `GET /account/user` | Name (lokal), **maskierte** E-Mail, Anzahl der verknüpften Zugänge |

Die **Registerkarte Berechtigungen** der Hauptkarte (für Administratoren sichtbar) bietet Filter (Kategorie, Herkunft *Nuki Accès XA*
oder *Bestehend*, Zustand, Suche nach Name). Von der Integration verwaltete Codes (Gäste, Profile) sind mit *Nuki Accès XA* gekennzeichnet und
haben keine manuelle Aktion. Für bestehende Berechtigungen erscheinen die Aktionen *deaktivieren / aktivieren / löschen* nur, wenn du
unter *Optionen → Allgemeine Einstellungen* **„Aktivieren, Deaktivieren und Löschen bestehender Berechtigungen erlauben“** einschaltest. Jede Aktion
verlangt dann eine Bestätigung (Dialog), gilt für **eine einzige** Berechtigung (nie gesammelt), läuft über `confirm_unmanaged`
und ist für die Schalter auf 5 Änderungen pro Stunde begrenzt. Deaktivieren löscht nichts; Löschen ist endgültig.

### Einen Code bei Bedarf anzeigen (Augen-Schaltfläche)

Codes bleiben **standardmäßig maskiert (••••••)**. Ein **Administrator** kann auf das Auge neben einem Code klicken (aktueller Aufenthalt, importierter
bestehender Zugang, Registerkarte Berechtigungen): Die Aktion `reveal_code` liest den Code **in diesem Moment bei Nuki**, die Karte zeigt ihn
**30 Sekunden** lang mit einer Schaltfläche **Kopieren** und maskiert ihn dann wieder. Die Aktion lehnt jeden Nicht-Administrator ab (und jeden Aufruf
ohne Benutzer, etwa aus einer Automation: Der Code bliebe in den Ablaufverfolgungen). Der Code wird **niemals** in einen Zustand, ein Attribut,
ein Ereignis, ein Protokoll oder die Diagnosen geschrieben (getestet). Die Option *Code-Anzeige erlauben (Administratoren)* (*Optionen → Allgemeine
Einstellungen*) ist **standardmäßig aktiv**; ist sie aus, wird das Auge ausgeblendet und Anfragen werden abgelehnt.

![Code für 30 s angezeigt — Demodaten](docs/images/profils-importes-code.png)

Die Namen bestehender Konten, Fingerabdrücke und Codes bleiben **in Home Assistant** (Option *Namen der Berechtigungen anzeigen*);
sie werden nirgendwo anders hingeschickt, fehlen in den Diagnosen, und das Aktivitätsprotokoll ordnet sie der
betreffenden Berechtigung zu (`actor_name`, leer für einen Nicht-Administrator).

## Entitäten

| Entität | Wo | Rolle |
|---|---|---|
| `calendar` Reservierungen | Unterkunft **Vermietung** | Aufenthalte (und Profil-Zeitfenster) |
| `sensor` Belegung, Nächste Anreise, Tatsächliche Anreise, Aktueller Aufenthalt | Unterkunft **Vermietung** | Zustand der Vermietung |
| `sensor` Aufenthaltsstatus | Unterkunft **Vermietung** | `no_reservation`, `awaiting_checkin`, `checked_in`, `checked_out`; Attribut `source` (`automatic`, `door_code`, `early_checkout`), ohne Name oder E-Mail |
| `calendar` Zugangsplan | **Hauptwohnsitz** | wiederkehrende Zeitfenster der verknüpften Profile (nie Aufenthalte) |
| `sensor` Personen zu Hause; `binary_sensor` Jemand zu Hause, eine Anwesenheit pro Mitglied | **Hauptwohnsitz** | Anzahl und Liste der Personen zu Hause (`person`-Entitäten) |
| `sensor` Zuletzt geöffnet von, Letztes Öffnen | **Hauptwohnsitz** | Profil oder Person (nie ein Code) und Uhrzeit des letzten Durchgangs |
| `binary_sensor` Belegt | Unterkunft | je nach Option *Belegungsmodus*: nach der **tatsächlichen Anreise** (Standard) oder während des Kalenderfensters |
| `sensor` Zugang *\<Profil\>* | Profil | `active`, `pending`, `scheduled`, `suspended`, `expired` |
| `switch` *\<Profil\>* | Profil | aktivieren / pausieren |
| `switch` Auto-Verriegelung, wenn alle abwesend sind; `switch` Urlaubsmodus | **Hauptwohnsitz** | ein Paar pro Zuhause (siehe *Funktionen des Hauptwohnsitzes*) |
| `binary_sensor` *\<Kind\>* heute zu Hause; `sensor` Letzte Rückkehr von *\<Kind\>*; `sensor` Temporäre Codes | **Hauptwohnsitz** | Rückkehr der Kinder und Anzahl aktiver temporärer Codes (nie ein Code) |
| `sensor` Keypad-Codes | Unterkunft / Schloss | Anzahl der belegten Codes (Limit 200, bzw. 100 bei Smart Lock 1.0 / 2.0 und Opener) |
| `sensor` Berechtigungen (gesamt); App-Konten, Keypad-Codes (alle), Fingerabdrücke, Fobs, NFC-Tags | Schloss | Anzahl pro Kategorie; das Attribut `items` listet jede Berechtigung (Typ, Herkunft, Zustand, letzte Nutzung, Zeitplan, Anzahl der Fingerabdrücke) — **niemals der Code** |
| `sensor` Bestehender Zugang *\<Bezeichnung\>* | Schloss | **importiertes Profil**: ein Keypad-Code (mit Fingerabdrücken), ein App-Konto oder ein NFC-Tag, das bereits bei Nuki existiert; Zustand `active`, `disabled`, `scheduled`, `expired`; Attribute: Fingerabdrücke, Zeitplan, letzter Durchgang, übernommener Profiltyp / Person — **niemals der Code** |
| `sensor` Fob *\<Bezeichnung\>* | Schloss | letzte Nutzung eines Fobs; Attribute: aktiviert, Anzahl der Öffnungen, verknüpftes Profil (lokale Verknüpfung) |
| `sensor` Zusammenfassung (Assist) | Schloss | kurzer Satz („Schloss verriegelt, Tür geschlossen, Batterie 82 %…“), je nach Sprache von Home Assistant |
| `switch` *\<bestehende Berechtigung\>* | Schloss | **nur wenn** die Option *… bestehende Berechtigungen erlauben* aktiv ist (standardmäßig aus): ein App-Konto, eine Fernbedienung oder einen manuellen Code aktivieren / deaktivieren |
| `sensor` Schlosszustand, Detaillierter Türzustand (Diagnose), Tür geöffnet um, Batterie, Modus, Verbindung zu Nuki Web, Letzte Aktivität | Schloss | aktueller Zustand |
| `binary_sensor` Online, Batterie kritisch, Keypad-Batterie kritisch, Batterie des Türsensors kritisch, Wird geladen, Tür, Tür offen bei verriegeltem Schloss | Schloss | Warnungen |
| `sensor` Firmware, Hardware, Konfiguration, Berechtigungen, Nuki-Web-Konto | Schloss / Konto | Diagnosen |
| `lock` Schloss | Schloss | **optional** (Option *lock-Entität*, standardmäßig aus), erfordert `smartlock.action`; nie für einen Opener |
| `binary_sensor` Ring to Open, Dauermodus | Opener | Zustand des Openers |
| `switch` Ring to Open, Dauermodus; `button` Öffnen (Türöffner) | Opener | **nur wenn** die Option *Opener-Aktionen* aktiv ist |
| `binary_sensor` Tür offen gelassen; `sensor` Letztes Öffnen der Tür; `button` Bestätigen / Pausieren | Unterkunft (**beide Typen**) | Türüberwachung (siehe *Tür offen gelassen*) |
| `binary_sensor` Reinigungscode aktiv; `sensor` Nächste Reinigung; `button` Willkommensnachricht vorbereiten | Unterkunft **Vermietung** | automatischer Reinigungscode und Willkommensnachricht (Optionen standardmäßig aus) |
| `sensor` Nuki-Webhooks | Konto | Diagnose: `disabled`, `not_authorized`, `no_url`, `registered`, `active`, `manual`, `error`; letzte Nachricht, Zähler |
| `switch` Nachtmodus | **Hauptwohnsitz** | aktiviert die Nachtsicherheit (standardmäßig aus); Attribute: Zeitfenster, Schwelle für offene Tür, letztes Ergebnis |
| `sensor` Wochenbericht; `sensor` Eintritte (7 Tage) | **Hauptwohnsitz** | Datum des letzten Berichts (Attribut `report`: Zähler und Profilbezeichnungen); Anzahl der identifizierten Eintritte |
| `sensor` Verbleibende Batterietage (geschätzt); Batteriewechsel (geschätzt) | Schloss (Diagnose) | Schätzung per Regression; unbekannt, solange der Verlauf zu kurz ist |

## Ereignisse

| Ereignis | Wann | Hauptinhalt |
|---|---|---|
| `nuki_accesxa_arrival` | Beginn eines Aufenthalts | Unterkunft, Daten, Nächte, `location` |
| `nuki_accesxa_departure` | Ende eines Aufenthalts | dasselbe; nach vorzeitiger Abreise: `early_checkout: true` und `checked_out` |
| `nuki_accesxa_guest_arrived` | erstes Öffnen mit dem Code eines Aufenthalts | `arrived`, Daten, `location` |
| `nuki_accesxa_profile_access` | Durchgang eines Profils | Typ, Bezeichnung, Mitglied, Uhrzeit, Aktion, `location` |
| `nuki_accesxa_code_created` | Code bei Nuki erstellt | Typ, Gültigkeit, `location`, `turnover` (Reinigung zwischen Aufenthalten) |
| `nuki_accesxa_activity` | Eintrag im Nuki-Protokoll | Typ, Aktion, Datum, betroffene Unterkünfte |
| `nuki_accesxa_invalid_code` | abgelehnter Keypad-Versuch (Code, Fingerabdruck oder Tag) | Anzahl im Zeitfenster, Methoden, Zeitstempel; **niemals der eingegebene Code** |
| `nuki_accesxa_unmanaged_auth_created` | neue Berechtigung außerhalb der Integration | Typ, Kategorie; der Name nur, wenn die Anzeigeoption aktiv ist |
| `nuki_accesxa_door_left_open` | Tür länger als die Schwelle offen | Dauer, Schwelle, Schloss; einmal pro Öffnungszeitraum |
| `nuki_accesxa_door_locked_open` | Tür offen, während das Schloss verriegelt ist | Zustand von Tür und Schloss |
| `nuki_accesxa_fob_used` | Fernbedienung benutzt | ID, letzte Nutzung, verknüpftes Profil; der Name nur, wenn die Anzeigeoption aktiv ist |
| `nuki_accesxa_ring` | Klingel von einem Opener erkannt | Gerät, Uhrzeit, `suppressed` (Klingel stummgeschaltet), Unterkünfte |
| `nuki_accesxa_family_presence` | ein Mitglied kommt / geht (Hauptwohnsitz) | Unterkunft, Person, `arrived` / `left`, `someone_home`; kein Code, kein Nuki-Name |
| `nuki_accesxa_child_home` / `nuki_accesxa_child_late` | ein Kind ist zurück / noch nicht zurück (Hauptwohnsitz) | Zuhause, Person, `method`, `late` oder `expected`; kein Code, kein Nuki-Name |
| `nuki_accesxa_auto_lock` | automatische Verriegelung (Hauptwohnsitz) | `result`: `locked`, `failed`, `door_open` oder `visitor` |
| `nuki_accesxa_temp_code` | temporärer Code (Hauptwohnsitz) | `type`: `created`, `used`, `used_deleted`, `expired`, `deleted`; lokaler Schlüssel, nie der Code |
| `nuki_accesxa_vacation` | Urlaubsmodus (Hauptwohnsitz) | `type`: `started` oder `ended` |
| `nuki_accesxa_household_alert` | verpasster Besuch oder Durchgang außerhalb des Zeitfensters (Hauptwohnsitz) | `type`, Unterkunft, Profil, Zeitfenster; kein Code, kein Nuki-Name |
| `nuki_accesxa_night` | Nachtsicherheit (Hauptwohnsitz) | `type`: `entry`, `start_locked`, `start_door_open`, `start_lock_failed`, `door_open_critical`; Profilbezeichnung, Uhrzeit, `photo` (Wahrheitswert); kein Code, kein Name |
| `nuki_accesxa_cleaner_code` | automatischer Reinigungscode (Vermietung) | `type`: `created`, `deleted`, `skipped`, `restored`, `regenerated`; Schlüssel des Aufenthalts, nie der Code |
| `nuki_accesxa_weekly_report` | Wochenbericht gesendet | Unterkunft, `report` (Zähler und Profilbezeichnungen) |
| `nuki_accesxa_battery_forecast` | frühzeitige Batterieerinnerung | Schloss (letzte 4 Ziffern), `pct`, `days`, `date` |

`location` enthält `address`, `latitude`, `longitude` und `links` (`google_maps`, `waze`, `apple_maps`). Ereignisse enthalten **niemals**
den Code.

## Dienste

| Dienst | Rolle |
|---|---|
| `refresh` / `sync_lock` | die Synchronisierung neu starten |
| `cleanup_orphans` | verwaiste Gästecodes löschen |
| `get_code` / `regenerate_code` | den Code eines Aufenthalts lesen / neu erzeugen (Administrator) |
| `early_checkout` | vorzeitige Abreise: beendet den Code des aktuellen Aufenthalts sofort, markiert ihn als abgereist (Abreise-Ereignis), danach nie neu erstellt; auch als Kartenschaltfläche (Administrator) |
| `reveal_code` | den Code einer Keypad-Berechtigung bei Bedarf lesen (Administrator, Option aktiv) |
| `get_access_info` | Code, Adresse und Links für eine Willkommensnachricht (Administrator) |
| `create_profile` / `update_profile` / `delete_profile` | Profile verwalten (`calendar_entity`, `keep_code`, `title_filter` für einen vom Kalender gesteuerten Code) |
| `set_profile_enabled` | ein Profil aktivieren oder pausieren |
| `list_profiles` / `get_profile_history` | lokales Lesen |
| `create_temporary_code` / `delete_temporary_code` | temporärer Code `NA-TMP-…` (Dauer, Bezeichnung, einmalige Nutzung); der Code wird nur an einen Administrator zurückgegeben (Hauptwohnsitz) |
| `retry_temporary_code` | einen bei Nuki fehlenden temporären Code neu erstellen (gleiche Bezeichnung, verbleibende Dauer, neuer Code); Administrator |
| `acknowledge_door_open` | die Erinnerungen an die offene Tür bestätigen oder pausieren |
| `skip_cleaner_code` / `regenerate_cleaner_code` | ein Reinigungsfenster überspringen oder wiederherstellen / seinen Code neu erzeugen (Vermietung) |
| `render_welcome_message` | die Willkommensnachricht eines Aufenthalts erzeugen (Dienstantwort; Code nur für einen Administrator, der ihn anfordert) |
| `set_vacation_mode` | Urlaubsmodus starten / beenden, mit Daten, Behaltensliste und `dry_run` (Hauptwohnsitz, Administrator) |
| `mark_child_home` | die Rückkehr eines Kindes von Hand melden (Hauptwohnsitz, Administrator) |
| `extend_profile_access` | das Enddatum eines Profils um N Tage verlängern (Hauptwohnsitz, Administrator) |
| `adopt_authorization` | einen bestehenden Nuki-Zugang mit einem Profiltyp / einer HA-Person verknüpfen (oder freigeben), **nur lokal** |
| `link_fob` | eine Fernbedienung mit einem Profil verknüpfen (oder lösen), **nur lokal** |
| `lock_action` | verriegeln / entriegeln / öffnen (**ausdrücklich**, `smartlock.action`); für einen Opener abgelehnt |
| `opener_action` | Opener: `activate_rto`, `deactivate_rto`, `electric_strike`, `activate_cm`, `deactivate_cm` (Option *Opener-Aktionen*) |
| `get_activity_log` / `list_authorizations` | Nuki-Lesevorgänge |
| `create_keypad_code` / `update_authorization` / `delete_authorization` | direkte Verwaltung der Berechtigungen |
| `set_lock_config` | Schlosseinstellungen |
| `send_weekly_report` | den Wochenbericht jetzt senden und als Antwort zurückgeben (Hauptwohnsitz, Administrator) |
| `delete_entry_photos` | alle Eintrittsfotos löschen (ein Zuhause oder alle) |

Dienste, die einen Code lesen oder schreiben, sind **Administratoren vorbehalten**.

## Blueprints

Fünfzehn Automations-Blueprints liegen in [`blueprints/automation/nuki_accesxa/`](blueprints/automation/nuki_accesxa)
(HACS installiert keine Blueprints: Importiere sie über ihre Adresse). Jeder Name trägt eine Kennzeichnung: **🏠 Hauptwohnsitz**, **🧳 Vermietung** oder **🔑 Alle Typen**. Die Blueprints in diesem Ordner sind zweisprachig Französisch / Englisch; jeder hat eine Eingabe *Sprache der Nachricht* (standardmäßig Französisch).

**Deutsche Fassungen:** Jeder Blueprint gibt es auch auf Deutsch in [`blueprints/automation/nuki_accesxa/de/`](blueprints/automation/nuki_accesxa/de) (Name, Beschreibung, Eingaben und Texte in der jeweiligen Sprache; die Eingabe *Sprache der Nachricht* ist standardmäßig Deutsch und bietet weiterhin Französisch, Englisch, Deutsch, Italienisch und Niederländisch). Die Tabelle unten importiert die deutsche Fassung; die zweisprachige Fassung findest du im Ordner darüber.

| Blueprint | Rolle | Import |
|---|---|---|
| Schwache Batterie | benachrichtigt, wenn die Batterie von Schloss oder Keypad kritisch ist, und erinnert dann alle N Tage | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Flow_battery.yaml) |
| Willkommensnachricht | erstellt die Nachricht (Code, Adresse, Links zu Google Maps / Waze / Apple Karten), wenn der Code erstellt wird, bei der Anreise oder **zwischen zwei Aufenthalten für die Reinigungskraft**, und übergibt sie **deiner** Sendeaktion | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Fwelcome_message.yaml) |
| Reinigungscode pro Aufenthalt | benachrichtigt, wenn der Reinigungscode eines Aufenthalts erstellt, aktualisiert, gelöscht, übersprungen oder neu erzeugt wird (**ohne den Code**) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Fcleaner_code.yaml) |
| Erinnerung an das Ende eines Zugangs | benachrichtigt N Tage vor dem Enddatum eines Zugangsprofils | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Fprofile_expiry_reminder.yaml) |
| Familienmitglied kommt oder geht | Benachrichtigung, wenn eine Person kommt oder geht und wenn niemand mehr zu Hause ist | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Ffamily_presence.yaml) |
| Rückkehr der Kinder | Benachrichtigung, wenn ein Kind nach Hause kommt, und ein Alarm „noch nicht zu Hause“ (ein Kind oder alle) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Fchild_return.yaml) |
| Automatische Verriegelung beim Weggehen | benachrichtigt, wenn die Tür verriegelt wurde, nicht verriegelt werden konnte, offen gelassen wurde oder sich ein Besucher geschätzt im Haus befindet | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Fauto_lock.yaml) |
| Verpasster Besuch oder Durchgang außerhalb des Zeitfensters | benachrichtigt, wenn ein Arzt, eine Pflegekraft, eine Reinigungskraft oder ein Hausmeister nicht gekommen ist oder ein Zugang außerhalb seines Zeitfensters benutzt wird | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Fhousehold_alert.yaml) |
| Abgelehnte Keypad-Versuche | alarmiert nach N abgelehnten Codes, Fingerabdrücken oder Tags innerhalb eines Zeitfensters (Schwelle und Dauer einstellbar) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Finvalid_code.yaml) |
| Neue Berechtigung außerhalb der Integration | benachrichtigt, wenn ein Konto, ein Code oder ein Tag über die Nuki-App angelegt wird | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Funmanaged_auth.yaml) |
| Tür offen gelassen | benachrichtigt, wenn die Tür länger als die Schwelle offen bleibt (standardmäßig 5 min, einstellbar) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Fdoor_left_open.yaml) |
| Tür offen bei verriegeltem Schloss | benachrichtigt über einen ungewöhnlichen Zustand (aufgebrochene Tür oder neu zu kalibrierender Sensor) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Fdoor_locked_open.yaml) |
| Fernbedienung benutzt | löst eine Szene, eine Ankunft oder eine Benachrichtigung aus, wenn ein Fob benutzt wird | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Ffob_used.yaml) |
| Klingel (Opener) | Benachrichtigung, Gong oder Kamera, wenn die Gegensprechanlage klingelt (Option: nur wenn das Klingeln stummgeschaltet ist; Option: Schaltfläche **2-h-Code erstellen** in der Benachrichtigung, Hauptwohnsitz) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Fring.yaml) |
| Nachtsicherheit | reagiert auf `nuki_accesxa_night`: Licht, Sirene, Kamera oder Nachricht zu Beginn der Nacht, bei jedem Eintritt und wenn die Tür offen bleibt | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fde%2Fnight_security.yaml) |

## Beispiele für Automationen

Alle folgenden Werte (Adresse, Koordinaten, Kennungen) sind **fiktiv**.

### Willkommensnachricht zu Beginn des Aufenthalts

```yaml
automation:
  - alias: "Guest welcome message"
    triggers:
      - trigger: event
        event_type: nuki_accesxa_arrival
    actions:
      - action: nuki_accesxa.get_access_info
        data:
          property_id: "{{ trigger.event.data.property_id }}"
          reservation_key: "{{ trigger.event.data.reservation_key }}"
        response_variable: access
      - action: notify.notify
        data:
          message: >-
            Welcome! Address: {{ access.location.address }}.
            Keypad code: {{ access.code }}.
            Directions: {{ access.location.links.google_maps }}
            (Waze: {{ access.location.links.waze }}).
```

### Ein Familienmitglied ist angekommen

```yaml
automation:
  - alias: "Family member came in"
    triggers:
      - trigger: event
        event_type: nuki_accesxa_profile_access
        event_data:
          kind: family
    actions:
      - action: notify.mobile_app_exemple
        data:
          message: "{{ trigger.event.data.member_name }} came in at {{ now().strftime('%H:%M') }}."
```

### Testadresse (Demonstrationsdaten)

```yaml
# Beispiel für einen Standort in der Konfiguration einer Unterkunft — fiktive Werte
address: "12 rue de l'Exemple, 00000 Ville-Exemple"
location:
  latitude: 48.0000
  longitude: 2.0000
```

## Bildschirmfotos

*Demonstrationsdaten, keine echten Informationen.*

![Karten — helles Design](docs/images/cards-light.png)

![Registerkarte Berechtigungen — fiktive Daten](docs/images/autorisations-light.png)
*Registerkarte Berechtigungen (fiktive Demonstrationsdaten): Konten, Codes, Fingerabdrücke, Fernbedienungen, NFC-Tags, Herkunft und Zustand.*

![Karten — dunkles Design](docs/images/cards-dark.png)

![Karte der Unterkünfte](docs/images/map-card.png)

![Zugangsverlauf — fiktive Daten](docs/images/historique-light.png)
*Karte Verlauf der Durchgänge (fiktive Demonstrationsdaten): Datum, Besucher, Methode (Code, Fingerabdruck, Fernbedienung oder Tür).*

![Türsensor — fiktive Daten](docs/images/porte-light.png)
*Hauptkarte (fiktive Demonstrationsdaten): Tür seit 8 min offen, Alarm „offen und verriegelt“.*

![Nuki Opener — fiktive Daten](docs/images/opener-light.png)
*Hauptkarte eines Openers (fiktive Daten): Ring to Open aktiv, Dauermodus, letztes Klingeln (stummgeschaltet), Aktionsschaltflächen
(Option aktiviert), Webhook-Abzeichen „Echtzeit“.*

![Fotos, Nacht, Bericht, Batterie — fiktive Daten](docs/images/veille-photos-nuit-bilan-light.png)
*Hauptkarte (fiktive Daten): Nachtmodus, Foto bei jedem Eintritt, letzte Eintritte mit Miniaturansichten, Wochenbericht und Batterieprognose.*

![Verlauf mit Fotos — fiktive Daten](docs/images/historique-photos-light.png)
*Karte Verlauf (fiktive Daten): eine Miniaturansicht für jeden fotografierten Eintritt (Administratoren).*

![Überwachung — dunkles Design, fiktive Daten](docs/images/veille-photos-nuit-bilan-dark.png)
*Dieselbe Karte im dunklen Design (fiktive Daten).*

![Reinigung zwischen Aufenthalten — fiktive Daten](docs/images/menage-calendrier-light.png)
*Kalenderkarte (fiktive Daten): Aufenthalte als Bänder und Reinigungsfenster zwischen zwei Aufenthalten in Grün.*

## FAQ

**Mein Schloss ist keinem Zuhause zugeordnet: erscheint es?** Ja. Jedes Smart Lock und jeder Opener Ihres Nuki-Kontos wird beim nächsten Aktualisieren automatisch angelegt (Gerät, Status, Batterie, Sensoren, Schloss-/Opener-Entität je nach Optionen); Sie können es später in den Optionen einem Zuhause zuordnen, ohne Duplikate. Berechtigungs-Entitäten gibt es nur für ein zugeordnetes Schloss.

**Brauche ich eine Bridge?** Nicht für ein Smart Lock Pro (integriertes WLAN). Für ein älteres Modell ohne WLAN brauchst du eine.

**Werden meine bestehenden Codes angefasst?** Nein. Nur Codes vom Typ Keypad, deren Name mit `NA-` beginnt (einstellbares Präfix), werden
verwaltet; die anderen werden **angezeigt** (Registerkarte *Berechtigungen*), aber nie geändert oder gelöscht, außer du aktivierst die
Option zur Verwaltung bestehender Berechtigungen und bestätigst jede Aktion.

**Ich sehe meine App-Konten und Fingerabdrücke nicht.** Sie erscheinen in der Registerkarte *Berechtigungen* der Karte und in den Sensoren *App-
Konten*, *Keypad-Codes (alle)*, *Fingerabdrücke*, *Fobs* und *NFC-Tags*. Wenn die Liste leer ist, prüfe, ob das
Token den Bereich `smartlock.auth` hat; für die Benutzer des Kontos den Bereich `account` (sonst bleibt die Benutzerliste leer,
ohne Fehler).

**Was zeigt die API für Fingerabdrücke?** Nur die Eigenschaft `fingerprints` einer Berechtigung vom Typ *Keypad-Code* (13): ein
Objekt `{Fingerabdruck-ID: Name}`. Es gibt **keine Ressource „Fingerabdruck“** in der Nuki Web API: keine separate Liste, kein Datum der letzten Nutzung
oder Aktivierung pro Fingerabdruck, kein Hinzufügen oder Löschen eines einzelnen Fingerabdrucks (das geht in der Nuki-App). Für jeden Keypad-
Code zeigt die Integration daher die **Anzahl** der Fingerabdrücke (Symbol ✋) und ihre (lokalen) Namen; das Deaktivieren des Codes
deaktiviert auch seine Fingerabdrücke. Im Aktivitätsprotokoll wird ein Öffnen per Fingerabdruck dank des Felds `source` (2) erkannt.

**Warum hat ein App-Konto keinen Code?** Nur Keypad-Codes (Typ 13) tragen einen `code`; er wird hier ohnehin nie angezeigt.

**Tierbetreuung, Nachbarn, Fremde: Wie richte ich das ein?** Lege einen Home-Assistant-Kalender an (zum Beispiel einen *Local Calendar* namens „Hauszugang“) und füge pro Besuch einen
Termin mit einem einfachen Titel hinzu. Dann erstellst du unter *Optionen → Zugangsprofil hinzufügen* ein Profil pro Fall, alle auf diesem Kalender:
- **Tierbetreuung** (Typ *Hausmeister*): Filter „Tiere“, *Denselben Code behalten* nicht angehakt. Jeder Urlaub („Tiere betreuen“) bekommt einen **neuen Code**, 2 Tage vorher erstellt und danach gelöscht.
- **Nachbarn** (Typ *Freunde*): Filter „Nachbarn“, **Denselben Code zwischen Terminen behalten** angehakt. Sie **behalten immer denselben Code**, der nur während der
  Termine „Nachbarn“ funktioniert (sonst bei Nuki deaktiviert).
- **Fremde** (Typ *Benutzerdefiniert*): Filter „Besuch“, nicht angehakt: ein **neuer Code für jeden Termin**. Für einen Besuch am selben Tag reicht die Aktion `create_temporary_code` (5 Minuten bis 24 Stunden).
Während eines Urlaubs kann der Urlaubsmodus die anderen Zugänge pausieren und diese behalten (die Liste „aktiv behalten“). Ein **Keypad ohne NFC** funktioniert ebenfalls: Die Integration erstellt nur
Keypad-Codes (Typ 13), verfügbar auf dem Keypad, Keypad 2 und Keypad 2 NFC; nur Fingerabdrücke sind dem Keypad 2 vorbehalten.

**Wie viele Codes?** Bei einem Smart Lock 3.0, der 4. oder 5. Generation akzeptiert das Keypad 200 Codes; die Integration stoppt
bei **190**, um einen Puffer zu behalten (Warnung bei 180). Beim Smart Lock 1.0 / 2.0 und beim Opener liegt das Nuki-Limit bei
**100** Codes: Stopp bei **95**, Warnung bei 90. Das Limit wird Schloss für Schloss anhand des von Nuki gemeldeten Gerätetyps gewählt
([Quelle: Nuki-Hilfe, Tabelle „Maximum number of users“](https://help.nuki.io/hc/en-001/articles/5543038254353)).

**Und wenn Airbnb oder Booking einen leeren Kalender liefert?** Ein Gastcode wird erst gelöscht, wenn seine Buchung bei
**3 erfolgreichen Synchronisationen in Folge** fehlt (einstellbar von 1 bis 10 unter *Konfigurieren → Einstellungen*). Ein Aufenthalt,
der **läuft oder innerhalb von 24 h beginnt**, wird aus diesem Grund allein nie gelöscht: Eine Reparatur „Reservierung während eines
Aufenthalts aus dem Kalender verschwunden“ erscheint, und der Code läuft zum geplanten Datum von selbst ab. Nimmt Nuki eine Löschung an, ohne sie
auszuführen, prüft die Integration das im nächsten Zyklus, versucht es mit wachsendem Abstand erneut (15 min, 30 min … bis 24 h) und
öffnet nach 3 Fehlschlägen eine Reparatur.

**Warum erscheint der Code nicht sofort?** Die Nuki API ist asynchron: Ein erstellter Code wird etwa 15 bis 20 s
später sichtbar. Die Integration wartet und vermeidet Duplikate.

**Wird der Name eines Besuchers an Nuki gesendet?** Nein. Nuki sieht nur `NA-MEN-1a2b3c4d`. Bezeichnungen und Personen bleiben in Home Assistant.

**Kann ich meine Tür von Home Assistant aus öffnen?** Nur wenn du die `lock`-Entität (oder den Dienst `lock_action`) mit einem
Token aktivierst, das den Bereich `smartlock.action` hat. Das ist standardmäßig deaktiviert.

**Wo lese ich eine PIN?** Über die Augen-Schaltfläche der Karten (30 s, kopierbar) oder über `reveal_code` / `get_code` / `get_access_info`, Administratoren vorbehalten (Option *Code-Anzeige erlauben*).

**Wie werde ich über eine Reihe abgelehnter Codes benachrichtigt?** Das Ereignis `nuki_accesxa_invalid_code` wird bei jeder Ablehnung ausgelöst
(Code, Fingerabdruck oder Tag, **niemals der eingegebene Code**). Eine Reparatur und eine Benachrichtigung erscheinen, wenn die Schwelle überschritten wird
(standardmäßig 3 Ablehnungen in 10 min, in den Optionen einstellbar). Importiere auch den Blueprint *Abgelehnte Keypad-Versuche*.

**Was passiert, wenn jemand einen Zugang in der Nuki-App anlegt?** Im nächsten Zyklus wird das Ereignis `nuki_accesxa_unmanaged_auth_created`
ausgelöst, eine dauerhafte Benachrichtigung und eine Reparatur erscheinen, und der Blueprint *Neue Berechtigung außerhalb der Integration*
kann dich benachrichtigen. Die Integration fasst ihn nicht an. Der erste Zyklus nach der Installation (oder nach dem Hinzufügen eines Schlosses)
sendet nichts: Er zeichnet nur die bereits vorhandenen Kennungen auf.

**Wird der Türsensor unterstützt?** Ja, sobald er gekoppelt ist (Zubehör *Nuki Door Sensor* oder der im
Smart Lock Pro 5 eingebaute Sensor: Die API unterscheidet sie nicht). Du erhältst einen `binary_sensor` für die Tür, einen Sensor für den detaillierten Zustand, den Zeitpunkt des
Öffnungsbeginns, einen Alarm „Tür seit X min offen“ (Schwelle in den Optionen, standardmäßig 5 min) und einen Alarm „Tür offen bei verriegeltem Schloss“.
Die Einstellungen der automatischen Verriegelung erfolgen mit dem bestehenden Dienst `set_lock_config`. Die Web API kann den Sensor nicht aktivieren, seine
Empfindlichkeit oder die Verzögerung „Tür offen gelassen“ nicht einstellen. Bei einer bereits bestehenden Installation war der Türsensor standardmäßig
deaktiviert: Aktiviere ihn bei Bedarf im Entitätsregister wieder.

**Kann ich eine Fernbedienung (Fob) von Home Assistant aus koppeln?** Nein: Die Kopplung erfolgt am Schloss, in der Nuki-App. Nach der Kopplung
erscheint die Fernbedienung in der Registerkarte *Berechtigungen* (Fernbedienungssymbol), mit einem Sensor für die letzte Nutzung. Die API stellt ihre Batterie **nicht** bereit. Ein Druck
wird meist daran erkannt, dass `lastActiveDate` fortschreitet; das Nuki-Protokoll enthält oft eine *Taste* ohne ID, wodurch sie sich nicht
von der Taste am Schlossgehäuse unterscheiden lässt. Der Dienst `link_fob` ordnet eine Fernbedienung einem Profil (Familie
usw.) nur in Home Assistant zu. Der Blueprint *Fernbedienung benutzt* kann eine Szene oder eine Ankunft starten.

**Funktioniert die Integration offline?** Nein: Sie hängt von der Nuki Web API ab (`connectivity: cloud`).

## Fehlerbehebung

| Symptom | Wahrscheinliche Ursache | Lösung |
|---|---|---|
| „Token abgelehnt“ / Authentifizierungsreparatur | Token abgelaufen oder widerrufen | *Neu konfigurieren* oder die Authentifizierung mit einem neuen Token neu starten |
| Fehler 403 | fehlender Bereich | `smartlock.auth`, `smartlock.log` (und bei Bedarf `smartlock.action`) hinzufügen |
| Fehler 429 | zu viele Anfragen (≈ 100/min) | die Integration bremst von selbst; die Intervalle erhöhen |
| Fehler 402 / 426 | Funktion nicht im Nuki-Web-Tarif enthalten | das Konto erweitern |
| Code fehlt auf dem Keypad | Synchronisierung noch nicht gelaufen | 20 s warten oder den Dienst `sync_lock` verwenden |
| Keine tatsächliche Anreise | Protokoll noch nicht gelesen oder Öffnen ohne Code | den Bereich `smartlock.log` prüfen; das Ereignis entsteht beim ersten Öffnen mit dem Code des Aufenthalts |
| Leere Karte | kein Netz zu OpenStreetMap (Kacheln) | die Koordinatenliste und die Links bleiben angezeigt |
| Reparatur „Code-Limit fast erreicht“ | 180 Codes oder mehr auf dem Schloss (neue Codes ab 190 gesperrt) | ungenutzte Codes in der Registerkarte *Berechtigungen* oder in der Nuki-App löschen |
| Reparatur „Kalender nicht erreichbar“ | unlesbarer Kalender oder iCal-Feed (Codes bleiben unberührt) | Schaltfläche **Beheben** der Reparatur: einen anderen Kalender oder eine andere iCal-URL wählen |
| „Nicht verfügbar“-Entitäten einer früheren Unterkunft | Unterkunft oder Schloss aus der Konfiguration entfernt | die Integration neu laden: Sie werden automatisch aus dem Register entfernt |

Für einen Fehlerbericht füge die **Diagnosen** der Integration bei (Token, Adresse, Namen und PINs sind maskiert).

## Deinstallation

Lösche die Integration unter *Geräte & Dienste*, dann den Ordner oder das HACS-Repository. Die noch auf dem
Schloss vorhandenen `NA-…`-Codes werden nicht automatisch gelöscht: Verwende `cleanup_orphans`, **bevor** du die Integration entfernst, oder lösche sie in der
Nuki-App.

## Bekannte Einschränkungen

- Nuki-Webhooks: nur mit einer **Nuki Advanced API**-Integration (Bereich `webhook.decentral`); sonst regelmäßige Abfrage.
  Änderungen in der Nuki-App kommen erst bei der täglichen Synchronisierung an.
- Opener: `openerAdvancedConfig` wird nicht geschrieben (Klingelunterdrückung, Dauern); stelle sie in der Nuki-App ein.
- Ein Keypad-Code wird nicht sofort aktualisiert (asynchrone API, ≈ 16 s).
- Die Karte nutzt browserseitig einen Dienst Dritter: die OpenStreetMap-Kacheln. Die Bibliothek Leaflet ist in die Integration eingebettet (kein CDN).
- Keine Code-Erstellung für Schlösser ohne Keypad; Tage/Uhrzeiten sind die der Nuki API.
- Vom Kalender gesteuerte Profile folgen dem aktuellen oder dem nächsten Termin (60 Tage im Voraus). Ohne *Denselben Code behalten* wird der Code zwischen den Terminen gelöscht.
- Überwachung: Das **Keypad hat keinen Prozentsatz** in der Nuki API (nur Kennzeichen kritisch, keine Schätzung); der **Frigate-Clip** wird nicht unterstützt (Foto, sonst Kamera); die nächtliche Verriegelung erfolgt nur bei **geschlossener Tür** und entriegelt nie; der Alarm „Tür zu lange offen“ benötigt einen Türsensor; Fotos sind **optional** und privat; Aufenthalte von Gästen einer Vermietung werden nicht erfasst.

## Stand der Überprüfung

- Erfolgreich: 353 reine Python-Tests (`pytest`: Module, API-Client gegen einen simulierten Server, zweisprachige Übersetzungen, Karten
  und Blueprints), 124 Tests mit einem **echten Home Assistant** (`tests_ha`, simulierter Nuki-Server und Kalender: Abläufe,
  erneute Authentifizierung, Benachrichtigungen und Ereignisse, WebSocket, Code-Anzeige), `pyflakes`,
  `node --check` für die Karten, Gültigkeit von JSON/YAML, Datenschutzprüfung.
- Gemessene Zeilenabdeckung: 98 %, jedes Modul über 95 % (Silver-Ziel: **erreicht**, Selbsteinschätzung); striktes `mypy`: 0 Fehler. `hassfest` und die HACS-Validierung laufen in der CI.
- Die automatischen Tests führen echte Aktionen am Schloss (verriegeln, entriegeln, einen Code erstellen) **nur in der Simulation** aus. Die Integration wird dennoch an einem echten Smart Lock Pro eingesetzt.
- Die Qualitätsskala (`quality_scale.yaml`) ist eine **Selbsteinschätzung**, keine Zertifizierung.

## Datenschutz und Sicherheit

Das Token wird nie protokolliert oder offengelegt; es wird nur im Konfigurationseintrag gespeichert. Codes werden im Speicher von Home Assistant aufbewahrt
(vor dem API-Aufruf festgehalten, um nach einem Stopp wiederhergestellt zu werden) und sind nur für einen Administrator sichtbar (bei Bedarf, über die Augen-Schaltfläche / `reveal_code`: nie in Zuständen, Attributen, Ereignissen,
Protokollen oder Diagnosen). Die Diagnosen maskieren das Token,
Adressen, Koordinaten, Bezeichnungen und Personen. Siehe [SECURITY.md](SECURITY.md).

## Entwicklung

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt pyflakes
pytest -q
pyflakes custom_components tests

# Vollständiger Home-Assistant-Teststand (Einrichtungsassistent, Start, Reparaturen):
pip install -r requirements_test_ha.txt
python -m pytest tests_ha -q
```

Dokumentation: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (Französisch) · [docs/API_COVERAGE.en.md](docs/API_COVERAGE.en.md) ([FR](docs/API_COVERAGE.md)) ·
[docs/RESEARCH.md](docs/RESEARCH.md) (Französisch) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CHANGELOG.md](CHANGELOG.md).

## In der Presse

Ein herzliches Dankeschön an die Seiten, die Nuki Accès XA am 9. Dezember 2026 vorgestellt haben! 🙏

- 🇩🇪 **SmarthomeAssistent** — [Nuki Accès XA | Keypad-Codes in Home Assistant automatisch](https://www.smarthomeassistent.de/nuki-acces-xa-home-assistant-keypad-codes/) (9. Dezember 2026)
- 🇩🇪 **simon42** — [Nuki Keypad: Gästecodes in Home Assistant automatisch](https://www.simon42.com/nuki-keypad-codes-home-assistant-automatisch/) (9. Dezember 2026)
- 🇮🇹 **SmartDomotica** — [Home Assistant, arriva Nuki Accès XA: codici Keypad automatici per gli ospiti](https://www.smartdomotica.it/news/nuki-acces-xa-codici-keypad-automatici-ospiti) (9. Dezember 2026)
- 🇳🇱 **Slimme Woning** — [Nuki-keypad maakt voortaan zelf gastcodes voor gasten van je vakantiewoning](https://slimme-woning.nl/nuki-keypad-gastcodes/) (9. Dezember 2026)
- 🇳🇱 **Tink** — [Nuki keypad gastcodes automatisch aanmaken](https://www.tink.nl/blog/nuki-keypad-gastcodes-home-assistant/) (9. Dezember 2026)

## Lizenz

[MIT](LICENSE) © Xavier Descamps (XAV59213). Produktbilder © Nuki Home Solutions. Eingebettete Bibliothek: [Leaflet 1.9.4](https://leafletjs.com) © Volodymyr Agafonkin, BSD-2-Clause-Lizenz ([custom_components/nuki_accesxa/frontend/leaflet/LICENSE](custom_components/nuki_accesxa/frontend/leaflet/LICENSE)).
