# Kinderdosering: welke middelen eerst?

**Bron:** geanonimiseerde Sanday-export van verstrekkingen aan kinderen van 0–12 jaar in één
apotheek, aanschrijfdatum 31-08-2026 t/m 11-12-2026 (ruim 3 maanden).
**Omvang:** 545 verstrekkingen aan 284 kinderen. 17 regels met dosering "IMM" (ampullen voor
direct gebruik, geen patiëntdosering) zijn weggelaten.
**Analyse:** `scripts/analyse/kinderverstrekkingen.py`. Dat script kun je ook op de export van
een andere apotheek draaien. De export zelf staat niet in de repository.

## Conclusie

Farmbot moet rekenen bij middelen waarvan de dosis afhangt van **gewicht of leeftijd**, die
meestal als **drank, suspensie of sachet** worden gegeven en vaak als **eerste uitgifte**
binnenkomen. Dat geldt voor 195 van de 545 verstrekkingen (36%). Het grootste deel van de rest
is huidzalf of -crème (165), neusspray (30) of oog- en oordruppels (14). Daarbij valt niets uit te
rekenen.

- **Prioriteit 1 (13 stoffen, 98 verstrekkingen):** de antibiotica en de acute middelen. Hier
  doet de rekenhulp ertoe: mg/kg, omrekenen naar ml en afronden. Deze middelen gaan in de
  eerste versie.
- **Prioriteit 2 (11 stoffen, 97 verstrekkingen):** leeftijds- of gewichtsafhankelijk, maar
  eenvoudiger. Macrogol is in aantallen zelfs het grootst. Deze middelen gaan in de eerste
  versie als dat in de tijd past, en anders in de tweede.
- **Overig (77 verstrekkingen):** inhalatoren, ADHD-middelen, anti-epileptica en
  benzodiazepinen. Die hebben een vaste dosering of worden door een specialist ingesteld en
  getitreerd. Geen rekenhulp; hooguit later een controle op de maximale dosis.

## Prioriteit 1: in de eerste versie

| Stof | Verstr. | Kinderen | 1e uitgifte | Leeftijd | Gebruikte producten en sterktes |
|---|---:|---:|---:|---|---|
| Amoxicilline | 35 | 31 | 24 | 0–12 | susp 125 mg/5 ml, susp 250 mg/5 ml (ook "forte"), disper tablet 500 mg, capsule 500 mg |
| Amoxicilline/clavulaanzuur | 13 | 12 | 8 | 0–10 | susp 250/62,5 mg/5 ml, tablet 500/125 mg |
| Flucloxacilline | 13 | 9 | 8 | 0–5 | Floxapen susp 125 mg/5 ml |
| Azitromycine | 10 | 4 | 2 | 1–8 | susp 200 mg/5 ml (één kind met profylaxe 3× per week) |
| Ondansetron | 9 | 8 | 8 | 0–10 | stroop 0,8 mg/ml, orodispergeerbare tablet 4 mg |
| Feneticilline | 4 | 3 | 3 | 1–6 | Broxil susp 125 mg/5 ml |
| Claritromycine | 3 | 3 | 3 | 1–5 | granulaat voor susp 250 mg/5 ml |
| Cotrimoxazol | 3 | 2 | 2 | 3–5 | susp 240 mg/5 ml |
| Prednisolon | 3 | 3 | 3 | 5–7 | drank 5 mg/ml en 1 mg/ml (bereiding) |
| Ibuprofen | 2 | 2 | 2 | 3–4 | susp 20 mg/ml |
| Paracetamol | 1 | 1 | 1 | 8 | zetpil 240 mg |
| Nitrofurantoïne | 1 | 1 | 1 | 6 | susp 10 mg/ml |
| Trimethoprim | 1 | 1 | 1 | 0 | drank 10 mg/ml |

Ibuprofen en paracetamol komen weinig voor op recept, want ze worden meestal zelf gekocht. Er
komen wel veel vragen over aan de balie. Bovendien is paracetamol vaak het middel naast een
antibioticum.

## Prioriteit 2: eerste versie als het past, anders de tweede

| Stof | Verstr. | Kinderen | 1e uitgifte | Leeftijd | Gebruikte producten en sterktes |
|---|---:|---:|---:|---|---|
| Macrogol (± elektrolyten) | 41 | 31 | 10 | 0–11 | Forlax Junior 4 g, macrogol/elektrolyten 6,9 g en 13,7 g, macrogolum 4000 poeder (los) |
| Desloratadine | 17 | 15 | 9 | 1–12 | drank 0,5 mg/ml, orodispergeerbare tablet 2,5 mg, tablet 5 mg |
| IJzer (ferrofumaraat) | 8 | 3 | 2 | 0–5 | susp 20 mg/ml |
| Nystatine | 7 | 6 | 5 | 0–4 | susp 100.000 IE/ml |
| Albendazol/mebendazol | 6 | 5 | 5 | 1–12 | Eskazole 400 mg, mebendazol 100 mg |
| Cetirizine/levocetirizine | 4 | 4 | 2 | 2–12 | drank 1 mg/ml en 0,5 mg/ml, tablet 5 mg |
| Lactulose | 4 | 3 | 3 | 0–2 | stroop 667–670 mg/ml |
| Esomeprazol granulaat | 4 | 3 | 2 | 0–4 | granulaat 10 mg in sachet |
| Malariaprofylaxe | 3 | 3 | 3 | 0–5 | atovaquon/proguanil 62,5/25 mg, mefloquine 250 mg |
| Ivermectine | 2 | 2 | 2 | 6–8 | tablet 3 mg |
| Ketotifen | 1 | 1 | 0 | 3 | stroop 0,2 mg/ml |

Malariaprofylaxe en ivermectine zijn klein in aantallen, maar ze worden op gewicht gedoseerd en
zijn foutgevoelig. Ze passen bij de groep asielzoekers (RMA), die 47 van de verstrekkingen
uitmaakt.

## Overig: geen rekenhulp

| Groep | Verstr. | Waarom niet |
|---|---:|---|
| Salbutamol en inhalatiecorticosteroïden | 38 | Vaste dosering. Hier helpt eerder een check op voorzetkamer en inhalatietechniek. |
| Methylfenidaat e.d. | 21 | Ingesteld en getitreerd door de specialist, vooral herhaalrecepten. |
| Anti-epileptica en benzodiazepinen/midazolam | 18 | Ingesteld door de specialist. |
| Huid, neus, oog en oor | 209 | Geen berekening nodig. |

## Wat dit betekent voor de doseertabel

1. **Eerste versie: 13 stoffen uit prioriteit 1**, met precies de sterktes uit de tabel. Per
   stof komen de indicaties erbij die in de eerste lijn spelen, bijvoorbeeld amoxicilline bij
   otitis media, pneumonie en tonsillitis. De doseringen komen uit het Kinderformularium en jij
   valideert ze als apotheker.
2. **Tweede stap: prioriteit 2.** Begin met macrogol en desloratadine, die komen het vaakst voor.
3. **Afronding (besloten):** Farmbot rekent op 0,1 ml nauwkeurig en stelt een afronding op 0,5 ml
   voor als dat veilig kan: binnen de bandbreedte, onder de maximale dosis en maximaal 10%
   afwijking. Zie `docs/PLAN.md` §4.2.
4. **Controle op het recept:** de export heeft de voorgeschreven dosering ("3D3,5ML"). Farmbot
   kan die later naast de berekende bandbreedte leggen en laten zien of de dosering binnen,
   onder of boven de bandbreedte valt.
