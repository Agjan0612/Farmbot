# Overdracht Farmbot (stand 14-12-2026)

Dit document is voor de volgende werksessie (vorige sessie: https://claude.ai/code/session_01RU18YqYtbxLVpKAKRx4GG1). Lees het samen met `docs/PLAN.md` (het plan, met in §9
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

## Stand per module

### Kinderdosering: tabellen klaar en gevalideerd

- **Doseertabel** (`data/kinderformularium/doseertabel.csv` / `doseertabel_ter_validatie.xlsx`):
  39 regels voor de 13 stoffen met prioriteit 1, uit het Kinderformularium. Alle regels zijn
  gevalideerd. Ibuprofen max 1200 mg/dag (NHG, keuze AG).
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

### Overbrugging herhaalservice: nog niet begonnen

De projectapotheker levert later 3 casussen en de velden van het herhaalprofiel aan.

## Open punten

1. **Volgende stap kiezen** (vraag aan de projectapotheker):
   - (a) beginnen met de website (week 1 van het plan, eerste module kinderdosering), of
   - (b) eerst de 11 stoffen met prioriteit 2 in de doseertabel (macrogol, desloratadine, ijzer,
     nystatine, albendazol/mebendazol, (levo)cetirizine, lactulose, esomeprazol granulaat,
     malariaprofylaxe, ivermectine, ketotifen; zie `docs/kinderdosering-focuslijst.md`). Voor
     (b): ids opzoeken in `/geneesmiddelen.json` van het Kinderformularium, toevoegen aan
     STOFFEN in `ophalen.py` en aan REGELS in `doseertabel_concept.py`, dan valideren.
2. Mosadex-inloggegevens instellen als geheime instelling op de server, samen met de
   projectapotheker, zodra de hosting staat.
3. NKFK benaderen over de licentie voor het gebruik van Kinderformularium-gegevens (doet de
   projectapotheker).
4. Overbrugging: wachten op de casussen.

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
