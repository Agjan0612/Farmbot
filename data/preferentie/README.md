# Preferentielijsten

Actuele lijsten met preferente geneesmiddelen van **Menzis**, **VGZ** en **Zilveren Kruis**,
opgehaald van de openbare pagina's voor apotheken en omgezet naar één tabel.

## Bijwerken

```bash
node scripts/preferentie/ophalen.mjs        # haalt de nieuwste Excel-bestanden op naar bron/
python3 scripts/preferentie/normaliseer.py  # maakt de CSV-bestanden hieronder
```

Verzekeraars publiceren meestal maandelijks een nieuwe lijst. In Farmbot draait dit straks
automatisch, bijvoorbeeld elke nacht.

## Bestanden

| Bestand | Inhoud |
|---|---|
| `preferent.csv` | Alle preferente middelen per verzekeraar: de **huidige** lijst en de **komende** lijst (per 1 januari 2027). Per regel: stof, sterkte, ZI-nummer, leverancier, ingangs- en einddatum, PRK en ATC (als de verzekeraar die geeft). |
| `zk-vervangend.csv` | Zilveren Kruis: per preferent ZI-nummer de **tijdelijk aangewezen vervangers** bij niet-leverbaarheid. |
| `menzis-leveringsproblemen.csv` | Menzis: preferente middelen met gemelde leveringsproblemen en de verwachte leverweek. |
| `overzicht.json` | Welke bronbestanden zijn gebruikt (huidig, komend of niet gebruikt), en de losse opmerkingen onderaan de lijsten (bijvoorbeeld "bicalutamide 150 mg wordt niet vergoed"). |
| `bron/` | De originele Excel-bestanden van de verzekeraars. |

**Let op bij gebruik**
- Kijk altijd naar de **ingangs- en einddatum per regel**, niet alleen naar de lijst. Een regel
  kan in de huidige lijst staan terwijl de preferentie al is afgelopen. Voorbeeld: esomeprazol
  20 mg van Sun bij Zilveren Kruis liep tot 30-04-2026.
- VGZ heeft per regel een **conditie** (voetnoot), bijvoorbeeld "alleen voor verzekerden van 18 jaar
  en ouder" of "alleen voor nieuwe gebruikers". De tekst van de voetnoten staat bovenaan de
  VGZ-lijst in `bron/`.
- Een paar regels in de komende lijsten hebben nog geen ZI-nummer (bij de verzekeraar "n.n.b.").

## Regels bij niet-leverbaarheid per verzekeraar

| Verzekeraar | Regel | Bron |
|---|---|---|
| **Zilveren Kruis** | Niet leverbaar betekent: zowel bij de fabrikant als bij de eigen volgesorteerde groothandel niet beschikbaar. Tijdens het onderzoek van Zilveren Kruis mag je tijdelijk afwijken; in de declaratie vermeld je **"Logistieke Noodzaak"**. Is er een tijdelijk alternatief aangewezen, lever dan dat (`zk-vervangend.csv`). Is er geen alternatief aangewezen, dan kies je zelf het merk, behalve (in eerste instantie) het spécialité. | Bijlage "Uitvoering Preferentiebeleid" bij de overeenkomst 2025–2026 (`bron/`, pdf) |
| **VGZ** | Is het aangewezen middel niet verkrijgbaar, dan mag je uitwijken naar **het voorgaande preferente middel of het goedkoopste middel uit de Z-index**. Zodra het aangewezen middel weer beschikbaar is, stap je terug. | Kop van de VGZ-lijst |
| **Menzis** | **Interne afspraak: geen afwijking van het preferentiebeleid.** Uitwijken gaat via een andere sterkte, vorm of stof van een preferent middel. Menzis publiceert zelf wel een lijst met leveringsproblemen; volgens de tekst op die lijst (november 2026) mag je voor die middelen een andere generieke variant leveren die wel beschikbaar is. Zie de open vraag in `docs/PLAN.md`. | Afspraak apotheek; `menzis-leveringsproblemen.csv` |

Zilveren Kruis meldt daarnaast dat het zijn preferente middelen ook aanvinkt in **tabel 161 van de
Z-index** (G-Standaard). Mogelijk is die informatie dus ook in Sanday beschikbaar.

## Bronnen

- Menzis: <https://www.menzis.nl/zorgaanbieders/zorgsoorten/farmaceutische-zorg/contractering/preferentiebeleid>
- VGZ: <https://www.cooperatievgz.nl/zorgaanbieders/farmaceutische-zorg/beleid/preferentiebeleid>
- Zilveren Kruis: <https://www.zilverenkruis.nl/zorgaanbieders/zorgsoort/extramurale-farmacie/preferente-geneesmiddelen>
