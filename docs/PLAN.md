# Farmbot: de vraagbaak voor de apotheek

**Projectplan, versie 0.1 (13 december 2026)**
Doel: binnen 2–3 weken een eerste werkende versie in één apotheek gebruiken.

---

## 1. Samenvatting

Farmbot wordt een interne website waar apothekersassistenten en apothekers snel praktische
receptproblemen oplossen. Elk probleem is een **module**, zoals nazendingen, kinderdosering of
overbrugging herhaalservice. Elke module:

- vraagt precies de invoer die nodig is (formulier, foto of lijst uploaden, of chat);
- raadpleegt de juiste bronnen (preferentielijst, groothandel, Kinderformularium, enzovoort);
- **rekent met vaste, controleerbare code** en laat de berekening zien;
- levert een **kopieerbare tekst** voor het apotheekinformatiesysteem (Sanday) of voor de
  voorschrijver.

Nieuwe ideeën worden nieuwe modules. Je groepeert modules in clusters (Levering, Dosering,
Herhaalservice, Vergoeding, …), zodat de site met het team mee kan groeien.

**Mijn oordeel:** sterk idee. Deze drie casussen hebben veel gemeen. Ze komen vaak voor, lopen
volgens een vast stappenplan, gebruiken meerdere bronnen en leveren een tekst op die je overtypt.
Juist daar levert software tijdwinst en minder fouten op. De grootste uitdagingen zijn niet
technisch. Het gaat om **toegang tot data** (groothandel, preferentielijsten) en om **veiligheid en
verantwoordelijkheid** bij doseringen. Daarom staan die zaken vooraan in dit plan.

---

## 2. Ontwerpprincipes

1. **Code rekent, de AI rekent niet.** Een taalmodel (Claude) leest foto's, begrijpt vrije tekst
   en legt uit. Elke dosis, hoeveelheid of datum komt uit vaste rekenregels die getest zijn. Zo
   geeft dezelfde invoer altijd hetzelfde antwoord.
2. **Altijd laten zien hoe het antwoord tot stand komt.** Bron, gebruikte waarden, tussenstappen
   en afronding staan erbij, zodat de apotheker de uitkomst in één oogopslag kan narekenen.
3. **De mens beslist.** Farmbot doet een voorstel. De assistent voert het in en de apotheker
   fiatteert, net als nu.
4. **Geen patiëntgegevens naar buiten.** De modules hebben geen naam, BSN of geboortedatum nodig.
   Leeftijd, gewicht en product volstaan. Bij een foto-upload worden patiëntkolommen eerst
   weggesneden of weggelakt (zie §7).
5. **Elke casus is een losse module.** Een module bestaat uit een beschrijving, invoervelden,
   bronnen, rekenlogica, een uitvoersjabloon en testgevallen. Een nieuwe module bouw je los van de
   rest en kan de rest niet breken.
6. **Regels staan in tabellen, niet in de code.** Doseertabellen, preferentieregels per
   verzekeraar en afrondingsregels staan in beheerbare tabellen. Een apotheker kan ze bijwerken
   zonder programmeur.
7. **Een eenvoudig scherm.** Per module één scherm, invoer bovenaan, antwoord met een
   kopieerknop eronder. Op de werkplek is weinig tijd.

---

## 3. Opbouw van de website

```
┌──────────────────────────────────────────────────────────────┐
│  Farmbot                     [ Zoek: "kind amoxicilline" ]   │
├──────────────────────────────────────────────────────────────┤
│  LEVERING            DOSERING             HERHAALSERVICE     │
│  ▸ Nazendingen       ▸ Kinderdosering     ▸ Overbrugging     │
│  ▸ (later) …         ▸ (later) …          ▸ (later) …        │
├──────────────────────────────────────────────────────────────┤
│  💬 Stel een vraag   │  💡 Idee voor een nieuwe module?       │
└──────────────────────────────────────────────────────────────┘
```

- **Startscherm:** tegels per cluster en een zoekbalk die naar de juiste module leidt.
- **Modulescherm:** invoer, resultaat met berekening en bron, en een knop "Kopieer naar Sanday".
- **Chat (de assistent):** een vraag in gewone taal. De chat stuurt door naar de juiste module en
  vult de invoer vooraf in. Zo blijft het rekenwerk in de geteste module.
- **Ideeënbus:** collega's dienen een nieuw probleem in (wat, hoe vaak, welke bronnen). Dat wordt
  de backlog voor nieuwe modules.
- **Beheer (alleen apotheker):** tabellen bijwerken (doseringen, preferentielijsten,
  verzekeraarsregels) en zien welke module hoe vaak wordt gebruikt.

---

## 4. De eerste drie modules

### 4.1 Nazendingen: alternatief bij een niet-leverbaar preferent middel

**Probleem:** een preferent product (bijvoorbeeld simvastatine 20 mg Sandoz) is niet leverbaar.
Een ander merk van dezelfde sterkte mag vaak niet van de verzekeraar. Je zoekt dus een
toegestaan alternatief.

**Invoer**
- Een foto of screenshot van de lijst met niet-binnengekomen recepten, óf een geplakte lijst.
  Claude leest daaruit per regel product, sterkte, hoeveelheid en verzekeraar.
- De gebruiker bevestigt of corrigeert de gelezen lijst voordat er iets wordt berekend.

**Bronnen**
| Bron | Waarvoor | Toegang |
|---|---|---|
| Preferentielijsten per verzekeraar | Welk merk is preferent, per stof en sterkte | Periodieke import (Excel/PDF) door beheerder |
| Groothandel (Mosadex) | Actuele leverbaarheid per artikel | Zie §6, start met export of plakken |
| Productgegevens (G-Standaard via Sanday-export) | Sterktes, deelbaarheid of breukstreep, toedieningsvorm, ZI/HPK | Export of beheertabel |
| Regels per verzekeraar bij niet-leverbaarheid | Wat mag je bij een tekort, en hoe declareer of documenteer je | Beheertabel, opgesteld door apotheker |
| Farmanco (KNMP) | Bekende tekorten en verwachte leverdatum | Ter info, link |

**Rekenlogica (beslisboom, per regel)**
1. Is hetzelfde preferente product leverbaar in een **andere verpakking of via een ander
   artikelnummer**?
2. Is het preferente merk leverbaar in **halve sterkte**? Dan twee keer zoveel stuks, met een
   nieuwe dosering (bijvoorbeeld 2× 10 mg).
3. Is het preferente merk leverbaar in **dubbele sterkte**, en mag die gedeeld worden
   (breukstreep, geen MGA/retard)? Dan halveren, met een nieuwe dosering en hoeveelheid.
   Waarschuwing bij oudere patiënten of slechte handfunctie.
4. Is er een **ander preferent of toegestaan** product van dezelfde stof?
5. Valt de situatie onder de **uitzonderingsregel van de verzekeraar** voor niet-leverbaarheid?
   Dan mag een niet-preferent merk, met de bijbehorende declaratie of documentatie.
6. Geen van de vorige stappen lukt: **overleg met de voorschrijver**. Farmbot stelt de tekst voor
   het verzoek op. Uitwijken naar een andere werkzame stof valt bewust buiten deze module.

**Uitvoer:** per regel het advies, de nieuwe hoeveelheid en dosering, de bron en de reden, plus
een kopieerbare etikettekst of notitie. De hele lijst is te exporteren als werklijst.

> De bestaande logica uit het project "Levertekorten / alternatieven binnen dezelfde stof"
> (Mosadex) kan hier grotendeels worden hergebruikt.

### 4.2 Kinderdosering

**Probleem:** recept voor een kind. Je moet snel en veilig de dosis per keer en het volume
uitrekenen, soms zonder bekend gewicht.

**Invoer:** product en sterkte (bijvoorbeeld amoxicilline suspensie 50 mg/ml), indicatie,
leeftijd, gewicht (optioneel) en voorgeschreven dosering (optioneel, voor controle).

**Bronnen**
- **Doseertabel** voor de 15–25 meest voorkomende eerstelijns kindermiddelen (antibiotica,
  paracetamol, ibuprofen, prednisolon/dexamethason, antihistaminica, macrogol, mebendazol, …).
  Een apotheker stelt die op en valideert hem aan de hand van het Kinderformularium. Elke regel
  krijgt een link naar de monografie en een datum van laatste controle.
- **Geschat gewicht op leeftijd** volgens dezelfde methode als het Kinderformularium (Nederlandse
  groeicurves, P50). Dit staat in een tabel en wordt altijd gemarkeerd als *geschat*.

**Rekenlogica:** mg/kg/dag × gewicht, dan begrenzen op de maximale (dag)dosis, verdelen over het
aantal giften, omrekenen naar ml en afronden op een afmeetbaar volume (afrondingsregel per
doseerspuit of maatbeker). Is er een voorgeschreven dosering, dan controleert Farmbot die tegen de
bandbreedte: binnen, onder of boven.

**Voorbeelduitvoer** (ter illustratie, niet gevalideerd):

```
Amoxicilline susp 50 mg/ml – indicatie: acute otitis media
Gewicht: 14 kg (GESCHAT o.b.v. leeftijd 3 jaar, P50)
Dosering: 40 mg/kg/dag in 3 giften (bron: Kinderformularium, gecontroleerd 01-12-2026)
Berekening: 40 × 14 = 560 mg/dag → 187 mg per gift → 3,7 ml per gift
Etiket: 3 maal daags 3,7 ml (= 185 mg)
```

**Belangrijk:** deze module heeft het hoogste veiligheids- en regelgevingsrisico (zie §7). Er
staan alleen middelen in die een apotheker in de tabel heeft gevalideerd. Bij een onbekend middel
verwijst Farmbot naar het Kinderformularium en rekent het zelf niets uit.

### 4.3 Overbrugging herhaalservice

**Probleem:** het gebruik verandert halverwege een herhaalperiode. Je wilt een overbrugging
aanvragen en het herhaalprofiel aanpassen, zodat alles weer tegelijk afloopt.

**Invoer:** middel, datum en hoeveelheid van de laatste levering, oude dosering, nieuwe dosering
met ingangsdatum, volgende geplande herhaaldatum en herhaalperiode.

**Rekenlogica en voorbeeld**
```
Metoprolol 50 mg – laatste levering 1 dec: 90 st, 1 dd 1
Per 1 jan: 2 dd 1. Volgende herhaling: 1 mrt.
Verbruikt 1 dec – 1 jan (31 d × 1)        = 31 st → nog 59 st
Nodig 1 jan – 1 mrt (59 d × 2)             = 118 st
Tekort tot volgende herhaling              = 59 st → overbrugging 60 st
Nieuw herhaalprofiel: 180 st per 90 dagen
```
Farmbot laat ook het alternatief zien: de herhaaldatum verschuiven in plaats van overbruggen.
Daarnaast maakt het een **kopieerbare receptaanvraag** voor de huisarts en een **checklist** voor
de wijziging in het herhaalprofiel in Sanday.

---

## 5. Techniek

| Onderdeel | Keuze | Waarom |
|---|---|---|
| Website | Next.js + TypeScript | Eén codebasis voor scherm en server; snel te bouwen en te onderhouden |
| Rekenmodules | Losse TypeScript-functies met unit tests per module | Voorspelbaar, testbaar, geen AI |
| AI | Claude API (vision voor foto's, chat met tools die de modules aanroepen) | Foto's lezen, vrije tekst begrijpen, doorverwijzen |
| Data | Database (Postgres, bijvoorbeeld Supabase, EU-regio) voor tabellen, ideeënbus en gebruikslog | Beheerbaar via een beheerscherm |
| Inloggen | Microsoft-account (Entra ID) van de Apothekersgroep | Alleen eigen medewerkers, geen apart wachtwoord |
| Hosting | EU-hosting (Vercel EU of Azure) | AVG |

**Module-anatomie** (zo voeg je later een idee toe):
```
modules/
  kinderdosering/
    module.json      ← naam, cluster, zoekwoorden, invoervelden, bronnen
    reken.ts         ← de rekenregels
    reken.test.ts    ← testgevallen, door apotheker goedgekeurd
    uitvoer.ts       ← sjabloon voor de kopieerbare tekst
```
Een nieuwe module is een nieuwe map. Na toevoegen verschijnt hij automatisch in het juiste cluster
en in de zoekfunctie.

**Kosten (indicatie):** hosting en database zijn bij dit gebruik gratis tot enkele tientjes per
maand. Claude API: een paar cent per foto of gesprek, naar verwachting enkele tientjes per maand
voor één apotheek.

---

## 6. Toegang tot de groothandel: aanpak in stappen

Geef inloggegevens **niet** in een chat. Zet ze later als geheime instelling op de server.

1. **Week 1–3 (MVP):** de assistent plakt of uploadt de beschikbaarheid (export, of een screenshot
   van de zoekresultaten). Claude leest die uit. Dat werkt meteen en is betrouwbaar.
2. **Parallel:** vraag Mosadex of er een **API, datafeed of dagelijkse export** van leverbaarheid
   is. Dat is de stabiele oplossing.
3. **Alleen als 2 niet lukt:** automatisch inloggen en opzoeken met een headless browser. Doe dat
   alleen na toestemming van Mosadex (gebruiksvoorwaarden), en houd er rekening mee dat het breekt
   zodra de site verandert.

Voor de preferentielijsten geldt hetzelfde: begin met een periodieke import door de beheerder. Kijk
daarnaast of Sanday of de G-Standaard de preferentie-informatie al bevat; dan is dat de beste bron.

---

## 7. Veiligheid, privacy en regelgeving

- **Privacy (AVG):** een nazendingenlijst bevat meestal patiëntnamen. In de upload kan de gebruiker
  eerst een kader trekken of kolommen weglakken; alleen productregels gaan naar de AI. Voor de
  Claude API sluiten we een verwerkersovereenkomst (DPA) af en kiezen we zero data retention waar
  dat kan. Het gebruikslog bevat geen patiëntgegevens.
- **Medisch hulpmiddel (MDR):** software die per patiënt een dosis berekent, valt mogelijk onder
  de MDR (regel 11). Voor eigen gebruik binnen een zorginstelling bestaat een in-house-uitzondering
  (art. 5 lid 5), met voorwaarden. **Actie:** laat vóór livegang van de kinderdosering toetsen
  (kwaliteitsfunctionaris, KNMP of jurist) of en hoe dit onder de uitzondering valt. De nazendingen-
  en overbruggingsmodules zijn logistiek en administratief en dragen dit risico veel minder.
- **Validatie:** elke rekenmodule krijgt testgevallen die een apotheker heeft nagerekend en
  goedgekeurd. Na elke wijziging draaien alle tests opnieuw.
- **Verantwoordelijkheid:** op elk resultaat staat "Voorstel – controle door apotheker vereist".
  De bestaande fiatteerstap in Sanday blijft ongewijzigd.
- **Actualiteit:** elke tabel heeft een datum van laatste controle. Is die ouder dan bijvoorbeeld
  drie maanden, dan toont Farmbot een waarschuwing.

---

## 8. Planning (3 weken)

| Week | Wat | Resultaat |
|---|---|---|
| **1** | Basis: website, inloggen, startscherm met clusters, module-structuur. **Overbrugging herhaalservice** (bijna puur rekenwerk). Doseertabel kinderdosering opstellen, door apotheker. | Overbrugging bruikbaar; skelet staat |
| **2** | **Kinderdosering** (eerste 10–15 middelen, getest). **Nazendingen**: upload, uitlezen, bevestigen, beslisboom met geïmporteerde preferentielijst en geplakte groothandelsdata. | Drie modules testbaar |
| **3** | Pilot in één apotheek met 2–4 gebruikers. Feedback verwerken, ideeënbus aan, chat-assistent die doorverwijst. Go/no-go met de apotheker. | In gebruik |
| Daarna | Groothandelskoppeling (indien beschikbaar), meer kindermiddelen, nieuwe modules uit de ideeënbus, uitrol naar andere apotheken | |

**Realistische verwachting:** na 3 weken zijn de drie modules in gebruik in een pilot, met
handmatige import van groothandel- en preferentiedata. Volledige automatische koppelingen komen
daarna.

---

## 9. Wat ik nodig heb

**Voorbeelden (geanonimiseerd)**
1. 2–3 screenshots of exports van een nazendingenlijst zoals jullie die nu zien.
2. Een screenshot of export van hoe leverbaarheid eruitziet op de groothandelssite.
3. De preferentielijsten van de verzekeraars die bij jullie het meest voorkomen (welke zijn dat?).
4. 3 uitgewerkte overbruggingscasussen zoals jullie ze nu doen, en welke velden het herhaalprofiel
   in Sanday heeft.

**Kennis en afspraken**
5. Jullie werkafspraken of werkinstructie bij niet-leverbaarheid: wat staan de verzekeraars toe en
   hoe declareren of documenteren jullie dat?
6. De top 15–25 kindermiddelen en indicaties die jullie het vaakst zien, en **welke apotheker de
   doseertabel valideert**.
7. Welke afronding gebruiken jullie bij drankjes (op 0,1 ml, 0,25 ml of 0,5 ml, of per
   doseerspuit)?

**Organisatie en IT**
8. Akkoord van de Apothekersgroep / IT voor hosting, inloggen met het Microsoft-account en het
   gebruik van de Claude API (verwerkersovereenkomst).
9. Contactpersoon bij Mosadex voor de vraag over een API of export.
10. Pilotapotheek en 2–4 pilotgebruikers.
11. Wie toetst de MDR-vraag voor de kinderdosering?

---

## 10. Ideeën voor latere modules (backlog)

| Cluster | Idee | Opmerking |
|---|---|---|
| Vergoeding | Machtiging of artsenverklaring nodig? Welke voorwaarden? | Logica bestaat deels al |
| Dosering | Dosisaanpassing bij verminderde nierfunctie | Bron: KNMP-richtlijnen; zelfde risicoklasse als kinderdosering |
| Dosering | Afbouwschema's (prednison, benzodiazepines, PPI) | Kopieerbaar schema voor etiket of patiënt |
| Toediening | Mag dit vermalen of door de sonde? | Opzoekhulp met bronvermelding |
| Levering | Hoeveelheid afronden op hele verpakkingen | Simpel, veel gebruikt |
| Communicatie | Standaardteksten voor de voorschrijver (receptaanvraag, wijzigingsverzoek) | Gedeeld door alle modules |
| Reizen | Medicijnverklaring of Schengenverklaring: wat is nodig? | Stappenplan |

---

## 11. Risico's

| Risico | Gevolg | Maatregel |
|---|---|---|
| Groothandelsdata niet automatisch beschikbaar | Handwerk blijft | MVP met plakken of upload; Mosadex parallel benaderen |
| Fout in doseertabel | Patiëntveiligheid | Alleen gevalideerde middelen, vier-ogen, testgevallen, controledatum |
| AI leest een foto verkeerd | Verkeerd advies | De gebruiker bevestigt de gelezen lijst altijd vóór de berekening |
| MDR-status onduidelijk | Kinderdosering kan niet live | Vroeg laten toetsen; overige modules gaan wel door |
| Patiëntgegevens in uploads | AVG-incident | Weglakken in de browser, DPA, geen opslag van uploads |
| Te veel tegelijk willen | Niets af in 3 weken | Strikt drie modules, rest naar de ideeënbus |
