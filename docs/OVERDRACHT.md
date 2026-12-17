# Overdracht Farmbot (stand 17-12-2026)

Dit document is voor de volgende werksessie (vorige sessie: https://claude.ai/code/session_01RU18YrNmBF7N7EqoETuSz5). Lees het samen met `docs/PLAN.md` (het plan, met in §9
de lijst van besluiten en open punten).

## Wie en wat

- **Opdrachtgever:** de projectapotheker van Apothekersgroep Groningen (AG), A. Janse. Communicatie
  in het **Nederlands**, zakelijk en kort. De projectapotheker is eindverantwoordelijk en valideert
  alle doseerregels.
- **Farmbot:** interne website, "de vraagbaak van de apothekersassistent en van de apotheker".
  Modulair: elk probleem is een module, modules worden in clusters gegroepeerd. Eerste drie
  modules: **kinderdosering**, **nazendingen** en **overbrugging herhaalservice**. Pilot binnen
  2–3 weken, getest door de projectapotheker vanaf de eigen laptop in meerdere apotheken.
- **Systemen bij AG:** AIS Sanday, groothandel Mosadex. Grootste verzekeraars: Menzis, VGZ,
  Zilveren Kruis.

## Werkafspraken (niet van afwijken)

1. **De code rekent, de AI niet.** Toon altijd de bron en de berekening. De mens beslist.
2. **Geen patiëntgegevens naar buiten.** De export met verstrekkingen aan kinderen
   (`VS_hzp_anoniem.xlsx`) staat bewust niet in de repository. Uploads voor nazendingen bevatten
   alleen productregels.
3. **Inloggegevens van Mosadex nooit via de chat.** Die worden later samen met de projectapotheker
   als geheime instelling op de server gezet.
4. **Alleen gevalideerde regels gebruiken.** Validaties zijn gekoppeld aan een vingerafdruk van de
   inhoud (`scripts/kinderformularium/validatie.py`). Verandert een regel, dan wordt de status
   OPNIEUW VALIDEREN. Leg een validatie alleen vast na expliciet akkoord ("x–y akkoord"), met
   `scripts/kinderformularium/valideer.py`.
5. **Geen getallen uit het geheugen.** Doseringen komen uit een bron (Kinderformularium, NHG) of
   worden met code afgeleid. Toon nieuwe of gewijzigde regels in de chat ter validatie.
6. **richtlijnen.nhg.org** weert geautomatiseerde bezoekers (Anubis). Niet omzeilen. Laat de
   projectapotheker de tekst aanleveren, bijvoorbeeld met Claude in Chrome.
7. Commit en push op branch `claude/modest-lovelace-o7px87`.
8. **Spoor 2 nazendingen (andere werkzame stof):** de AI mag daar een keuze voorstellen, maar altijd
   met bronpassage (naam, versiedatum, link), altijd gemarkeerd EXPERIMENTEEL tot de projectapotheker
   anders besluit, en de apotheker beoordeelt elk voorstel. Geen vaste tabellen met medische inhoud
   voor spoor 2: indicaties en doseerstap komen telkens uit de actuele richtlijn (besluit 17-12-2026).
   Voor hoeveelheden en doseringen in de andere modules blijft gelden: de code rekent.

## Stand per module

### Kinderdosering: tabellen klaar en gevalideerd

- **Doseertabel** (`data/kinderformularium/doseertabel.csv` / `doseertabel_ter_validatie.xlsx`):
  84 regels voor 28 stoffen uit het Kinderformularium (15 monografieën). Alle regels zijn gevalideerd.
  - Regels 1–39: de 13 stoffen met prioriteit 1 (13-12-2026). Ibuprofen max 1200 mg/dag (NHG,
    keuze AG).
  - Regels 40–84: prioriteit 2 (16-12-2026): macrogol 3350/elektrolyten en 4000, desloratadine,
    ferrofumaraat, nystatine, albendazol, mebendazol, cetirizine, levocetirizine, lactulose,
    esomeprazol (oraal), atovaquon/proguanil en mefloquine (alleen profylaxe), ivermectine,
    ketotifen. Alleen eerstelijnsindicaties; specialistische indicaties zijn bewust weggelaten.
  - Eenheden: macrogol en lactulose in mg (KF-gram × 1000 in de code), nystatine in IE (type
    `IE/dag`). Afronden op 0,5 ml alleen bij een dosis per kg.
  - Besluiten AG 16-12-2026: macrogol is gram macrogol per kg, niet per sachet (sachets bestaan in
    verschillende hoeveelheden). Ferrofumaraat susp 20 mg/ml = 20 mg ferrofumaraat per ml; de
    dosis in de tabel is mg elementair ijzer (1 mg Fe2+ = 3 mg ferrofumaraat).
- **Vaste dosis per leeftijd** (`vaste_dosis_per_leeftijd.csv/.xlsx`): 49 regels voor paracetamol
  (zetpil, drank, tablet) en ibuprofen (drank, tablet). Alle regels zijn gevalideerd. Farmbot
  leidt ze af uit de KF-grenzen, het mediane gewicht (TNO/LUMC) en de beschikbare sterktes
  (`sterktes_eerste_lijn.csv`). De regels staan in de docstring van
  `scripts/kinderformularium/vaste_dosis_per_leeftijd.py`:
  - eerst de range van het Kinderformularium;
  - paracetamol oraal: daarna de NHG-grens (tot 20 mg/kg per gift bij max 3× per dag);
  - daarna een zachte ondergrens (tot 10% onder het minimum, met LET OP);
  - de maxima zijn altijd hard;
  - tabletten pas vanaf 6 jaar;
  - bij 8 jaar een bewuste afwijking van de bijsluiter (opmerking staat bij de regel).
- **Gewicht schatten:** de TNO/LUMC-tabel van het Kinderformularium
  (`gewicht_naar_leeftijd.csv`). Farmbot mag op een geschat gewicht een dosis voorstellen, mits
  overal gemarkeerd als GESCHAT. Een bekend gewicht gaat altijd voor.
- **Afronden:** rekenen op 0,1 ml. Een suggestie om af te ronden op 0,5 ml mag alleen als die
  binnen de range blijft, maximaal 10% afwijkt, onder de maxima blijft en afronden voor de stof
  is toegestaan. Een vaste dosis in mg (bijvoorbeeld desloratadine 2,5 mg) wordt nooit afgerond.
  Een dosis per kg wel (zie §4.2 van het plan).
- **NHG-bron:** `data/nhg/` (NHG-Standaard Pijn M106, tabel 4 en 8; de standaard is "in
  herziening"). Waarschuwingen uit de NHG:
  - paracetamol en NSAID niet combineren of afwisselen;
  - geen NSAID bij waterpokken of gordelroos;
  - Sinaspril stroop niet bij kinderen onder de 5 jaar.

### Nazendingen: data en koppeling voorbereid

- **Preferentielijsten** van Menzis, VGZ en ZK: `scripts/preferentie/ophalen.mjs`, daarna
  `normaliseer.py`, met als uitvoer `data/preferentie/preferent.csv` (+ `zk-vervangend.csv`,
  `menzis-leveringsproblemen.csv`). De regels per verzekeraar staan in
  `data/preferentie/README.md`. **Menzis wijkt nooit uit naar een ander merk.**
- **Mosadex:** het portaal is `https://groothandel.mosadex.nl/perl/site.pl/user/login`
  (formulier met `alias` en `pwd`, cookie `psessionid`). Gewone HTTP is genoeg; Playwright is de
  terugval.
  - Zoeken gaat via `/user/stock/search`, met per zoekopdracht een export ("Excel versie").
  - Parser: `scripts/mosadex/zoekresultaat.py`. Voorraad **J = leverbaar, N = niet leverbaar**,
    elke andere waarde = onbekend.
  - In de Excel-versie is de kolom Status leeg (de P komt niet mee). Farmbot bepaalt de
    preferentie zelf via KNMP-nr = ZI.
- De nazendingenlijst uit Sanday heeft **geen verzekeraar**. Farmbot toont daarom het advies voor
  Menzis, VGZ en ZK naast elkaar, plus een kolom "overige verzekeraars".

### Overbrugging herhaalservice: rekenregels en teksten gevalideerd

- Rekenregels in `scripts/herhaalservice/overbrugging.py` (docstring), samengevat in §4.3 van het
  plan. Gevalideerd 16-12-2026 met 4 testgevallen (gebruik omhoog, gebruik omlaag, nieuw product,
  metoprolol), `data/herhaalservice/validaties.json`. De vingerafdruk omvat docstring, rekenfunctie
  en testgevallen; verandert er iets, dan wordt de status OPNIEUW VALIDEREN. Vastleggen alleen na
  akkoord: `python3 scripts/herhaalservice/overbrugging.py --valideer "<naam>" [datum]`.
- Tests: `python3 -m pytest tests/herhaalservice`.
- Besluiten AG 16-12-2026: startdatum overbrugging = de dag dat de voorraad op is; afronden op hele
  tabletten; zo nodig telt niet mee; wisselend schema = gemiddelde per dag; halve tabletten beoordeelt
  de apotheek zelf; andere sterkte = oude stoppen, nieuwe starten (situatie nieuw product); geen
  marge in dagen; bij gebruik omlaag gaat de herhaaldatum van de regel naar de datum op, en na de
  overbrugging terug naar de herhaaldatum van de rest.
- Teksten in `scripts/herhaalservice/uitvoer.py`: checklist herhaalprofiel, overbruggingsrecept,
  bewijslast (de berekening) en notitie receptcommunicatie. Gevalideerd 16-12-2026, zelfde
  mechanisme (`uitvoer.py --valideer`).

## Volgende sessie: de website bouwen (besluit projectapotheker 17-12-2026)

Week 1 van het plan. Begin met een korte opzet ter goedkeuring, dan bouwen en lokaal testen:
- Next.js + TypeScript (§5 van het plan); inloggen met **e-mail + wachtwoord** (geen Entra ID),
  accounts beheerd door de apotheker; startscherm met clusters en zoekbalk (§3).
- Module **overbrugging herhaalservice**: rekenregels uit `scripts/herhaalservice/overbrugging.py`
  en teksten uit `uitvoer.py` overzetten naar TypeScript. Dezelfde 4 testgevallen moeten slagen
  (de Python-versie blijft de referentie). Invoerveld voorschrijver; resultaat met kopieerknoppen.
- Module **nazendingen spoor 1**: beslisboom uit `scripts/nazendingen/spoor1.py` overzetten, met
  T1–T6. Eerst met een geüpload Mosadex-Excelbestand ("Excel versie"); live zoeken pas als de
  inloggegevens als geheime instelling op de server staan. Onbekende vormcode markeren als "vorm
  controleren".
- Op elk resultaat: "Voorstel Farmbot – controle door apotheker vereist" en de bron/berekening.
- Daarna samen met de projectapotheker: Azure inrichten (zij hebben dit eerder voor een andere
  website gedaan), Mosadex-inloggegevens en Claude API-sleutel als geheime instelling (nooit via de
  chat), DPA/zero data retention voor de Claude API.

## Open punten

1. **Overbrugging herhaalservice:** rekenregels en teksten gevalideerd. Besluit 16-12-2026:
   voorschrijver op het overbruggingsrecept = voorschrijver van het nieuwe recept (in de teksten
   verwerkt en opnieuw gevalideerd).
   Volgende stap: de website (week 1 van het plan) met deze module als eerste scherm; de rekenregels
   gaan dan mee naar TypeScript, met dezelfde 4 testgevallen.
2. Mosadex-inloggegevens instellen als geheime instelling op de server, samen met de
   projectapotheker, zodra de hosting staat.
3. NKFK benaderen over de licentie voor het gebruik van Kinderformularium-gegevens (doet de
   projectapotheker).
4. **Nazendingen (focus):** twee sporen, zie §4.1 van het plan (besluit 17-12-2026). Spoor 1
   (binnen dezelfde stof) is in aanbouw: `scripts/nazendingen/`. Invoer is een schermafbeelding of
   één product opzoeken/intoetsen; halveerbaarheid controleert de apotheek zelf; zoeken op KNMP/ZI
   werkt; gebruiksvoorwaarden Mosadex akkoord. Geen Z-index beschikbaar: kandidaten komen uit het
   Mosadex-zoekresultaat op de stofnaam, preferentie via ZI. De skill "alternatieven binnen
   dezelfde stof" is niet de juiste basis (alleen binnen de stof, vraagt een Z-index).
   Beslisboom spoor 1 en testgevallen T1–T6 gevalideerd 17-12-2026 (`data/nazendingen/validaties.json`,
   `spoor1.py --valideer`). Besluiten 17-12-2026: Farmbot stelt niet actief "wachten" voor (de
   verwachte leverdatum is alleen informatie); andere vormcodes van Mosadex dan `ca`/`tb` zijn
   onbekend: verzamelen zodra ze voorkomen, en een onbekende vorm markeren als "vorm controleren".
   Live zoeken op alleen de stofnaam (zonder sterkte), anders ontbreken andere sterktes.
   Volgende stap: één product opzoeken (naam of ZI) → Mosadex → spoor 1.
   Spoor 2 (andere stof): wacht op testset, bronnen en eerste indicatiegebieden.
5. **Kinderdosering:** testgevallen voor de berekening samen doorlopen aan de hand van casussen.
   Claude controleert het Kinderformularium eens per maand op wijzigingen.
6. **Website:** hosting op Azure, samen inrichten. Inloggen met e-mail + wachtwoord (geen Entra ID).
   Claude API: projectapotheker wil hulp bij het aanvragen en instellen.

## Omgeving

- Cloudomgeving "Farmbot". Toegestane hosts: groothandel.mosadex.nl, menzis.nl, zilverenkruis.nl,
  cooperatievgz.nl/vgz.nl, kinderformularium.nl en richtlijnen.nhg.org (die laatste geeft wel de
  bot-check).
- Python 3 met openpyxl, BeautifulSoup en lxml. Playwright (Chromium) is voorgeïnstalleerd;
  `ophalen.mjs` laadt het via `createRequire`.
- Tabellen opnieuw genereren:

```bash
python3 scripts/kinderformularium/doseertabel_concept.py
python3 scripts/kinderformularium/vaste_dosis_per_leeftijd.py -v
```
