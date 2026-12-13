[🇫🇷 Français](README.md) · [🇬🇧 English](README.en.md) · [🇩🇪 Deutsch](README.de.md) · [🇮🇹 Italiano](README.it.md) · **🇳🇱 Nederlands**

![Nuki Accès XA — banner](docs/images/banner.jpg)

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz) [![Quality Scale zelfevaluatie](https://img.shields.io/badge/Quality%20Scale%20(zelfevaluatie)-48%20done%20%2F%200%20todo%20%2F%206%20exempt-blue)](custom_components/nuki_accesxa/quality_scale.yaml) [![Release](https://img.shields.io/github/v/release/XAV59213/nuki_accesxa?label=release)](https://github.com/XAV59213/nuki_accesxa/releases/latest) [![Downloads](https://img.shields.io/github/downloads/XAV59213/nuki_accesxa/total)](https://github.com/XAV59213/nuki_accesxa/releases) [![Hassfest](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/hassfest.yaml?branch=main&label=Hassfest&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/hassfest.yaml) [![HACS validation](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/validate.yaml?branch=main&label=HACS%20validation&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/validate.yaml) [![Tests](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/tests.yaml?branch=main&label=Tests&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/tests.yaml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Version](https://img.shields.io/badge/VERSION-0.15.0-blue)](CHANGELOG.md) [![Home Assistant](https://img.shields.io/badge/HOME%20ASSISTANT-%3E%3D2026.8.0-41BDF5.svg)](https://www.home-assistant.io) [![Ontdek mijn etalage](docs/badges/vitrine-badge-40.svg)](https://xav59213.github.io/forumdomotique/) [![GitHub Stars](https://img.shields.io/github/stars/XAV59213/nuki_accesxa?style=social)](https://github.com/XAV59213/nuki_accesxa/stargazers)

[![Buy Me A Coffee](https://img.buymeacoffee.com/button-api/?text=xav59213&emoji=&slug=xav59213&button_colour=5F7FFF&font_colour=ffffff&font_family=Cookie&outline_colour=000000&coffee_colour=FFDD00)](https://www.buymeacoffee.com/xav59213)

<!-- ha-marketplace:exclude-start -->
## Via HACS (aangepaste repository)

> [!NOTE]
> De integratie staat **niet** in de standaardlijst van HACS en niet in de Home Assistant Marketplace: je voegt haar toe als **aangepaste repository**.

1. HACS → ⋮ → **Aangepaste repository's** → `https://github.com/XAV59213/nuki_accesxa`, categorie **Integratie**.
2. Download **Nuki Accès XA** en herstart Home Assistant.
3. **Instellingen → Apparaten en diensten → Integratie toevoegen → Nuki Accès XA**.

[![Open de repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=XAV59213&repository=nuki_accesxa&category=integration)

[![Stel de integratie in](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=nuki_accesxa)

**Handmatige installatie**: kopieer `custom_components/nuki_accesxa` naar `config/custom_components/` en herstart.
<!-- ha-marketplace:exclude-end -->

# Nuki Accès XA

<img src="docs/images/logo.png" alt="Logo van Nuki Accès XA" height="72">

**Home Assistant**-integratie om de **Nuki Keypad-codes** van een **hoofdwoning** en van **verhuuraccommodaties** te beheren,
met een **Nuki Smart Lock Pro (5e generatie)** en een **Keypad 2 NFC**, via de Nuki Web API.

**Huidige versie:** 0.15.0 · Home Assistant **2026.8.0+** · MIT-licentie

> Onafhankelijk project, niet verbonden aan Nuki Home Solutions. „Nuki” is een handelsmerk van de eigenaar.
> In gebruik op een echte Smart Lock Pro. De automatische tests van de repository draaien nog steeds in simulatie: zie [Status van de verificatie](#status-van-de-verificatie).

## Compatibele hardware

| Nuki Smart Lock Pro (5e generatie) | Nuki Keypad 2 NFC |
|:---:|:---:|
| <img src="docs/images/smart-lock-pro.png" alt="Nuki Smart Lock Pro 5e generatie" width="260"> | <img src="docs/images/keypad-2-nfc.png" alt="Nuki Keypad 2 NFC" width="260"> |
| [Productpagina](https://nuki.io/en/products/smart-lock-pro-5th-gen) | [Productpagina](https://nuki.io/en/products/keypad-2-nfc) |

*Afbeeldingen © Nuki Home Solutions.* De Smart Lock Pro heeft ingebouwde wifi: voor de Nuki Web API is geen Bridge nodig.
De andere apparaten van het account worden ook ondersteund: Smart Lock 1/2/3/4/5, Smart Door en **Nuki Opener**
(intercom: Ring to Open, continue modus, deurbel, Keypad-codes). Alleen **Keypad-codes** worden aangemaakt en verwijderd.

## Functies

| Onderdeel | Wat het doet |
|---|---|
| Twee soorten accommodatie | **Hoofdwoning** (familie, zorgverleners, vrienden, diensten: aanwezigheid, laatste opening, toegangsschema) of **Verhuur** (verblijven + profielen), per accommodatie gekozen, later te wijzigen zonder verweesde entiteiten |
| Gastcodes | Eén 6-cijferige Keypad-code per verblijf, een paar dagen vooraf aangemaakt, geldig van aankomst tot vertrek (met marges), daarna verwijderd |
| Toegangsprofielen | Schoonmaak, arts, zorgverlener, beheerder, vrienden, familie, aangepast: dagen, tijdvakken, datums, HA-kalender (met een **vaste code** tussen afspraken en een **filter op de titel van de afspraak**) |
| Familie | Eén code **per lid** (`person`-entiteiten), **alleen lokaal** toegewezen, optionele mobiele melding |
| Onderbreken | Een profiel inschakelen/onderbreken/verwijderen via de opties, een dienst, een schakelaar of de kaart |
| Doorgangen | Wie er binnenkwam en wanneer (profielen); **werkelijke aankomst** van een gast bij de eerste opening; lokale geschiedenis |
| Adres en kaart | Adres + coördinaten per accommodatie (standaard `zone.home`), links naar Google Maps / Waze / Apple Kaarten, Leaflet-kaart |
| Slot | Status, deur (gekoppelde sensor), batterij, Keypad, afstandsbedieningen, modus, verbinding, firmware, activiteitenlogboek; **optionele** `lock`-entiteit |
| Nuki Web API | Volledige dekking via diensten: zie [docs/API_COVERAGE.en.md](docs/API_COVERAGE.en.md) |
| Alle autorisaties | App-accounts, Keypad-codes, **vingerafdrukken** (als eigenschap van een Keypad-code), **afstandsbedieningen (Fob)** en NFC-tags, gebruikers van het Nuki Web-account, standaard **alleen-lezen** weergegeven (tabblad *Autorisaties* van de kaart) |
| Français / English / Deutsch / Italiano / Nederlands | Interface, kaarten en meldingen in **vijf talen** (taal van Home Assistant), blueprints tweetalig Frans / Engels en in het Duits, Italiaans en Nederlands; documentatie: [README.en.md](README.en.md) (Engels) · [README.md](README.md) (Frans) |
| Lovelace-kaarten | Vijf kaarten met een visuele editor: hoofdkaart (tabblad *Autorisaties*), kalender, geografische kaart, geschiedenis van doorgangen, overzicht (Statuspagina) |
| Schoonmaak tussen verblijven | De code van het schoonmaakprofiel wordt automatisch gepland **van vertrek (+ vertraging) tot de volgende aankomst**, met een uiterste eindtijd, een maximale duur en het geval „geen volgend verblijf” |
| Nuki Opener | Statussen (online, Ring to Open, continue modus), **deurbel** (met belonderdrukking) uit het logboek, acties RTO / continue modus / deuropener **achter een optie**, Keypad-codes van profielen op de Opener |
| Realtime (optie) | Ontvanger voor ondertekende **Nuki-webhooks** (Nabu Casa of externe URL), langere polling zolang ze binnenkomen; vereist een **Nuki Advanced API**-integratie — zie [Realtime](#realtime-nuki-webhooks) |
| Blueprints | Batterij bijna leeg, welkomstbericht (en **schoonmaker** tussen twee verblijven), herinnering aan het einde van een toegang, geweigerde Keypad-pogingen, nieuwe autorisatie buiten de integratie, deur open gelaten, deur open terwijl vergrendeld, afstandsbediening gebruikt, **Opener-deurbel** |
| Bewaking van het huis | **Foto bij elke binnenkomst** (elke camera, Frigate optioneel, privéopslag), **nachtbeveiliging**, **weekrapport**, **batterijprognose** (hoofdwoning) — zie [Bewaking van de hoofdwoning](#bewaking-van-de-hoofdwoning) |
| Assist | Een sensor „Samenvatting (Assist)” met een kant-en-klare zin om voor te lezen |
| Beveiliging | Token nooit gelogd, geen persoonsnaam naar Nuki gestuurd, gemaskeerde diagnostiek, pincode alleen leesbaar door een beheerder |

## Vereisten

- Een **Nuki Web**-account en een **API-token** (web.nuki.io → API → API-tokens). Scopes: `smartlock`, `smartlock.auth`,
  `smartlock.log`. **`smartlock.action`** alleen als je de `lock`-entiteit of de dienst `lock_action` inschakelt.
- Een Smart Lock Pro 5 (of een compatibel slot) met een gekoppelde **Keypad 2 NFC**.
- Voor verhuur: een **Home Assistant-kalender** (Airbnb, Booking, Google Agenda, CalDAV…) of een iCal-URL.

## Instellen

1. Plak het token. De integratie toont je sloten.
2. **Soort accommodatie**: *Hoofdwoning* of *Verhuur*. Geef een naam, kies het slot of de sloten, en dan (verhuur) de
   bronkalender. Adres en locatie zijn optioneel.
3. Voeg meer accommodaties of toegangsprofielen toe en rond af.

Het type wordt **per accommodatie** ingesteld. Voor verschillende typen per slot (bijvoorbeeld de voordeur als
hoofdwoning en de deur van het vakantiehuis als verhuur) maak je **één accommodatie per slot** aan.

### Meerdere accommodaties op één slot

Dit wordt **ondersteund**: elke accommodatie houdt haar eigen verblijven, profielen en codes (verschillende `NA-…`-namen), en de limiet van
190 codes geldt voor het hele slot. Twee eenvoudige regels:

- **geef nooit dezelfde kalender op** in twee accommodaties van hetzelfde slot (het verblijf zou twee codes krijgen);
- voor een huis dat het hele jaar bewoond is, is één accommodatie genoeg: voeg geen „test”-accommodatie toe op dezelfde deur.

Als je een slot kiest dat al door een andere accommodatie wordt gebruikt, **waarschuwt** het formulier je **één keer**; verstuur opnieuw om te bevestigen. De entiteiten
van een accommodatie of slot die uit de configuratie zijn verwijderd, worden bij het herladen **automatisch uit het register verwijderd** (geen
verweesde „niet beschikbaar”-entiteiten meer).

### Kalender onbereikbaar: begeleide reparatie

Als de boekingsbron van een accommodatie niet meer antwoordt, wordt er geen code aangeraakt en verschijnt er een **reparatie**
(*Instellingen → Systeem → Reparaties*). De knop **Herstellen** opent een wizard waarin je een andere Home Assistant-kalender of
een andere iCal-URL voor die accommodatie kunt kiezen; daarna herlaadt de integratie zichzelf.

### Een kalender of iCal-URL koppelen (begeleide import)

*Opties → Kalender / iCal-URL koppelen*: kies een verhuuraccommodatie, dan de Home Assistant-kalender en/of de iCal-URL die je wilt
toevoegen. De bron wordt **één keer, alleen-lezen**, gelezen voordat er iets verandert; de wizard toont dan een **voorbeeld** (aantal
verblijven, datums en nachten van de volgende) en laat je *Deze bron koppelen* of de bron wijzigen. Een onleesbare of al gekoppelde
bron wordt geweigerd met een duidelijke melding. Het voorbeeld toont **nooit** een gastnaam of de titel van een afspraak, en tijdens de wizard wordt
niets bij Nuki geschreven.

### Talen

**Ondersteunde talen: Français, English, Deutsch, Italiano, Nederlands.** De installatiewizard, entiteiten, statussen, reparaties, acties, Lovelace-
kaarten en meldingen zijn beschikbaar in deze vijf talen; de blueprints bestaan tweetalig Frans / Engels en, in aparte bestanden, in het Duits, Italiaans en Nederlands. De taal
volgt die van Home Assistant (andere talen vallen terug op Engels); datums op de kaarten
volgen je regio en de 12-uurs- / 24-uursnotatie van je profiel. Meldingen die de integratie verstuurt, gebruiken de taal van Home Assistant;
elke blueprint heeft een invoerveld *Taal van het bericht* (standaard Frans). De Engelse documentatie is
[README.en.md](README.en.md), de Franse [README.md](README.md).

### De boekingsbron kiezen

Home Assistant kan kalenders lezen, dus de integratie neemt de kalender van je keuze:

- Airbnb, Booking, VRBO… exporteren een **iCal**-link: voeg die toe aan Home Assistant met de integratie **Remote Calendar** en
  kies dan de `calendar.*`-entiteit die deze aanmaakt.
- Google Agenda, CalDAV, Microsoft 365…: kies de `calendar.*`-entiteit rechtstreeks.
- Plak anders een iCal-URL in de integratie.

Afspraken met de naam „Not available”, „Blocked”, „Indisponible” of „Bloqué” worden genegeerd (geblokkeerde dagen, geen verblijven).

## Scenario 1 — Hoofdwoning

Je woont in de accommodatie, geen boekingen: alleen **profielen** worden gebruikt.

1. Voeg de accommodatie toe als *Hoofdwoning* (de locatie is `zone.home`).
2. Maak profielen aan (opties → *Toegangsprofiel toevoegen*):
   - **Schoonmaak**: dinsdag en vrijdag, 09:00–12:00;
   - **Zorgverlener**: elke dag, 07:00–08:00;
   - **Familie**: selecteer de betreffende `person`-entiteiten, elk krijgt een eigen code.
3. De code is alleen actief binnen zijn tijdvak. Een doorgang wordt gemeld en in de geschiedenis vastgelegd.
4. Op vakantie? Een schakelaar *onderbreekt* het profiel zonder de code kwijt te raken; met één klik is het weer terug.

## Scenario 2 — Verhuur

1. Voeg de accommodatie toe als *Verhuur* met haar kalender, de standaardtijden voor aankomst/vertrek (16:00 / 10:00), de
   marges (30 min voor/na) en het aantal dagen vóór aankomst waarop de code wordt aangemaakt (2).
   Tussen twee opeenvolgende verblijven worden de marges begrensd: overlappen ze, dan wordt de tijd tussen vertrek en aankomst
   in het midden gedeeld, zodat de oude en de nieuwe code nooit tegelijk geldig zijn.
2. Vul het **adres** en de **coördinaten** van de accommodatie in voor het welkomstbericht.
3. Elk verblijf genereert een code; bij aankomst wordt de gebeurtenis `nuki_accesxa_arrival` afgevuurd, bij de eerste opening met de code
   `nuki_accesxa_guest_arrived` (werkelijke aankomst), bij vertrek `nuki_accesxa_departure`, en de code wordt verwijderd.
4. Voeg een **Schoonmaak**profiel toe dat *door een kalender wordt gestuurd*: het is alleen actief tijdens de afspraken van die kalender (bijvoorbeeld
   het schoonmaakmoment tussen twee verblijven).

## Hoofdwoning: familie, zorgverleners, vrienden en diensten

Een **hoofdwoning** heeft geen verblijven, gasten of boekingen. In plaats daarvan toont de integratie **wie er thuis is**, **wie er langs is geweest** en **wat er
vandaag gepland is** voor de profielen die aan dit huis gekoppeld zijn: **Familie**, **Zorgverleners** (arts, zorgverlener), **Vrienden**, **Diensten** (schoonmaak,
beheerder) en **Overig** (aangepast). De twee typen zijn duidelijk verschillend:

| | 🏠 Hoofdwoning | 🧳 Verhuur |
|---|---|---|
| Badge op de kaart, apparaatmodel | huis met hart, groen, „Hoofdwoning” | koffer, oranje, „Verhuur” |
| Entiteiten van de accommodatie | Personen thuis, Iemand thuis, Laatst geopend door / Laatste opening, één aanwezigheid per lid, Toegangsschema | Bezetting, Volgende aankomst, Werkelijke aankomst, Huidig verblijf, Verblijfsstatus, Bezet, Reserveringen |
| Hoofdkaart | groepen (Familie, Zorgverleners, Vrienden, Diensten), vandaag geplande bezoeken, bestaande toegangen om te koppelen | huidig of volgend verblijf, code van het verblijf |
| Kalender | **Toegangsschema** (maand en week) | **Verblijven** als balken |
| Optionele meldingen | lid komt thuis / vertrekt, doorgang buiten het tijdvak, gemist bezoek | aankomsten, vertrekken, schoonmaak |
| Blueprints | label *Hoofdwoning* | label *Verhuur*; *Alle typen* voor de overige |

![Hoofdwoning — demonstratiegegevens](docs/images/maison-principale-light.png)

**Wie telt als „thuis”.** Een familielid dat aan een `person`-entiteit gekoppeld is, is thuis wanneer die entiteit `home` is. Voor de anderen (zorgverlener,
schoonmaak, vrienden…) meldt Nuki het vertrek niet: „ter plaatse” is een **schatting** op basis van de laatste doorgang met Keypad of vingerafdruk, begrensd door
het einde van het tijdvak. Er verschijnt nooit een code of een Nuki-naam.

**Wat de kaart volgt.** Ze wordt gestuurd door de profielen die **aan de geselecteerde woning gekoppeld** zijn: hier aangemaakte profielen en bestaande toegangen
die zijn **overgenomen** (zie *Bestaande toegangen geïmporteerd als profielen*), niet die van een ander huis dat het slot deelt. Een lege groep wordt
verborgen; een profiel toevoegen, verwijderen of koppelen werkt de kaart bij zonder herladen. Elk profiel toont zijn aanwezigheid, laatste doorgang,
de tijdvakken van vandaag, de bezoeken van de week, het code-oog (beheerder, optie aan) en snelle acties: de code onderbreken / hervatten, een
toegang met 1 of 7 dagen verlengen (`extend_profile_access`). Bestaande toegangen die nog niet gekoppeld zijn, blijven in een ingeklapte lijst „te koppelen”.

### Het type van een accommodatie wijzigen

*Instellingen → Apparaten en diensten → Nuki Accès XA → Configureren → **Type van een accommodatie wijzigen (verhuur ↔ hoofdwoning)***, kies de accommodatie,
dan **Hoofdwoning** (of **Verhuur**) en bevestig. Bij het aanmaken van een accommodatie wordt het type **eerst** gevraagd, met uitleg bij elke
keuze.

Het **huidige type is vooraf geselecteerd**: bevestigen zonder te wijzigen heeft geen effect (een melding zegt dat). In de apparatenlijst verschijnt „Hoofdwoning” /
„Verhuur” alleen bij **accommodaties**; het account heet „Nuki Web-account” en het slot toont zijn echte model (bijv. „Smart Lock Pro (5th gen)”).

- Entiteiten die bij het oude type horen, worden **uit het register verwijderd** (geen wezen); die van het nieuwe type worden aangemaakt.
- Verhuur → hoofdwoning: boekingen worden niet meer gelezen; gastcodes die door de integratie worden beheerd, worden in de volgende cyclus verwijderd (de
  bevestiging zegt dat). Kalenders en tijden blijven bewaard als je terugschakelt naar *Verhuur*.
- Hoofdwoning → verhuur: de profielen blijven; stel daarna een kalender of een iCal-URL in.

Het veld **Familieleden zonder Keypad-code** (`person`-entiteiten) voedt de aanwezigheid; **Meldingen voor het huis** schakelt optioneel aankomst / vertrek van een lid,
doorgang buiten het tijdvak en gemist bezoek in (alles staat **standaard uit**). Elk profiel houdt zijn eigen optie voor doorgangsmeldingen.

### Toegangsschema

Voor een hoofdwoning toont de kalenderkaart het **Toegangsschema** in plaats van verblijven: terugkerende tijdvakken van de gekoppelde profielen (gekleurd per
groep), **werkelijke doorgangen** uit het logboek, **gemiste** bezoeken (✗) en doorgangen **buiten het tijdvak** (⚠). Weergaven **Maand** en **Week**;
`mode: auto` (standaard), `stays` of `plan`. De `calendar`-entiteit *Toegangsschema* stelt dezelfde tijdvakken beschikbaar aan Home Assistant. Nuki dwingt
tijdvakken aan de serverkant af, dus een doorgang buiten het tijdvak is zeldzaam (bijv. een slecht ingestelde overgenomen toegang).

![Toegangsschema — demonstratiegegevens](docs/images/planning-acces-light.png)

## Functies van de hoofdwoning

Vier aanvullende functies, voorbehouden aan **hoofdwoningen** (Opties → *Functies van de hoofdwoning*: kies het huis, dan de functie). Ze steunen op de
Nuki Web API en de aanwezigheid van `person`-entiteiten; in statussen, attributen, logboeken, gebeurtenissen, meldingen of diagnostiek verschijnt nooit een code of een naam.

![Hoofdwoning: kinderen, automatisch vergrendelen, tijdelijke code, vakantie — fictieve gegevens](docs/images/maison-fonctions-light.png)

### Thuiskomst van kinderen

Kies de **kinderen** (`person`-entiteiten, al familieleden) en de **verwachte thuiskomsttijd per weekdag** (bijv. ma, di, do, vr 17:30,
wo 12:30) met een **marge**. Een thuiskomst wordt herkend aan de **Keypad-code**, **vingerafdruk**, **Fob** of **app** van het kind (toegang gekoppeld aan de persoon),
anders aan zijn **aankomende aanwezigheid** thuis; een doorgang in de ochtend is geen thuiskomst. Elke thuiskomst vuurt de gebeurtenis `nuki_accesxa_child_home` en een melding af. Is de
verwachte tijd plus de marge verstreken zonder thuiskomst: gebeurtenis `nuki_accesxa_child_late` en een melding (één keer per dag, nooit achteraf na een herstart). Je kunt een entiteit kiezen die de
dag **overslaat** (schoolvakantie, vrije dag, een kalender) of een entiteit „werkdag”; de meldingsdiensten zijn instelbaar (knoppen
**Markeer als thuis** en **OK** in de mobiele app).
Entiteiten: een `binary_sensor` *vandaag thuis* en een `sensor` *laatste thuiskomst* per kind. De dienst `mark_child_home` meldt een thuiskomst handmatig.

### Vergrendelen wanneer iedereen weg is

Wanneer de aanwezigheid van de familie gedurende de gekozen tijd (standaard 5 min) naar **nul** zakt en het slot **ontgrendeld** is, wordt het
**vergrendeld** (Nuki-actie „lock”, nooit „unlock”) en word je gewaarschuwd. Als de deursensor aangeeft dat de **deur open** is, wordt er niets vergrendeld:
in plaats daarvan gaat er een melding „deur open gelaten” uit (met een knop **Nu vergrendelen**). Optie: niet vergrendelen wanneer naar schatting een **bezoeker** (zorgverlener, schoonmaker…)
binnen is. Een **schakelaar per huis** (*Automatisch vergrendelen wanneer iedereen weg is*, standaard uit) schakelt de functie in; een onbekende aanwezigheid leidt nooit
tot vergrendeling. De integratie **ontgrendelt nooit** automatisch; een Opener valt hier niet onder.

### Tijdelijke code met één klik

De dienst `create_temporary_code` (of de knop op de kaart) maakt een code **`NA-TMP-…`** aan voor **30 min, 1 u, 2 u, 4 u of 1 dag**, met een lokaal **label** (Koerier, Vakman, Bezoek…) dat nooit
naar Nuki wordt gestuurd. De **code wordt alleen aan een beheerder teruggegeven** (antwoord van de dienst, wanneer het tonen van codes is ingeschakeld): de kaart toont hem **één keer** in een dialoogvenster met **Kopiëren** en **Delen**, en wist hem daarna
(hoogstens 2 min). De code wordt bij het verlopen **automatisch verwijderd** (+ 2 min), de optie **eenmalig gebruik** beperkt het tijdvak tot 2 u en verwijdert de code bij de **eerste gedetecteerde doorgang** (zie de beperkingen hieronder), en een
melding laat je het eerste gebruik weten. De blueprint *Deurbel* kan een knop **Maak een code van 2 u** aanbieden (melding met actie): de code staat nooit in de melding, je leest hem op de kaart. De
zachte limiet van **190 Keypad-codes** per slot wordt gerespecteerd. Entiteit: een `sensor` *Tijdelijke codes* (aantal).

**Nooit „Actief” zonder echte code bij Nuki (0.13.0).** Een code toont alleen *Actief* als zijn autorisatie echt op het slot bestaat: het aanmaken wordt **geannuleerd met een duidelijke
fout** als er geen slot is ingesteld of als de autorisatie niet op tijd verschijnt (waarschuwing in het logboek, zonder de code); de status wordt elke cyclus vergeleken met de
autorisaties van Nuki (*In afwachting* tijdens de synchronisatie, anders *Fout: niet aangemaakt bij Nuki*). Een spookcode levert een **reparatie**, een melding (zonder code) en de gebeurtenis `missing` op; de kaart biedt
**Opnieuw proberen** (actie `retry_temporary_code`) of **Verwijderen**.

![Tijdelijke code met fout: niet aangemaakt bij Nuki — demogegevens](docs/images/code-temporaire-erreur-light.png)

![Tijdelijke code één keer getoond — fictieve code](docs/images/code-temporaire-light.png)

### Vakantiemodus

Een **schakelaar per huis** (*Vakantiemodus*) of de dienst `set_vacation_mode` **onderbreekt** (schakelt uit, verwijdert nooit) de codes van profielen buiten de familie en de **overgenomen** Keypad-codes, behalve een **lijst om te behouden** (beheerder, buur);
familiecodes kunnen optioneel worden meegenomen. Begin- en einddatum zijn optioneel: zonder datums is het handmatig. De kaart vraagt om een **bevestiging** met voorbeeld (`dry_run`), toont een **badge** (kaart en overzicht) en
**herstelt aan het einde precies de vorige toestand** (wat al onderbroken was, blijft dat). De toestand **overleeft herstarts**. Niet-overgenomen Nuki-toegangen worden **nooit aangeraakt**; overgenomen toegangen worden alleen gewijzigd als de optie
*… bestaande autorisaties toestaan* aan staat, en volgen de **beperking van 5 wijzigingen per uur**: een grote set wordt **in batches** over meerdere uren verwerkt (de kaart toont de geschatte vertraging), zonder de limiet ooit stilzwijgend te overschrijden.

![Bevestiging van de vakantiemodus met voorbeeld — fictieve gegevens](docs/images/mode-vacances-light.png)

**Beperkingen om te weten.** Nuki heeft **geen eenmalige code**: „eenmalig gebruik” = kort tijdvak + verwijdering bij de eerste doorgang die uit het logboek wordt gelezen (in het tempo van de polling, bijna realtime met webhooks). De aanwezigheid van een bezoeker is een **schatting**. De thuiskomsttijden gelden **gezamenlijk** voor de kinderen van een huis.

## Bewaking van de hoofdwoning

Vier bewakingsfuncties, voorbehouden aan **hoofdwoningen** (Opties → *Functies van de hoofdwoning*: *Foto bij elke binnenkomst*, *Nachtbeveiliging*,
*Weekrapport*, *Batterijprognose*). Alles staat **standaard uit** (behalve de passieve batterijschatting). Geen code, gastnaam of Nuki-naam
verschijnt in statussen, attributen, logboeken, gebeurtenissen, meldingen of diagnostiek: alleen **profiellabels** (Familie, Zorgverlener…) worden gebruikt.

![Foto's, nachtbeveiliging, weekrapport en batterijprognose — fictieve gegevens](docs/images/veille-photos-nuit-bilan-light.png)

### Foto bij elke binnenkomst

Kies per huis **een camera** (elke `camera`-entiteit van Home Assistant: Frigate, Reolink, ONVIF…; Frigate is niet vereist) en een **vertraging** (standaard 2 s, zodat de persoon in beeld is).
Bij elke **geïdentificeerde binnenkomst** (code of vingerafdruk van een profiel, familielid, tijdelijke code, overgenomen toegang of gekoppelde Fob) maakt de integratie een foto, slaat die op in een **privémap** en:

- voegt de foto toe aan de **melding** (mobiele app: `data.image` + bijlage); één melding per binnenkomst (de foto en de nachtmelding worden samengevoegd);
- toont een **miniatuur** op de kaart *Geschiedenis* en in de activiteit van de hoofdkaart (alleen beheerders);
- gebruikt, wanneer de integratie **Frigate** aanwezig is en *Bron: Frigate* is gekozen, de recente foto van de Frigate-`image`-entiteit van de camera (eerst `person`),
  en valt **anders** terug op `camera.snapshot`. De **videoclip van Frigate wordt niet ondersteund** (alleen foto).

Instellingen: inschakelen (**standaard uit**), camera, vertraging, **bewaartermijn** (1, 3, 7, 14, 30, 60 of 90 dagen; standaard 7), bron, opslag, ook de familie fotograferen, melding met foto.
Binnenkomsten van een **onbekende** toegang (geen profiel, tijdelijke code of overgenomen toegang) worden **alleen 's nachts** gefotografeerd. Verblijven van gasten bij verhuur worden niet vastgelegd.

**Privacy van de foto's.**

- **Privé**opslag: `<config>/nuki_accesxa_photos/` (nooit `/config/www`, dus nooit zonder authenticatie aangeboden) of optioneel `<media>/nuki_accesxa_photos/` — in dat geval zijn de
  bestanden **zichtbaar in de mediabrowser van Home Assistant** voor de gebruikers ervan.
- De bestanden krijgen een naam met een **willekeurige 80-bits identificatie**; het adres `/api/nuki_accesxa/photo/<id>` **vereist authenticatie bij Home Assistant**, of een kortdurende **ondertekende link**
  (24 u in meldingen, 60 min op de kaarten, alleen beheerders). Geen enkele foto is zonder token bereikbaar op een openbaar adres.
- **Automatisch opruimen** volgens de bewaartermijn (controle elke 30 min: verlopen foto's en verweesde bestanden); dienst `delete_entry_photos` om alles te wissen;
  de foto's worden **verwijderd** wanneer de integratie wordt verwijderd. De diagnostiek toont alleen **aantallen**.
- Vergeet niet de betrokken personen te informeren (bordje, AVG): dat is aan jou.

### Nachtbeveiliging

Een **schakelaar per huis** (*Nachtmodus*, **standaard uit**) en een **nachtvenster** (standaard 23:00 → 06:00, over middernacht heen). Aan het **begin van de nacht**, één keer per nacht:

- slot **ontgrendeld** en deur **dicht** (of geen deursensor) → de integratie **vergrendelt** (alleen de actie *lock* wordt verzonden); mislukt → melding;
- deur **open** → melding „deur open” (het slot wordt niet aangeraakt);
- **nooit een automatische ontgrendeling**.

Tijdens de nacht: melding bij **elke binnenkomst** (wie, wanneer, foto indien ingeschakeld); de **familie** is optioneel en kan **per persoon worden gedempt**. Een **kritieke** melding
(iOS: onderbrekingsniveau *critical*; Android: kanaal `alarm_stream`) wordt verzonden wanneer de deur langer dan **N minuten** open blijft (standaard 10), **één keer per opening** — daarvoor is een Nuki-**deursensor** nodig.
Gebeurtenis `nuki_accesxa_night` (`entry`, `start_locked`, `start_door_open`, `start_lock_failed`, `door_open_critical`) en een blueprint 🏠 *Nachtbeveiliging* (licht, sirene, camera, bericht…).

### Weekrapport

Dag en tijd instelbaar (standaard **zondag 19:00**, **standaard uit**); inhalen op dezelfde dag als Home Assistant uit stond. Het rapport beslaat de laatste 7 dagen: binnenkomsten per **groep**
(familie, zorgverleners, vrienden, onbekend…) en per profiel, zorgbezoeken **gedaan / gepland / gemist** (een tijdvak telt pas als het voorbij is, +30 min marge), binnenkomsten **buiten de tijden**, **nachtelijke** binnenkomsten, tijdelijke codes **aangemaakt**
en **gebruikt**, **batterij**status. Het wordt als melding verzonden (en optioneel als **permanente melding**), gepubliceerd via de gebeurtenis `nuki_accesxa_weekly_report`, samengevat door de sensoren *Weekrapport* (verzenddatum, attribuut `report`)
en *Binnenkomsten (7 dagen)*, en getoond op de hoofdkaart (voorbeeld + knop *Nu verzenden*). Dienst `send_weekly_report` (beheerder; optioneel `property_id`) die het rapport teruggeeft. **Alleen profiellabels en tellers.**

### Batterijprognose

De integratie bewaart de geschiedenis van het **batterijpercentage van het slot** (tot 120 dagen; geen meting tijdens het laden) en schat met **lineaire regressie** (venster instelbaar van 30 tot 90 dagen, standaard 60)
wanneer de **vervangingsdrempel (15 %)** wordt bereikt. (Diagnostische) sensoren *Resterende batterijdagen (geschat)* en *Batterijvervanging (geschat)* (datum). Een **batterijwissel** (een sprong van minstens 10 punten) **zet de trend terug**;
bij **minder dan 5 metingen of minder dan 3 dagen** geschiedenis, of zonder meetbare daling, is de status **onbekend** (attribuut `reason`). Een **herinnering** N dagen van tevoren (standaard 7, hoogstens elke 3 dagen, gebeurtenis `nuki_accesxa_battery_forecast`) en een **reparatie**
in Home Assistant wanneer de batterij kritiek is. De instellingen komen van de eerste hoofdwoning van het slot.

**Beperking van het Keypad.** De Nuki API geeft **geen percentage voor het Keypad**, alleen de vlag *kritiek*: er is dus **geen schatting voor het Keypad**, alleen de melding (melding, reparatie, chip) wanneer het kritiek wordt.

## Toegangsprofielen

| Type | Nuki-voorvoegsel | Typisch gebruik |
|---|---|---|
| Schoonmaak | `NA-MEN-` | wekelijkse tijdvakken |
| Arts | `NA-MED-` | incidentele bezoeken |
| Zorgverlener | `NA-INF-` | elke dag, kort tijdvak |
| Beheerder | `NA-GAR-` | langere toegang, toezicht |
| Vrienden | `NA-AMI-` | bepaalde periode |
| Familie | `NA-FAM-` | één code per persoon |
| Aangepast | `NA-PER-` | al het andere |
| *(gast)* | `NA-VOY-` | een verblijf bij verhuur |

De naam die naar Nuki wordt gestuurd is `NA-<TYPE>-<8 hexadecimale tekens>`: **geen label, naam of adres verlaat ooit Home Assistant**.

- **Planning**: weekdagen, tijdvak, optionele begin-/einddatum, of afspraken van een HA-kalender
  (zie [Door een kalender gestuurd profiel](#door-een-kalender-gestuurd-profiel-vaste-code-voor-buren-een-huisdieroppas-bezoekers)).
- **Onderbreken**: de code wordt bij Nuki uitgeschakeld maar bewaard; een onderbroken profiel zonder code wordt niet aangemaakt.
- **Verwijderen**: de code wordt bij Nuki verwijderd. Een verwijderde datum leidt tot een heropbouw (verwijderen en opnieuw aanmaken, dezelfde code), omdat de
  API een datum niet kan wissen.
- **Geschiedenis**: elke geslaagde doorgang wordt lokaal vastgelegd (de laatste 200) en vuurt `nuki_accesxa_profile_access` af.
- **Limiet**: hoogstens 190 Keypad-codes (de hardware accepteert er 200); daarboven worden aanmaakacties uitgesteld en wordt een reparatie
  gemeld.
- **Apparaten**: kies per accommodatie welke sloten / Openers de profielcodes ontvangen (*Opties → Schoonmaak tussen verblijven &
  apparaten*). Standaard alle apparaten van de accommodatie; profielcodes worden verwijderd van niet-aangevinkte apparaten.

### Door een kalender gestuurd profiel: vaste code voor buren, een huisdieroppas, bezoekers

*Opties → Toegangsprofiel toevoegen* (of *Profiel bewerken / onderbreken*), veld **Schema uit een kalender**: het profiel volgt een Home Assistant-kalender
(lokale kalender, Google Agenda, CalDAV, externe iCal…). De code wordt een paar dagen vóór de huidige of volgende afspraak aangemaakt („Code N dagen van tevoren aanmaken”,
standaard 2), is geldig van het begin tot het einde van de afspraak (een afspraak van een hele dag beslaat de volledige dagen), en wordt daarna **standaard verwijderd**: elke afspraak
krijgt een **nieuwe code**. Twee opties (beide hebben een kalender nodig):

| Optie | Effect |
|---|---|
| **Dezelfde code tussen afspraken behouden** (`keep_code`) | Zonder afspraak wordt de code **bij Nuki uitgeschakeld, nooit verwijderd**, en in Home Assistant bewaard. Bij de volgende afspraak (binnen het aanmaakvenster) wordt hij **met dezelfde code** en de datums van die afspraak **weer ingeschakeld**. Ideaal voor buren of vaste bezoekers. |
| **Filter op de titel van de afspraak** (`title_filter`) | Alleen afspraken waarvan de **titel** dit woord of deze tekst **bevat** (hoofdletters/kleine letters genegeerd) tellen voor dit profiel, zodat één gedeelde kalender meerdere profielen kan bedienen. Leeg = alle afspraken. De titel blijft in Home Assistant: hij wordt nooit naar Nuki gestuurd. |

- **Getoonde status** (kaart, sensor *Toegang …*) voor een vaste code: **Wacht op de volgende afspraak** (geen code bij Nuki, of de afspraak is dichtbij maar nog niet begonnen), **Actief** tijdens de afspraak,
  **Onderbroken tussen afspraken** (de code bestaat maar is uitgeschakeld). De sensor stelt ook `keep_code`, `title_filter` en het venster beschikbaar.
- **Autorisatie buiten de integratie verwijderd** (via de Nuki-app): ze wordt bij de volgende afspraak **met dezelfde code** opnieuw aangemaakt (nooit tussen twee afspraken).
  Als die code intussen door een andere autorisatie is ingenomen, of door Nuki wordt geweigerd, wordt een **nieuwe code** gegenereerd en een waarschuwing gelogd (zonder de code).
- **Vakantiemodus**: het profiel wordt net als de andere onderbroken (behalve als het op de lijst „actief houden” staat). Aan het einde van de vakantie **beslist de kalender**:
  een vaste code wordt nooit buiten zijn afspraken weer ingeschakeld.
- **Kalender onbereikbaar**: een vaste code wordt niet „voor de zekerheid” uitgeschakeld of verwijderd; het laatst bekende venster blijft tot het einde behouden.
- **Beperkingen**: een bewaarde code telt mee voor de 200 codes van het Keypad (softwaredrempel 190). De kalender wordt 60 dagen vooruit gelezen; één afspraak (huidige of volgende) tegelijk per profiel.
  Om een vaste code te **wijzigen** (gelekt, een buur vertrekt), verwijder je het profiel en maak je het opnieuw aan: het krijgt een nieuwe code.

![Door een kalender gestuurde profielen — fictieve gegevens](docs/images/code-fixe-calendrier-light.png)
*Hoofdkaart (fictieve gegevens): een profiel met vaste code „onderbroken tussen afspraken”, een actieve huisdieroppas, geplande bezoekers, een vaste code die op zijn eerste afspraak wacht.*

## Bestaande toegangen geïmporteerd als profielen

Je codes, vingerafdrukken, app-accounts, afstandsbedieningen en NFC-tags die **al bij Nuki zijn aangemaakt** (app of Nuki Web) verschijnen als
„geïmporteerde” profielen, zonder dat je iets opnieuw hoeft in te stellen:

- **Hoofdkaart**: sectie *Bestaande toegangen (geïmporteerd uit Nuki)* onder de bezoekers, met de naam (beheerders;
  optie *Namen van autorisaties tonen*, standaard aan), het type, de **vingerafdrukken** van een Keypad-code (aantal en namen),
  het schema, de status (actief, uitgeschakeld, gepland, verlopen) en de laatste doorgang.
- **Sensoren**: één sensor *Bestaande toegang \<label\>* per Keypad-code, app-account of NFC-tag (afstandsbedieningen houden hun
  sensor *Afstandsbediening*); status = status van de toegang, attributen = type, vingerafdrukken, schema, laatste doorgang, aantal gevolgde
  doorgangen, overgenomen profieltype en persoon. **Nooit de code.**
- **Geschiedenis**: elk gebruik wordt aan de toegang gekoppeld (regel in het Nuki-logboek met zijn `authId`, of een oplopende `lastActiveDate`)
  en is voor beheerders zichtbaar op de kaart *Geschiedenis*.
- **Overnemen** (beheerders): knop *Overnemen* van een toegang, of de dienst `adopt_authorization`; hij wordt gekoppeld aan een
  **profieltype** (familie, schoonmaak, vrienden…) en/of een Home Assistant-**persoon**. De overname wordt alleen in Home
  Assistant opgeslagen: bij Nuki wordt niets hernoemd, opnieuw aangemaakt of verzonden. *Vrijgeven* verwijdert de overname.
- **Veiligheid**: een geïmporteerde toegang wordt **nooit door de rotatie verwijderd** (alleen codes met het voorvoegsel `NA-` worden dat, en elke overgenomen
  toegang is uitgesloten van elk verwijderplan). Een bestaande toegang inschakelen, uitschakelen of verwijderen blijft onderworpen aan de
  optie *… bestaande autorisaties toestaan* (standaard uit) en aan een bevestiging.
- **Optie**: *Bestaande Nuki-toegangen als profielen tonen* (standaard aan; kaart: `show_imported: false` om de sectie te verbergen).

![Geïmporteerde bestaande toegangen — fictieve gegevens](docs/images/profils-importes-light.png)
*Sectie „Bestaande toegangen” (fictieve gegevens): codes met vingerafdrukken, tag, afstandsbediening, app-accounts, overname.*

![Een bestaande toegang overnemen — fictieve gegevens](docs/images/profils-importes-adopter.png)

## Schoonmaak tussen verblijven

Voor een **verhuuraccommodatie** koppelt *Opties → Schoonmaak tussen verblijven & apparaten* een profiel (meestal *Schoonmaak*,
`NA-MEN-…`) aan de boekingen:

| Instelling | Effect |
|---|---|
| Inschakelen | het profiel volgt zijn weekschema niet meer: zijn code is **tussen twee verblijven** geldig |
| Vertraging na vertrek | begin van het tijdvak = vertrektijd + vertraging (standaard 0) |
| Uiterste eindtijd | beëindigt het tijdvak (dezelfde dag, of de volgende dag als die tijd al voorbij is) |
| Maximale duur | standaard 12 u |
| Geen volgend verblijf | niets doen (standaard) of een tijdvak met vaste lengte openen (standaard 4 u) |

Dezelfde waarborgen als bij de andere profielen: 6-cijferige code behouden, een paar dagen vooraf aangemaakt, limiet van 190 codes, verwijdering na het
tijdvak. De tijdvakken verschijnen **in het groen** op de kalenderkaart (🧹), de doorgangen op de geschiedeniskaart („Schoonmaak tussen verblijven”). De
gebeurtenis `nuki_accesxa_code_created` bevat `turnover: true`: de blueprint **Welkomstbericht**, ingesteld op *Schoonmaak tussen
verblijven*, waarschuwt de schoonmaker (code, adres, tijdvak).

## Deur open gelaten

Voor **elke accommodatie** (verhuur *en* hoofdwoning) stelt *Opties → Deur open gelaten* de deurbewaking in. Ze gebruikt de deurstatus die al van het slot wordt gelezen
(accessoire *Nuki Door Sensor* of de ingebouwde sensor van de Smart Lock Pro): geen extra Nuki-aanroep.

| Instelling | Effect |
|---|---|
| Vertraging vóór de melding | standaard de algemene instelling *Deur open*; de binaire sensor **Deur open gelaten** gaat daarna aan |
| Herinneringen (interval, maximum) | één herinnering elke N minuten tot het gekozen maximum; 0 = geen herinneringen |
| Sluimeren | duur van **Sluimeren** (standaard 30 min) |
| Sterke melding | kortere vertraging (nooit langer dan de normale), twee keer zo vaak herinneringen, **kritieke** melding |
| Meldingen | via de meldingsdoelen van de accommodatie (of de algemene dienst); de tekst bevat geen code en geen naam |

De melding is **sterker** wanneer de **nachtmodus** aan staat, wanneer **iedereen weg** is (hoofdwoning), in de **vakantiemodus**, of wanneer een **verhuur leegstaat** (geen verblijf en
geen lopende schoonmaak). **Bevestigen** stopt de herinneringen tot de deur dicht is; **Sluimeren** pauzeert ze. De integratie **vergrendelt** de deur **nooit** zelf.
Entiteiten: `binary_sensor` *Deur open gelaten*, `sensor` *Laatste deuropening*, `button` *Bevestigen* en *Sluimeren*; gebeurtenis `nuki_accesxa_door_left_open` (`type`: `alert`,
`escalation`, `reminder`); actie `acknowledge_door_open`. De sectie **Deur** van de hoofd- en overzichtskaart toont de status, duur, redenen en knoppen. Blueprint: *Deur open gelaten*.

![Deur open gelaten — sterke melding (demogegevens)](docs/images/porte-ouverte-light.png)

## Automatische schoonmaakcode

Voor **verhuur** maakt *Opties → Schoonmaakcode per verblijf* (standaard uit) **na elk vertrek** een Keypad-code met de naam **`NA-MSJ-…`** aan voor de schoonmaker. Die is geldig
van **vertrek + verschuiving** (standaard 30 min) tot **volgende aankomst − marge** (standaard 60 min), begrensd door de maximale duur (standaard 12 u, 1–48 u); zonder volgend
verblijf duurt hij de **standaardduur** (4 u), daarna wordt hij **verwijderd**.

- Waarborgen: zachte limiet van **190 codes** per slot, hoogstens **5 Nuki-schrijfacties per uur** (de rest wacht op de volgende cyclus), geen massale verwijdering, en schoonmaakcodes van een andere
  accommodatie die het slot deelt worden nooit aangeraakt. Sluit het profiel *Schoonmaak tussen verblijven* uit (één per accommodatie).
- Gesynchroniseerd op de **achtergrond** (zoals de andere codes): het opstarten wacht er nooit op.
- Getoond in de **toegangsplanning**, de kalender en de overzichtskaart (tijdvak, *actief / aankomend / overgeslagen*). Entiteiten: `binary_sensor` *Schoonmaakcode actief*,
  `sensor` *Volgende schoonmaak*. Acties: `skip_cleaner_code` (een tijdvak overslaan of herstellen), `regenerate_cleaner_code` (nieuwe code). Gebeurtenis `nuki_accesxa_cleaner_code`
  (`created`, `deleted`, `skipped`, `restored`, `regenerated`), **nooit de code**. Blueprint: *Schoonmaakcode*.

![Schoonmaakcode in de kalender — demogegevens](docs/images/menage-code-light.png)

## Kant-en-klaar welkomstbericht

Voor **verhuur** legt *Opties → Welkomstbericht* een **sjabloon** vast (standaard Frans) met de plaatshouders `{prenom}`/`{first_name}`, `{logement}`/`{property}`,
`{arrivee_date}`, `{arrivee_heure}`, `{depart_date}`, `{depart_heure}`, `{nuits}`, `{adresse}`, `{instructions}`, `{wifi}` en `{code}`. De vervanging is **veilig** (geen Jinja).
De knop **Welkomstbericht voorbereiden** en de actie `render_welcome_message` stellen de tekst samen voor een verblijf (standaard het volgende): een antwoord van de dienst voor
automatiseringen, een permanente melding voor de beheerder.

- De **code** wordt alleen opgenomen als een **beheerder** er uitdrukkelijk om vraagt (`include_code`) **en** de optie voor het tonen van codes aan staat. De permanente melding, zichtbaar voor elke
  Home Assistant-gebruiker, bevat de code **nooit** (`[code niet inbegrepen]`).
- Het samengestelde bericht wordt **nooit opgeslagen, gelogd of in een attribuut gezet**; wifi en instructies zijn gemaskeerd in de diagnostiek.
- **Er wordt niets automatisch naar de gast gestuurd**: je kopieert of stuurt het bericht zelf door.

![Kant-en-klaar welkomstbericht — demogegevens](docs/images/message-accueil-light.png)

## Nuki Opener

Een Opener (type 2) verschijnt net als de sloten, in de configuratie aangeduid met „(Opener)”.

- `binary_sensor`s **Ring to Open** en **Continue modus**; gedetailleerde status (`online`, `ring_to_open_active`, `open`…). De
  Opener wordt gevoed door de intercom: **geen batterij** (lege sensor).
- Logboek: **deurbel** (actie 224) met *belonderdrukking* (`openerLog.flagDoorbellSuppression`) en de bron;
  gebeurtenis `nuki_accesxa_ring` (na de eerste cyclus), lokale geschiedenis, blueprint *Deurbel*.
- Acties **standaard uitgeschakeld** (optie *Opener-acties toestaan*): schakelaars Ring to Open en Continue modus, knop *Openen
  (elektrische deuropener)*, dienst `opener_action`, knoppen op de kaart (beheerders). De `lock`-entiteit en de
  dienst `lock_action` weigeren een Opener (de actiecodes betekenen niet hetzelfde).
- Keypad-codes (type 13): een Keypad dat aan de Opener is gekoppeld, ontvangt de profielcodes net als een slot; een gast die met
  het Keypad opent, telt als **werkelijke aankomst**.

## Realtime (Nuki-webhooks)

**Wat mogelijk is.** Nuki biedt *gedecentraliseerde webhooks* (`/api/decentralWebhook`): bij elke statuswijziging, nieuwe logboekregel,
wijziging van een autorisatie of van de configuratie stuurt Nuki een ondertekende POST (`X-Nuki-Signature-SHA256`, HMAC-SHA256 van de inhoud met
het geheim dat bij de registratie is ontvangen).

**Wat niet mogelijk is met een gewoon token.** De registratie vereist de OAuth-scope `webhook.decentral`, voorbehouden aan
**Nuki Advanced API**-integraties die door Nuki zijn gevalideerd (OAuth2-*code*-flow). Een API-token dat in Nuki Web is aangemaakt, heeft die niet:
Nuki antwoordt met **401**. In dat geval toont de integratie *Niet geautoriseerd (Advanced API vereist)*, opent een reparatie en
**gaat verder met polling** — verder verandert er niets.

Wanneer de optie is ingeschakeld (*Opties → Algemene instellingen*, standaard uit):

1. wordt een Home Assistant-webhook aangemaakt (willekeurige id, alleen POST);
2. is het openbare adres een **Nabu Casa-cloudhook** als er een abonnement actief is, anders de **externe
   HTTPS**-URL van Home Assistant;
3. probeert de integratie hem bij Nuki te registreren (`DEVICE_STATUS`, `DEVICE_CONFIG`, `DEVICE_LOGS`, `DEVICE_AUTHS`);
4. wordt elk bericht **gecontroleerd** vóór enige verwerking (anders 401): een `DEVICE_STATUS` werkt de status bij zonder
   API-aanroep, de andere leiden tot een gericht opnieuw lezen;
5. zolang er berichten binnenkomen (of minder dan 26 u na de registratie) gaat de polling op de achtergrond naar 30 min; ze wordt
   **nooit verwijderd** (Nuki geeft wijzigingen uit de app pas door bij de dagelijkse synchronisatie).

*Handmatige modus*: als je de webhook zelf hebt geregistreerd (OAuth-tool van een Advanced API-integratie), plak je het geheim in de
opties: de integratie ontvangt en controleert dan gewoon. De webhook wordt verwijderd wanneer de optie wordt uitgeschakeld of de
integratie wordt verwijderd. De diagnostische sensor **Nuki-webhooks** toont de status, het laatste bericht, het aantal ontvangen/geweigerde
berichten — nooit de URL of het geheim.

## Familie en kaart

Een profiel **Familie** geldt voor `person`-entiteiten: **elk lid heeft zijn eigen code**, **lokaal** toegewezen en getoond.
Als je de melding inschakelt, krijgt het lid bij elke doorgang een bericht op zijn telefoon (`notify.mobile_app_*`).

De **kaart** (Leaflet + OpenStreetMap, op aanvraag geladen met integriteitscontrole vanaf unpkg) toont de accommodaties en de
positie van gekoppelde leden. Offline blijven de lijst met coördinaten en de links beschikbaar.
De kaartsectie van de hoofdkaart is inklapbaar; de aparte kaart heeft zijn eigen visuele editor.

## Lovelace-kaarten

De kaarten worden automatisch geregistreerd (bestanden aangeboden onder `/nuki_accesxa_static/…`), zonder dat je handmatig een bron hoeft toe te voegen.

```yaml
# Hoofdkaart: slot, verblijf, bezoekers, inklapbare kaart, logboek
type: custom:nuki-accesxa-card
property: ma_maison          # optional: property id
show_map: true
show_profiles: true
activity_count: 5
```

```yaml
# Kalender: verblijven als balken (verhuur) of Toegangsschema (hoofdwoning)
type: custom:nuki-accesxa-calendar-card
mode: auto                    # auto | stays | plan
property: ma_maison           # primary home: which one to show (optional)
entities:
  - calendar.reservations_exemple   # rental: the property's calendar entity
show_profiles: true
show_occupancy: true
```

```yaml
# Kaart: accommodaties en familie
type: custom:nuki-accesxa-map-card
properties: [ma_maison]       # empty = all
show_persons: true
show_links: true
zoom: 15
height: 280
```

```yaml
# Geschiedenis van de doorgangen van een profiel (of van alle)
type: custom:nuki-accesxa-history-card
property: ma_maison          # optional
profile: all                 # or a profile id
limit: 50
```

## Overzicht en Statuspagina

```yaml
# Alle accommodaties in één oogopslag + tabblad Status
type: custom:nuki-accesxa-overview-card
view: homes        # or status
days: 14           # 7- or 14-day timeline
show_locks: true
accent: "#03a9f4"  # optional
```

Het tabblad **Accommodaties** vat elke accommodatie samen: bezet of vrij, volgende aankomst en vertrek, schoonmaakmomenten, een **tijdlijn van 7 of
14 dagen** (verblijven, aankomsten, vertrekken, schoonmaak), status van slot en deur, batterij en het aantal Keypad-codes ten opzichte van de
limiet. Geen code en geen gastnaam. Het tabblad **Status** toont de laatste synchronisatie en haar tempo, het gebruik van de Nuki API (per
minuut en per uur, 429-weigeringen), codes ten opzichte van de limiet (waarschuwing bij 180, zachte blokkade bij 190, Nuki-limiet 200), de webhookstatus,
lopende rotaties, fouten en openstaande reparaties, met een knop **Nu synchroniseren** (beheerders: die roept alleen de
actie `refresh` aan). Visuele editor, Frans / Engels, lichte en donkere thema's.

![Overzicht — demogegevens](docs/images/vue-ensemble-light.png)

![Statuspagina — demogegevens](docs/images/statut-light.png)

## Alle autorisaties van het slot bekijken (en beheren)

Standaard **raakt** de integratie alleen de `NA-…`-codes aan die ze aanmaakt, maar ze **toont** alles wat de Nuki Web API
voor het slot beschikbaar stelt:

| Categorie | API-bron | Zichtbare details |
|---|---|---|
| App-accounts (type 0) | `GET /smartlock/{id}/auth` | naam, actief of niet, externe toegang, aantal keren gebruikt, laatste gebruik, dagen en tijden |
| Keypad-codes (type 13) | dezelfde | naam, actief, datums en tijden, laatste gebruik; **de code zelf wordt nooit getoond** |
| Vingerafdrukken van de Keypad 2 | eigenschap `fingerprints` van een Keypad-code | aantal en namen (lokaal); zie de FAQ |
| Fob-afstandsbedieningen (type 2) | dezelfde | naam, actief, laatste gebruik, Fob-acties; **geen batterij** in de API; koppelen alleen **op het slot** |
| NFC-tags (type 5) | dezelfde | naam, actief, laatste gebruik |
| Gebruikers van het Nuki Web-account | `GET /account/user` | naam (lokaal), **gemaskeerd** e-mailadres, aantal gekoppelde toegangen |

Het **tabblad Autorisaties** van de hoofdkaart (zichtbaar voor beheerders) biedt filters (categorie, herkomst *Nuki Accès XA*
of *Bestaand*, status, zoeken op naam). Codes die door de integratie worden beheerd (gasten, profielen) zijn gemarkeerd als *Nuki Accès XA* en
hebben geen handmatige actie. Voor bestaande autorisaties verschijnen de acties *uitschakelen / inschakelen / verwijderen* alleen als je
in *Opties → Algemene instellingen* **„Inschakelen, uitschakelen en verwijderen van bestaande autorisaties toestaan”** aanzet. Elke actie
vraagt dan om een bevestiging (dialoogvenster), geldt voor **één enkele** autorisatie (nooit in bulk), loopt via `confirm_unmanaged`
en is voor de schakelaars beperkt tot 5 wijzigingen per uur. Uitschakelen wist niets; verwijderen is definitief.

### Een code op aanvraag tonen (oogknop)

Codes blijven **standaard gemaskeerd (••••••)**. Een **beheerder** kan op het oog naast een code klikken (huidig verblijf, geïmporteerde
bestaande toegang, tabblad Autorisaties): de actie `reveal_code` leest de code **op dat moment bij Nuki**, de kaart toont hem
**30 seconden** met een knop **Kopiëren** en maskeert hem daarna weer. De actie weigert elke gebruiker die geen beheerder is (en elke aanroep
zonder gebruiker, zoals een automatisering: de code zou in de traces blijven staan). De code wordt **nooit** in een status, een attribuut,
een gebeurtenis, een logboek of de diagnostiek gezet (getest). De optie *Codes tonen toestaan (beheerders)* (*Opties → Algemene
instellingen*) staat **standaard aan**; staat ze uit, dan is het oog verborgen en worden aanvragen geweigerd.

![Code 30 s getoond — demogegevens](docs/images/profils-importes-code.png)

De namen van bestaande accounts, vingerafdrukken en codes blijven **in Home Assistant** (optie *Namen van autorisaties tonen*);
ze worden nooit ergens anders naartoe gestuurd, ontbreken in de diagnostiek, en het activiteitenlogboek koppelt ze aan de
betreffende autorisatie (`actor_name`, leeg voor iemand die geen beheerder is).

## Entiteiten

| Entiteit | Waar | Rol |
|---|---|---|
| `calendar` Reserveringen | accommodatie **verhuur** | verblijven (en tijdvakken van profielen) |
| `sensor` Bezetting, Volgende aankomst, Werkelijke aankomst, Huidig verblijf | accommodatie **verhuur** | status van de verhuur |
| `sensor` Verblijfsstatus | accommodatie **verhuur** | `no_reservation`, `awaiting_checkin`, `checked_in`, `checked_out`; attribuut `source` (`automatic`, `door_code`, `early_checkout`), zonder naam of e-mail |
| `calendar` Toegangsschema | **hoofdwoning** | terugkerende tijdvakken van de gekoppelde profielen (nooit verblijven) |
| `sensor` Personen thuis; `binary_sensor` Iemand thuis, één aanwezigheid per lid | **hoofdwoning** | aantal en lijst van personen thuis (`person`-entiteiten) |
| `sensor` Laatst geopend door, Laatste opening | **hoofdwoning** | profiel of persoon (nooit een code) en tijd van de laatste doorgang |
| `binary_sensor` Bezet | accommodatie | afhankelijk van de optie *bezettingsmodus*: na de **werkelijke aankomst** (standaard) of tijdens het kalendervenster |
| `sensor` Toegang *\<profiel\>* | profiel | `active`, `pending`, `scheduled`, `suspended`, `expired` |
| `switch` *\<profiel\>* | profiel | inschakelen / onderbreken |
| `switch` Automatisch vergrendelen wanneer iedereen weg is; `switch` Vakantiemodus | **hoofdwoning** | één paar per huis (zie *Functies van de hoofdwoning*) |
| `binary_sensor` *\<kind\>* vandaag thuis; `sensor` Laatste thuiskomst van *\<kind\>*; `sensor` Tijdelijke codes | **hoofdwoning** | thuiskomst van de kinderen en aantal actieve tijdelijke codes (nooit een code) |
| `sensor` Keypad-codes | accommodatie / slot | aantal gebruikte codes (limiet 200, of 100 op Smart Lock 1.0 / 2.0 en Opener) |
| `sensor` Autorisaties (totaal); App-accounts, Keypad-codes (alle), Vingerafdrukken, Fobs, NFC-tags | slot | aantal per categorie; het attribuut `items` somt elke autorisatie op (type, herkomst, status, laatste gebruik, schema, aantal vingerafdrukken) — **nooit de code** |
| `sensor` Bestaande toegang *\<label\>* | slot | **geïmporteerd profiel**: een Keypad-code (met vingerafdrukken), een app-account of een NFC-tag die al bij Nuki bestaat; status `active`, `disabled`, `scheduled`, `expired`; attributen: vingerafdrukken, schema, laatste doorgang, overgenomen profieltype / persoon — **nooit de code** |
| `sensor` Fob *\<label\>* | slot | laatste gebruik van een Fob; attributen: ingeschakeld, aantal openingen, gekoppeld profiel (lokale koppeling) |
| `sensor` Samenvatting (Assist) | slot | korte zin („Slot vergrendeld, deur dicht, batterij 82 %…”), afhankelijk van de taal van Home Assistant |
| `switch` *\<bestaande autorisatie\>* | slot | **alleen als** de optie *… bestaande autorisaties toestaan* aan staat (standaard uit): een app-account, een afstandsbediening of een handmatige code in- / uitschakelen |
| `sensor` Slotstatus, Gedetailleerde deurstatus (diagnostiek), Deur geopend om, Batterij, Modus, Verbinding met Nuki Web, Laatste activiteit | slot | huidige status |
| `binary_sensor` Online, Batterij kritiek, Keypad-batterij kritiek, Batterij van de deursensor kritiek, Bezig met opladen, Deur, Deur open terwijl vergrendeld | slot | waarschuwingen |
| `sensor` Firmware, Hardware, Configuratie, Autorisaties, Nuki Web-account | slot / account | diagnostiek |
| `lock` Slot | slot | **optioneel** (optie *lock-entiteit*, standaard uit), vereist `smartlock.action`; nooit voor een Opener |
| `binary_sensor` Ring to Open, Continue modus | Opener | status van de Opener |
| `switch` Ring to Open, Continue modus; `button` Openen (elektrische deuropener) | Opener | **alleen als** de optie *Opener-acties* aan staat |
| `binary_sensor` Deur open gelaten; `sensor` Laatste deuropening; `button` Bevestigen / Sluimeren | accommodatie (**beide typen**) | deurbewaking (zie *Deur open gelaten*) |
| `binary_sensor` Schoonmaakcode actief; `sensor` Volgende schoonmaak; `button` Welkomstbericht voorbereiden | accommodatie **verhuur** | automatische schoonmaakcode en welkomstbericht (opties standaard uit) |
| `sensor` Nuki-webhooks | account | diagnostiek: `disabled`, `not_authorized`, `no_url`, `registered`, `active`, `manual`, `error`; laatste bericht, tellers |
| `switch` Nachtmodus | **hoofdwoning** | schakelt de nachtbeveiliging in (standaard uit); attributen: venster, drempel voor open deur, laatste resultaat |
| `sensor` Weekrapport; `sensor` Binnenkomsten (7 dagen) | **hoofdwoning** | datum van het laatste rapport (attribuut `report`: tellers en profiellabels); aantal geïdentificeerde binnenkomsten |
| `sensor` Resterende batterijdagen (geschat); Batterijvervanging (geschat) | slot (diagnostiek) | schatting via regressie; onbekend zolang de geschiedenis te kort is |

## Gebeurtenissen

| Gebeurtenis | Wanneer | Belangrijkste inhoud |
|---|---|---|
| `nuki_accesxa_arrival` | begin van een verblijf | accommodatie, datums, nachten, `location` |
| `nuki_accesxa_departure` | einde van een verblijf | hetzelfde; na vroegtijdig vertrek: `early_checkout: true` en `checked_out` |
| `nuki_accesxa_guest_arrived` | eerste opening met de code van een verblijf | `arrived`, datums, `location` |
| `nuki_accesxa_profile_access` | doorgang van een profiel | type, label, lid, tijd, actie, `location` |
| `nuki_accesxa_code_created` | code aangemaakt bij Nuki | type, geldigheid, `location`, `turnover` (schoonmaak tussen verblijven) |
| `nuki_accesxa_activity` | regel in het Nuki-logboek | type, actie, datum, betrokken accommodaties |
| `nuki_accesxa_invalid_code` | geweigerde Keypad-poging (code, vingerafdruk of tag) | aantal in het venster, methoden, tijdstempels; **nooit de ingevoerde code** |
| `nuki_accesxa_unmanaged_auth_created` | nieuwe autorisatie buiten de integratie | type, categorie; de naam alleen als de weergaveoptie aan staat |
| `nuki_accesxa_door_left_open` | deur langer open dan de drempel | duur, drempel, slot; één keer per openingsperiode |
| `nuki_accesxa_door_locked_open` | deur open terwijl het slot vergrendeld is | status van deur en slot |
| `nuki_accesxa_fob_used` | afstandsbediening gebruikt | id, laatste gebruik, gekoppeld profiel; de naam alleen als de weergaveoptie aan staat |
| `nuki_accesxa_ring` | deurbel gedetecteerd door een Opener | apparaat, tijd, `suppressed` (bel gedempt), accommodaties |
| `nuki_accesxa_family_presence` | een lid komt thuis / vertrekt (hoofdwoning) | accommodatie, persoon, `arrived` / `left`, `someone_home`; geen code, geen Nuki-naam |
| `nuki_accesxa_child_home` / `nuki_accesxa_child_late` | een kind is thuisgekomen / nog niet thuis (hoofdwoning) | huis, persoon, `method`, `late` of `expected`; geen code, geen Nuki-naam |
| `nuki_accesxa_auto_lock` | automatische vergrendeling (hoofdwoning) | `result`: `locked`, `failed`, `door_open` of `visitor` |
| `nuki_accesxa_temp_code` | tijdelijke code (hoofdwoning) | `type`: `created`, `used`, `used_deleted`, `expired`, `deleted`; lokale sleutel, nooit de code |
| `nuki_accesxa_vacation` | vakantiemodus (hoofdwoning) | `type`: `started` of `ended` |
| `nuki_accesxa_household_alert` | gemist bezoek of doorgang buiten het tijdvak (hoofdwoning) | `type`, accommodatie, profiel, tijdvak; geen code, geen Nuki-naam |
| `nuki_accesxa_night` | nachtbeveiliging (hoofdwoning) | `type`: `entry`, `start_locked`, `start_door_open`, `start_lock_failed`, `door_open_critical`; profiellabel, tijd, `photo` (booleaan); geen code, geen naam |
| `nuki_accesxa_cleaner_code` | automatische schoonmaakcode (verhuur) | `type`: `created`, `deleted`, `skipped`, `restored`, `regenerated`; sleutel van het verblijf, nooit de code |
| `nuki_accesxa_weekly_report` | weekrapport verzonden | accommodatie, `report` (tellers en profiellabels) |
| `nuki_accesxa_battery_forecast` | vroegtijdige batterijherinnering | slot (laatste 4 cijfers), `pct`, `days`, `date` |

`location` bevat `address`, `latitude`, `longitude` en `links` (`google_maps`, `waze`, `apple_maps`). Gebeurtenissen bevatten **nooit**
de code.

## Diensten

| Dienst | Rol |
|---|---|
| `refresh` / `sync_lock` | de synchronisatie opnieuw starten |
| `cleanup_orphans` | verweesde gastcodes verwijderen |
| `get_code` / `regenerate_code` | de code van een verblijf lezen / opnieuw genereren (beheerder) |
| `early_checkout` | vroegtijdig vertrek: beëindigt de code van het huidige verblijf nu, markeert het verblijf als vertrokken (vertrekgebeurtenis), daarna nooit opnieuw aangemaakt; ook als knop op de kaart (beheerder) |
| `reveal_code` | de code van een Keypad-autorisatie op aanvraag lezen (beheerder, optie aan) |
| `get_access_info` | code, adres en links voor een welkomstbericht (beheerder) |
| `create_profile` / `update_profile` / `delete_profile` | profielen beheren (`calendar_entity`, `keep_code`, `title_filter` voor een door een kalender gestuurde code) |
| `set_profile_enabled` | een profiel inschakelen of onderbreken |
| `list_profiles` / `get_profile_history` | lokaal lezen |
| `create_temporary_code` / `delete_temporary_code` | tijdelijke code `NA-TMP-…` (duur, label, eenmalig gebruik); de code wordt alleen aan een beheerder teruggegeven (hoofdwoning) |
| `retry_temporary_code` | een tijdelijke code die bij Nuki ontbreekt opnieuw aanmaken (zelfde label, resterende duur, nieuwe code); beheerder |
| `acknowledge_door_open` | de herinneringen voor een open gelaten deur bevestigen of sluimeren |
| `skip_cleaner_code` / `regenerate_cleaner_code` | een schoonmaakmoment overslaan of herstellen / de code ervan opnieuw genereren (verhuur) |
| `render_welcome_message` | het welkomstbericht van een verblijf samenstellen (antwoord van de dienst; code alleen voor een beheerder die erom vraagt) |
| `set_vacation_mode` | de vakantiemodus starten / beëindigen, met datums, lijst om te behouden en `dry_run` (hoofdwoning, beheerder) |
| `mark_child_home` | de thuiskomst van een kind handmatig melden (hoofdwoning, beheerder) |
| `extend_profile_access` | de einddatum van een profiel met N dagen verlengen (hoofdwoning, beheerder) |
| `adopt_authorization` | een bestaande Nuki-toegang koppelen aan (of vrijgeven van) een profieltype / een HA-persoon, **alleen lokaal** |
| `link_fob` | een afstandsbediening aan een profiel koppelen (of ontkoppelen), **alleen lokaal** |
| `lock_action` | vergrendelen / ontgrendelen / openen (**expliciet**, `smartlock.action`); geweigerd voor een Opener |
| `opener_action` | Opener: `activate_rto`, `deactivate_rto`, `electric_strike`, `activate_cm`, `deactivate_cm` (optie *Opener-acties*) |
| `get_activity_log` / `list_authorizations` | Nuki-leesacties |
| `create_keypad_code` / `update_authorization` / `delete_authorization` | rechtstreeks beheer van autorisaties |
| `set_lock_config` | slotinstellingen |
| `send_weekly_report` | het weekrapport nu verzenden en als antwoord teruggeven (hoofdwoning, beheerder) |
| `delete_entry_photos` | alle foto's van binnenkomsten wissen (één huis of alle) |

Diensten die een code lezen of schrijven, zijn **voorbehouden aan beheerders**.

## Blueprints

Vijftien automatiseringsblueprints staan in [`blueprints/automation/nuki_accesxa/`](blueprints/automation/nuki_accesxa)
(HACS installeert geen blueprints: importeer ze via hun adres). Elke naam draagt een label: **🏠 Hoofdwoning**, **🧳 Verhuur** of **🔑 Alle typen**. De blueprints in deze map zijn tweetalig Frans / Engels; elke blueprint heeft een invoerveld *Taal van het bericht* (standaard Frans).

**Nederlandse versies:** elke blueprint bestaat ook in het Nederlands in [`blueprints/automation/nuki_accesxa/nl/`](blueprints/automation/nuki_accesxa/nl) (naam, beschrijving, invoervelden en teksten in die taal; het invoerveld *Taal van het bericht* staat standaard op Nederlands en biedt nog steeds Frans, Engels, Duits, Italiaans en Nederlands). De tabel hieronder importeert de Nederlandse versie; de tweetalige versie staat in de map erboven.

| Blueprint | Rol | Importeren |
|---|---|---|
| Batterij bijna leeg | waarschuwt wanneer de batterij van het slot of het Keypad kritiek is, en herinnert daarna elke N dagen | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Flow_battery.yaml) |
| Welkomstbericht | stelt het bericht samen (code, adres, links naar Google Maps / Waze / Apple Kaarten) wanneer de code wordt aangemaakt, bij aankomst of **tussen twee verblijven voor de schoonmaker**, en geeft het door aan **jouw** verzendactie | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Fwelcome_message.yaml) |
| Schoonmaakcode per verblijf | waarschuwt wanneer de schoonmaakcode van een verblijf wordt aangemaakt, bijgewerkt, verwijderd, overgeslagen of opnieuw gegenereerd (**zonder de code**) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Fcleaner_code.yaml) |
| Herinnering aan het einde van een toegang | waarschuwt N dagen vóór de einddatum van een toegangsprofiel | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Fprofile_expiry_reminder.yaml) |
| Familielid komt thuis of vertrekt | melding wanneer een persoon thuiskomt of vertrekt, en wanneer er niemand meer thuis is | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Ffamily_presence.yaml) |
| Thuiskomst van kinderen | melding wanneer een kind thuiskomt en een waarschuwing „nog niet thuis” (één kind of alle) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Fchild_return.yaml) |
| Automatisch vergrendelen bij vertrek | waarschuwt wanneer de deur is vergrendeld, niet kon worden vergrendeld, open is gelaten, of wanneer naar schatting een bezoeker binnen is | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Fauto_lock.yaml) |
| Gemist bezoek of doorgang buiten het tijdvak | waarschuwt wanneer een arts, zorgverlener, schoonmaker of beheerder niet is gekomen, of een toegang buiten zijn tijdvak wordt gebruikt | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Fhousehold_alert.yaml) |
| Geweigerde Keypad-pogingen | waarschuwt na N geweigerde codes, vingerafdrukken of tags binnen een venster (drempel en duur instelbaar) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Finvalid_code.yaml) |
| Nieuwe autorisatie buiten de integratie | waarschuwt wanneer een account, een code of een tag via de Nuki-app wordt aangemaakt | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Funmanaged_auth.yaml) |
| Deur open gelaten | waarschuwt wanneer de deur langer open blijft dan de drempel (standaard 5 min, instelbaar) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Fdoor_left_open.yaml) |
| Deur open terwijl vergrendeld | waarschuwt voor een ongebruikelijke toestand (geforceerde deur of sensor die opnieuw moet worden gekalibreerd) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Fdoor_locked_open.yaml) |
| Afstandsbediening gebruikt | start een scène, een aankomst of een melding wanneer een Fob wordt gebruikt | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Ffob_used.yaml) |
| Deurbel (Opener) | melding, bel of camera wanneer de intercom belt (optie: alleen als het bellen gedempt is; optie: knop **Maak een code van 2 u** op de melding, hoofdwoning) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Fring.yaml) |
| Nachtbeveiliging | reageert op `nuki_accesxa_night`: licht, sirene, camera of bericht aan het begin van de nacht, bij elke binnenkomst en wanneer de deur open blijft | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fnl%2Fnight_security.yaml) |

## Voorbeelden van automatiseringen

Alle onderstaande waarden (adres, coördinaten, identificaties) zijn **fictief**.

### Welkomstbericht aan het begin van het verblijf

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

### Een familielid is aangekomen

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

### Testadres (demonstratiegegevens)

```yaml
# Voorbeeld van een locatie ingevoerd in de configuratie van een accommodatie — fictieve waarden
address: "12 rue de l'Exemple, 00000 Ville-Exemple"
location:
  latitude: 48.0000
  longitude: 2.0000
```

## Schermafbeeldingen

*Demonstratiegegevens, geen echte informatie.*

![Kaarten — licht thema](docs/images/cards-light.png)

![Tabblad Autorisaties — fictieve gegevens](docs/images/autorisations-light.png)
*Tabblad Autorisaties (fictieve demonstratiegegevens): accounts, codes, vingerafdrukken, afstandsbedieningen, NFC-tags, herkomst en status.*

![Kaarten — donker thema](docs/images/cards-dark.png)

![Kaart van de accommodaties](docs/images/map-card.png)

![Toegangsgeschiedenis — fictieve gegevens](docs/images/historique-light.png)
*Kaart geschiedenis van doorgangen (fictieve demonstratiegegevens): datum, bezoeker, methode (code, vingerafdruk, afstandsbediening of deur).*

![Deursensor — fictieve gegevens](docs/images/porte-light.png)
*Hoofdkaart (fictieve demonstratiegegevens): deur al 8 min open, melding „open en vergrendeld”.*

![Nuki Opener — fictieve gegevens](docs/images/opener-light.png)
*Hoofdkaart van een Opener (fictieve gegevens): Ring to Open actief, continue modus, laatste keer gebeld (gedempt), actieknoppen
(optie ingeschakeld), webhook-badge „Realtime”.*

![Foto's, nacht, rapport, batterij — fictieve gegevens](docs/images/veille-photos-nuit-bilan-light.png)
*Hoofdkaart (fictieve gegevens): nachtmodus, foto bij elke binnenkomst, laatste binnenkomsten met miniaturen, weekrapport en batterijprognose.*

![Geschiedenis met foto's — fictieve gegevens](docs/images/historique-photos-light.png)
*Geschiedeniskaart (fictieve gegevens): een miniatuur voor elke gefotografeerde binnenkomst (beheerders).*

![Bewaking — donker thema, fictieve gegevens](docs/images/veille-photos-nuit-bilan-dark.png)
*Dezelfde kaart in het donkere thema (fictieve gegevens).*

![Schoonmaak tussen verblijven — fictieve gegevens](docs/images/menage-calendrier-light.png)
*Kalenderkaart (fictieve gegevens): verblijven als balken en schoonmaakmomenten tussen twee verblijven in het groen.*

## FAQ

**Mijn slot is niet aan een woning gekoppeld: verschijnt het?** Ja. Elk slimme slot of elke Opener van je Nuki-account wordt bij de volgende verversing automatisch aangemaakt (apparaat, status, batterij, sensoren, slot-/Opener-entiteit volgens je opties); je kunt het later in de opties aan een woning koppelen, zonder dubbele entiteiten. Autorisatie-entiteiten bestaan alleen voor een gekoppeld slot.

**Heb ik een Bridge nodig?** Niet voor een Smart Lock Pro (ingebouwde wifi). Voor een ouder model zonder wifi heb je er wel een nodig.

**Worden mijn bestaande codes aangeraakt?** Nee. Alleen codes van het type Keypad waarvan de naam met `NA-` begint (instelbaar voorvoegsel) worden
beheerd; de andere worden **getoond** (tabblad *Autorisaties*) maar nooit gewijzigd of verwijderd, tenzij je de
optie voor het beheer van bestaande autorisaties inschakelt en elke actie bevestigt.

**Ik zie mijn app-accounts en vingerafdrukken niet.** Ze verschijnen op het tabblad *Autorisaties* van de kaart en in de sensoren *App-
accounts*, *Keypad-codes (alle)*, *Vingerafdrukken*, *Fobs* en *NFC-tags*. Als de lijst leeg is, controleer dan of het
token de scope `smartlock.auth` heeft; voor de gebruikers van het account de scope `account` (anders blijft de gebruikerslijst leeg,
zonder fout).

**Wat toont de API voor vingerafdrukken?** Alleen de eigenschap `fingerprints` van een autorisatie van het type *Keypad-code* (13): een
object `{vingerafdruk-id: naam}`. Er bestaat **geen bron „vingerafdruk”** in de Nuki Web API: geen aparte lijst, geen datum van laatste gebruik
of activering per vingerafdruk, geen toevoegen of verwijderen van één vingerafdruk (dat doe je in de Nuki-app). Voor elke Keypad-
code toont de integratie daarom het **aantal** vingerafdrukken (pictogram ✋) en hun (lokale) namen; de code uitschakelen
schakelt ook zijn vingerafdrukken uit. In het activiteitenlogboek wordt een opening met vingerafdruk herkend dankzij het veld `source` (2).

**Waarom heeft een app-account geen code?** Alleen Keypad-codes (type 13) hebben een `code`; die wordt hier sowieso nooit getoond.

**Huisdieroppas, buren, onbekenden: hoe stel ik dat in?** Maak een Home Assistant-kalender aan (bijvoorbeeld een *Local Calendar* met de naam „Toegang huis”) en voeg per bezoek een
afspraak met een eenvoudige titel toe. Maak dan in *Opties → Toegangsprofiel toevoegen* één profiel per geval aan, allemaal op die kalender:
- **Huisdieroppas** (type *Beheerder*): filter „huisdieren”, *Dezelfde code behouden* niet aangevinkt. Elke vakantie („Zorg voor huisdieren”) krijgt een **nieuwe code**, 2 dagen van tevoren aangemaakt en daarna verwijderd.
- **Buren** (type *Vrienden*): filter „buren”, **Dezelfde code tussen afspraken behouden** aangevinkt. Ze **houden altijd dezelfde code**, die alleen werkt tijdens de
  afspraken „Buren” (de rest van de tijd bij Nuki uitgeschakeld).
- **Onbekenden** (type *Aangepast*): filter „bezoek”, niet aangevinkt: een **nieuwe code voor elke afspraak**. Voor een bezoek op dezelfde dag volstaat de actie `create_temporary_code` (5 minuten tot 24 uur).
Tijdens een vakantie kan de vakantiemodus de andere toegangen onderbreken en deze behouden (de lijst „actief houden”). Een **Keypad zonder NFC** werkt ook: de integratie maakt alleen
Keypad-codes (type 13) aan, beschikbaar op het Keypad, Keypad 2 en Keypad 2 NFC; alleen vingerafdrukken zijn voorbehouden aan de Keypad 2.

**Hoeveel codes?** Op een Smart Lock 3.0, 4e of 5e generatie accepteert het Keypad 200 codes; de integratie stopt bij **190**
om een marge te houden (waarschuwing bij 180). Op een Smart Lock 1.0 / 2.0 en op de Opener is de Nuki-limiet **100** codes: stop
bij **95**, waarschuwing bij 90. De limiet wordt per slot gekozen op basis van het apparaattype dat Nuki meldt
([bron: Nuki-help, tabel “Maximum number of users”](https://help.nuki.io/hc/en-001/articles/5543038254353)).

**En als Airbnb of Booking een lege kalender teruggeeft?** Een gastcode wordt pas verwijderd als de reservering
**3 geslaagde synchronisaties op rij** ontbreekt (instelbaar van 1 tot 10 in *Configureren → Instellingen*). Een verblijf dat
**bezig is of binnen 24 uur begint**, wordt daarom alleen nooit verwijderd: er verschijnt een reparatie “Reservering verdwenen
uit de agenda tijdens een verblijf” en de code verloopt vanzelf op de geplande datum. Als Nuki een verwijdering accepteert zonder ze uit te
voeren, controleert de integratie dat bij de volgende cyclus, probeert opnieuw met een groeiende tussentijd (15 min, 30 min… tot
24 uur) en opent na 3 mislukkingen een reparatie.

**Waarom verschijnt de code niet meteen?** De Nuki API is asynchroon: een aangemaakte code wordt ongeveer 15 tot 20 s
later zichtbaar. De integratie wacht en voorkomt dubbele codes.

**Wordt de naam van een bezoeker naar Nuki gestuurd?** Nee. Nuki ziet alleen `NA-MEN-1a2b3c4d`. Labels en personen blijven in Home Assistant.

**Kan ik mijn deur openen vanuit Home Assistant?** Alleen als je de `lock`-entiteit (of de dienst `lock_action`) inschakelt met een
token dat de scope `smartlock.action` heeft. Dat staat standaard uit.

**Waar lees ik een pincode?** Met de oogknop van de kaarten (30 s, te kopiëren), of met `reveal_code` / `get_code` / `get_access_info`, voorbehouden aan beheerders (optie *Codes tonen toestaan*).

**Hoe word ik gewaarschuwd bij een reeks geweigerde codes?** De gebeurtenis `nuki_accesxa_invalid_code` wordt bij elke weigering afgevuurd
(code, vingerafdruk of tag, **nooit de ingevoerde code**). Een reparatie en een melding verschijnen wanneer de drempel wordt overschreden
(standaard 3 weigeringen in 10 min, instelbaar in de opties). Importeer ook de blueprint *Geweigerde Keypad-pogingen*.

**Wat gebeurt er als iemand een toegang aanmaakt in de Nuki-app?** In de volgende cyclus wordt de gebeurtenis `nuki_accesxa_unmanaged_auth_created`
afgevuurd, verschijnen een permanente melding en een reparatie, en kan de blueprint *Nieuwe autorisatie buiten de integratie*
je waarschuwen. De integratie raakt die niet aan. De eerste cyclus na de installatie (of na het toevoegen van een slot)
stuurt niets: die legt alleen de al aanwezige identificaties vast.

**Wordt de deursensor ondersteund?** Ja, zodra hij gekoppeld is (accessoire *Nuki Door Sensor* of de sensor die in de
Smart Lock Pro 5 is ingebouwd: de API maakt geen onderscheid). Je krijgt een `binary_sensor` voor de deur, een sensor voor de gedetailleerde status, het tijdstip waarop de
opening begon, een melding „deur al X min open” (drempel in de opties, standaard 5 min) en een melding „deur open terwijl
vergrendeld”. De instellingen voor automatisch vergrendelen gaan via de bestaande dienst `set_lock_config`. De Web API kan de sensor niet inschakelen en zijn
gevoeligheid of de vertraging „deur open gelaten” niet instellen. Bij een installatie die al bestond, stond de deursensor standaard
uit: schakel hem zo nodig weer in in het entiteitenregister.

**Kan ik een afstandsbediening (Fob) koppelen vanuit Home Assistant?** Nee: het koppelen gebeurt op het slot, in de Nuki-app. Na het koppelen
verschijnt de afstandsbediening op het tabblad *Autorisaties* (pictogram afstandsbediening), met een sensor voor het laatste gebruik. De API geeft haar batterij **niet** door. Een druk
wordt meestal herkend doordat `lastActiveDate` oploopt; het Nuki-logboek bevat vaak een *knop* zonder id, waardoor hij niet
van de knop op de behuizing van het slot te onderscheiden is. De dienst `link_fob` koppelt een afstandsbediening aan een profiel (familie
enz.) alleen in Home Assistant. De blueprint *Afstandsbediening gebruikt* kan een scène of een aankomst starten.

**Werkt de integratie offline?** Nee: ze is afhankelijk van de Nuki Web API (`connectivity: cloud`).

## Problemen oplossen

| Symptoom | Waarschijnlijke oorzaak | Oplossing |
|---|---|---|
| „Token geweigerd” / authenticatiereparatie | token verlopen of ingetrokken | *Opnieuw configureren* of de authenticatie opnieuw starten met een nieuw token |
| Fout 403 | ontbrekende scope | voeg `smartlock.auth`, `smartlock.log` (en zo nodig `smartlock.action`) toe |
| Fout 429 | te veel aanvragen (≈ 100/min) | de integratie vertraagt vanzelf; vergroot de intervallen |
| Fout 402 / 426 | functie niet inbegrepen in het Nuki Web-abonnement | upgrade het account |
| Code ontbreekt op het Keypad | synchronisatie nog niet uitgevoerd | wacht 20 s, of gebruik de dienst `sync_lock` |
| Geen werkelijke aankomst | logboek nog niet gelezen, of opening zonder code | controleer de scope `smartlock.log`; de gebeurtenis komt van de eerste opening met de code van het verblijf |
| Lege kaart | geen netwerk naar unpkg / OpenStreetMap | de lijst met coördinaten en de links blijven zichtbaar |
| Reparatie „Codelimiet bijna bereikt” | 180 codes of meer op het slot (nieuwe codes geblokkeerd bij 190) | verwijder ongebruikte codes op het tabblad *Autorisaties* of in de Nuki-app |
| Reparatie „Kalender onbereikbaar” | onleesbare kalender of iCal-feed (codes blijven onaangeroerd) | knop **Herstellen** van de reparatie: kies een andere kalender of iCal-URL |
| „Niet beschikbaar”-entiteiten van een vroegere accommodatie | accommodatie of slot uit de configuratie verwijderd | herlaad de integratie: ze worden automatisch uit het register verwijderd |

Voeg voor een foutmelding de **diagnostiek** van de integratie toe (token, adres, namen en pincodes zijn gemaskeerd).

## Verwijderen

Verwijder de integratie in *Apparaten en diensten*, en daarna de map of de HACS-repository. De `NA-…`-codes die nog op het
slot staan, worden niet automatisch verwijderd: gebruik `cleanup_orphans` **voordat** je de integratie verwijdert, of verwijder ze in de
Nuki-app.

## Bekende beperkingen

- Nuki-webhooks: alleen met een **Nuki Advanced API**-integratie (scope `webhook.decentral`); anders periodieke polling.
  Wijzigingen in de Nuki-app komen pas door bij de dagelijkse synchronisatie.
- Opener: `openerAdvancedConfig` wordt niet geschreven (belonderdrukking, duren); stel ze in in de Nuki-app.
- Een Keypad-code wordt niet onmiddellijk bijgewerkt (asynchrone API, ≈ 16 s).
- De kaart gebruikt diensten van derden (Leaflet via unpkg, OpenStreetMap-tegels) aan de browserkant.
- Geen codes aanmaken voor sloten zonder Keypad; dagen/tijden zijn die van de Nuki API.
- Door een kalender gestuurde profielen volgen de huidige of de volgende afspraak (60 dagen vooruit). Zonder *Dezelfde code behouden* wordt de code tussen afspraken verwijderd.
- Bewaking: het **Keypad heeft geen percentage** in de Nuki API (alleen de vlag kritiek, geen schatting); de **Frigate-clip** wordt niet ondersteund (foto, anders camera); de nachtelijke vergrendeling gebeurt alleen bij een **gesloten deur** en ontgrendelt nooit; de melding „deur te lang open” heeft een deursensor nodig; foto's zijn **optioneel** en privé; verblijven van gasten bij verhuur worden niet vastgelegd.

## Status van de verificatie

- Geslaagd: 353 pure Python-tests (`pytest`: modules, API-client tegen een gesimuleerde server, tweetalige vertalingen, kaarten
  en blueprints), 124 tests met een **echte Home Assistant** (`tests_ha`, gesimuleerde Nuki-server en kalender: flows,
  herauthenticatie, meldingen en gebeurtenissen, WebSocket, codes tonen), `pyflakes`,
  `node --check` op de kaarten, geldigheid van JSON/YAML, privacycontrole.
- Gemeten regeldekking: 98 %, elke module boven 95 % (Silver-doel: **gehaald**, zelfevaluatie); strikte `mypy`: 0 fouten. `hassfest` en de HACS-validatie draaien in de CI.
- De automatische tests voeren echte acties op het slot (vergrendelen, ontgrendelen, een code aanmaken) **alleen in simulatie** uit. De integratie wordt niettemin gebruikt op een echte Smart Lock Pro.
- De kwaliteitsschaal (`quality_scale.yaml`) is een **zelfevaluatie**, geen certificering.

## Privacy en beveiliging

Het token wordt nooit gelogd of blootgesteld; het wordt alleen opgeslagen in de configuratie-invoer. Codes worden bewaard in de opslag van Home Assistant
(vastgelegd vóór de API-aanroep om ze na een stop te herstellen) en zijn alleen zichtbaar voor een beheerder (op aanvraag, via de oogknop / `reveal_code`: nooit in statussen, attributen, gebeurtenissen,
logboeken of diagnostiek). De diagnostiek maskeert het token,
adressen, coördinaten, labels en personen. Zie [SECURITY.md](SECURITY.md).

## Ontwikkeling

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt pyflakes
pytest -q
pyflakes custom_components tests

# Volledige Home Assistant-testbank (installatiewizard, opstarten, reparaties):
pip install -r requirements_test_ha.txt
python -m pytest tests_ha -q
```

Documentatie: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (Frans) · [docs/API_COVERAGE.en.md](docs/API_COVERAGE.en.md) ([FR](docs/API_COVERAGE.md)) ·
[docs/RESEARCH.md](docs/RESEARCH.md) (Frans) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CHANGELOG.md](CHANGELOG.md).

## In de media

Hartelijk dank aan de sites die Nuki Accès XA op 9 december 2026 hebben besproken! 🙏

- 🇩🇪 **SmarthomeAssistent** — [Nuki Accès XA | Keypad-Codes in Home Assistant automatisch](https://www.smarthomeassistent.de/nuki-acces-xa-home-assistant-keypad-codes/) (9 december 2026)
- 🇩🇪 **simon42** — [Nuki Keypad: Gästecodes in Home Assistant automatisch](https://www.simon42.com/nuki-keypad-codes-home-assistant-automatisch/) (9 december 2026)
- 🇮🇹 **SmartDomotica** — [Home Assistant, arriva Nuki Accès XA: codici Keypad automatici per gli ospiti](https://www.smartdomotica.it/news/nuki-acces-xa-codici-keypad-automatici-ospiti) (9 december 2026)
- 🇳🇱 **Slimme Woning** — [Nuki-keypad maakt voortaan zelf gastcodes voor gasten van je vakantiewoning](https://slimme-woning.nl/nuki-keypad-gastcodes/) (9 december 2026)
- 🇳🇱 **Tink** — [Nuki keypad gastcodes automatisch aanmaken](https://www.tink.nl/blog/nuki-keypad-gastcodes-home-assistant/) (9 december 2026)

## Licentie

[MIT](LICENSE) © Xavier Descamps (XAV59213). Productafbeeldingen © Nuki Home Solutions.
