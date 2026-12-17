# Farmbot: de vraagbaak voor de apotheek

**Projectplan, versie 0.2 (13 december 2026)**
_Wijzigingen 0.2: directe groothandelskoppeling, pilot door de projectapotheker, standpunt kinderdosering (§4.2, §6, §7, §8, §9, §11)._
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
- Een schermafbeelding van de lijst met niet-binnengekomen recepten (Sanday kan de lijst niet
  exporteren; bevestigd 16-12-2026). Claude leest daaruit per regel product, sterkte en hoeveelheid.
- Of: de gebruiker zoekt één product met leveringsproblemen op of toetst het in (naam, ZI- of
  KNMP-nummer).
- De gebruiker bevestigt of corrigeert de gelezen lijst voordat er iets wordt berekend.

**Bronnen**
| Bron | Waarvoor | Toegang |
|---|---|---|
| Preferentielijsten Menzis, VGZ, Zilveren Kruis | Welk merk is preferent, per stof en sterkte | Automatisch van de websites van de verzekeraars (`data/preferentie/`) |
| Groothandel (Mosadex) | Actuele leverbaarheid per artikel | Live, automatisch via de groothandelswebsite (zie §6) |
| Productgegevens (Z-index-uitdraai) | Werkzame stof, ATC, toedieningsweg, sterkte, PRK/ZI | Uitdraai, zoals voor de skill alternatieven binnen dezelfde stof. Halveerbaarheid controleert de apotheek zelf (besluit 16-12-2026) |
| Regels per verzekeraar bij niet-leverbaarheid | Wat mag je bij een tekort, en hoe declareer of documenteer je | Uitgezocht voor de drie verzekeraars (`data/preferentie/README.md`), vastgesteld door de apotheker |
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
   Dan mag een niet-preferent merk, met de bijbehorende declaratie of documentatie. Dat geldt voor
   Zilveren Kruis ("Logistieke Noodzaak", eventueel aangewezen vervanger) en VGZ (voorgaand
   preferent middel of goedkoopste uit de Z-index). **Bij Menzis wordt deze stap altijd
   overgeslagen**, ook als het middel op de Menzis-lijst leveringsproblemen staat.
6. Geen van de vorige stappen lukt: **overleg met de voorschrijver** over een andere werkzame
   stof (spoor 2, hieronder). Farmbot stelt de tekst voor het verzoek op.

**Twee sporen (besluit projectapotheker 17-12-2026)**

*Spoor 1: binnen dezelfde stof (vaste logica, gevalideerd met testgevallen).* Stap 1–5 hierboven.
Farmbot zoekt bij Mosadex alle artikelen van de stof, met leverbaarheid en KNMP/ZI-nummer, en
bepaalt per verzekeraar de preferentie. Volgorde: zo dicht mogelijk bij het huidige product
(zelfde product ander artikel/verpakking → andere sterkte → andere vorm die prettig is voor de
patiënt). Halveerbaarheid controleert de apotheek zelf.

*Spoor 2: andere werkzame stof (experimenteel, in schaduwmodus).* Pas als spoor 1 niets oplevert.
- **De indicatie is meestal onbekend** (de arts geeft die niet mee). Farmbot redeneert daarom zoals
  een apotheker: welke indicaties heeft het middel, welke stoffen komen in aanmerking (zelfde groep
  en de stoffen die de richtlijnen bij die indicaties noemen), en hoe groot is de **overlap in
  indicaties** per kandidaat. Hoe meer overlap, hoe hoger in de lijst; daarna farmacologische
  nabijheid, leverbaarheid en preferentie. Voorbeeld (projectapotheker): bij metoprolol (o.a.
  hartfalen, hypertensie) komt bisoprolol bovenaan; sotalol (vooral ritmestoornissen) in eerste
  instantie niet. De overlap staat zichtbaar in het voorstel, zodat de keuze te beargumenteren is
  bij de voorschrijver. Is de indicatie wel bekend, dan kan de medewerker die aanklikken.
- **Geen vaste tabellen**, ook niet voor de dosering. Indicaties en de logische doseerstap komen bij
  elke aanvraag uit de actuele bron (NHG, FMS en andere richtlijnen), altijd met de passage,
  bronnaam, versiedatum en link. Zonder bronpassage geen voorstel. Wijzigt een richtlijn, dan
  verandert het voorstel vanzelf mee.
- **Taakverdeling:** de AI leest de bron (indicaties, doseerstap, voorwaarden); de code rekent de
  overlap, maakt de rangorde en controleert leverbaarheid en preferentie; de mens beoordeelt en
  overlegt met de voorschrijver.
- **Testen:** we testen de werkwijze, niet de inhoud. Een testset van 15–20 echte tekorten met de
  uiteindelijke keuze, en schaduwmodus: de apotheek werkt zoals nu, de apotheker beoordeelt het
  voorstel van Farmbot (goed / bruikbaar / fout). Tot het goed genoeg is staat op elk voorstel
  EXPERIMENTEEL. Begin met 3–5 indicatiegebieden (bijvoorbeeld pijn: NHG-Standaard Pijn staat al in
  `data/nhg/`).
- Nodig: testset, keuze van toegestane bronnen, de eerste indicatiegebieden. De NHG-site weert
  geautomatiseerd verkeer; niet omzeilen (officiële koppeling uitzoeken of tekst laten aanleveren).

**Uitvoer:** per regel het advies, de nieuwe hoeveelheid en dosering, de bron en de reden, plus
een kopieerbare etikettekst of notitie. De hele lijst is te exporteren als werklijst.

**Wat we uit de voorbeelden weten (13 december 2026)**

*Nazendingenlijst in Sanday*
- Per regel staat de etiketnaam in hoofdletters, met fabrikant, vorm en sterkte, bijvoorbeeld
  `ESOMEPRAZOL PCH CAPSULE MSR 20MG`. Uit de naam haalt Farmbot de stof, de sterkte, de vorm en de
  toevoegingen (MSR, MGA, retard). Die toevoegingen bepalen of delen mag.
- Op de lijst staan ook specialités (Nexium, Levemir, Ikervis), hulpmiddelen (Attends) en
  dubbele regels (gliclazide Mylan twee keer). Farmbot ontdubbelt de lijst en zet de
  niet-geneesmiddelen in een aparte groep.
- De pictogrammen (koelen, opmerking, gevaarlijke stof) neemt Farmbot over als waarschuwing.
- Er staat geen verzekeraar op de lijst (zie hieronder).
- De uitsnede bevat geen patiëntgegevens. Dat is de werkwijze die we aanhouden.

*Zoekresultaten Mosadex ("Assortiment raadplegen")*
- Zoeken kan op omschrijving (bijvoorbeeld `esomeprazol 20mg`, alle woorden moeten voorkomen) en
  op KNMP-nummer (= ZI-nummer); bevestigd 16-12-2026.
- Per artikel toont het portaal: artikelnummer, status (**P** = preferent bij één of meer
  verzekeraars), omschrijving, pictogram "er zijn alternatieven", inhoud, **voorraad (groene J =
  leverbaar, rode N = niet leverbaar; bevestigd 13-12-2026)**, categorie, leverancier, **KNMP-nummer (= ZI-nummer)** en **verwachte leverdatum**.
- Let op: in de legenda betekent een **N in de kolom Status** "nieuw in het assortiment". Dat is iets
  anders dan de N in de kolom Voorraad.
- Zoekopties: "Zoek ook bij Holland Pharma", "Alleen voorkeurs artikelen" en "Zoek binnen
  resultaten". Een andere waarde dan J of N bij Voorraad behandelt Farmbot als onbekend (niet als
  leverbaar).
- Elke zoekopdracht heeft een knop **"Excel versie"**. Farmbot leest bij voorkeur dat bestand in
  plaats van de webpagina: gestructureerde data, dus betrouwbaarder.
- De P-status zegt niet bij **welke** verzekeraar het product preferent is. In de Excel-versie
  ontbreekt de P zelfs helemaal (kolom Status is leeg). Farmbot bepaalt de preferentie daarom zelf,
  via het KNMP-nummer en de preferentielijsten (`scripts/mosadex/zoekresultaat.py`).
- De Excel-versie heeft de kolommen Art.nr., Status, Omschrijving, Inhoud, Voorraad, Categorie,
  Leverancier, KNMP nr., Minikaartnr. en Verw. leverdat. Voorbeeld:
  `tests/fixtures/mosadex/zoekresultaat_esomeprazol_20mg.xlsx`.

*Geen verzekeraar op de nazendingenlijst (bevestigd 13-12-2026)*
- De nazendingenlijst uit Sanday bevat geen verzekeraar. Farmbot toont daarom per regel het advies
  **naast elkaar voor Menzis, VGZ en Zilveren Kruis**, plus een kolom "overige verzekeraars"
  (alleen leverbaarheid, zonder preferentiecheck). De assistent kiest de kolom die bij de patiënt
  hoort. Optioneel kan de assistent per regel de verzekeraar aanklikken; dan toont Farmbot alleen
  dat advies.

*Voorbeeld: esomeprazol 20 mg*
Alle vijf de artikelen staan op N, ook de twee preferente (Sun, verwacht 28-12-2026 en
04-01-2027). Een halve capsule van 40 mg kan niet, want een MSR-capsule mag niet gedeeld worden.
Nexium 20 mg staat zelf ook op de nazendingenlijst. Er is dus geen enkele esomeprazol 20 mg
leverbaar. Farmbot zou hier voorstellen: (1) als de patiënt genoeg heeft tot 28-12-2026, wachten op
de preferente Sun-variant; (2) anders overleggen met de voorschrijver over een tijdelijk andere
maagzuurremmer, met een kant-en-klare tekst voor dat verzoek.

> De logica van de skill "alternatieven binnen dezelfde stof" (project Levertekorten, regels
> juli 2026: match op stof + ATC-4, route-poort, sterkte ×½ tot ×4, niet breken bij MGA/MSR/capsule,
> cascade andere vorm → andere sterkte → beide → niet-uitwisselbare vorm) wordt hergebruikt voor
> stap 1–4 van de beslisboom.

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
- **Geschat gewicht op leeftijd** volgens de tabel "Schatten van gewicht op basis van leeftijd"
  van het Kinderformularium: mediane waarden per leeftijd en geslacht (TNO/LUMC-groeidiagrammen
  2010). De tabel staat in `data/kinderformularium/gewicht_naar_leeftijd.csv`.
  - Een bekend gewicht gaat altijd voor. Farmbot vraagt daarom eerst naar het gewicht en schat
    alleen als het echt niet bekend is.
  - Een geschat gewicht is altijd zichtbaar gemarkeerd als **GESCHAT (mediaan, leeftijd x)**, in
    het scherm en in de kopieerbare tekst voor Sanday.
  - Leeftijd wordt uitgerekend uit jaren en maanden, volgens de indeling van de tabel (0–6
    maanden per maand, daarna 9, 12 en 18 maanden, en vanaf 2 jaar per jaar).
  - Bij een geschat gewicht toont Farmbot een hint: "vraag het gewicht na bij de ouder als dat
    kan".
  - Het NKFK schrijft dat deze tabel bedoeld is voor de *controle* van kinderdoseringen door de
    apotheker, en niet om de dosis te berekenen. **Besluit (13-12-2026, projectapotheker):**
    Farmbot mag bij een onbekend gewicht tóch een dosis voorstellen op basis van het geschatte
    gewicht. Die dosis is dan overal duidelijk gemarkeerd als GESCHAT: in de uitkomst, in de
    kopieerbare tekst voor Sanday en met de herinnering om het gewicht na te vragen.

**Rekenlogica:** mg/kg/dag × gewicht, dan begrenzen op de maximale (dag)dosis, verdelen over het
aantal giften en omrekenen naar ml. Is er een voorgeschreven dosering, dan controleert Farmbot die
tegen de bandbreedte: binnen, onder of boven.

**Afronding (besloten 13-12-2026):** Farmbot rekent de dosis per gift altijd uit **op 0,1 ml
nauwkeurig**. Daarnaast doet het een **suggestie om af te ronden op 0,5 ml**, maar alleen als dat
veilig kan. Een 0,5 ml-stap (de dichtstbijzijnde omlaag of omhoog) geldt als veilig als:
1. de dosis in mg/kg/dag binnen de bandbreedte uit de doseertabel blijft;
2. de maximale dosis per gift en per dag niet wordt overschreden;
3. de afwijking ten opzichte van de berekende dosis maximaal 10% is;
4. afronden voor deze stof is toegestaan in de doseertabel. De apotheker kan het per stof
   uitzetten. **Noemt de doseertabel een vaste dosis in mg (bijvoorbeeld desloratadine 2,5 mg of
   feneticilline 125 mg per keer), dan rondt Farmbot niet af** (besloten 13-12-2026). Een dosis per
   kg wordt wel afgerond. Heeft die dosis geen range (bijvoorbeeld azitromycine 10 mg/kg/dag), dan
   vervalt voorwaarde 1 en gelden voorwaarden 2 t/m 4: maximaal 10% afwijking en onder de maxima.

Voldoen beide stappen, dan kiest Farmbot de dichtstbijzijnde (bij gelijke afstand de lagere).
Voldoet geen van beide, dan meldt Farmbot dat afronden niet veilig is en waarom. Het etiket toont
altijd beide waarden, zodat de assistent kiest en de apotheker bij het fiatteren ziet wat er
gebeurd is.

**Voorbeelduitvoer** (ter illustratie, niet gevalideerd):

```
Amoxicilline susp 250 mg/5 ml (50 mg/ml) – indicatie: bacteriële infectie
Gewicht: 14,5 kg (GESCHAT, mediaan meisje 3 jaar)
Dosering: 50 mg/kg/dag in 3 doses, max 1,5 g/dag; range 40–60 mg/kg/dag
          (bron: Kinderformularium, amoxicilline, oraal, 1 maand tot 18 jaar)
Berekening: 50 × 14,5 = 725 mg/dag → 241,7 mg per gift → 4,83 ml per gift

Op 0,1 ml:  3 maal daags 4,8 ml (= 240 mg; 49,7 mg/kg/dag)
Afronden op 0,5 ml:
  4,5 ml → 46,6 mg/kg/dag (−7%)  ✓ binnen range
  5,0 ml → 51,7 mg/kg/dag (+3%)  ✓ binnen range, onder max 1,5 g/dag – dichtst bij berekend
Suggestie etiket: 3 maal daags 5 ml (= 250 mg)
```
_(Rekenvoorbeeld met de conceptregel uit de doseertabel; nog niet gevalideerd.)_

**Paracetamol en ibuprofen: vaste dosis per leeftijd (13-12-2026).** In de eerste lijn
werken we bij paracetamol meestal met een vaste dosis per leeftijdscategorie, niet met mg/kg. Het
Kinderformularium geeft alleen mg/kg (oraal 10–15 mg/kg/dosis, rectaal 10–20 mg/kg/dosis, max
60 mg/kg/dag en 4 g/dag). Farmbot krijgt daarom een tweede soort regel in de doseertabel:
- **type `vast_per_leeftijd`:** leeftijdscategorie → toedieningsvorm en sterkte (zetpil 120/240/500
  mg, drank 24 mg/ml, tablet 500 mg) → dosis per gift en giften per dag. De bron is de
  NHG-Standaard (zie §9, punt 7c). De getallen komen in de tabel zodra de NHG-tabel is aangeleverd.
- **Controle tegen het Kinderformularium:** Farmbot rekent de vaste dosis om naar mg/kg met het
  bekende of het geschatte gewicht (TNO/LUMC). Dat is precies waar het NKFK de gewichtstabel voor
  bedoeld heeft. Valt de vaste dosis buiten 10–15 (oraal) of 10–20 (rectaal) mg/kg/dosis of boven
  60 mg/kg/dag, dan geeft Farmbot een waarschuwing. Bij een bekend gewicht dat sterk afwijkt van
  de mediaan (bijvoorbeeld een klein of groot kind) is dat het moment om toch per kg te doseren.

**Belangrijk:** deze module is een hulpmiddel bij het Kinderformularium en vraagt de meeste
zorgvuldigheid (zie §7). Er staan alleen middelen in die de projectapotheker heeft gevalideerd. Bij
een onbekend middel verwijst Farmbot naar het Kinderformularium en rekent het zelf niets uit.

### 4.3 Overbrugging herhaalservice

**Probleem:** het gebruik verandert halverwege een herhaalperiode. Je wilt een overbrugging
aanvragen en het herhaalprofiel aanpassen, zodat alles weer tegelijk afloopt.

**Begrippen (AG, 16-12-2026):** synchronisatiedatum = de volgende herhaaldatum van het PAH-profiel;
datum wijziging = datum van het recept; oud gebruik = dosering in het herhaalprofiel; nieuw gebruik =
gebruik op het recept. Standaard leverperiode 90 of 84 dagen.

**Invoer:** middel, datum en hoeveelheid van de laatste uitgifte (uit het verstrekkingenscherm),
oud gebruik, nieuw gebruik met datum recept, synchronisatiedatum en leverperiode.

**Rekenregels (gevalideerd 16-12-2026):** `scripts/herhaalservice/overbrugging.py`, met 4
testgevallen (`tests/herhaalservice/`).
- Dagen tellen als verschil tussen twee datums. Voorraad = geleverd − (datum recept − leverdatum) × oud gebruik.
- Datum op = datum recept + voorraad ÷ nieuw gebruik (hele dagen, naar beneden). Dat is de startdatum
  van het overbruggingsrecept.
- Gebruik omhoog: overbruggen tot de synchronisatiedatum. Gebruik omlaag: herhaaldatum van de regel
  verschuiven en, als het op is, overbruggen tot de eerstvolgende herhaaldatum van de rest
  (synchronisatiedatum + n × leverperiode).
- Overbrugging = (overbruggen tot − datum recept) × nieuw gebruik − voorraad, naar boven afgerond op
  hele tabletten.
- Nieuw product (ook een andere sterkte: oude stoppen, nieuwe starten): aanschrijfdatum en geleverde
  hoeveelheid; einddatum eerste levering = aanschrijfdatum + geleverd ÷ daggebruik.
- Zo-nodig-gebruik telt niet mee. Wisselend schema: gemiddeld gebruik per dag. Halve tabletten: de
  apotheek beoordeelt zelf of dat kan.

```
Metoprolol 50 mg – laatste uitgifte 1 dec 2026: 90 st, 1 dd 1
Recept 1 jan: 2 dd 1. Synchronisatiedatum: 1 mrt.
Verbruikt 1 dec – 1 jan (31 d × 1)        = 31 st → voorraad 59 st
Voorraad op vanaf 30 jan (59 ÷ 2 = 29,5 d)
Nodig 1 jan – 1 mrt (59 d × 2)             = 118 st
Overbrugging 118 − 59                      = 59 st, start 30 jan
```

**Wat de medewerker doet (en Farmbot oplevert):**
1. Het gebruik wijzigen in het herhaalprofiel (nieuwe dosering met nieuwe ingangsdatum op dezelfde
   regel), met bewijslast en recept.
2. De overbrugging aanschrijven als handmatig recept: juiste startdatum, product, gebruik en
   hoeveelheid. Bewijslast voor de apotheker: het recept en de berekening.
3. De patiënt informeren: een notitie in de receptcommunicatie.

Bij gebruik omlaag gaat de herhaaldatum van de regel naar de datum op en na de overbrugging terug
naar de herhaaldatum van de rest. Teksten gevalideerd 16-12-2026 (`scripts/herhaalservice/uitvoer.py`).

**Herhaalprofiel in Sanday:** Herhaaldatum PAH-profiel; per regel Artikel, Dosering (met
ingangsdatum), C (verstrekking of profielwijziging nog te controleren), Hvh, Uitgifte-periode,
Herhaaldatum (kan per regel afwijken), Afr. (afroepbaar), Laatste uitgifte, Autorisatie t/m,
Voorschrijver. De hoeveelheid van de laatste uitgifte staat in het verstrekkingenscherm.

---

## 5. Techniek

| Onderdeel | Keuze | Waarom |
|---|---|---|
| Website | Next.js + TypeScript | Eén codebasis voor scherm en server; snel te bouwen en te onderhouden |
| Rekenmodules | Losse TypeScript-functies met unit tests per module | Voorspelbaar, testbaar, geen AI |
| AI | Claude API (vision voor foto's, chat met tools die de modules aanroepen) | Foto's lezen, vrije tekst begrijpen, doorverwijzen |
| Data | Database (Postgres, bijvoorbeeld Supabase, EU-regio) voor tabellen, ideeënbus en gebruikslog | Beheerbaar via een beheerscherm |
| Groothandelskoppeling | Op de server: inloggen op het portaal en de eigen dataverzoeken van de site gebruiken; Playwright (onzichtbare browser) als terugval | Live leverbaarheid zonder handwerk (zie §6) |
| Inloggen | E-mail + wachtwoord (besluit 16-12-2026) | Alleen eigen medewerkers; accounts beheerd door de apotheker; werkt vanaf elke laptop |
| Hosting | Azure (EU), samen in te richten (besluit 16-12-2026); akkoord van de Apothekersgroep/IT | AVG |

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

## 6. Toegang tot de groothandel: directe koppeling

**Besluit:** Mosadex biedt geen API of export, en handmatig knippen en plakken door assistenten valt
af. Farmbot haalt de actuele leverbaarheid daarom zelf rechtstreeks op van de groothandelswebsite,
met de inlog van de apotheek.

**Hoe (slimste route eerst)**
1. **De eigen dataverzoeken van de website gebruiken.** Moderne bestelportalen halen zoekresultaten
   en leverbaarheid achter de schermen op als gestructureerde data (JSON). Farmbot logt in zoals een
   gebruiker en vraagt daarna precies die data op. Dat is snel (een fractie van een seconde per
   artikel), nauwkeurig en minder gevoelig voor wijzigingen in het uiterlijk van de site.
2. **Terugval: een onzichtbare browser (Playwright) op de server** die inlogt, zoekt en de pagina
   uitleest. Dat werkt altijd, maar is trager en gaat eerder stuk als de site verandert.

**Bevinding (13 december 2026):** het portaal is een klassieke website waarvan de server elke pagina
kant-en-klaar aanlevert. Het inlogformulier stuurt gewoon `alias` (gebruikersnaam, max. 15 tekens)
en `pwd` (wachtwoord) mee, zonder versleuteling of extra controle in de browser. Daarna onthoudt
het portaal de sessie met een cookie (`psessionid`). Er is een zoekpagina (`/user/stock/search`,
zoekveld `query`). Er is ook een tweede inlogoptie via een NCONTROL-account; die gebruiken we niet.

Dat betekent dat Farmbot **geen onzichtbare browser nodig heeft**. Een eenvoudige verbinding op de
server logt in, bewaart het sessiecookie, roept de zoekpagina aan en leest de leverbaarheid uit de
pagina. Dat is snel, licht en eenvoudig te onderhouden. Playwright blijft alleen achter de hand als
reserve.

**Afspraken rond de koppeling**
- Inloggegevens komen nooit in een chat of in de code. Ze staan als versleutelde, geheime
  instelling op de server.
- Farmbot vraagt alleen op wat nodig is, op het moment dat het nodig is (per artikel op de lijst),
  met een korte cache van ongeveer 15 minuten. Er komt geen massale bevraging. De belasting blijft
  zo vergelijkbaar met een assistent die zelf zoekt, en het account loopt geen risico op blokkering.
- Bij voorkeur een apart account voor Farmbot, zodat herkenbaar is welk verkeer van Farmbot komt.
- ✅ Gebruiksvoorwaarden van het portaal gelezen en akkoord (16-12-2026).
- Een dagelijkse controle test of inloggen en zoeken nog werken. Zo niet, dan krijgt de beheerder
  een melding en toont de module dat de leverbaarheid tijdelijk niet live is.

**Bekend**
- Portaal: `https://groothandel.mosadex.nl/perl/site.pl/user/login`
- Inloggen gaat met gebruikersnaam en wachtwoord.
- Elke apotheek heeft een eigen account, maar de leverbaarheid in het portaal is voor alle
  apotheken gelijk. Farmbot gebruikt daarom **één account** voor de leverbaarheid. Dat geldt voor
  alle apotheken en je hoeft in Farmbot niet te kiezen voor welke apotheek je werkt.

**Nog uit te zoeken (week 1)**
- Hoe je zoekt (ZI-nummer, artikelnaam of HPK) en welke informatie er per artikel staat (status,
  verwachte leverdatum, alternatieven).

**Preferentielijsten:** Farmbot haalt de lijsten van Menzis, VGZ en Zilveren Kruis automatisch op
van de openbare pagina's voor apotheken (`scripts/preferentie/`) en zet ze om naar één tabel
(`data/preferentie/`). Zilveren Kruis meldt zijn preferente middelen ook in tabel 161 van de
Z-index; mogelijk is die informatie dus ook via Sanday beschikbaar.

---

## 7. Veiligheid, privacy en regelgeving

- **Privacy (AVG):** een nazendingenlijst bevat meestal patiëntnamen. In de upload kan de gebruiker
  eerst een kader trekken of kolommen weglakken; alleen productregels gaan naar de AI. Voor de
  Claude API sluiten we een verwerkersovereenkomst (DPA) af en kiezen we zero data retention waar
  dat kan. Het gebruikslog bevat geen patiëntgegevens.
- **Kinderdosering (besloten):** de module is een hulpmiddel en een verlengstuk van het
  Kinderformularium, dat nu al handmatig wordt geraadpleegd. Er komt geen MDR-registratie. De
  apotheek blijft eindverantwoordelijk voor de genoteerde dosering en de berekening. De
  projectapotheker beoordeelt en valideert de doseertabel en de uitkomsten. Farmbot toont daarom
  altijd de bron (link naar de monografie) en de volledige berekening, zodat elke uitkomst naast
  het Kinderformularium te leggen is.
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
| **1** | Basis: website, inloggen, startscherm met clusters, module-structuur. **Groothandelskoppeling verkennen en bouwen**: proefversie die de leverbaarheid van één artikel live ophaalt. **Overbrugging herhaalservice** (bijna puur rekenwerk). Doseertabel kinderdosering opstellen door de projectapotheker. | Overbrugging bruikbaar; live leverbaarheid werkt voor één artikel |
| **2** | **Kinderdosering** (eerste 10–15 middelen, getest). **Nazendingen**: upload, uitlezen, bevestigen, beslisboom met live leverbaarheid en geïmporteerde preferentielijst. | Drie modules testbaar |
| **3** | Pilot: de projectapotheker test op de eigen laptop in meerdere apotheken, samen met de assistenten ter plekke. Feedback verwerken, ideeënbus aan, chat-assistent die doorverwijst. | In gebruik |
| Daarna | Meer kindermiddelen, preferentie-informatie automatisch (Sanday/G-Standaard), nieuwe modules uit de ideeënbus, breder gebruik door assistenten | |

**Realistische verwachting:** na 3 weken zijn de drie modules in gebruik in de pilot, met live
leverbaarheid van de groothandel. De preferentielijsten worden automatisch opgehaald
door de beheerder. De grootste onzekerheid is hoe het groothandelsportaal inloggen afhandelt
(bijvoorbeeld tweestapsverificatie). Dat wordt in week 1 duidelijk.

---

## 9. Wat ik nodig heb

**Voorbeelden (geanonimiseerd)**
1. ✅ Nazendingenlijst: schermafbeelding (Sanday kan niet exporteren) of één product opzoeken.
2. ✅ Zoekflow groothandelssite bekend; zoeken op KNMP/ZI werkt; gebruiksvoorwaarden akkoord.
3. ✅ Verzekeraars: Menzis, Zilveren Kruis en VGZ. De lijsten worden automatisch opgehaald
   (`data/preferentie/`).
4. ✅ Overbrugging: schetsen van 3 situaties (gebruik omhoog, omlaag, nieuw product) en een
   screenshot van het herhaalprofiel ontvangen. Rekenregels en 4 testgevallen gevalideerd op
   16-12-2026 (`data/herhaalservice/validaties.json`). Afronden op hele tabletten: de overbrugging
   in het metoprololvoorbeeld is daarom 59 st (was 60).

**Kennis en afspraken**
5. ✅ Regels bij niet-leverbaarheid: Zilveren Kruis en VGZ uitgezocht uit hun eigen documenten
   (`data/preferentie/README.md`). Menzis: nooit uitwijken naar een ander merk, ook niet bij
   middelen op de Menzis-lijst leveringsproblemen. Alleen een andere sterkte, vorm of stof van een
   preferent middel.
6. 🟡 Kindermiddelen: ✅ bepaald uit 3 maanden verstrekkingen (`docs/kinderdosering-focuslijst.md`):
   13 stoffen met prioriteit 1, 11 met prioriteit 2. ✅ Indicaties per stof vastgesteld (eerste lijn).
   Validatie: de projectapotheker ✅.
7a. ✅ **Geschat gewicht:** Farmbot mag bij een onbekend gewicht een dosis voorstellen op basis
   van het geschatte gewicht, duidelijk gemarkeerd als GESCHAT.
7b. ✅ **Doseertabel valideren:** alle 39 regels gevalideerd op 13-12-2026 door de
   projectapotheker (`data/kinderformularium/validaties.json`). Regels 36–37 opnieuw gevalideerd
   na de keuze voor ibuprofen max 1200 mg/dag; regels 38–39 (paracetamol mg/kg) zijn de grens
   voor de vaste dosis per leeftijd.
   ✅ Prioriteit 2 toegevoegd (regels 40–84, 15 monografieën) en gevalideerd op 16-12-2026. De
   doseertabel heeft nu 84 regels voor 28 stoffen, alle gevalideerd. Besluiten: macrogol in gram
   per kg (niet per sachet); ferrofumaraat susp 20 mg/ml = 20 mg ferrofumaraat per ml.
7c. ✅ **Vaste dosis per leeftijd voor paracetamol en ibuprofen.** Bron gekozen: NHG
   (13-12-2026). ✅ Tabel 4 en tabel 8 uit de NHG-Standaard Pijn M106 overgenomen
   (`data/nhg/`). **Bevinding:** ook de NHG geeft alleen mg/kg, geen vaste dosis per leeftijd
   (paracetamol 60 mg/kg/dag in 3-4 giften, max 4 g; ibuprofen 20 mg/kg/dag in 3-4 giften, max
   30 mg/kg/dag en 1200 mg/dag).
   ✅ Besloten 13-12-2026:
   - **Farmbot leidt de vaste dosis per leeftijd zelf af** (optie a). Dat gebeurt uit de
     mg/kg-grenzen van het Kinderformularium, het mediane gewicht (TNO/LUMC) en de beschikbare
     sterktes (`data/kinderformularium/sterktes_eerste_lijn.csv`, o.a. paracetamolzetpil 60 mg).
     Script: `scripts/kinderformularium/vaste_dosis_per_leeftijd.py`, uitvoer
     `vaste_dosis_per_leeftijd.xlsx` (49 regels).
   - **Het maximum is hard, het minimum is zacht.** Als niets binnen de range past, mag de dosis tot
     10% onder het minimum, met de markering LET OP. Zo krijgt bijvoorbeeld ook een kind van 7 jaar
     een zetpil (240 mg).
   - **Ibuprofen max 1200 mg/dag** (NHG). Regels 36–37 van de doseertabel zijn aangepast en moeten
     opnieuw gevalideerd worden.
   - **Paracetamol oraal:** eerst de range van het Kinderformularium (10–15 mg/kg per gift). Past
     daarin niets, dan **de NHG-grens: tot 20 mg/kg per gift bij maximaal 3 giften per dag**
     (60 mg/kg/dag; besloten 13-12-2026). Zo'n regel is gemarkeerd met NHG-GRENS. Voorbeeld:
     9 jaar → 1 tablet 500 mg, zo nodig max 3× per dag.
   Een vaste dosis is alleen bruikbaar als de bronregel in de doseertabel ook gevalideerd is.
   ✅ Sterktes bevestigd: zetpil 60, 120, 240, 500 en 1000 mg; tablet 500 mg, ook als halve tablet
   (250 mg). ✅ Halve tablet gevalideerd.
   - **Tabletten pas vanaf 6 jaar** (besloten 13-12-2026). Jongere kinderen krijgen alleen drank
     of een zetpil. Instelling `VORM_MIN_LEEFTIJD` in het script.
   - Vergeleken met de bijsluiter van paracetamol 500 mg (Teva): komt overeen, behalve bij 8 jaar
     (bijsluiter ½ tablet, Farmbot 1 tablet max 3× volgens de NHG-grens). Besluit 14-12-2026: zo
     laten, met een opmerking bij de regel. Farmbot blijft ook onder de 60 mg/kg/dag en max 4×
     per dag, waar de bijsluiter aan de bovenkant tot 6× per dag toestaat.
   - ✅ Alle 49 regels met vaste dosis per leeftijd gevalideerd, 13 en 14-12-2026
     (`validaties_vaste_dosis.json`).
7. ✅ Afronding: berekenen op 0,1 ml, met een suggestie om af te ronden op 0,5 ml als dat veilig
   kan (regels in §4.2). ✅ Bevestigd 13-12-2026: maximaal 10% afwijking; een vaste dosis in mg wordt
   niet afgerond, een dosis per kg wel (ook zonder range, dan binnen 10% en onder de maxima).

**Organisatie en IT**
8. ✅ Akkoord van de Apothekersgroep / IT voor hosting en het gebruik van de Claude API.
9. ✅ Mosadex: geen contactpersoon, geen API of export. Besluit: directe koppeling met de
   groothandelswebsite (zie §6).
10. ✅ Pilot: de projectapotheker test vanaf de eigen laptop in meerdere apotheken.
11. ✅ Kinderdosering: geen MDR-registratie; hulpmiddel bij het Kinderformularium, apotheek blijft
    eindverantwoordelijk (zie §7).

**Nieuw, voor de groothandelskoppeling**

12. ✅ Portaal: `https://groothandel.mosadex.nl/perl/site.pl/user/login`, inloggen met
    gebruikersnaam en wachtwoord.
13. ✅ Elke apotheek heeft een eigen account, maar de leverbaarheid is overal gelijk. Farmbot
    gebruikt één account.
14. ⏳ De inloggegevens zelf: niet via de chat, maar als geheime instelling op de server. Dat
    regelen we samen zodra de hosting staat.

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
| Groothandelsportaal verandert of blokkeert automatische toegang | Leverbaarheid tijdelijk niet live | Dagelijkse controle met melding, beperkte bevraging met cache, apart account, Playwright als terugval |
| Fout in doseertabel | Patiëntveiligheid | Alleen gevalideerde middelen, vier-ogen, testgevallen, controledatum |
| AI leest een foto verkeerd | Verkeerd advies | De gebruiker bevestigt de gelezen lijst altijd vóór de berekening |
| Patiëntgegevens in uploads | AVG-incident | Weglakken in de browser, DPA, geen opslag van uploads |
| Te veel tegelijk willen | Niets af in 3 weken | Strikt drie modules, rest naar de ideeënbus |
