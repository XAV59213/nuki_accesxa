[🇫🇷 Français](README.md) · [🇬🇧 English](README.en.md) · [🇩🇪 Deutsch](README.de.md) · **🇮🇹 Italiano** · [🇳🇱 Nederlands](README.nl.md)

![Nuki Accès XA — banner](docs/images/banner.jpg)

[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://hacs.xyz) [![Quality Scale autovalutazione](https://img.shields.io/badge/Quality%20Scale%20(autovalutazione)-48%20done%20%2F%200%20todo%20%2F%206%20exempt-blue)](custom_components/nuki_accesxa/quality_scale.yaml) [![Release](https://img.shields.io/github/v/release/XAV59213/nuki_accesxa?label=release)](https://github.com/XAV59213/nuki_accesxa/releases/latest) [![Downloads](https://img.shields.io/github/downloads/XAV59213/nuki_accesxa/total)](https://github.com/XAV59213/nuki_accesxa/releases) [![Hassfest](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/hassfest.yaml?branch=main&label=Hassfest&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/hassfest.yaml) [![HACS validation](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/validate.yaml?branch=main&label=HACS%20validation&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/validate.yaml) [![Tests](https://img.shields.io/github/actions/workflow/status/XAV59213/nuki_accesxa/tests.yaml?branch=main&label=Tests&logo=github)](https://github.com/XAV59213/nuki_accesxa/actions/workflows/tests.yaml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Version](https://img.shields.io/badge/VERSION-0.16.4-blue)](CHANGELOG.md) [![Home Assistant](https://img.shields.io/badge/HOME%20ASSISTANT-%3E%3D2026.8.0-41BDF5.svg)](https://www.home-assistant.io) [![Scopri la mia vetrina](docs/badges/vitrine-badge-40.svg)](https://xav59213.github.io/) [![Discuti su Forum Domotique](docs/badges/forum-domotique-badge-40.svg)](https://forumdomotique.com/forums/topic/4117-nuki-acc%C3%A8s-xa-le-keypad-enfin-g%C3%A9r%C3%A9-par-home-assistant/) [![GitHub Stars](https://img.shields.io/github/stars/XAV59213/nuki_accesxa?style=social)](https://github.com/XAV59213/nuki_accesxa/stargazers)

[![Discuti su Forum Domotique](docs/badges/forum-domotique-badge-40.svg)](https://forumdomotique.com/forums/topic/4117-nuki-acc%C3%A8s-xa-le-keypad-enfin-g%C3%A9r%C3%A9-par-home-assistant/)

[![Buy Me A Coffee](https://img.buymeacoffee.com/button-api/?text=xav59213&emoji=&slug=xav59213&button_colour=5F7FFF&font_colour=ffffff&font_family=Cookie&outline_colour=000000&coffee_colour=FFDD00)](https://www.buymeacoffee.com/xav59213)

<!-- ha-marketplace:exclude-start -->
## Tramite HACS (consigliato)

> [!NOTE]
> L'integrazione è disponibile nell'**elenco predefinito di HACS**. È un'integrazione della community: non fa parte delle integrazioni ufficiali di Home Assistant (Marketplace / core).

1. Apri **HACS** e cerca **Nuki Accès XA**.
2. **Scarica**, poi riavvia Home Assistant.
3. **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Nuki Accès XA**.

[![Apri il repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=XAV59213&repository=nuki_accesxa&category=integration)

[![Configura l'integrazione](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=nuki_accesxa)

**Installazione manuale**: copia `custom_components/nuki_accesxa` in `config/custom_components/`, poi riavvia.
<!-- ha-marketplace:exclude-end -->

# Nuki Accès XA

<img src="docs/images/logo.png" alt="Logo di Nuki Accès XA" height="72">

Integrazione per **Home Assistant** per gestire i **codici Keypad Nuki** di una **residenza principale** e di **alloggi in
affitto**, con una **Nuki Smart Lock Pro (5ª generazione)** e un **Keypad 2 NFC**, tramite l'API Nuki Web.

**Versione attuale:** 0.16.4 · Home Assistant **2026.8.0+** · licenza MIT

> Progetto indipendente, non affiliato a Nuki Home Solutions. « Nuki » è un marchio del suo proprietario.
> Usata su una Smart Lock Pro reale. I test automatici del repository restano in simulazione: vedi [Stato della verifica](#stato-della-verifica).

## Hardware compatibile

| Nuki Smart Lock Pro (5ª generazione) | Nuki Keypad 2 NFC |
|:---:|:---:|
| <img src="docs/images/smart-lock-pro.png" alt="Nuki Smart Lock Pro 5ª generazione" width="260"> | <img src="docs/images/keypad-2-nfc.png" alt="Nuki Keypad 2 NFC" width="260"> |
| [Pagina del prodotto](https://nuki.io/en/products/smart-lock-pro-5th-gen) | [Pagina del prodotto](https://nuki.io/en/products/keypad-2-nfc) |

*Immagini © Nuki Home Solutions.* La Smart Lock Pro ha il Wi-Fi integrato: per l'API Nuki Web non serve alcun Bridge.
Sono supportati anche gli altri dispositivi dell'account: Smart Lock 1/2/3/4/5, Smart Door e **Nuki Opener**
(citofono: Ring to Open, modalità continua, campanello, codici Keypad). Vengono creati ed eliminati solo i **codici Keypad**.

## Funzionalità

| Area | Cosa fa |
|---|---|
| Due tipi di alloggio | **Residenza principale** (famiglia, assistenti, amici, servizi: presenza, ultima apertura, piano di accesso) o **Affitto** (soggiorni + profili), scelto per ogni alloggio, modificabile in seguito senza entità orfane |
| Codici degli ospiti | Un codice Keypad di 6 cifre per soggiorno, creato qualche giorno prima, valido dall'arrivo alla partenza (con margini), eliminato dopo |
| Profili di accesso | Pulizia, medico, infermiere, custode, amici, famiglia, personalizzato: giorni, fasce orarie, date, calendario HA (con **codice fisso** tra gli eventi e **filtro sul titolo dell'evento**) |
| Famiglia | Un codice **per membro** (entità `person`), assegnato **solo localmente**, notifica mobile facoltativa |
| Sospensione | Attivare/sospendere/eliminare un profilo dalle opzioni, da un servizio, da un interruttore o dalla scheda |
| Passaggi | Chi è entrato e quando (profili); **arrivo effettivo** di un ospite alla prima apertura; cronologia locale |
| Indirizzo e mappa | Indirizzo + coordinate per alloggio (`zone.home` per impostazione predefinita), link Google Maps / Waze / Apple Maps, mappa Leaflet |
| Serratura | Stato, porta (sensore abbinato), batteria, Keypad, telecomandi, modalità, connessione, firmware, registro attività; entità `lock` **facoltativa** |
| API Nuki Web | Copertura completa tramite servizi: vedi [docs/API_COVERAGE.en.md](docs/API_COVERAGE.en.md) |
| Tutte le autorizzazioni | Account dell'app, codici Keypad, **impronte digitali** (come proprietà di un codice Keypad), **telecomandi (Fob)** e tag NFC, utenti dell'account Nuki Web, elencati **in sola lettura** per impostazione predefinita (scheda *Autorizzazioni* della card) |
| Français / English / Deutsch / Italiano / Nederlands | Interfaccia, card e notifiche in **cinque lingue** (lingua di Home Assistant), blueprint bilingui francese / inglese e in tedesco, italiano e olandese; documentazione: [README.en.md](README.en.md) (inglese) · [README.md](README.md) (francese) |
| Card Lovelace | Cinque card con editor visivo: principale (scheda *Autorizzazioni*), calendario, mappa geografica, cronologia dei passaggi, panoramica (pagina Stato) |
| Pulizia tra i soggiorni | Il codice del profilo di pulizia viene programmato automaticamente **dalla partenza (+ ritardo) all'arrivo successivo**, con un orario di fine massimo, una durata massima e il caso « nessun soggiorno successivo » |
| Nuki Opener | Stati (online, Ring to Open, modalità continua), **campanello** (con soppressione della suoneria) dal registro, azioni RTO / modalità continua / serratura elettrica **dietro un'opzione**, codici Keypad dei profili sull'Opener |
| Tempo reale (opzione) | Ricevitore di **webhook Nuki** firmati (Nabu Casa o URL esterno), polling più distanziato finché arrivano; richiede un'integrazione **Nuki Advanced API** — vedi [Tempo reale](#tempo-reale-webhook-nuki) |
| Blueprint | Batteria scarica, messaggio di benvenuto (e **addetto alle pulizie** tra due soggiorni), promemoria di fine accesso, tentativi Keypad rifiutati, nuova autorizzazione fuori dall'integrazione, porta lasciata aperta, porta aperta con serratura bloccata, telecomando usato, **campanello dell'Opener** |
| Sorveglianza della casa | **Foto a ogni ingresso** (qualsiasi telecamera, Frigate facoltativo, archiviazione privata), **sicurezza notturna**, **report settimanale**, **previsione della batteria** (residenza principale) — vedi [Sorveglianza della residenza principale](#sorveglianza-della-residenza-principale) |
| Assist | Un sensore « Riepilogo (Assist) » con una frase pronta da leggere a voce |
| Sicurezza | Token mai registrato nei log, nessun nome di persona inviato a Nuki, diagnostica mascherata, PIN leggibile solo da un amministratore |

## Requisiti

- Un account **Nuki Web** e un **token API** (web.nuki.io → API → Token API). Ambiti: `smartlock`, `smartlock.auth`,
  `smartlock.log`. **`smartlock.action`** solo se attivi l'entità `lock` o il servizio `lock_action`.
- Una Smart Lock Pro 5 (o una serratura compatibile) con un **Keypad 2 NFC** abbinato.
- Per un affitto: un **calendario di Home Assistant** (Airbnb, Booking, Google Calendar, CalDAV…) o un URL iCal.

## Configurazione

1. Incolla il token. L'integrazione elenca le tue serrature.
2. **Tipo di alloggio**: *Residenza principale* o *Affitto*. Dagli un nome, scegli la o le serrature, poi (affitto) il
   calendario di origine. Indirizzo e posizione sono facoltativi.
3. Aggiungi altri alloggi o profili di accesso, poi termina.

Il tipo si imposta **per alloggio**. Per tipi diversi a seconda della serratura (per esempio la porta di casa come
residenza principale e la porta della casa vacanze come affitto), crea **un alloggio per serratura**.

### Più alloggi su una stessa serratura

È **supportato**: ogni alloggio mantiene i propri soggiorni, profili e codici (nomi `NA-…` distinti), e il limite di
190 codici vale per l'intera serratura. Due regole semplici:

- **non dichiarare mai lo stesso calendario** in due alloggi della stessa serratura (il soggiorno riceverebbe due codici);
- per una casa abitata tutto l'anno basta un solo alloggio: non aggiungere un alloggio « di prova » sulla stessa porta.

Quando scegli una serratura già usata da un altro alloggio, il modulo **ti avvisa una volta**; invia di nuovo per confermare. Le entità
di un alloggio o di una serratura rimossi dalla configurazione vengono **rimosse automaticamente dal registro** al ricaricamento (niente più
entità orfane « non disponibile »).

### Calendario non raggiungibile: riparazione guidata

Se la fonte delle prenotazioni di un alloggio smette di rispondere, nessun codice viene toccato e compare una **riparazione**
(*Impostazioni → Sistema → Riparazioni*). Il pulsante **Correggi** apre una procedura guidata in cui puoi scegliere un altro calendario di Home Assistant o
un altro URL iCal per quell'alloggio; poi l'integrazione si ricarica da sola.

### Collegare un calendario o un URL iCal (importazione guidata)

*Opzioni → Collega un calendario / URL iCal*: scegli un alloggio in affitto, poi il calendario di Home Assistant e/o l'URL iCal da
aggiungere. La fonte viene **letta una volta, in sola lettura**, prima di qualsiasi modifica; la procedura mostra poi un'**anteprima** (numero di
soggiorni, date e notti dei prossimi) e ti lascia *Collegare questa fonte* o cambiarla. Una fonte illeggibile o già collegata
viene rifiutata con un messaggio chiaro. L'anteprima **non** mostra mai il nome di un ospite né il titolo di un evento, e durante la procedura
non viene scritto nulla su Nuki.

### Lingue

**Lingue supportate: Français, English, Deutsch, Italiano, Nederlands.** La procedura di configurazione, le entità, gli stati, le riparazioni, le azioni, le card
Lovelace e le notifiche sono disponibili in queste cinque lingue; i blueprint esistono in versione bilingue francese / inglese e, in file separati, in tedesco, italiano e olandese. La lingua
segue quella di Home Assistant (le altre lingue ripiegano sull'inglese); le date delle card
seguono la tua regione e il formato 12 h / 24 h del tuo profilo. Le notifiche inviate dall'integrazione usano la lingua di Home Assistant;
ogni blueprint offre un campo *Lingua del messaggio* (francese per impostazione predefinita). La documentazione in inglese è
[README.en.md](README.en.md), quella in francese [README.md](README.md).

### Scegliere la fonte delle prenotazioni

Home Assistant sa leggere i calendari, quindi l'integrazione prende il calendario che preferisci:

- Airbnb, Booking, VRBO… esportano un link **iCal**: aggiungilo a Home Assistant con l'integrazione **Remote Calendar**, poi
  scegli l'entità `calendar.*` che crea.
- Google Calendar, CalDAV, Microsoft 365…: scegli direttamente l'entità `calendar.*`.
- Altrimenti, incolla un URL iCal nell'integrazione.

Gli eventi chiamati « Not available », « Blocked », « Indisponible » o « Bloqué » vengono ignorati (giorni bloccati, non soggiorni).

## Scenario 1 — Residenza principale

Vivi nell'alloggio, nessuna prenotazione: si usano solo i **profili**.

1. Aggiungi l'alloggio come *Residenza principale* (la posizione è `zone.home`).
2. Crea i profili (opzioni → *Aggiungi un profilo di accesso*):
   - **Pulizia**: martedì e venerdì, 09:00–12:00;
   - **Infermiere**: tutti i giorni, 07:00–08:00;
   - **Famiglia**: seleziona le entità `person` interessate, ognuna riceve il proprio codice.
3. Il codice è attivo solo nella sua fascia oraria. Un passaggio viene notificato e registrato nella cronologia.
4. In vacanza? Un interruttore *sospende* il profilo senza perdere il suo codice; torna con un clic.

## Scenario 2 — Affitto

1. Aggiungi l'alloggio come *Affitto* con il suo calendario, gli orari predefiniti di arrivo/partenza (16:00 / 10:00), i
   margini (30 min prima/dopo) e il numero di giorni prima dell'arrivo in cui creare il codice (2).
   Tra due soggiorni consecutivi i margini sono limitati: se si sovrappongono, l'intervallo tra partenza e arrivo viene diviso
   a metà, così il vecchio e il nuovo codice non sono mai validi contemporaneamente.
2. Inserisci l'**indirizzo** e le **coordinate** dell'alloggio per il messaggio di benvenuto.
3. Ogni soggiorno genera un codice; all'arrivo viene emesso l'evento `nuki_accesxa_arrival`, alla prima apertura con il codice
   `nuki_accesxa_guest_arrived` (arrivo effettivo), alla partenza `nuki_accesxa_departure`, e il codice viene eliminato.
4. Aggiungi un profilo **Pulizia** *guidato da un calendario*: è attivo solo durante gli eventi di quel calendario (per esempio
   la fascia di pulizia tra due soggiorni).

## Residenza principale: famiglia, assistenti, amici e servizi

Una **residenza principale** non ha soggiorni, ospiti né prenotazioni. Al loro posto l'integrazione mostra **chi è in casa**, **chi è passato** e **cosa è
previsto oggi** per i profili collegati a questa casa: **Famiglia**, **Assistenti** (medico, infermiere), **Amici**, **Servizi** (pulizia,
custode) e **Altro** (personalizzato). I due tipi sono chiaramente distinti:

| | 🏠 Residenza principale | 🧳 Affitto |
|---|---|---|
| Badge della card, modello del dispositivo | casa con cuore, verde, « Residenza principale » | valigia, arancione, « Affitto » |
| Entità dell'alloggio | Persone in casa, Qualcuno in casa, Ultima apertura di / Ultima apertura, una presenza per membro, Piano di accesso | Occupazione, Prossimo arrivo, Arrivo effettivo, Soggiorno in corso, Stato del soggiorno, Occupato, Prenotazioni |
| Card principale | gruppi (Famiglia, Assistenti, Amici, Servizi), visite previste oggi, accessi esistenti da collegare | soggiorno in corso o prossimo, codice del soggiorno |
| Calendario | **Piano di accesso** (mese e settimana) | **Soggiorni** a fasce |
| Notifiche facoltative | membro arriva / esce, passaggio fuori fascia, visita mancata | arrivi, partenze, pulizia |
| Blueprint | etichetta *Residenza principale* | etichetta *Affitto*; *Tutti i tipi* per gli altri |

![Residenza principale — dati dimostrativi](docs/images/maison-principale-light.png)

**Chi conta come « in casa ».** Un membro della famiglia collegato a un'entità `person` è in casa quando quell'entità è `home`. Per gli altri (infermiere,
pulizia, amici…) Nuki non segnala l'uscita: « sul posto » è una **stima** basata sull'ultimo passaggio con Keypad o impronta, limitata
dalla fine della fascia. Non compare mai un codice né un nome Nuki.

**Cosa segue la card.** È guidata dai profili **collegati alla casa selezionata**: i profili creati qui e gli accessi esistenti
che sono stati **adottati** (vedi *Accessi esistenti importati come profili*), non quelli di un'altra casa che condivide la serratura. Un gruppo vuoto è
nascosto; aggiungere, rimuovere o collegare un profilo aggiorna la card senza ricaricare. Ogni profilo mostra la sua presenza, l'ultimo passaggio,
le fasce di oggi, le visite della settimana, l'occhio del codice (amministratore, opzione attiva) e azioni rapide: sospendere / riprendere il codice, prolungare un
accesso di 1 o 7 giorni (`extend_profile_access`). Gli accessi esistenti non ancora collegati restano in un elenco richiudibile « da collegare ».

### Cambiare il tipo di un alloggio

*Impostazioni → Dispositivi e servizi → Nuki Accès XA → Configura → **Cambia il tipo di un alloggio (affitto ↔ residenza principale)***, scegli l'alloggio,
poi **Residenza principale** (o **Affitto**) e conferma. Quando si crea un alloggio, il tipo viene chiesto **per primo**, con una spiegazione di ogni
scelta.

Il **tipo attuale è preselezionato**: confermare senza cambiare non ha alcun effetto (un messaggio lo segnala). Nell'elenco dei dispositivi, « Residenza principale » /
« Affitto » compare solo sugli **alloggi**; l'account è « Account Nuki Web » e la serratura mostra il suo modello reale (es. « Smart Lock Pro (5th gen) »).

- Le entità specifiche del vecchio tipo vengono **rimosse dal registro** (niente orfani); quelle del nuovo tipo vengono create.
- Affitto → residenza principale: le prenotazioni non vengono più lette; i codici degli ospiti gestiti dall'integrazione vengono eliminati al ciclo successivo (la
  conferma lo segnala). Calendari e orari vengono conservati se torni ad *Affitto*.
- Residenza principale → affitto: i profili restano; poi imposta un calendario o un URL iCal.

Il campo **Membri della famiglia senza codice Keypad** (entità `person`) alimenta la presenza; **Avvisi della casa** attiva facoltativamente arrivo / uscita di un membro,
passaggio fuori fascia e visita mancata (tutto è **disattivato per impostazione predefinita**). Ogni profilo mantiene la propria opzione di notifica dei passaggi.

### Piano di accesso

Per una residenza principale la card calendario mostra il **Piano di accesso** al posto dei soggiorni: fasce ricorrenti dei profili collegati (colorate per
gruppo), **passaggi effettivi** dal registro, visite **mancate** (✗) e passaggi **fuori fascia** (⚠). Viste **Mese** e **Settimana**;
`mode: auto` (predefinito), `stays` o `plan`. L'entità `calendar` *Piano di accesso* espone le stesse fasce a Home Assistant. Nuki applica
le fasce lato server, quindi un passaggio fuori fascia è raro (es. un accesso adottato configurato male).

![Piano di accesso — dati dimostrativi](docs/images/planning-acces-light.png)

## Funzioni della residenza principale

Quattro funzioni complementari, riservate alle **residenze principali** (Opzioni → *Funzioni della residenza principale*: scegli la casa, poi la funzione). Si basano sull'
API Nuki Web e sulla presenza delle entità `person`; in stati, attributi, log, eventi, notifiche o diagnostica non compare mai un codice né un nome.

![Residenza principale: bambini, blocco automatico, codice temporaneo, vacanza — dati fittizi](docs/images/maison-fonctions-light.png)

### Rientro dei bambini

Scegli i **bambini** (entità `person`, già membri della famiglia) e l'**orario di rientro previsto per ogni giorno della settimana** (es. lun, mar, gio, ven 17:30,
mer 12:30) con una **tolleranza**. Un rientro viene riconosciuto dal **codice Keypad**, dall'**impronta**, dal **Fob** o dall'**app** del bambino (accesso collegato alla persona),
altrimenti dalla sua **presenza in arrivo** a casa; un passaggio al mattino non è un rientro. Ogni rientro emette l'evento `nuki_accesxa_child_home` e una notifica. Superati
l'orario previsto più la tolleranza senza rientro: evento `nuki_accesxa_child_late` e un avviso (una sola volta al giorno, mai in ritardo dopo un riavvio). Puoi scegliere un'entità che
**salta** il giorno (vacanze scolastiche, giorno libero, un calendario) o un'entità « giorno lavorativo »; i servizi di notifica sono configurabili (pulsanti
**Segna come rientrato** e **OK** nell'app mobile).
Entità: un `binary_sensor` *in casa oggi* e un `sensor` *ultimo rientro* per bambino. Il servizio `mark_child_home` dichiara un rientro a mano.

### Bloccare quando tutti sono usciti

Quando la presenza della famiglia scende a **zero** per il tempo scelto (5 min per impostazione predefinita) e la serratura è **sbloccata**, viene
**bloccata** (azione Nuki « lock », mai « unlock ») e vieni avvisato. Se il sensore indica la **porta aperta**, non viene bloccato nulla:
al suo posto parte un avviso « porta lasciata aperta » (con un pulsante **Blocca ora**). Opzione: non bloccare quando si stima che un **visitatore** (infermiere, addetto alle pulizie…)
sia dentro. Un **interruttore per casa** (*Blocco automatico quando tutti sono fuori*, disattivato per impostazione predefinita) attiva la funzione; una presenza sconosciuta non provoca mai
un blocco. L'integrazione **non sblocca mai** automaticamente; un Opener non è interessato.

### Codice temporaneo con un clic

Il servizio `create_temporary_code` (o il pulsante della card) crea un codice **`NA-TMP-…`** per **30 min, 1 h, 2 h, 4 h o 1 giorno**, con un'**etichetta** locale (Corriere, Artigiano, Visita…) che non viene mai
inviata a Nuki. Il **codice viene restituito solo a un utente amministratore** (risposta del servizio, quando la visualizzazione dei codici è attiva): la card lo mostra **una sola volta** in una finestra con **Copia** e **Condividi**, poi lo cancella
(2 min al massimo). Il codice viene **eliminato automaticamente** alla scadenza (+ 2 min), l'opzione **uso singolo** limita la fascia a 2 h ed elimina il codice al **primo passaggio rilevato** (vedi i limiti più sotto), e una
notifica ti informa del primo uso. Il blueprint *Suoneria del campanello* può offrire un pulsante **Crea un codice di 2 h** (notifica azionabile): il codice non è mai nella notifica, lo leggi nella card. Il
limite morbido di **190 codici Keypad** per serratura viene rispettato. Entità: un `sensor` *Codici temporanei* (conteggio).

**Mai « Attivo » senza un codice reale su Nuki (0.13.0).** Un codice mostra *Attivo* solo se la sua autorizzazione esiste davvero sulla serratura: la creazione viene **annullata con un
errore chiaro** se nessuna serratura è configurata o se l'autorizzazione non compare in tempo (avviso nel log, senza il codice); lo stato viene confrontato a ogni ciclo con le
autorizzazioni di Nuki (*In attesa* durante la sincronizzazione, altrimenti *Errore: non creato su Nuki*). Un codice fantasma genera una **riparazione**, una notifica (senza codice) e l'evento `missing`; la card propone
**Riprova** (azione `retry_temporary_code`) o **Elimina**.

![Codice temporaneo in errore: non creato su Nuki — dati demo](docs/images/code-temporaire-erreur-light.png)

![Codice temporaneo mostrato una volta — codice fittizio](docs/images/code-temporaire-light.png)

### Modalità vacanza

Un **interruttore per casa** (*Modalità vacanza*) o il servizio `set_vacation_mode` **sospende** (disattiva, non elimina mai) i codici dei profili non familiari e i codici Keypad **adottati**, tranne un **elenco da mantenere** (custode, vicino);
i codici della famiglia possono essere inclusi come opzione. Le date di inizio e fine sono facoltative: senza date è manuale. La card chiede una **conferma** con anteprima (`dry_run`), mostra un **badge** (card e panoramica) e alla fine
**ripristina esattamente lo stato precedente** (ciò che era già sospeso resta tale). Lo stato **sopravvive ai riavvii**. Gli accessi Nuki non adottati non vengono **mai toccati**; gli accessi adottati vengono modificati solo quando l'opzione
*Consenti … autorizzazioni esistenti* è attiva, e seguono la **protezione di 5 modifiche all'ora**: un insieme numeroso viene elaborato **a lotti** nell'arco di più ore (la card mostra il ritardo stimato), senza mai superare il limite in silenzio.

![Conferma della modalità vacanza con anteprima — dati fittizi](docs/images/mode-vacances-light.png)

**Limiti da conoscere.** Nuki **non ha codici monouso**: « uso singolo » = fascia breve + eliminazione al primo passaggio letto dal registro (al ritmo del polling, quasi in tempo reale con i webhook). La presenza di un visitatore è una **stima**. Gli orari di rientro sono **condivisi** dai bambini di una casa.

## Sorveglianza della residenza principale

Quattro funzioni di sorveglianza, riservate alle **residenze principali** (Opzioni → *Funzioni della residenza principale*: *Foto a ogni ingresso*, *Sicurezza notturna*,
*Report settimanale*, *Previsione della batteria*). Tutto è **disattivato per impostazione predefinita** (tranne la stima passiva della batteria). Nessun codice, nome di ospite o nome Nuki
compare in stati, attributi, log, eventi, notifiche o diagnostica: vengono usate solo le **etichette dei profili** (Famiglia, Infermiere…).

![Foto, sicurezza notturna, report settimanale e previsione della batteria — dati fittizi](docs/images/veille-photos-nuit-bilan-light.png)

### Foto a ogni ingresso

Per ogni casa, scegli **una telecamera** (qualsiasi entità `camera` di Home Assistant: Frigate, Reolink, ONVIF…; Frigate non è obbligatorio) e un **ritardo** (2 s per impostazione predefinita, così la persona è inquadrata).
A ogni **ingresso identificato** (codice o impronta di un profilo, membro della famiglia, codice temporaneo, accesso adottato o Fob collegato), l'integrazione scatta una foto, la salva in una **cartella privata** e:

- allega la foto alla **notifica** (app mobile: `data.image` + allegato); una notifica per ingresso (foto e avviso notturno vengono uniti);
- mostra una **miniatura** nella card *Cronologia* e nell'attività della card principale (solo amministratori);
- quando è presente l'integrazione **Frigate** e si sceglie *Fonte: Frigate*, usa la foto recente dell'entità `image` Frigate della telecamera (prima `person`),
  **altrimenti** ripiega su `camera.snapshot`. La **clip video di Frigate non è supportata** (solo foto).

Impostazioni: attivazione (**disattivata per impostazione predefinita**), telecamera, ritardo, **conservazione** (1, 3, 7, 14, 30, 60 o 90 giorni; 7 per impostazione predefinita), fonte, archiviazione, fotografare anche la famiglia, notifica con foto.
Gli ingressi di un accesso **sconosciuto** (nessun profilo, codice temporaneo o accesso adottato) vengono fotografati **solo di notte**. I soggiorni degli ospiti di un affitto non vengono registrati.

**Privacy delle foto.**

- Archiviazione **privata**: `<config>/nuki_accesxa_photos/` (mai `/config/www`, quindi mai servita senza autenticazione) oppure, facoltativamente, `<media>/nuki_accesxa_photos/` — in questo caso i
  file sono **visibili nel browser multimediale di Home Assistant** ai suoi utenti.
- I file hanno un nome con un **identificatore casuale a 80 bit**; l'indirizzo `/api/nuki_accesxa/photo/<id>` **richiede l'autenticazione a Home Assistant**, oppure un **link firmato** di breve durata
  (24 h nelle notifiche, 60 min nelle card, solo amministratori). Nessuna foto è raggiungibile a un indirizzo pubblico senza token.
- **Pulizia automatica** secondo il periodo di conservazione (controllo ogni 30 min: foto scadute e file orfani); servizio `delete_entry_photos` per cancellare tutto;
  le foto vengono **eliminate** quando l'integrazione viene rimossa. La diagnostica mostra solo **conteggi**.
- Ricordati di informare le persone interessate (cartelli, GDPR): sta a te.

### Sicurezza notturna

Un **interruttore per casa** (*Modalità notte*, **disattivato per impostazione predefinita**) e una **fascia notturna** (23:00 → 06:00 per impostazione predefinita, oltre la mezzanotte). All'**inizio della notte**, una volta per notte:

- serratura **sbloccata** e porta **chiusa** (o nessun sensore porta) → l'integrazione **blocca** (viene inviata solo l'azione *lock*); errore → avviso;
- porta **aperta** → avviso « porta aperta » (la serratura non viene toccata);
- **mai uno sblocco automatico**.

Durante la notte: avviso a **ogni ingresso** (chi, quando, foto se attiva); la **famiglia** è facoltativa e può essere **silenziata persona per persona**. Un avviso **critico**
(iOS: livello di interruzione *critical*; Android: canale `alarm_stream`) viene inviato quando la porta resta aperta più di **N minuti** (10 per impostazione predefinita), **una volta per apertura** — serve un **sensore porta** Nuki.
Evento `nuki_accesxa_night` (`entry`, `start_locked`, `start_door_open`, `start_lock_failed`, `door_open_critical`) e un blueprint 🏠 *Sicurezza notturna* (luce, sirena, telecamera, messaggio…).

### Report settimanale

Giorno e ora configurabili (**domenica 19:00** per impostazione predefinita, **disattivato per impostazione predefinita**); recupero nello stesso giorno se Home Assistant era spento. Il report copre gli ultimi 7 giorni: ingressi per **gruppo**
(famiglia, assistenti, amici, sconosciuti…) e per profilo, visite di assistenza **fatte / previste / mancate** (una fascia conta solo quando è terminata, +30 min di tolleranza), ingressi **fuori orario**, ingressi **notturni**, codici temporanei **creati**
e **usati**, stato della **batteria**. Viene inviato come notifica (e facoltativamente come **notifica persistente**), pubblicato tramite l'evento `nuki_accesxa_weekly_report`, riassunto dai sensori *Report settimanale* (data di invio, attributo `report`)
e *Ingressi (7 giorni)*, e mostrato nella card principale (anteprima + pulsante *Invia ora*). Servizio `send_weekly_report` (amministratore; `property_id` facoltativo) che restituisce il report. **Solo etichette dei profili e conteggi.**

### Previsione della batteria

L'integrazione conserva la cronologia della **percentuale di batteria della serratura** (fino a 120 giorni; nessuna lettura durante la ricarica) e stima con una **regressione lineare** (finestra regolabile da 30 a 90 giorni, 60 per impostazione predefinita)
quando raggiungerà la **soglia di sostituzione (15 %)**. Sensori (diagnostici) *Giorni di batteria rimanenti (stima)* e *Sostituzione della batteria (stima)* (data). Una **sostituzione della batteria** (un salto di almeno 10 punti) **azzera la tendenza**;
con **meno di 5 letture o meno di 3 giorni** di cronologia, o senza una diminuzione misurabile, lo stato è **sconosciuto** (attributo `reason`). Un **promemoria** N giorni prima (7 per impostazione predefinita, al massimo ogni 3 giorni, evento `nuki_accesxa_battery_forecast`) e una **riparazione**
di Home Assistant quando la batteria è critica. Le impostazioni provengono dalla prima residenza principale della serratura.

**Limite del Keypad.** L'API Nuki **non fornisce alcuna percentuale per il Keypad**, solo l'indicatore *critico*: non c'è quindi **alcuna stima per il Keypad**, solo l'avviso (notifica, riparazione, chip) quando diventa critico.

## Profili di accesso

| Tipo | Prefisso Nuki | Uso tipico |
|---|---|---|
| Pulizia | `NA-MEN-` | fasce settimanali |
| Medico | `NA-MED-` | visite occasionali |
| Infermiere | `NA-INF-` | tutti i giorni, fascia breve |
| Custode | `NA-GAR-` | accesso prolungato, sorveglianza |
| Amici | `NA-AMI-` | periodo stabilito |
| Famiglia | `NA-FAM-` | un codice per persona |
| Personalizzato | `NA-PER-` | tutto il resto |
| *(ospite)* | `NA-VOY-` | un soggiorno in affitto |

Il nome inviato a Nuki è `NA-<TIPO>-<8 caratteri esadecimali>`: **nessuna etichetta, nome o indirizzo esce mai da Home Assistant**.

- **Programmazione**: giorni della settimana, fascia oraria, date di inizio/fine facoltative, oppure eventi di un calendario HA
  (vedi [Profilo guidato da un calendario](#profilo-guidato-da-un-calendario-codice-fisso-per-vicini-un-pet-sitter-visitatori)).
- **Sospensione**: il codice viene disattivato su Nuki ma conservato; un profilo sospeso senza codice non viene creato.
- **Eliminazione**: il codice viene eliminato su Nuki. Una data rimossa provoca una ricostruzione (eliminazione poi ricreazione, stesso codice) perché l'
  API non può cancellare una data.
- **Cronologia**: ogni passaggio riuscito viene registrato localmente (gli ultimi 200) ed emette `nuki_accesxa_profile_access`.
- **Limite**: al massimo 190 codici Keypad (l'hardware ne accetta 200); oltre, le creazioni vengono rinviate e viene generata una
  riparazione.
- **Dispositivi**: per ogni alloggio, scegli quali serrature / Opener ricevono i codici dei profili (*Opzioni → Pulizia tra i soggiorni e
  dispositivi*). Per impostazione predefinita tutti i dispositivi dell'alloggio; i codici dei profili vengono rimossi dai dispositivi non selezionati.

### Profilo guidato da un calendario: codice fisso per vicini, un pet sitter, visitatori

*Opzioni → Aggiungi un profilo di accesso* (o *Modifica / sospendi un profilo*), campo **Programma da un calendario**: il profilo segue un calendario di Home Assistant
(calendario locale, Google Calendar, CalDAV, iCal remoto…). Il codice viene creato qualche giorno prima dell'evento in corso o successivo (« Crea il codice N giorni prima »,
2 per impostazione predefinita), è valido dall'inizio alla fine dell'evento (un evento di tutto il giorno copre le giornate intere), e poi, **per impostazione predefinita, viene eliminato**: ogni evento
riceve un **nuovo codice**. Due opzioni (entrambe richiedono un calendario):

| Opzione | Effetto |
|---|---|
| **Mantieni lo stesso codice tra gli eventi** (`keep_code`) | Senza eventi, il codice viene **disattivato su Nuki, mai eliminato**, e conservato in Home Assistant. All'evento successivo (entro la finestra di creazione) viene **riattivato con lo stesso codice** e con le date di quell'evento. Ideale per vicini o visitatori abituali. |
| **Filtro sul titolo dell'evento** (`title_filter`) | Solo gli eventi il cui **titolo contiene** questa parola o questo testo (maiuscole/minuscole ignorate) contano per questo profilo, così un calendario condiviso può servire più profili. Vuoto = tutti gli eventi. Il titolo resta in Home Assistant: non viene mai inviato a Nuki. |

- **Stato mostrato** (card, sensore *Accesso …*) per un codice fisso: **In attesa del prossimo evento** (nessun codice su Nuki, oppure l'evento è vicino ma non è iniziato), **Attivo** durante l'evento,
  **Sospeso tra gli eventi** (il codice esiste ma è disattivato). Il sensore espone anche `keep_code`, `title_filter` e la finestra.
- **Autorizzazione eliminata fuori dall'integrazione** (dall'app Nuki): viene ricreata **con lo stesso codice** all'evento successivo (mai tra due eventi).
  Se nel frattempo quel codice è stato preso da un'altra autorizzazione, o viene rifiutato da Nuki, viene generato un **nuovo codice** e registrato un avviso nel log (senza il codice).
- **Modalità vacanza**: il profilo viene sospeso come gli altri (a meno che non sia nell'elenco « mantieni attivo »). Alla fine della vacanza, **decide il calendario**:
  un codice fisso non viene mai riattivato fuori dai suoi eventi.
- **Calendario non raggiungibile**: un codice fisso non viene né disattivato né eliminato « per sicurezza »; l'ultima finestra nota viene mantenuta fino alla sua fine.
- **Limiti**: un codice conservato conta nei 200 codici del Keypad (soglia software 190). Il calendario viene letto con 60 giorni di anticipo; un evento (in corso o successivo) alla volta per profilo.
  Per **cambiare** un codice fisso (fuga di notizie, un vicino che se ne va), elimina il profilo e ricrealo: riceve un nuovo codice.

![Profili guidati da un calendario — dati fittizi](docs/images/code-fixe-calendrier-light.png)
*Card principale (dati fittizi): un profilo a codice fisso « sospeso tra gli eventi », un pet sitter attivo, visitatori previsti, un codice fisso in attesa del suo primo evento.*

## Accessi esistenti importati come profili

I tuoi codici, impronte, account dell'app, telecomandi e tag NFC **già creati su Nuki** (app o Nuki Web) compaiono come
profili « importati », senza nulla da riconfigurare:

- **Card principale**: sezione *Accessi esistenti (importati da Nuki)* sotto i visitatori, con il nome (amministratori;
  opzione *Mostra i nomi delle autorizzazioni*, attiva per impostazione predefinita), il tipo, le **impronte** di un codice Keypad (conteggio e nomi),
  la programmazione, lo stato (attivo, disattivato, programmato, scaduto) e l'ultimo passaggio.
- **Sensori**: un sensore *Accesso esistente \<etichetta\>* per codice Keypad, account dell'app o tag NFC (i telecomandi mantengono il loro
  sensore *Telecomando*); stato = stato dell'accesso, attributi = tipo, impronte, programmazione, ultimo passaggio, numero di passaggi
  tracciati, tipo di profilo adottato e persona. **Mai il codice.**
- **Cronologia**: ogni uso viene associato all'accesso (riga del registro Nuki con il suo `authId`, o `lastActiveDate` che avanza)
  ed è visibile nella card *Cronologia* agli amministratori.
- **Adotta** (amministratori): pulsante *Adotta* di un accesso, o servizio `adopt_authorization`; viene associato a un
  **tipo di profilo** (famiglia, pulizia, amici…) e/o a una **persona** di Home Assistant. L'adozione viene salvata solo in Home
  Assistant: su Nuki non viene rinominato, ricreato o inviato nulla. *Rilascia* rimuove l'adozione.
- **Sicurezza**: un accesso importato **non viene mai eliminato dalla rotazione** (lo sono solo i codici con prefisso `NA-`, e ogni accesso
  adottato è escluso da ogni piano di eliminazione). Attivare, disattivare o eliminare un accesso esistente resta soggetto all'
  opzione *Consenti … autorizzazioni esistenti* (disattivata per impostazione predefinita) e a una conferma.
- **Opzione**: *Mostra gli accessi Nuki esistenti come profili* (attiva per impostazione predefinita; card: `show_imported: false` per nascondere la sezione).

![Accessi esistenti importati — dati fittizi](docs/images/profils-importes-light.png)
*Sezione « Accessi esistenti » (dati fittizi): codici con impronte, tag, telecomando, account dell'app, adozione.*

![Adottare un accesso esistente — dati fittizi](docs/images/profils-importes-adopter.png)

## Pulizia tra i soggiorni

Per un **alloggio in affitto**, *Opzioni → Pulizia tra i soggiorni e dispositivi* collega un profilo (di solito *Pulizia*,
`NA-MEN-…`) alle prenotazioni:

| Impostazione | Effetto |
|---|---|
| Attiva | il profilo non segue più la sua programmazione settimanale: il suo codice è valido **tra due soggiorni** |
| Ritardo dopo la partenza | inizio della fascia = ora di partenza + ritardo (0 per impostazione predefinita) |
| Orario di fine massimo | interrompe la fascia (lo stesso giorno, o il giorno dopo se quell'ora è già passata) |
| Durata massima | 12 h per impostazione predefinita |
| Nessun soggiorno successivo | non fare nulla (predefinito) o aprire una fascia di durata fissa (4 h per impostazione predefinita) |

Stesse protezioni degli altri profili: codice a 6 cifre conservato, creato qualche giorno prima, limite di 190 codici, eliminazione dopo la
fascia. Le fasce compaiono **in verde** nella card calendario (🧹), i passaggi nella card cronologia (« Pulizia tra i soggiorni »). L'
evento `nuki_accesxa_code_created` contiene `turnover: true`: il blueprint **Messaggio di benvenuto**, impostato su *Pulizia tra i
soggiorni*, avvisa l'addetto alle pulizie (codice, indirizzo, fascia).

## Porta lasciata aperta

Per **ogni alloggio** (affitto *e* residenza principale), *Opzioni → Porta lasciata aperta* regola il monitoraggio della porta. Riusa lo stato della porta già letto dalla serratura
(accessorio *Nuki Door Sensor* o sensore integrato della Smart Lock Pro): nessuna chiamata Nuki in più.

| Impostazione | Effetto |
|---|---|
| Ritardo prima dell'avviso | per impostazione predefinita quello generale *Porta aperta*; il sensore binario **Porta lasciata aperta** si attiva dopo questo ritardo |
| Promemoria (intervallo, massimo) | un promemoria ogni N minuti fino al massimo scelto; 0 = nessun promemoria |
| Posticipa | durata di **Posticipa** (30 min per impostazione predefinita) |
| Avviso forte | ritardo più breve (mai più lungo di quello normale), promemoria due volte più frequenti, notifica **critica** |
| Notifiche | tramite i destinatari delle notifiche dell'alloggio (o il servizio generale); il testo non contiene né codice né nomi |

L'avviso è **più forte** quando è attiva la **modalità notte**, quando **tutti sono fuori** (residenza principale), in **modalità vacanza**, o quando un **affitto è libero** (nessun soggiorno e
nessuna pulizia in corso). **Conferma** ferma i promemoria finché la porta non viene chiusa; **Posticipa** li sospende. L'integrazione **non blocca mai** la porta da sola.
Entità: `binary_sensor` *Porta lasciata aperta*, `sensor` *Ultima apertura della porta*, `button` *Conferma* e *Posticipa*; evento `nuki_accesxa_door_left_open` (`type`: `alert`,
`escalation`, `reminder`); azione `acknowledge_door_open`. La sezione **Porta** delle card principale e panoramica mostra stato, durata, motivi e pulsanti. Blueprint: *Porta lasciata aperta*.

![Porta lasciata aperta — avviso forte (dati demo)](docs/images/porte-ouverte-light.png)

## Codice di pulizia automatico

Per un **affitto**, *Opzioni → Codice di pulizia per soggiorno* (disattivato per impostazione predefinita) crea, **dopo ogni partenza**, un codice Keypad chiamato **`NA-MSJ-…`** per l'addetto alle pulizie. È valido
da **partenza + scarto** (30 min per impostazione predefinita) a **arrivo successivo − margine** (60 min per impostazione predefinita), limitato alla durata massima (12 h per impostazione predefinita, 1–48 h); senza un soggiorno
successivo dura la **durata predefinita** (4 h), poi viene **eliminato**.

- Protezioni: limite morbido di **190 codici** per serratura, al massimo **5 scritture Nuki all'ora** (il resto attende il ciclo successivo), nessuna eliminazione di massa, e i codici di pulizia di un altro
  alloggio che condivide la serratura non vengono mai toccati. Si esclude a vicenda con il profilo *Pulizia tra i soggiorni* (uno per alloggio).
- Sincronizzato in **background** (come gli altri codici): l'avvio non lo aspetta mai.
- Mostrato nella **pianificazione degli accessi**, nel calendario e nella card panoramica (fascia, *attivo / imminente / saltato*). Entità: `binary_sensor` *Codice di pulizia attivo*,
  `sensor` *Prossima pulizia*. Azioni: `skip_cleaner_code` (saltare o ripristinare una fascia), `regenerate_cleaner_code` (nuovo codice). Evento `nuki_accesxa_cleaner_code`
  (`created`, `deleted`, `skipped`, `restored`, `regenerated`), **mai il codice**. Blueprint: *Codice di pulizia*.

![Codice di pulizia nel calendario — dati demo](docs/images/menage-code-light.png)

## Messaggio di benvenuto pronto

Per un **affitto**, *Opzioni → Messaggio di benvenuto* definisce un **modello** (francese per impostazione predefinita) con i segnaposto `{prenom}`/`{first_name}`, `{logement}`/`{property}`,
`{arrivee_date}`, `{arrivee_heure}`, `{depart_date}`, `{depart_heure}`, `{nuits}`, `{adresse}`, `{instructions}`, `{wifi}` e `{code}`. La sostituzione è **sicura** (niente Jinja).
Il pulsante **Prepara il messaggio di benvenuto** e l'azione `render_welcome_message` generano il testo per un soggiorno (il prossimo per impostazione predefinita): una risposta del servizio per
le automazioni, una notifica persistente per l'amministratore.

- Il **codice** viene incluso solo se un **amministratore** lo chiede esplicitamente (`include_code`) **e** l'opzione di visualizzazione dei codici è attiva. La notifica persistente, visibile a ogni
  utente di Home Assistant, **non** contiene mai il codice (`[codice non incluso]`).
- Il messaggio generato **non viene mai salvato, registrato nei log o messo in un attributo**; Wi-Fi e istruzioni sono mascherati nella diagnostica.
- **Nulla viene inviato all'ospite** automaticamente: copi o inoltri il messaggio tu stesso.

![Messaggio di benvenuto pronto — dati demo](docs/images/message-accueil-light.png)

## Nuki Opener

Un Opener (tipo 2) compare come le serrature, indicato con «(Opener)» nella configurazione.

- `binary_sensor` **Ring to Open** e **Modalità continua**; stato dettagliato (`online`, `ring_to_open_active`, `open`…). L'
  Opener è alimentato dal citofono: **nessuna batteria** (sensore vuoto).
- Registro: **campanello** (azione 224) con *soppressione della suoneria* (`openerLog.flagDoorbellSuppression`) e la fonte;
  evento `nuki_accesxa_ring` (dopo il primo ciclo), cronologia locale, blueprint *Campanello*.
- Azioni **disattivate per impostazione predefinita** (opzione *Consenti le azioni dell'Opener*): interruttori Ring to Open e Modalità continua, pulsante *Apri
  (serratura elettrica)*, servizio `opener_action`, pulsanti nella card (amministratori). L'entità `lock` e il
  servizio `lock_action` rifiutano un Opener (i codici delle azioni non significano la stessa cosa).
- Codici Keypad (tipo 13): un Keypad abbinato all'Opener riceve i codici dei profili come una serratura; un ospite che apre con
  il Keypad conta come **arrivo effettivo**.

## Tempo reale (webhook Nuki)

**Cosa è possibile.** Nuki offre i *webhook decentralizzati* (`/api/decentralWebhook`): a ogni cambio di stato, nuova voce di registro,
modifica di un'autorizzazione o della configurazione, Nuki invia un POST firmato (`X-Nuki-Signature-SHA256`, HMAC-SHA256 del corpo con
il segreto ricevuto alla registrazione).

**Cosa non è possibile con un semplice token.** La registrazione richiede l'ambito OAuth `webhook.decentral`, riservato alle
integrazioni **Nuki Advanced API** convalidate da Nuki (flusso OAuth2 *code*). Un token API creato in Nuki Web non lo ha:
Nuki risponde **401**. In quel caso l'integrazione mostra *Non autorizzato (Advanced API richiesta)*, apre una riparazione e
**continua con il polling** — nient'altro cambia.

Quando l'opzione è attiva (*Opzioni → Impostazioni generali*, disattivata per impostazione predefinita):

1. viene creato un webhook di Home Assistant (id casuale, solo POST);
2. il suo indirizzo pubblico è un **cloudhook Nabu Casa** se è attivo un abbonamento, altrimenti l'URL **HTTPS
   esterno** di Home Assistant;
3. l'integrazione prova a registrarlo su Nuki (`DEVICE_STATUS`, `DEVICE_CONFIG`, `DEVICE_LOGS`, `DEVICE_AUTHS`);
4. ogni messaggio viene **verificato** prima di qualsiasi elaborazione (altrimenti 401): un `DEVICE_STATUS` aggiorna lo stato senza
   chiamata API, gli altri provocano una rilettura mirata;
5. finché arrivano messaggi (o meno di 26 h dopo la registrazione), il polling in background passa a 30 min; non viene
   **mai rimosso** (Nuki inoltra le modifiche fatte nell'app solo alla sincronizzazione giornaliera).

*Modalità manuale*: se hai registrato il webhook tu stesso (strumento OAuth di un'integrazione Advanced API), incolla il segreto nelle
opzioni: l'integrazione si limita a ricevere e verificare. Il webhook viene rimosso quando l'opzione viene disattivata o l'
integrazione eliminata. Il sensore diagnostico **Webhook Nuki** mostra lo stato, l'ultimo messaggio, i conteggi ricevuti/rifiutati
— mai l'URL o il segreto.

## Famiglia e mappa

Un profilo **Famiglia** si applica alle entità `person`: **ogni membro ha il proprio codice**, assegnato e mostrato **localmente**.
Se attivi la notifica, il membro riceve un messaggio sul telefono (`notify.mobile_app_*`) a ogni passaggio.

La **mappa** (Leaflet + OpenStreetMap, inclusa nell'integrazione, nessun CDN, caricata su richiesta) mostra gli alloggi e la
posizione dei membri collegati. Offline, restano disponibili l'elenco delle coordinate e i link.
La sezione mappa della card principale è richiudibile; la card dedicata ha il proprio editor visivo.

## Card Lovelace

Le card vengono registrate automaticamente (file serviti sotto `/nuki_accesxa_static/…`), senza risorse manuali da aggiungere.

```yaml
# Card principale: serratura, soggiorno, visitatori, mappa richiudibile, registro
type: custom:nuki-accesxa-card
property: ma_maison          # optional: property id
show_map: true
show_profiles: true
activity_count: 5
```

```yaml
# Calendario: soggiorni a fasce (affitto) o Piano di accesso (residenza principale)
type: custom:nuki-accesxa-calendar-card
mode: auto                    # auto | stays | plan
property: ma_maison           # primary home: which one to show (optional)
entities:
  - calendar.reservations_exemple   # rental: the property's calendar entity
show_profiles: true
show_occupancy: true
```

```yaml
# Mappa: alloggi e famiglia
type: custom:nuki-accesxa-map-card
properties: [ma_maison]       # empty = all
show_persons: true
show_links: true
zoom: 15
height: 280
```

```yaml
# Cronologia dei passaggi di un profilo (o di tutti)
type: custom:nuki-accesxa-history-card
property: ma_maison          # optional
profile: all                 # or a profile id
limit: 50
```

## Panoramica e pagina Stato

```yaml
# Tutti gli alloggi a colpo d'occhio + scheda Stato
type: custom:nuki-accesxa-overview-card
view: homes        # or status
days: 14           # 7- or 14-day timeline
show_locks: true
accent: "#03a9f4"  # optional
```

La scheda **Alloggi** riassume ogni alloggio: occupato o libero, prossimo arrivo e partenza, fasce di pulizia, una **cronologia di 7 o
14 giorni** (soggiorni, arrivi, partenze, pulizia), stato di serratura e porta, batteria e numero di codici Keypad rispetto al
limite. Nessun codice e nessun nome di ospite. La scheda **Stato** mostra l'ultima sincronizzazione e la sua cadenza, l'uso dell'API Nuki (al
minuto e all'ora, rifiuti 429), i codici rispetto al limite (avviso a 180, blocco morbido a 190, limite Nuki 200), lo stato dei webhook,
rotazioni in corso, errori e riparazioni in sospeso, con un pulsante **Sincronizza ora** (amministratori: chiama solo l'
azione `refresh`). Editor visivo, francese / inglese, temi chiaro e scuro.

![Panoramica — dati demo](docs/images/vue-ensemble-light.png)

![Pagina Stato — dati demo](docs/images/statut-light.png)

## Vedere (e gestire) tutte le autorizzazioni della serratura

Per impostazione predefinita l'integrazione **tocca** solo i codici `NA-…` che crea, ma **mostra** tutto ciò che l'API Nuki Web
espone per la serratura:

| Categoria | Fonte API | Dettagli visibili |
|---|---|---|
| Account dell'app (tipo 0) | `GET /smartlock/{id}/auth` | nome, attivo o no, accesso remoto, numero di usi, ultimo uso, giorni e orari |
| Codici Keypad (tipo 13) | stessa | nome, attivo, date e orari, ultimo uso; **il codice stesso non viene mai mostrato** |
| Impronte del Keypad 2 | proprietà `fingerprints` di un codice Keypad | conteggio e nomi (locali); vedi le FAQ |
| Telecomandi Fob (tipo 2) | stessa | nome, attivo, ultimo uso, azioni del Fob; **nessuna batteria** nell'API; abbinamento solo **sulla serratura** |
| Tag NFC (tipo 5) | stessa | nome, attivo, ultimo uso |
| Utenti dell'account Nuki Web | `GET /account/user` | nome (locale), e-mail **mascherata**, numero di accessi collegati |

La **scheda Autorizzazioni** della card principale (visibile agli amministratori) offre filtri (categoria, origine *Nuki Accès XA*
o *Esistente*, stato, ricerca per nome). I codici gestiti dall'integrazione (ospiti, profili) sono contrassegnati *Nuki Accès XA* e
non hanno azioni manuali. Per le autorizzazioni esistenti, le azioni *disattiva / attiva / elimina* compaiono solo se attivi,
in *Opzioni → Impostazioni generali*, **« Consenti di attivare, disattivare ed eliminare le autorizzazioni esistenti »**. Ogni azione
chiede poi una conferma (finestra di dialogo), si applica a **una sola** autorizzazione (mai in blocco), passa da `confirm_unmanaged`
ed è limitata a 5 modifiche all'ora per gli interruttori. Disattivare non cancella nulla; eliminare è definitivo.

### Mostrare un codice su richiesta (pulsante occhio)

I codici restano **mascherati (••••••) per impostazione predefinita**. Un **amministratore** può fare clic sull'occhio accanto a un codice (soggiorno in corso, accesso
esistente importato, scheda Autorizzazioni): l'azione `reveal_code` legge il codice **su Nuki in quel momento**, la card lo mostra
per **30 secondi** con un pulsante **Copia**, poi lo maschera di nuovo. L'azione rifiuta qualsiasi utente non amministratore (e qualsiasi chiamata
senza utente, come un'automazione: il codice resterebbe nelle tracce). Il codice **non** viene mai messo in uno stato, un attributo,
un evento, un log o la diagnostica (testato). L'opzione *Consenti la visualizzazione dei codici (amministratori)* (*Opzioni → Impostazioni
generali*) è **attiva per impostazione predefinita**; se disattivata, l'occhio è nascosto e le richieste vengono rifiutate.

![Codice mostrato per 30 s — dati demo](docs/images/profils-importes-code.png)

I nomi di account, impronte e codici esistenti restano **in Home Assistant** (opzione *Mostra i nomi delle autorizzazioni*);
non vengono mai inviati altrove, sono assenti dalla diagnostica, e il registro attività li attribuisce all'
autorizzazione interessata (`actor_name`, vuoto per un non amministratore).

## Entità

| Entità | Dove | Ruolo |
|---|---|---|
| `calendar` Prenotazioni | alloggio **in affitto** | soggiorni (e fasce dei profili) |
| `sensor` Occupazione, Prossimo arrivo, Arrivo effettivo, Soggiorno in corso | alloggio **in affitto** | stato dell'affitto |
| `sensor` Stato del soggiorno | alloggio **in affitto** | `no_reservation`, `awaiting_checkin`, `checked_in`, `checked_out`; attributo `source` (`automatic`, `door_code`, `early_checkout`), senza nome né e-mail |
| `calendar` Piano di accesso | **residenza principale** | fasce ricorrenti dei profili collegati (mai soggiorni) |
| `sensor` Persone in casa; `binary_sensor` Qualcuno in casa, una presenza per membro | **residenza principale** | numero ed elenco delle persone in casa (entità `person`) |
| `sensor` Ultima apertura di, Ultima apertura | **residenza principale** | profilo o persona (mai un codice) e ora dell'ultimo passaggio |
| `binary_sensor` Occupato | alloggio | secondo l'opzione *modalità di occupazione*: dopo l'**arrivo effettivo** (predefinito) o durante la finestra del calendario |
| `sensor` Accesso *\<profilo\>* | profilo | `active`, `pending`, `scheduled`, `suspended`, `expired` |
| `switch` *\<profilo\>* | profilo | attivare / sospendere |
| `switch` Blocco automatico quando tutti sono fuori; `switch` Modalità vacanza | **residenza principale** | una coppia per casa (vedi *Funzioni della residenza principale*) |
| `binary_sensor` *\<bambino\>* in casa oggi; `sensor` Ultimo rientro di *\<bambino\>*; `sensor` Codici temporanei | **residenza principale** | rientro dei bambini e numero di codici temporanei attivi (mai un codice) |
| `sensor` Codici Keypad | alloggio / serratura | numero di codici usati (limite 200, o 100 su Smart Lock 1.0 / 2.0 e Opener) |
| `sensor` Autorizzazioni (totale); Account app, Codici Keypad (tutti), Impronte digitali, Fob, Tag NFC | serratura | conteggio per categoria; l'attributo `items` elenca ogni autorizzazione (tipo, origine, stato, ultimo uso, programmazione, numero di impronte) — **mai il codice** |
| `sensor` Accesso esistente *\<etichetta\>* | serratura | **profilo importato**: un codice Keypad (con impronte), un account dell'app o un tag NFC già su Nuki; stato `active`, `disabled`, `scheduled`, `expired`; attributi: impronte, programmazione, ultimo passaggio, tipo di profilo / persona adottati — **mai il codice** |
| `sensor` Fob *\<etichetta\>* | serratura | ultimo uso di un Fob; attributi: attivato, numero di aperture, profilo collegato (collegamento locale) |
| `sensor` Riepilogo (Assist) | serratura | frase breve (« Serratura bloccata, porta chiusa, batteria 82 %… »), secondo la lingua di Home Assistant |
| `switch` *\<autorizzazione esistente\>* | serratura | **solo se** l'opzione *Consenti … autorizzazioni esistenti* è attiva (disattivata per impostazione predefinita): attivare / disattivare un account dell'app, un telecomando o un codice manuale |
| `sensor` Stato della serratura, Stato dettagliato della porta (diagnostica), Porta aperta alle, Batteria, Modalità, Connessione a Nuki Web, Ultima attività | serratura | stato attuale |
| `binary_sensor` Online, Batteria critica, Batteria del Keypad critica, Batteria del sensore porta critica, In carica, Porta, Porta aperta con serratura bloccata | serratura | avvisi |
| `sensor` Firmware, Hardware, Configurazione, Autorizzazioni, Account Nuki Web | serratura / account | diagnostica |
| `lock` Serratura | serratura | **facoltativa** (opzione *entità lock*, disattivata per impostazione predefinita), richiede `smartlock.action`; mai per un Opener |
| `binary_sensor` Ring to Open, Modalità continua | Opener | stato dell'Opener |
| `switch` Ring to Open, Modalità continua; `button` Apri (serratura elettrica) | Opener | **solo se** l'opzione *Azioni dell'Opener* è attiva |
| `binary_sensor` Porta lasciata aperta; `sensor` Ultima apertura della porta; `button` Conferma / Posticipa | alloggio (**entrambi i tipi**) | monitoraggio della porta (vedi *Porta lasciata aperta*) |
| `binary_sensor` Codice di pulizia attivo; `sensor` Prossima pulizia; `button` Prepara il messaggio di benvenuto | alloggio **in affitto** | codice di pulizia automatico e messaggio di benvenuto (opzioni disattivate per impostazione predefinita) |
| `sensor` Webhook Nuki | account | diagnostica: `disabled`, `not_authorized`, `no_url`, `registered`, `active`, `manual`, `error`; ultimo messaggio, contatori |
| `switch` Modalità notte | **residenza principale** | attiva la sicurezza notturna (disattivata per impostazione predefinita); attributi: fascia, soglia di porta aperta, ultimo risultato |
| `sensor` Report settimanale; `sensor` Ingressi (7 giorni) | **residenza principale** | data dell'ultimo report (attributo `report`: conteggi ed etichette dei profili); numero di ingressi identificati |
| `sensor` Giorni di batteria rimanenti (stima); Sostituzione della batteria (stima) | serratura (diagnostica) | stima per regressione; sconosciuto finché la cronologia è troppo breve |

## Eventi

| Evento | Quando | Contenuto principale |
|---|---|---|
| `nuki_accesxa_arrival` | inizio di un soggiorno | alloggio, date, notti, `location` |
| `nuki_accesxa_departure` | fine di un soggiorno | uguale; dopo una partenza anticipata: `early_checkout: true` e `checked_out` |
| `nuki_accesxa_guest_arrived` | prima apertura con il codice di un soggiorno | `arrived`, date, `location` |
| `nuki_accesxa_profile_access` | passaggio di un profilo | tipo, etichetta, membro, ora, azione, `location` |
| `nuki_accesxa_code_created` | codice creato su Nuki | tipo, validità, `location`, `turnover` (pulizia tra i soggiorni) |
| `nuki_accesxa_activity` | voce del registro Nuki | tipo, azione, data, alloggi interessati |
| `nuki_accesxa_invalid_code` | tentativo Keypad rifiutato (codice, impronta o tag) | conteggio nella finestra, metodi, orari; **mai il codice inserito** |
| `nuki_accesxa_unmanaged_auth_created` | nuova autorizzazione fuori dall'integrazione | tipo, categoria; il nome solo se l'opzione di visualizzazione è attiva |
| `nuki_accesxa_door_left_open` | porta aperta più a lungo della soglia | durata, soglia, serratura; una volta per periodo di apertura |
| `nuki_accesxa_door_locked_open` | porta aperta mentre la serratura è bloccata | stato di porta e serratura |
| `nuki_accesxa_fob_used` | telecomando usato | id, ultimo uso, profilo collegato; il nome solo se l'opzione di visualizzazione è attiva |
| `nuki_accesxa_ring` | campanello rilevato da un Opener | dispositivo, ora, `suppressed` (suoneria silenziata), alloggi |
| `nuki_accesxa_family_presence` | un membro arriva / esce (residenza principale) | alloggio, persona, `arrived` / `left`, `someone_home`; nessun codice, nessun nome Nuki |
| `nuki_accesxa_child_home` / `nuki_accesxa_child_late` | un bambino è rientrato / non è ancora rientrato (residenza principale) | casa, persona, `method`, `late` o `expected`; nessun codice, nessun nome Nuki |
| `nuki_accesxa_auto_lock` | blocco automatico (residenza principale) | `result`: `locked`, `failed`, `door_open` o `visitor` |
| `nuki_accesxa_temp_code` | codice temporaneo (residenza principale) | `type`: `created`, `used`, `used_deleted`, `expired`, `deleted`; chiave locale, mai il codice |
| `nuki_accesxa_vacation` | modalità vacanza (residenza principale) | `type`: `started` o `ended` |
| `nuki_accesxa_household_alert` | visita mancata o passaggio fuori fascia (residenza principale) | `type`, alloggio, profilo, fascia; nessun codice, nessun nome Nuki |
| `nuki_accesxa_night` | sicurezza notturna (residenza principale) | `type`: `entry`, `start_locked`, `start_door_open`, `start_lock_failed`, `door_open_critical`; etichetta del profilo, ora, `photo` (booleano); nessun codice, nessun nome |
| `nuki_accesxa_cleaner_code` | codice di pulizia automatico (affitto) | `type`: `created`, `deleted`, `skipped`, `restored`, `regenerated`; chiave del soggiorno, mai il codice |
| `nuki_accesxa_weekly_report` | report settimanale inviato | alloggio, `report` (conteggi ed etichette dei profili) |
| `nuki_accesxa_battery_forecast` | promemoria anticipato della batteria | serratura (ultime 4 cifre), `pct`, `days`, `date` |

`location` contiene `address`, `latitude`, `longitude` e `links` (`google_maps`, `waze`, `apple_maps`). Gli eventi **non**
contengono mai il codice.

## Servizi

| Servizio | Ruolo |
|---|---|
| `refresh` / `sync_lock` | riavviare la sincronizzazione |
| `cleanup_orphans` | eliminare i codici ospite orfani |
| `get_code` / `regenerate_code` | leggere / rigenerare il codice di un soggiorno (amministratore) |
| `early_checkout` | partenza anticipata: termina subito il codice del soggiorno in corso, segna il soggiorno come concluso (evento di partenza), mai ricreato in seguito; anche come pulsante della scheda (amministratore) |
| `reveal_code` | leggere su richiesta il codice di un'autorizzazione Keypad (utente amministratore, opzione attiva) |
| `get_access_info` | codice, indirizzo e link per un messaggio di benvenuto (amministratore) |
| `create_profile` / `update_profile` / `delete_profile` | gestire i profili (`calendar_entity`, `keep_code`, `title_filter` per un codice guidato da un calendario) |
| `set_profile_enabled` | attivare o sospendere un profilo |
| `list_profiles` / `get_profile_history` | lettura locale |
| `create_temporary_code` / `delete_temporary_code` | codice temporaneo `NA-TMP-…` (durata, etichetta, uso singolo); il codice viene restituito solo a un amministratore (residenza principale) |
| `retry_temporary_code` | ricreare un codice temporaneo mancante su Nuki (stessa etichetta, durata rimanente, nuovo codice); amministratore |
| `acknowledge_door_open` | confermare o posticipare i promemoria di porta lasciata aperta |
| `skip_cleaner_code` / `regenerate_cleaner_code` | saltare o ripristinare una fascia di pulizia / rigenerare il suo codice (affitto) |
| `render_welcome_message` | generare il messaggio di benvenuto di un soggiorno (risposta del servizio; codice solo per un amministratore che lo chiede) |
| `set_vacation_mode` | avviare / terminare la modalità vacanza, con date, elenco da mantenere e `dry_run` (residenza principale, amministratore) |
| `mark_child_home` | dichiarare a mano il rientro di un bambino (residenza principale, amministratore) |
| `extend_profile_access` | prolungare di N giorni la data di fine di un profilo (residenza principale, amministratore) |
| `adopt_authorization` | collegare (o rilasciare) un accesso Nuki esistente a un tipo di profilo / una persona HA, **solo localmente** |
| `link_fob` | collegare (o scollegare) un telecomando a un profilo, **solo localmente** |
| `lock_action` | bloccare / sbloccare / aprire (**esplicito**, `smartlock.action`); rifiutato per un Opener |
| `opener_action` | Opener: `activate_rto`, `deactivate_rto`, `electric_strike`, `activate_cm`, `deactivate_cm` (opzione *Azioni dell'Opener*) |
| `get_activity_log` / `list_authorizations` | letture Nuki |
| `create_keypad_code` / `update_authorization` / `delete_authorization` | gestione diretta delle autorizzazioni |
| `set_lock_config` | impostazioni della serratura |
| `send_weekly_report` | inviare subito il report settimanale e restituirlo come risposta (residenza principale, amministratore) |
| `delete_entry_photos` | cancellare tutte le foto degli ingressi (una casa o tutte) |

I servizi che leggono o scrivono un codice sono **riservati agli amministratori**.

## Blueprint

Quindici blueprint di automazione sono forniti in [`blueprints/automation/nuki_accesxa/`](blueprints/automation/nuki_accesxa)
(HACS non installa i blueprint: importali dal loro indirizzo). Ogni nome porta un'etichetta: **🏠 Residenza principale**, **🧳 Affitto** o **🔑 Tutti i tipi**. I blueprint in questa cartella sono bilingui francese / inglese; ognuno ha un campo *Lingua del messaggio* (francese per impostazione predefinita).

**Versioni in italiano:** ogni blueprint esiste anche in italiano in [`blueprints/automation/nuki_accesxa/it/`](blueprints/automation/nuki_accesxa/it) (nome, descrizione, campi e testi nella lingua; il campo *Lingua del messaggio* è in italiano per impostazione predefinita e propone comunque francese, inglese, tedesco, italiano e olandese). La tabella qui sotto importa la versione italiana; la versione bilingue si trova nella cartella superiore.

| Blueprint | Ruolo | Importazione |
|---|---|---|
| Batteria scarica | avvisa quando la batteria della serratura o del Keypad è critica, poi ricorda ogni N giorni | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Flow_battery.yaml) |
| Messaggio di benvenuto | costruisce il messaggio (codice, indirizzo, link Google Maps / Waze / Apple Maps) quando il codice viene creato, all'arrivo o **tra due soggiorni per l'addetto alle pulizie**, e lo passa alla **tua** azione di invio | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Fwelcome_message.yaml) |
| Codice di pulizia per soggiorno | avvisa quando il codice di pulizia di un soggiorno viene creato, aggiornato, eliminato, saltato o rigenerato (**senza il codice**) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Fcleaner_code.yaml) |
| Promemoria di fine accesso | avvisa N giorni prima della data di fine di un profilo di accesso | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Fprofile_expiry_reminder.yaml) |
| Un membro della famiglia arriva o esce | notifica quando una persona arriva o esce, e quando non c'è più nessuno in casa | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Ffamily_presence.yaml) |
| Rientro dei bambini | notifica quando un bambino rientra e avviso « non ancora rientrato » (un bambino o tutti) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Fchild_return.yaml) |
| Blocco automatico all'uscita | avvisa quando la porta è stata bloccata, non ha potuto esserlo, è stata lasciata aperta, o si stima che un visitatore sia dentro | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Fauto_lock.yaml) |
| Visita mancata o passaggio fuori fascia | avvisa quando un medico, un infermiere, un addetto alle pulizie o un custode non è venuto, o un accesso viene usato fuori dalla sua fascia | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Fhousehold_alert.yaml) |
| Tentativi Keypad rifiutati | avvisa dopo N codici, impronte o tag rifiutati entro una finestra (soglia e durata regolabili) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Finvalid_code.yaml) |
| Nuova autorizzazione fuori dall'integrazione | avvisa quando un account, un codice o un tag viene creato dall'app Nuki | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Funmanaged_auth.yaml) |
| Porta lasciata aperta | avvisa quando la porta resta aperta più a lungo della soglia (5 min per impostazione predefinita, regolabile) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Fdoor_left_open.yaml) |
| Porta aperta con serratura bloccata | avvisa di uno stato insolito (porta forzata o sensore da ricalibrare) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Fdoor_locked_open.yaml) |
| Telecomando usato | avvia una scena, un arrivo o una notifica quando viene usato un Fob | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Ffob_used.yaml) |
| Campanello (Opener) | notifica, suoneria o telecamera quando suona il citofono (opzione: solo se la suoneria è silenziata; opzione: pulsante **Crea un codice di 2 h** sulla notifica, residenza principale) | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Fring.yaml) |
| Sicurezza notturna | reagisce a `nuki_accesxa_night`: luce, sirena, telecamera o messaggio all'inizio della notte, a ogni ingresso e quando la porta resta aperta | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FXAV59213%2Fnuki_accesxa%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fnuki_accesxa%2Fit%2Fnight_security.yaml) |

## Esempi di automazioni

Tutti i valori seguenti (indirizzo, coordinate, identificatori) sono **fittizi**.

### Messaggio di benvenuto all'inizio del soggiorno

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

### Un membro della famiglia è arrivato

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

### Indirizzo di prova (dati dimostrativi)

```yaml
# Esempio di posizione inserita nella configurazione di un alloggio — valori fittizi
address: "12 rue de l'Exemple, 00000 Ville-Exemple"
location:
  latitude: 48.0000
  longitude: 2.0000
```

## Schermate

*Dati dimostrativi, nessuna informazione reale.*

![Card — tema chiaro](docs/images/cards-light.png)

![Scheda Autorizzazioni — dati fittizi](docs/images/autorisations-light.png)
*Scheda Autorizzazioni (dati dimostrativi fittizi): account, codici, impronte, telecomandi, tag NFC, origine e stato.*

![Card — tema scuro](docs/images/cards-dark.png)

![Mappa degli alloggi](docs/images/map-card.png)

![Cronologia degli accessi — dati fittizi](docs/images/historique-light.png)
*Card cronologia dei passaggi (dati dimostrativi fittizi): data, visitatore, metodo (codice, impronta, telecomando o porta).*

![Sensore porta — dati fittizi](docs/images/porte-light.png)
*Card principale (dati dimostrativi fittizi): porta aperta da 8 min, avviso « aperta e bloccata ».*

![Nuki Opener — dati fittizi](docs/images/opener-light.png)
*Card principale di un Opener (dati fittizi): Ring to Open attivo, modalità continua, ultimo campanello (silenziato), pulsanti di azione
(opzione attiva), badge webhook « Tempo reale ».*

![Foto, notte, report, batteria — dati fittizi](docs/images/veille-photos-nuit-bilan-light.png)
*Card principale (dati fittizi): modalità notte, foto a ogni ingresso, ultimi ingressi con miniature, report settimanale e previsione della batteria.*

![Cronologia con foto — dati fittizi](docs/images/historique-photos-light.png)
*Card cronologia (dati fittizi): una miniatura per ogni ingresso fotografato (amministratori).*

![Sorveglianza — tema scuro, dati fittizi](docs/images/veille-photos-nuit-bilan-dark.png)
*La stessa card nel tema scuro (dati fittizi).*

![Pulizia tra i soggiorni — dati fittizi](docs/images/menage-calendrier-light.png)
*Card calendario (dati fittizi): soggiorni a fasce e fasce di pulizia tra due soggiorni in verde.*

## FAQ

**La mia serratura non è associata a nessuna casa: compare?** Sì. Ogni Smart Lock o Opener del tuo account Nuki viene creato automaticamente (dispositivo, stato, batteria, sensori, entità serratura/Opener secondo le opzioni) al prossimo aggiornamento; puoi associarla a una casa più tardi nelle opzioni, senza duplicati. Le entità delle autorizzazioni esistono solo per una serratura associata.

**Serve un Bridge?** Non per una Smart Lock Pro (Wi-Fi integrato). Serve per un modello più vecchio senza Wi-Fi.

**I miei codici esistenti vengono toccati?** No. Vengono gestiti solo i codici di tipo Keypad il cui nome inizia con `NA-` (prefisso
configurabile); gli altri vengono **mostrati** (scheda *Autorizzazioni*) ma mai modificati o eliminati, a meno che tu non attivi l'
opzione di gestione delle autorizzazioni esistenti e confermi ogni azione.

**Non vedo i miei account dell'app e le impronte.** Compaiono nella scheda *Autorizzazioni* della card e nei sensori *Account
app*, *Codici Keypad (tutti)*, *Impronte digitali*, *Fob* e *Tag NFC*. Se l'elenco è vuoto, verifica che il
token abbia l'ambito `smartlock.auth`; per gli utenti dell'account, l'ambito `account` (altrimenti l'elenco degli utenti resta vuoto,
senza errore).

**Cosa mostra l'API per le impronte?** Solo la proprietà `fingerprints` di un'autorizzazione *Codice Keypad* (13): un
oggetto `{id impronta: nome}`. Nell'API Nuki Web **non esiste una risorsa « impronta »**: nessun elenco separato, nessuna data di ultimo uso
né attivazione per impronta, nessuna aggiunta o eliminazione di una singola impronta (si fa nell'app Nuki). Per ogni codice
Keypad l'integrazione mostra quindi il **numero** di impronte (icona ✋) e i loro nomi (locali); disattivare il codice
disattiva anche le sue impronte. Nel registro attività, un'apertura con impronta viene riconosciuta grazie al campo `source` (2).

**Perché un account dell'app non ha un codice?** Solo i codici Keypad (tipo 13) hanno un `code`; comunque qui non viene mai mostrato.

**Pet sitter, vicini, sconosciuti: come si configura?** Crea un calendario di Home Assistant (per esempio un *Local Calendar* chiamato « Accesso casa ») e aggiungi un
evento per visita con un titolo semplice. Poi, in *Opzioni → Aggiungi un profilo di accesso*, crea un profilo per caso, tutti su quel calendario:
- **Pet sitter** (tipo *Custode*): filtro « animali », *Mantieni lo stesso codice* deselezionato. Ogni vacanza (« Cura animali ») riceve un **nuovo codice**, creato 2 giorni prima ed eliminato dopo.
- **Vicini** (tipo *Amici*): filtro « vicini », **Mantieni lo stesso codice tra gli eventi** selezionato. **Mantengono sempre lo stesso codice**, che funziona solo durante gli
  eventi « Vicini » (disattivato su Nuki il resto del tempo).
- **Sconosciuti** (tipo *Personalizzato*): filtro « visita », deselezionato: un **nuovo codice per ogni evento**. Per una visita in giornata basta l'azione `create_temporary_code` (da 5 minuti a 24 ore).
Durante una vacanza, la modalità vacanza può sospendere gli altri accessi mantenendo questi (l'elenco « mantieni attivo »). Funziona anche un **Keypad senza NFC**: l'integrazione crea solo
codici Keypad (tipo 13), disponibili su Keypad, Keypad 2 e Keypad 2 NFC; solo le impronte sono riservate al Keypad 2.

**Quanti codici?** Su una Smart Lock 3.0, di 4ª o 5ª generazione, il Keypad accetta 200 codici; l'integrazione si ferma a **190**
per mantenere un margine (avviso a 180). Su Smart Lock 1.0 / 2.0 e sull'Opener il limite Nuki è di **100** codici: stop a **95**,
avviso a 90. Il limite viene scelto serratura per serratura in base al tipo di dispositivo indicato da Nuki
([fonte: guida Nuki, tabella “Maximum number of users”](https://help.nuki.io/hc/en-001/articles/5543038254353)).

**E se Airbnb o Booking restituiscono un calendario vuoto?** Un codice ospite viene eliminato solo se la sua prenotazione manca per
**3 sincronizzazioni riuscite di fila** (regolabile da 1 a 10 in *Configura → Impostazioni*). Un soggiorno **in corso o che inizia
entro 24 h** non viene mai eliminato per questo solo motivo: compare una riparazione “Prenotazione scomparsa dal calendario durante un soggiorno” e
il codice scade da solo alla data prevista. Se Nuki accetta un'eliminazione senza applicarla, l'integrazione lo verifica al ciclo
successivo, riprova con un intervallo crescente (15 min, 30 min… fino a 24 h) e apre una riparazione dopo 3 tentativi falliti.

**Perché il codice non compare subito?** L'API Nuki è asincrona: un codice creato diventa visibile circa 15-20 s
dopo. L'integrazione attende ed evita i duplicati.

**Il nome di un visitatore viene inviato a Nuki?** No. Nuki vede solo `NA-MEN-1a2b3c4d`. Etichette e persone restano in Home Assistant.

**Posso aprire la porta da Home Assistant?** Solo se attivi l'entità `lock` (o il servizio `lock_action`) con un
token che ha l'ambito `smartlock.action`. È disattivata per impostazione predefinita.

**Dove leggo un PIN?** Con il pulsante occhio delle card (30 s, copiabile), oppure con `reveal_code` / `get_code` / `get_access_info`, riservati agli amministratori (opzione *Consenti la visualizzazione dei codici*).

**Come vengo avvisato di una serie di codici rifiutati?** L'evento `nuki_accesxa_invalid_code` viene emesso a ogni rifiuto
(codice, impronta o tag, **mai il codice inserito**). Una riparazione e una notifica compaiono quando la soglia viene superata
(3 rifiuti in 10 min per impostazione predefinita, regolabile nelle opzioni). Importa anche il blueprint *Tentativi Keypad rifiutati*.

**Cosa succede se qualcuno crea un accesso nell'app Nuki?** Al ciclo successivo viene emesso l'evento `nuki_accesxa_unmanaged_auth_created`,
compaiono una notifica persistente e una riparazione, e il blueprint *Nuova autorizzazione fuori dall'integrazione*
può avvisarti. L'integrazione non lo tocca. Il primo ciclo dopo l'installazione (o dopo l'aggiunta di una serratura)
non emette nulla: registra solo gli identificatori già presenti.

**Il sensore porta è supportato?** Sì, appena è abbinato (accessorio *Nuki Door Sensor* o sensore integrato nella
Smart Lock Pro 5: l'API non li distingue). Ottieni un `binary_sensor` porta, un sensore di stato dettagliato, l'ora di inizio
dell'apertura, un avviso « porta aperta da X min » (soglia nelle opzioni, 5 min per impostazione predefinita) e un avviso « porta aperta con serratura
bloccata ». Le impostazioni del blocco automatico si fanno con il servizio esistente `set_lock_config`. L'API Web non può attivare il sensore, impostare
la sua sensibilità o il ritardo « porta lasciata aperta ». Su un'installazione già esistente, il sensore porta era disattivato per
impostazione predefinita: riattivalo nel registro delle entità se serve.

**Posso abbinare un telecomando (Fob) da Home Assistant?** No: l'abbinamento si fa sulla serratura, nell'app Nuki. Una volta abbinato, il telecomando
compare nella scheda *Autorizzazioni* (icona telecomando), con un sensore di ultimo uso. L'API **non** espone la sua batteria. Una pressione
viene rilevata soprattutto perché `lastActiveDate` avanza; il registro Nuki riporta spesso un *pulsante* senza id, che non
permette di distinguerlo dal pulsante sul corpo della serratura. Il servizio `link_fob` associa un telecomando a un profilo (famiglia,
ecc.) solo in Home Assistant. Il blueprint *Telecomando usato* può avviare una scena o un arrivo.

**L'integrazione funziona offline?** No: dipende dall'API Nuki Web (`connectivity: cloud`).

## Risoluzione dei problemi

| Sintomo | Causa probabile | Soluzione |
|---|---|---|
| « Token rifiutato » / riparazione di autenticazione | token scaduto o revocato | *Riconfigura* o riavvia l'autenticazione con un nuovo token |
| Errore 403 | ambito mancante | aggiungi `smartlock.auth`, `smartlock.log` (e `smartlock.action` se serve) |
| Errore 429 | troppe richieste (≈ 100/min) | l'integrazione rallenta da sola; aumenta gli intervalli |
| Errore 402 / 426 | funzione non inclusa nel piano Nuki Web | aggiorna l'account |
| Codice mancante sul Keypad | la sincronizzazione non è ancora avvenuta | attendi 20 s, oppure usa il servizio `sync_lock` |
| Nessun arrivo effettivo | registro non ancora letto, o apertura senza codice | verifica l'ambito `smartlock.log`; l'evento deriva dalla prima apertura con il codice del soggiorno |
| Mappa vuota | nessuna rete verso OpenStreetMap (tile) | l'elenco delle coordinate e i link restano visualizzati |
| Riparazione « Limite di codici quasi raggiunto » | 180 codici o più sulla serratura (nuovi codici bloccati a 190) | elimina i codici inutilizzati nella scheda *Autorizzazioni* o nell'app Nuki |
| Riparazione « Calendario non raggiungibile » | calendario o feed iCal illeggibile (codici lasciati intatti) | pulsante **Correggi** della riparazione: scegli un altro calendario o URL iCal |
| Entità « non disponibile » di un vecchio alloggio | alloggio o serratura rimossi dalla configurazione | ricarica l'integrazione: vengono rimosse automaticamente dal registro |

Per una segnalazione di bug, allega la **diagnostica** dell'integrazione (token, indirizzo, nomi e PIN sono mascherati).

## Disinstallazione

Elimina l'integrazione in *Dispositivi e servizi*, poi la cartella o il repository HACS. I codici `NA-…` ancora presenti sulla
serratura non vengono eliminati automaticamente: usa `cleanup_orphans` **prima** di rimuovere l'integrazione, oppure eliminali nell'
app Nuki.

## Limiti noti

- Webhook Nuki: solo con un'integrazione **Nuki Advanced API** (ambito `webhook.decentral`); altrimenti polling periodico.
  Le modifiche fatte nell'app Nuki arrivano solo alla sincronizzazione giornaliera.
- Opener: `openerAdvancedConfig` non viene scritto (soppressione della suoneria, durate); impostale nell'app Nuki.
- Un codice Keypad non viene aggiornato all'istante (API asincrona, ≈ 16 s).
- La mappa usa un servizio di terze parti lato browser: le tile OpenStreetMap. La libreria Leaflet è inclusa nell'integrazione (nessun CDN).
- Nessuna creazione di codici per serrature senza Keypad; giorni/orari sono quelli dell'API Nuki.
- I profili guidati da un calendario seguono l'evento in corso o il successivo (60 giorni di anticipo). Senza *Mantieni lo stesso codice*, il codice viene eliminato tra gli eventi.
- Sorveglianza: il **Keypad non ha una percentuale** nell'API Nuki (solo indicatore critico, nessuna stima); la **clip di Frigate** non è supportata (foto, altrimenti telecamera); il blocco notturno avviene solo con la **porta chiusa** e non sblocca mai; l'avviso « porta aperta troppo a lungo » richiede un sensore porta; le foto sono **facoltative** e private; i soggiorni degli ospiti di un affitto non vengono registrati.

## Stato della verifica

- Superati: 353 test Python puri (`pytest`: moduli, client API contro un server simulato, traduzioni bilingui, card
  e blueprint), 124 test con un **Home Assistant reale** (`tests_ha`, server Nuki e calendario simulati: procedure,
  riautenticazione, notifiche ed eventi, WebSocket, visualizzazione dei codici), `pyflakes`,
  `node --check` sulle card, validità JSON/YAML, controllo della privacy.
- Copertura delle righe misurata: 98 %, ogni modulo oltre il 95 % (obiettivo Silver: **raggiunto**, autovalutazione); `mypy` strict: 0 errori. `hassfest` e la convalida HACS girano nella CI.
- I test automatici eseguono azioni reali sulla serratura (bloccare, sbloccare, creare un codice) **solo in simulazione**. L'integrazione è comunque usata su una Smart Lock Pro reale.
- La scala di qualità (`quality_scale.yaml`) è un'**autovalutazione**, non una certificazione.

## Privacy e sicurezza

Il token non viene mai registrato né esposto; è salvato solo nella voce di configurazione. I codici sono conservati nell'archiviazione di Home Assistant
(memorizzati prima della chiamata API per recuperarli dopo un arresto), visibili solo a un amministratore (su richiesta, tramite il pulsante occhio / `reveal_code`: mai in stati, attributi, eventi,
log o diagnostica). La diagnostica maschera il token,
gli indirizzi, le coordinate, le etichette e le persone. Vedi [SECURITY.md](SECURITY.md).

## Sviluppo

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt pyflakes
pytest -q
pyflakes custom_components tests

# Banco di prova Home Assistant completo (procedura di configurazione, avvio, riparazioni):
pip install -r requirements_test_ha.txt
python -m pytest tests_ha -q
```

Documentazione: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (francese) · [docs/API_COVERAGE.en.md](docs/API_COVERAGE.en.md) ([FR](docs/API_COVERAGE.md)) ·
[docs/RESEARCH.md](docs/RESEARCH.md) (francese) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CHANGELOG.md](CHANGELOG.md).

## Ne parlano

Un grande grazie ai siti che hanno presentato Nuki Accès XA il 9 dicembre 2026! 🙏

- 🇩🇪 **SmarthomeAssistent** — [Nuki Accès XA | Keypad-Codes in Home Assistant automatisch](https://www.smarthomeassistent.de/nuki-acces-xa-home-assistant-keypad-codes/) (9 dicembre 2026)
- 🇩🇪 **simon42** — [Nuki Keypad: Gästecodes in Home Assistant automatisch](https://www.simon42.com/nuki-keypad-codes-home-assistant-automatisch/) (9 dicembre 2026)
- 🇮🇹 **SmartDomotica** — [Home Assistant, arriva Nuki Accès XA: codici Keypad automatici per gli ospiti](https://www.smartdomotica.it/news/nuki-acces-xa-codici-keypad-automatici-ospiti) (9 dicembre 2026)
- 🇳🇱 **Slimme Woning** — [Nuki-keypad maakt voortaan zelf gastcodes voor gasten van je vakantiewoning](https://slimme-woning.nl/nuki-keypad-gastcodes/) (9 dicembre 2026)
- 🇳🇱 **Tink** — [Nuki keypad gastcodes automatisch aanmaken](https://www.tink.nl/blog/nuki-keypad-gastcodes-home-assistant/) (9 dicembre 2026)

## Licenza

[MIT](LICENSE) © Xavier Descamps (XAV59213). Immagini dei prodotti © Nuki Home Solutions. Libreria di terze parti inclusa: [Leaflet 1.9.4](https://leafletjs.com) © Volodymyr Agafonkin, licenza BSD 2-Clause ([custom_components/nuki_accesxa/frontend/leaflet/LICENSE](custom_components/nuki_accesxa/frontend/leaflet/LICENSE)).
