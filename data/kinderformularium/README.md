# Kinderformularium: doseringen en gewicht naar leeftijd

Bron: het Kinderformularium van het NKFK (<https://www.kinderformularium.nl>). Opgehaald op
13 december 2026 (prioriteit 1) en 14 december 2026 (prioriteit 2; prioriteit 1 toen opnieuw opgehaald, ongewijzigd).

## Bestanden

| Bestand | Inhoud |
|---|---|
| `doseertabel_ter_validatie.xlsx` | **De doseertabel in Excel, om te lezen en te valideren.** 84 regels voor 28 stoffen (prioriteit 1 en 2). De kolom `status` is groen (gevalideerd), geel (concept) of oranje (opnieuw valideren). |
| `vaste_dosis_per_leeftijd.xlsx` / `.csv` | **Vaste dosis per leeftijd** voor paracetamol (zetpil, drank, tablet) en ibuprofen (drank, tablet). Afgeleid door Farmbot, zie hieronder. |
| `sterktes_eerste_lijn.csv` | De sterktes die Farmbot kent voor de vaste dosis per leeftijd. |
| `validaties_vaste_dosis.json` | Validaties van de tabel met vaste dosis per leeftijd. |
| `validaties.json` | Wie welke regel wanneer heeft gevalideerd, met de vingerafdruk van de regel op dat moment. |
| `doseertabel.csv` | Dezelfde tabel als CSV, voor Farmbot. |
| `doseringen_ruw.json` | Alle doseerregels uit de 28 monografieën (alle indicaties, toedieningswegen en doelgroepen), letterlijk zoals in het Kinderformularium. |
| `gewicht_naar_leeftijd.csv` | Mediaan gewicht, lengte en lichaamsoppervlak naar leeftijd, voor jongens en meisjes (0 maanden – 18 jaar). |
| `bronnen.json` | Welke pagina's zijn opgehaald, en wanneer. |

Bijwerken:

```bash
python3 scripts/kinderformularium/ophalen.py            # haalt monografieën en gewichtstabel op
python3 scripts/kinderformularium/doseertabel_concept.py  # stelt de doseertabel samen (csv + xlsx)
python3 scripts/kinderformularium/vaste_dosis_per_leeftijd.py  # leidt de vaste dosis per leeftijd af
python3 scripts/kinderformularium/valideer.py "<naam>" 1-37 2026-12-13  # legt een validatie vast
python3 scripts/kinderformularium/valideer.py --tabel vaste_dosis "<naam>" 1-49
```

Het tweede script stopt als een gekozen bronregel niet meer in het Kinderformularium staat. Zo
valt een wijziging in een monografie altijd op.

## Hoe de doseertabel werkt

- Elke regel is één combinatie van **stof, indicatie, toedieningsweg en doelgroep** (leeftijd in
  maanden, eventueel gewicht). De kolom `bron_tekst` bevat de tekst letterlijk uit het
  Kinderformularium, zodat je elke regel kunt controleren.
- `type` zegt hoe de dosis werkt: `mg/kg/dag` (verdelen over de giften), `mg/kg/dosis`, `mg/dag`
  of `mg/dosis` (vast).
- `dosis` is het standaardadvies, `dosis_min` en `dosis_max` zijn de range. Die range is de
  bandbreedte voor de veilige afronding op 0,5 ml. Bij een vaste dosis in mg (`type`
  mg/dag of mg/dosis) staat `afronden_0_5_ml` op nee: dan rondt Farmbot niet af. Een dosis per kg
  zonder range mag wel worden afgerond, binnen 10% en onder de maxima (besluit AG 13-12-2026).
- Maxima: `max_per_gift_mg`, `max_per_dag_mg` en `max_per_dag_mg_kg`. Bij ibuprofen en
  paracetamol gelden zowel een maximum per kg als een absoluut maximum.
- Bij combinatiepreparaten (amoxicilline/clavulaanzuur, cotrimoxazol) gaat de dosis over de
  component in `component`. De andere component staat in `opmerking`.
- **Status.** Farmbot rekent alleen met regels die op **GEVALIDEERD** staan.
  - Bij het valideren wordt een vingerafdruk van de regel vastgelegd (stof, indicatie, doelgroep,
    dosis, maxima, opmerking en de letterlijke brontekst).
  - Verandert daarna iets, hier of in het Kinderformularium, dan wordt de status
    **OPNIEUW VALIDEREN** en rekent Farmbot niet meer met die regel.
  - Stand 16-12-2026: alle 84 regels gevalideerd door A. Janse (projectapotheker). Ook de 49
    regels met vaste dosis per leeftijd zijn gevalideerd.
  - Validaties zijn gekoppeld aan de inhoud van een regel (vingerafdruk), niet aan het
    regelnummer. Komt er een regel bij, dan blijven de andere regels gevalideerd.
  - Een vaste dosis per leeftijd krijgt de status BRONREGEL NIET GEVALIDEERD als de regel in de
    doseertabel waar hij op steunt niet (meer) gevalideerd is. Farmbot gebruikt hem dan niet.

## Spelregels uit het Kinderformularium zelf

Deze regels neemt Farmbot over in de berekening:

1. **Notatie:** het Kinderformularium noteert de totale dagdosering, dan het aantal giften en
   dan de maximale dagdosering ("Wijze noteren dosis").
2. **Maximale dosering:** de berekende dosis mag de maximale dosis niet overschrijden. Is de
   berekende dosis lager dan het maximum, dan mag je **niet ophogen tot het maximum**
   ("Maximale dosering – interpretatie").
3. **Range:** bij een range (bijvoorbeeld 40–60 mg/kg/dag) doseer je op basis van klinische
   respons en indicatie.
4. **Vanaf 12 jaar:** de apotheker vraagt het gewicht na. Vanaf 12 jaar en 40 kg kan voor de
   meeste middelen de volwassenendosering gelden. Onder 12 jaar en/of onder 40 kg volgt een
   dosisberekening ("Medicatiebewaking", uit de KNMP-richtlijn).

## Gewicht schatten op leeftijd

De pagina "Schatten van gewicht op basis van leeftijd" geeft **mediane** waarden voor gewicht,
lengte en lichaamsoppervlak, per leeftijd en per geslacht. Als bron noemt de pagina:
TNO/LUMC, Groeidiagram jongens/meisjes, 0–15 maanden en 1–21 jaar, 2010. Lichaamsoppervlak volgens
Mosteller. Dit is de schaal die de apotheek gebruikt (bevestigd 13-12-2026).

**Let op:** het NKFK schrijft er nadrukkelijk bij dat deze tabellen bedoeld zijn **voor de
controle van kinderdoseringen door apothekers**, en *niet* om de dosis voor een kind te
berekenen. Het werkelijke gewicht kan flink afwijken van de mediaan.

**Besluit (13-12-2026, projectapotheker):** Farmbot mag bij een onbekend gewicht toch een dosis
voorstellen op basis van het geschatte gewicht. Die dosis is altijd duidelijk gemarkeerd als
GESCHAT, ook in de tekst voor Sanday.

## Gebruik van de inhoud

De doseringen zijn eigendom van het NKFK. Dit is een interne rekenhulp die naar het
Kinderformularium verwijst. Vraag het NKFK of dit gebruik binnen de voorwaarden valt, en of
er een licentie of datakoppeling is (zie `docs/PLAN.md`).

## Vaste dosis per leeftijd (paracetamol, ibuprofen)

In de eerste lijn doseren we paracetamol en ibuprofen meestal met een vaste dosis per leeftijd.
Het Kinderformularium en de NHG-Standaard Pijn geven geen vaste dosis per leeftijd. Daarom leidt
Farmbot die zelf af (keuze AG, 13-12-2026):

- **Grenzen:** uit de doseertabel (Kinderformularium).
  - Paracetamol oraal: 10–15 mg/kg per gift. Rectaal: 10–20 mg/kg per gift. Altijd max
    60 mg/kg/dag en 4 g/dag.
  - Ibuprofen: 7–10 mg/kg per gift, max 30 mg/kg/dag, 400 mg per gift en **1200 mg/dag** (NHG,
    keuze AG).
- **Gewicht:** het mediane gewicht per leeftijd voor meisjes en jongens (TNO/LUMC). De dosis moet
  voor beide passen.
- **Sterktes:** zetpil 60, 120, 240, 500 en 1000 mg; tablet 500 mg, ook als halve tablet (250 mg);
  drank 24 mg/ml (paracetamol) en 20 mg/ml (ibuprofen); ibuprofen tablet 200 en 400 mg.
- **Tabletten pas vanaf 6 jaar.** Jongere kinderen krijgen alleen drank of een zetpil (besluit AG
  13-12-2026).
- **Keuze:** de sterkte of het volume (in stappen van 0,5 ml) het dichtst bij het midden van de
  range, en het hoogste aantal giften per dag dat binnen het dagmaximum blijft.
- **Paracetamol oraal, NHG-grens:** past binnen 10–15 mg/kg per gift niets, dan mag tot 20 mg/kg
  per gift bij maximaal 3 giften per dag (NHG-Standaard Pijn tabel 4; besluit AG 13-12-2026).
  Gemarkeerd met NHG-GRENS.
- **Maximum is hard, minimum is zacht.** Past er binnen de range geen enkele sterkte, dan mag de
  dosis tot 10% onder het minimum per gift, met de markering LET OP. Voorbeeld: paracetamolzetpil
  240 mg bij 7 jaar is 9,8 mg/kg per gift.
- **Een bekend gewicht gaat voor.** Wijkt het gewicht sterk af van de mediaan, dan rekent Farmbot
  op gewicht.
- **Waarschuwingen (NHG):**
  - paracetamol en NSAID niet combineren of afwisselen;
  - geen NSAID bij waterpokken of gordelroos;
  - Sinaspril stroop niet bij kinderen onder de 5 jaar;
  - ibuprofen bij voorkeur maximaal 3 dagen, rectaal alleen bij uitzondering (daarom geen vaste
    tabel voor ibuprofen rectaal).
