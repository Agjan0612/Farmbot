# Kinderformularium: doseringen en gewicht naar leeftijd

Bron: het Kinderformularium van het NKFK (<https://www.kinderformularium.nl>). Opgehaald op
13 december 2026.

## Bestanden

| Bestand | Inhoud |
|---|---|
| `doseertabel_ter_validatie.xlsx` | **De conceptversie van de doseertabel, om te valideren.** 39 regels voor de 13 stoffen met prioriteit 1. Vul per regel `gevalideerd_door` en `gevalideerd_op` in (geel). |
| `doseertabel.csv` | Dezelfde tabel als CSV, voor Farmbot. |
| `doseringen_ruw.json` | Alle doseerregels uit de 13 monografieën (alle indicaties, toedieningswegen en doelgroepen), letterlijk zoals in het Kinderformularium. |
| `gewicht_naar_leeftijd.csv` | Mediaan gewicht, lengte en lichaamsoppervlak naar leeftijd, voor jongens en meisjes (0 maanden – 18 jaar). |
| `bronnen.json` | Welke pagina's zijn opgehaald, en wanneer. |

Bijwerken:

```bash
python3 scripts/kinderformularium/ophalen.py            # haalt monografieën en gewichtstabel op
python3 scripts/kinderformularium/doseertabel_concept.py  # stelt de concept-doseertabel samen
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
  bandbreedte voor de veilige afronding op 0,5 ml.
- Maxima: `max_per_gift_mg`, `max_per_dag_mg` en `max_per_dag_mg_kg`. Bij ibuprofen en
  paracetamol gelden zowel een maximum per kg als een absoluut maximum.
- Bij combinatiepreparaten (amoxicilline/clavulaanzuur, cotrimoxazol) gaat de dosis over de
  component in `component`. De andere component staat in `opmerking`.
- **Status: CONCEPT.** Farmbot rekent pas met een regel als die is gevalideerd.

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
