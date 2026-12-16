"""Stelt de CONCEPT-doseertabel samen voor de module Kinderdosering.

Gebruik:  python3 scripts/kinderformularium/doseertabel_concept.py

Invoer:  data/kinderformularium/doseringen_ruw.json   (zie ophalen.py)
Uitvoer: data/kinderformularium/doseertabel.csv

Elke regel hieronder is een keuze voor de eerste lijn uit de monografie van het
Kinderformularium. Het script zoekt de bijbehorende brontekst op en zet die letterlijk in de
kolom `bron_tekst`. Bestaat de bronregel niet (meer), dan stopt het script, zodat een wijziging
in het Kinderformularium niet ongemerkt blijft.

Validatie: Farmbot rekent alleen met regels die de apotheker heeft gevalideerd. De validaties staan
in validaties.json, gekoppeld aan een vingerafdruk (hash) van de inhoud van de regel op het moment
van valideren (zie validatie.py). Verandert de regel daarna (door een aanpassing hier of doordat
de tekst in het Kinderformularium wijzigt), dan klopt de vingerafdruk niet meer. De status wordt
dan OPNIEUW VALIDEREN en Farmbot rekent er niet mee.

  status  CONCEPT            nog niet gevalideerd
          GEVALIDEERD        gevalideerd, inhoud ongewijzigd
          OPNIEUW VALIDEREN  gevalideerd, maar de inhoud is sindsdien veranderd

Uitvoer ook: data/kinderformularium/doseertabel_ter_validatie.xlsx

Begrippen:
  type   mg/kg/dag    dosis per kg per dag, te verdelen over `giften`
         mg/kg/dosis  dosis per kg per gift
         mg/dag       vaste dagdosis, te verdelen over `giften`
         mg/dosis     vaste dosis per gift
         IE/dag       vaste dagdosis in internationale eenheden (nystatine); maxima dan ook in IE
  leeftijd in maanden (min inclusief, max exclusief); gewicht in kg (idem).
  Bij combinatiepreparaten gaat de dosis over de eerstgenoemde component (zie `component`).
"""

import csv
import json
from pathlib import Path

import validatie

ROOT = Path(__file__).resolve().parents[2]
KF = ROOT / "data/kinderformularium"

KOLOMMEN = [
    "nr", "stof", "component", "indicatie", "route", "lft_min_mnd", "lft_max_mnd", "gew_min_kg", "gew_max_kg",
    "type", "dosis", "dosis_min", "dosis_max", "giften", "max_per_gift_mg", "max_per_dag_mg", "max_per_dag_mg_kg",
    "behandelduur", "opmerking", "afronden_0_5_ml", "status", "gevalideerd_door", "gevalideerd_op",
    "vingerafdruk", "kf_url", "kf_indicatie", "kf_doelgroep", "bron_tekst",
]

J = 12  # maanden per jaar

NAMEN = {
    "amoxicilline": "Amoxicilline", "amoxicilline-clavulaanzuur": "Amoxicilline/clavulaanzuur",
    "flucloxacilline": "Flucloxacilline", "feneticilline": "Feneticilline", "azitromycine": "Azitromycine",
    "claritromycine": "Claritromycine", "cotrimoxazol-sulfamethoxazol-trimethoprim": "Cotrimoxazol",
    "nitrofurantoine": "Nitrofurantoïne", "trimethoprim": "Trimethoprim", "ondansetron": "Ondansetron",
    "prednisolon": "Prednisolon", "ibuprofen": "Ibuprofen", "paracetamol": "Paracetamol",
    # Prioriteit 2
    "macrogol-3350electrolyten": "Macrogol 3350/elektrolyten", "macrogol-4000": "Macrogol 4000",
    "desloratadine": "Desloratadine", "ferrofumaraat-ijzer-oraal": "Ferrofumaraat (ijzer oraal)",
    "nystatine": "Nystatine", "albendazol": "Albendazol", "mebendazol": "Mebendazol",
    "cetirizine": "Cetirizine", "levocetirizine": "Levocetirizine", "lactulose": "Lactulose",
    "esomeprazol": "Esomeprazol", "atovaquonproguanil": "Atovaquon/proguanil", "mefloquine": "Mefloquine",
    "ivermectine-oraal": "Ivermectine", "ketotifen-oraal": "Ketotifen",
}

G = 1000  # mg per g: het Kinderformularium noteert macrogol en lactulose (max) in gram; de tabel rekent in mg
GEEN = ("", "")  # geen leeftijdsgrens in de bron (doelgroep alleen op gewicht)

# (slug, kf_indicatie (begin), kf_route, kf_doelgroep, velden)
REGELS = [
    # ---------- Amoxicilline ----------
    ("amoxicilline", "Bacteriele infecties", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Bacteriële infecties (o.a. otitis media, pneumonie, tonsillitis)", lft=(1, 18 * J),
        type="mg/kg/dag", dosis=50, dmin=40, dmax=60, giften="3", max_dag=1500)),
    ("amoxicilline", "Ernstige bacteriele infecties", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Ernstige bacteriële infecties", lft=(1, 18 * J),
        type="mg/kg/dag", dosis=90, giften="3", max_dag=6000)),
    ("amoxicilline", "Vroege gelokaliseerde en gedissemineerde Lymeziekte", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Lymeziekte (vroeg gelokaliseerd/gedissemineerd)", lft=(1, 18 * J),
        type="mg/kg/dag", dosis=50, giften="3", max_dag=1500)),
    ("amoxicilline", "Endocarditis profylaxe", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Endocarditisprofylaxe (eenmalig, 30–60 min voor de ingreep)", lft=(1, 18 * J),
        type="mg/kg/dosis", dosis=50, giften="1 (eenmalig)", max_gift=2000)),
    # ---------- Amoxicilline/clavulaanzuur ----------
    ("amoxicilline-clavulaanzuur", "Bacteriele infecties", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Bacteriële infecties – preparaat 4:1 (o.a. susp 250/62,5 mg/5 ml, tablet 500/125 mg)",
        component="amoxicilline", lft=(1, 18 * J), type="mg/kg/dag", dosis=50, dmin=40, dmax=60, giften="3",
        max_dag=1500, opm="Clavulaanzuur 12,5 mg/kg/dag (range 10–15), max 375 mg/dag.")),
    ("amoxicilline-clavulaanzuur", "Bacteriele infecties", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Bacteriële infecties – preparaat 8:1", component="amoxicilline", lft=(1, 18 * J),
        type="mg/kg/dag", dosis=50, dmin=40, dmax=60, giften="3", max_dag=1500,
        opm="Clavulaanzuur 6,25 mg/kg/dag (range 5–7,5), max 187,5 mg/dag.")),
    # ---------- Flucloxacilline ----------
    ("flucloxacilline", "Bacteriele infecties", "Oraal", "1 maand tot 12 jaar", dict(
        indicatie="Bacteriële infecties (o.a. impetigo, cellulitis)", lft=(1, 12 * J),
        type="mg/kg/dag", dmin=25, dmax=50, giften="3", max_dag=1500,
        opm="Doseerinterval van 8 uur aanhouden.")),
    ("flucloxacilline", "Bacteriele infecties", "Oraal", "12 jaar tot 18 jaar", dict(
        indicatie="Bacteriële infecties", lft=(12 * J, 18 * J), type="mg/dag", dosis=1500, giften="3")),
    ("flucloxacilline", "Ernstige bacteriele infecties", "Oraal", "1 maand tot 18 jaar en < 30 kg", dict(
        indicatie="Ernstige bacteriële infecties", lft=(1, 18 * J), gew=("", 30),
        type="mg/kg/dag", dosis=100, giften="3", opm="Doseerinterval van 8 uur aanhouden.")),
    ("flucloxacilline", "Ernstige bacteriele infecties", "Oraal", "1 maand tot 18 jaar en ≥ 30 kg", dict(
        indicatie="Ernstige bacteriële infecties", lft=(1, 18 * J), gew=(30, ""),
        type="mg/dag", dosis=3000, giften="3")),
    # ---------- Feneticilline ----------
    ("feneticilline", "Niet ernstige infecties", "Oraal", "1 maand tot 2 jaar", dict(
        indicatie="Niet-ernstige infecties", lft=(1, 2 * J), type="mg/dosis", dosis=62.5, giften="3")),
    ("feneticilline", "Niet ernstige infecties", "Oraal", "2 jaar tot 10 jaar", dict(
        indicatie="Niet-ernstige infecties", lft=(2 * J, 10 * J), type="mg/dosis", dosis=125, giften="3")),
    ("feneticilline", "Niet ernstige infecties", "Oraal", "≥ 10 jaar", dict(
        indicatie="Niet-ernstige infecties", lft=(10 * J, 18 * J), type="mg/dosis", dosis=250, giften="3")),
    ("feneticilline", "Matig ernstige infecties", "Oraal", "1 maand tot 2 jaar", dict(
        indicatie="Matig ernstige infecties", lft=(1, 2 * J), type="mg/dosis", dosis=125, giften="3-6")),
    ("feneticilline", "Matig ernstige infecties", "Oraal", "2 jaar tot 10 jaar", dict(
        indicatie="Matig ernstige infecties", lft=(2 * J, 10 * J), type="mg/dosis", dosis=250, giften="3-6")),
    ("feneticilline", "Matig ernstige infecties", "Oraal", "≥ 10 jaar", dict(
        indicatie="Matig ernstige infecties", lft=(10 * J, 18 * J), type="mg/dosis", dosis=500, giften="3-6")),
    # ---------- Azitromycine ----------
    ("azitromycine", "Bacteriele infecties", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Bacteriële infecties", lft=(1, 18 * J), type="mg/kg/dag", dosis=10, giften="1",
        max_dag=500, duur="3 dagen",
        opm="Alternatief: dag 1 10 mg/kg (max 500 mg), dag 2–5 5 mg/kg/dag (max 250 mg).")),
    ("azitromycine", "Streptokokken faryngitis", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Streptokokkenfaryngitis", lft=(1, 18 * J), type="mg/kg/dag", dmin=10, dmax=20, giften="1",
        max_dag=500, duur="3 dagen")),
    ("azitromycine", "Vroege gelokaliseerde lymeziekte", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Erythema migrans / lymfocytoom", lft=(1, 18 * J), type="mg/kg/dag", dosis=10, giften="1",
        max_dag=500, duur="5 dagen")),
    ("azitromycine", "Profylaxe na een tekenbeet", "Oraal", "< 8 jaar", dict(
        indicatie="Profylaxe na tekenbeet (eenmalig)", lft=(0, 8 * J), type="mg/kg/dosis", dosis=10,
        giften="1 (eenmalig)", max_gift=500,
        opm="Vanaf 8 jaar: doxycycline. Alleen als teek > 24 uur op de huid zat, start binnen 72 uur.")),
    # ---------- Claritromycine ----------
    ("claritromycine", "Bacteriele infecties", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Bacteriële infecties", lft=(1, 18 * J), type="mg/kg/dag", dosis=15, giften="2",
        max_dag=500, opm="Bij ernstige infecties max 1000 mg/dag.")),
    # ---------- Cotrimoxazol ----------
    ("cotrimoxazol-sulfamethoxazol-trimethoprim", "Bacteriele infecties", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Bacteriële infecties", component="trimethoprim", lft=(1, 18 * J), type="mg/kg/dag",
        dosis=6, giften="2", max_dag=320,
        opm="Sulfamethoxazol 30 mg/kg/dag, max 1600 mg/dag. Susp 240 mg/5 ml = 8 mg/ml trimethoprim + "
            "40 mg/ml sulfamethoxazol. Na 14 dagen dosering halveren.")),
    ("cotrimoxazol-sulfamethoxazol-trimethoprim", "Profylaxe van recidiverende urineweginfecties", "Oraal",
     "1 maand tot 18 jaar", dict(
        indicatie="Profylaxe recidiverende urineweg-/luchtweginfecties", component="trimethoprim",
        lft=(1, 18 * J), type="mg/kg/dag", dmin=3, dmax=5, giften="1", max_dag=160,
        opm="Sulfamethoxazol 15–25 mg/kg/dag, max 800 mg/dag.")),
    # ---------- Nitrofurantoïne ----------
    ("nitrofurantoine", "Behandeling ongecompliceerde urineweginfectie", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Ongecompliceerde urineweginfectie", lft=(1, 18 * J), type="mg/kg/dag", dmin=5, dmax=6,
        giften="4", max_dag=200,
        opm="Advies geldt voor de macrokristallijne formulering. Let op: de suspensie 10 mg/ml is "
            "niet macrokristallijn – apotheker beoordeelt.")),
    ("nitrofurantoine", "Behandeling ongecompliceerde urineweginfectie", "Oraal", "≥ 12 jaar", dict(
        indicatie="Ongecompliceerde urineweginfectie", lft=(12 * J, 18 * J), type="mg/dag", dosis=200,
        giften="2", opm="Vanaf 12 jaar noemt het Kinderformularium ook deze vaste dosering.")),
    ("nitrofurantoine", "Profylaxe van recidiverende urineweginfecties", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Profylaxe recidiverende urineweginfecties", lft=(1, 18 * J), type="mg/kg/dag", dosis=2,
        giften="1", max_dag=100, duur="6 maanden", opm="'s Avonds innemen. Macrokristallijne formulering.")),
    # ---------- Trimethoprim ----------
    ("trimethoprim", "Ongecompliceerde urineweginfecties", "Oraal", "3 maanden tot 5 jaar", dict(
        indicatie="Ongecompliceerde urineweginfectie", lft=(3, 5 * J), type="mg/kg/dag", dmin=6, dmax=9,
        giften="2", duur="3–5 dagen")),
    ("trimethoprim", "Ongecompliceerde urineweginfecties", "Oraal", "5 jaar tot 12 jaar", dict(
        indicatie="Ongecompliceerde urineweginfectie", lft=(5 * J, 12 * J), type="mg/kg/dag", dmin=6, dmax=9,
        giften="1-2", duur="3–5 dagen", opm="Bij 1 dd: 's avonds innemen.")),
    ("trimethoprim", "Ongecompliceerde urineweginfecties", "Oraal", "12 jaar tot 18 jaar", dict(
        indicatie="Ongecompliceerde urineweginfectie", lft=(12 * J, 18 * J), type="mg/dag", dosis=300,
        giften="1", duur="3–5 dagen", opm="'s Avonds innemen.")),
    ("trimethoprim", "Onderhoudsbehandeling chronische en profylaxe", "Oraal", "< 5 jaar", dict(
        indicatie="Profylaxe recidiverende urineweginfecties", lft=(0, 5 * J), type="mg/kg/dag", dosis=2,
        giften="1", max_dag=50, opm="'s Avonds innemen.")),
    ("trimethoprim", "Onderhoudsbehandeling chronische en profylaxe", "Oraal", "5 jaar tot 12 jaar", dict(
        indicatie="Profylaxe recidiverende urineweginfecties", lft=(5 * J, 12 * J), type="mg/dag", dosis=50,
        giften="1", opm="'s Avonds innemen.")),
    # ---------- Ondansetron ----------
    ("ondansetron", "Acute gastro-enteritis met braken met dehydratie", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Acute gastro-enteritis met braken en dehydratie", lft=(1, 18 * J), type="mg/kg/dosis",
        dosis=0.1, giften="zo nodig max 3", max_gift=8, opm="Interval minimaal 4 uur.")),
    # ---------- Prednisolon ----------
    ("prednisolon", "Status astmaticus", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Astma-exacerbatie (status astmaticus)", lft=(1, 2 * J), type="mg/kg/dag", dmin=1, dmax=2,
        giften="2", max_dag=20, duur="3–5 dagen",
        opm="Max 20 mg/dag bij < 2 jaar. Bij voorkeur drank. Eerste gift uitgebraakt: opnieuw geven. "
            "Afbouwen niet nodig.")),
    ("prednisolon", "Status astmaticus", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Astma-exacerbatie (status astmaticus)", lft=(2 * J, 5 * J), type="mg/kg/dag", dmin=1, dmax=2,
        giften="2", max_dag=30, duur="3–5 dagen",
        opm="Max 30 mg/dag bij 2–5 jaar. Bij voorkeur drank. Eerste gift uitgebraakt: opnieuw geven. "
            "Afbouwen niet nodig.")),
    ("prednisolon", "Status astmaticus", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Astma-exacerbatie (status astmaticus)", lft=(5 * J, 18 * J), type="mg/kg/dag", dmin=1, dmax=2,
        giften="2", max_dag=40, duur="3–5 dagen",
        opm="Max 40 mg/dag bij > 5 jaar. Bij voorkeur drank. Eerste gift uitgebraakt: opnieuw geven. "
            "Afbouwen niet nodig.")),
    # ---------- Ibuprofen ----------
    ("ibuprofen", "Pijnbestrijding en ontstekingsremming", "Oraal", "3 maanden tot 12 jaar", dict(
        indicatie="Pijn, koorts, ontsteking", lft=(3, 12 * J), type="mg/kg/dosis", dmin=7, dmax=10,
        giften="zo nodig 3-4", max_gift=400, max_dag=1200, max_dag_kg=30,
        opm="Jonge kinderen hebben vaak de bovenkant van de range nodig. Max 1200 mg/dag volgens "
            "NHG-Standaard Pijn M106 tabel 8 (keuze AG 13-12-2026); het Kinderformularium noemt 1600 mg/dag.")),
    ("ibuprofen", "Pijnbestrijding en ontstekingsremming", "Rectaal", "3 maanden tot 12 jaar", dict(
        indicatie="Pijn, koorts, ontsteking", lft=(3, 12 * J), type="mg/kg/dosis", dmin=7, dmax=10,
        giften="zo nodig 3-4", max_dag=1200, max_dag_kg=30,
        opm="Max 1200 mg/dag volgens NHG-Standaard Pijn M106 tabel 8 (keuze AG 13-12-2026). "
            "NHG: rectaal alleen bij uitzondering (magistrale bereiding).")),
    # ---------- Paracetamol ----------
    ("paracetamol", "Milde tot matige pijn; koorts", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Milde tot matige pijn; koorts", lft=(1, 18 * J), type="mg/kg/dosis", dmin=10, dmax=15,
        giften="zo nodig max 4", max_dag=4000, max_dag_kg=60)),
    ("paracetamol", "Milde tot matige pijn; koorts", "Rectaal", "1 maand tot 18 jaar en ≥ 3 kg", dict(
        indicatie="Milde tot matige pijn; koorts", lft=(1, 18 * J), gew=(3, ""), type="mg/kg/dosis",
        dmin=10, dmax=20, giften="zo nodig 3-4", max_dag=4000, max_dag_kg=60)),

    # ======================= Prioriteit 2 (toegevoegd 14-12-2026) =======================
    # ---------- Macrogol 3350/elektrolyten ----------
    ("macrogol-3350electrolyten", "Obstipatie", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Obstipatie (onderhoud)", component="macrogol 3350", lft=(1, 18 * J), type="mg/kg/dag",
        dmin=0.3 * G, dmax=0.8 * G, giften="1 of meer", max_dag_kg=1.5 * G,
        opm="KF noteert 0,3–0,8 g/kg/dag, max 1,5 g/kg/dag. Onderhoudsdosis op geleide van respons "
            "(Bristol 4). Hoger dan 1,5 g/kg/dag: overleg kinder-MDL. De dosis is gram macrogol per kg, "
            "niet per sachet; sachets bestaan in verschillende hoeveelheden (AG 16-12-2026).")),
    ("macrogol-3350electrolyten", "Faecale impactie", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Faecale impactie (desimpactie)", component="macrogol 3350", lft=(1, 18 * J),
        type="mg/kg/dag", dmin=1 * G, dmax=1.5 * G, giften="1 of meer", duur="max 6 dagen",
        opm="KF noteert 1–1,5 g/kg/dag. Daarna doorgaan met de dosering voor obstipatie. De dosis is gram "
            "macrogol per kg, niet per sachet (AG 16-12-2026).")),
    # ---------- Macrogol 4000 ----------
    ("macrogol-4000", "Obstipatie", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Obstipatie (onderhoud)", lft=(1, 18 * J), type="mg/kg/dag",
        dmin=0.3 * G, dmax=0.8 * G, giften="1", max_dag_kg=1.5 * G,
        opm="KF noteert 0,3–0,8 g/kg/dag, max 1,5 g/kg/dag. Onderhoudsdosis op geleide van respons "
            "(Bristol 4). Hoger dan 1,5 g/kg/dag: overleg kinder-MDL.")),
    ("macrogol-4000", "Faecale impactie", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Faecale impactie (desimpactie)", lft=(1, 18 * J), type="mg/kg/dag",
        dmin=1 * G, dmax=1.5 * G, giften="1", duur="max 6 dagen",
        opm="KF noteert 1–1,5 g/kg/dag. Daarna doorgaan met de dosering voor obstipatie.")),
    # ---------- Desloratadine ----------
    ("desloratadine", "Allergische rinitis en chronische urticaria", "Oraal", "6 maanden tot 1 jaar", dict(
        indicatie="Allergische rinitis, chronische urticaria", lft=(6, 1 * J), type="mg/dag", dosis=1, giften="1")),
    ("desloratadine", "Allergische rinitis en chronische urticaria", "Oraal", "1 jaar tot 6 jaar", dict(
        indicatie="Allergische rinitis, chronische urticaria", lft=(1 * J, 6 * J), type="mg/dag", dosis=1.25,
        giften="1")),
    ("desloratadine", "Allergische rinitis en chronische urticaria", "Oraal", "6 jaar tot 12 jaar", dict(
        indicatie="Allergische rinitis, chronische urticaria", lft=(6 * J, 12 * J), type="mg/dag", dosis=2.5,
        giften="1")),
    ("desloratadine", "Allergische rinitis en chronische urticaria", "Oraal", "12 jaar tot 18 jaar", dict(
        indicatie="Allergische rinitis, chronische urticaria", lft=(12 * J, 18 * J), type="mg/dag", dosis=5,
        giften="1")),
    # ---------- Ferrofumaraat ----------
    ("ferrofumaraat-ijzer-oraal", "IJzergebreks anemie", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="IJzergebreksanemie", component="elementair ijzer (Fe2+)", lft=(1, 18 * J),
        type="mg/kg/dag", dosis=1, dmin=1, dmax=3, giften="1", max_dag=60,
        opm="Dosis in mg elementair ijzer: 1 mg Fe2+ = 3 mg ferrofumaraat (KF). Suspensie 20 mg/ml = "
            "20 mg ferrofumaraat per ml (AG 16-12-2026). Start 1 mg/kg/dag, zo nodig "
            "ophogen tot 3 mg/kg/dag. Tussen de maaltijden, niet met melkproducten. Totale duur in "
            "principe max 3 maanden.")),
    # ---------- Nystatine ----------
    ("nystatine", "Candidiasis van mond/keelholte", "Oraal", "a terme neonaat", dict(
        indicatie="Spruw (candidiasis mond/keelholte)", lft=(0, 1), type="IE/dag", dmin=400000, dmax=800000,
        giften="4", duur="tot 1 week na verdwijnen laesies",
        opm="Alternatief: na elke voeding 50.000–100.000 IE, max 800.000 IE/dag.")),
    ("nystatine", "Candidiasis van mond/keelholte", "Oraal", "1 maand tot 1 jaar", dict(
        indicatie="Spruw (candidiasis mond/keelholte)", lft=(1, 1 * J), type="IE/dag", dmin=400000,
        dmax=800000, giften="4", duur="tot 1 week na verdwijnen laesies",
        opm="Alternatief: na elke voeding 50.000–100.000 IE/dosis, max 800.000 IE/dag.")),
    ("nystatine", "Candidiasis van mond/keelholte", "Oraal", "1 jaar tot 18 jaar", dict(
        indicatie="Spruw (candidiasis mond/keelholte)", lft=(1 * J, 18 * J), type="IE/dag", dmin=1600000,
        dmax=2400000, giften="4",
        opm="Over beide zijden van de mond verdelen en zo mogelijk enkele minuten in de mond houden.")),
    # ---------- Albendazol ----------
    ("albendazol", "Ascariasis, enterobiasis en mijnworminfecties", "Oraal", "1 jaar tot 18 jaar", dict(
        indicatie="Ascariasis, enterobiasis, mijnworminfecties", lft=(1 * J, 18 * J), type="mg/kg/dosis",
        dosis=15, giften="1 (eenmalig)", max_gift=400, opm="Bij enterobiasis: herhalen na 14 dagen.")),
    ("albendazol", "Trichuriasis", "Oraal", "1 jaar tot 18 jaar", dict(
        indicatie="Trichuriasis", lft=(1 * J, 18 * J), type="mg/kg/dag", dosis=15, giften="1", max_dag=400,
        duur="3 dagen")),
    ("albendazol", "Giardia lamblia", "Oraal", "1 jaar tot 18 jaar", dict(
        indicatie="Giardiasis", lft=(1 * J, 18 * J), type="mg/kg/dag", dosis=15, giften="1", max_dag=400,
        duur="5 dagen")),
    ("albendazol", "Larva migrans cutanea", "Oraal", "1 jaar tot 18 jaar", dict(
        indicatie="Larva migrans cutanea", lft=(1 * J, 18 * J), type="mg/kg/dag", dosis=20, giften="1",
        max_dag=400, duur="5 dagen")),
    # ---------- Mebendazol ----------
    ("mebendazol", "Enterobiasis", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Enterobiasis (aarsmaden)", lft=(1, 18 * J), type="mg/dosis", dosis=100,
        giften="1 op dag 0 en dag 14",
        opm="Zo nodig kuur herhalen. Jonger dan 2 jaar alleen als hygiënische maatregelen niet helpen.")),
    ("mebendazol", "Ascariasis, trichuriasis, toxocariasis en mijnworminfecties", "Oraal", "1 maand tot 18 jaar",
     dict(indicatie="Ascariasis, trichuriasis, toxocariasis, mijnworminfecties", lft=(1, 18 * J), type="mg/dag",
          dosis=200, giften="2", duur="3 dagen")),
    # ---------- Cetirizine ----------
    ("cetirizine", "Symptomatische behandeling van allergische rinitis", "Oraal", "1 jaar tot 2 jaar", dict(
        indicatie="Allergische rinitis, chronische urticaria, acute voedselallergie", lft=(1 * J, 2 * J),
        type="mg/kg/dag", dosis=0.5, giften="2", max_dag=5)),
    ("cetirizine", "Symptomatische behandeling van allergische rinitis", "Oraal", "2 jaar tot 6 jaar", dict(
        indicatie="Allergische rinitis, chronische urticaria, acute voedselallergie", lft=(2 * J, 6 * J),
        type="mg/dag", dosis=5, giften="1-2",
        opm="Chronische urticaria: zo nodig tot max 4× de dagdosering. Drank bevat propyleenglycol.")),
    ("cetirizine", "Symptomatische behandeling van allergische rinitis", "Oraal", "6 jaar tot 12 jaar", dict(
        indicatie="Allergische rinitis, chronische urticaria, acute voedselallergie", lft=(6 * J, 12 * J),
        type="mg/dag", dosis=10, giften="1-2",
        opm="Chronische urticaria: zo nodig tot max 4× de dagdosering. Drank bevat propyleenglycol.")),
    ("cetirizine", "Symptomatische behandeling van allergische rinitis", "Oraal", "12 jaar tot 18 jaar", dict(
        indicatie="Allergische rinitis, chronische urticaria, acute voedselallergie", lft=(12 * J, 18 * J),
        type="mg/dag", dosis=10, giften="1",
        opm="Chronische urticaria: zo nodig tot max 4× de dagdosering. Drank bevat propyleenglycol.")),
    # ---------- Levocetirizine ----------
    ("levocetirizine", "Symptomatische behandeling van allergische rinitis", "Oraal", "1 jaar tot 2 jaar", dict(
        indicatie="Allergische rinitis, chronische urticaria", lft=(1 * J, 2 * J), type="mg/kg/dag",
        dosis=0.25, giften="2", max_dag=2.5)),
    ("levocetirizine", "Symptomatische behandeling van allergische rinitis", "Oraal", "2 jaar tot 6 jaar", dict(
        indicatie="Allergische rinitis, chronische urticaria", lft=(2 * J, 6 * J), type="mg/dag", dosis=2.5,
        giften="2", opm="Chronische urticaria: zo nodig tot max 4× de dagdosering.")),
    ("levocetirizine", "Symptomatische behandeling van allergische rinitis", "Oraal", "6 jaar tot 18 jaar", dict(
        indicatie="Allergische rinitis, chronische urticaria", lft=(6 * J, 18 * J), type="mg/dag", dosis=5,
        giften="1", opm="Chronische urticaria: zo nodig tot max 4× de dagdosering.")),
    # ---------- Lactulose ----------
    ("lactulose", "Obstipatie", "Oraal", "1 maand tot 7 maanden", dict(
        indicatie="Obstipatie", lft=(1, 7), type="mg/kg/dag", dmin=350, dmax=700, giften="1-2")),
    ("lactulose", "Obstipatie", "Oraal", "7 maanden tot 18 jaar", dict(
        indicatie="Obstipatie", lft=(7, 18 * J), type="mg/kg/dag", dmin=600, dmax=2000, giften="1-2",
        max_dag=66 * G, opm="KF: max 66 g/dag. Na enkele dagen de dosis verlagen naar behoefte.")),
    # ---------- Esomeprazol (oraal; granulaat 10 mg) ----------
    ("esomeprazol", "Gastro-oesofageale reflux ziekte", "Oraal", "1 maand tot 12 jaar en 5 tot 10 kg", dict(
        indicatie="Gastro-oesofageale refluxziekte", lft=(1, 12 * J), gew=(5, 10), type="mg/dag", dosis=5,
        giften="1", opm="Vaste dosering, niet per kg.")),
    ("esomeprazol", "Gastro-oesofageale reflux ziekte", "Oraal", "1 maand tot 12 jaar en ≥ 10 kg", dict(
        indicatie="Gastro-oesofageale refluxziekte", lft=(1, 12 * J), gew=(10, ""), type="mg/dag", dosis=10,
        giften="1", duur="tot 8 weken", opm="Maagsapresistente granules.")),
    ("esomeprazol", "Gastro-oesofageale reflux ziekte", "Oraal", "12 jaar tot 18 jaar", dict(
        indicatie="Gastro-oesofageale refluxziekte", lft=(12 * J, 18 * J), type="mg/dag", dosis=20, giften="1",
        duur="max 4 weken", opm="Bij recidiverende klachten onderhoud 20 mg 1× per dag.")),
    ("esomeprazol", "Reflux oesophagitis", "Oraal", "1 maand tot 12 jaar en 5 tot 10 kg", dict(
        indicatie="Refluxoesofagitis", lft=(1, 12 * J), gew=(5, 10), type="mg/dag", dosis=5, giften="1")),
    ("esomeprazol", "Reflux oesophagitis", "Oraal", "1 maand tot 12 jaar en 10 tot 20 kg", dict(
        indicatie="Refluxoesofagitis", lft=(1, 12 * J), gew=(10, 20), type="mg/dag", dosis=10, giften="1")),
    ("esomeprazol", "Reflux oesophagitis", "Oraal", "1 maand tot 12 jaar en ≥ 20 kg", dict(
        indicatie="Refluxoesofagitis", lft=(1, 12 * J), gew=(20, ""), type="mg/dag", dmin=10, dmax=20,
        giften="1", duur="8 weken", opm="Maagsapresistente granules.")),
    ("esomeprazol", "Reflux oesophagitis", "Oraal", "12 jaar tot 18 jaar", dict(
        indicatie="Refluxoesofagitis", lft=(12 * J, 18 * J), type="mg/dag", dosis=40, giften="1",
        duur="4–8 weken", opm="Daarna eventueel onderhoud 20 mg/dag.")),
    # ---------- Atovaquon/proguanil (profylaxe) ----------
    ("atovaquonproguanil", "Profylaxe malaria", "Oraal", "5 tot 9 kg", dict(
        indicatie="Malariaprofylaxe", component="atovaquon", lft=GEEN, gew=(5, 9), type="mg/dag", dosis=31.25,
        giften="1", opm="Proguanil 12,5 mg/dag. Start 24–48 uur voor vertrek, tijdens verblijf, tot 7 dagen na "
                        "terugkeer.")),
    ("atovaquonproguanil", "Profylaxe malaria", "Oraal", "9 tot 11 kg", dict(
        indicatie="Malariaprofylaxe", component="atovaquon", lft=GEEN, gew=(9, 11), type="mg/dag", dosis=46.875,
        giften="1", opm="Proguanil 18,75 mg/dag. Start 24–48 uur voor vertrek, tijdens verblijf, tot 7 dagen na "
                        "terugkeer.")),
    ("atovaquonproguanil", "Profylaxe malaria", "Oraal", "11 tot 21 kg", dict(
        indicatie="Malariaprofylaxe", component="atovaquon", lft=GEEN, gew=(11, 21), type="mg/dag", dosis=62.5,
        giften="1", opm="Proguanil 25 mg/dag. Start 24–48 uur voor vertrek, tijdens verblijf, tot 7 dagen na "
                        "terugkeer.")),
    ("atovaquonproguanil", "Profylaxe malaria", "Oraal", "21 tot 31 kg", dict(
        indicatie="Malariaprofylaxe", component="atovaquon", lft=GEEN, gew=(21, 31), type="mg/dag", dosis=125,
        giften="1", opm="Proguanil 50 mg/dag. Start 24–48 uur voor vertrek, tijdens verblijf, tot 7 dagen na "
                        "terugkeer.")),
    ("atovaquonproguanil", "Profylaxe malaria", "Oraal", "31 tot 41 kg", dict(
        indicatie="Malariaprofylaxe", component="atovaquon", lft=GEEN, gew=(31, 41), type="mg/dag", dosis=187.5,
        giften="1", opm="Proguanil 75 mg/dag. Start 24–48 uur voor vertrek, tijdens verblijf, tot 7 dagen na "
                        "terugkeer.")),
    ("atovaquonproguanil", "Profylaxe malaria", "Oraal", "≥ 41 kg", dict(
        indicatie="Malariaprofylaxe", component="atovaquon", lft=GEEN, gew=(41, ""), type="mg/dag", dosis=250,
        giften="1", opm="Proguanil 100 mg/dag. Start 24–48 uur voor vertrek, tijdens verblijf, tot 7 dagen na "
                        "terugkeer.")),
    # ---------- Mefloquine (profylaxe) ----------
    ("mefloquine", "Profylaxe malaria", "Oraal", "≥ 5 kg", dict(
        indicatie="Malariaprofylaxe", lft=GEEN, gew=(5, ""), type="mg/kg/dosis", dosis=5, giften="1× per week",
        duur="tot 4 weken na terugkeer",
        opm="KF: 5–20 kg 62,5 mg; >20–30 kg 125 mg; >30–45 kg 187,5 mg; >45 kg 250 mg per week. Start 10 dagen "
            "voor vertrek (dosis op dag -10 en -3), anders oplaaddosis op dag 1, 2, 3 en 8. Tablet mag gebroken "
            "en in drank gesuspendeerd worden.")),
    # ---------- Ivermectine ----------
    ("ivermectine-oraal", "Strongylo", "Oraal", "1 maand tot 18 jaar", dict(
        indicatie="Scabiës, strongyloïdiasis", lft=(1, 18 * J), type="mg/kg/dosis", dosis=0.2,
        giften="1 (eenmalig)",
        opm="Zo nodig herhalen na 7–14 dagen. Onder 15 kg geen geschikte toedieningsvorm: alleen zonder "
            "alternatief, apotheker beoordeelt vorm en wijze.")),
    # ---------- Ketotifen (oraal) ----------
    ("ketotifen-oraal", "Allergische huidaandoeningen", "Oraal", "6 maanden tot 3 jaar", dict(
        indicatie="Allergische huidaandoeningen, allergische rinitis, profylaxe allergisch astma",
        lft=(6, 3 * J), type="mg/dag", dosis=1, giften="2")),
    ("ketotifen-oraal", "Allergische huidaandoeningen", "Oraal", "3 jaar tot 6 jaar", dict(
        indicatie="Allergische huidaandoeningen, allergische rinitis, profylaxe allergisch astma",
        lft=(3 * J, 6 * J), type="mg/dag", dmin=1, dmax=2, giften="2")),
    ("ketotifen-oraal", "Allergische huidaandoeningen", "Oraal", "6 jaar tot 18 jaar", dict(
        indicatie="Allergische huidaandoeningen, allergische rinitis, profylaxe allergisch astma",
        lft=(6 * J, 18 * J), type="mg/dag", dmin=2, dmax=4, giften="2",
        opm="Bij snel slaperig: starten met ½ tablet 1 mg 's avonds, opbouwen in ca. 5 dagen.")),
]


# Validaties staan in data/kinderformularium/validaties.json, gekoppeld aan de vingerafdruk van de
# regel (zie validatie.py). Een nieuwe validatie vastleggen: scripts/kinderformularium/valideer.py.
VALIDATIE_BESTAND = KF / "validaties.json"

# Velden die meetellen voor de vingerafdruk: alles wat de dosis of de bron bepaalt.
VINGERAFDRUK_VELDEN = [k for k in KOLOMMEN if k not in (
    "nr", "status", "gevalideerd_door", "gevalideerd_op", "vingerafdruk", "afronden_0_5_ml")]


def vingerafdruk(regel):
    return validatie.vingerafdruk(regel, VINGERAFDRUK_VELDEN)


def schrijf_excel(uit, pad, kolommen=None):
    kolommen = kolommen or KOLOMMEN
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Doseertabel"
    ws.append(kolommen)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3864")
        c.alignment = Alignment(wrap_text=True, vertical="top")
    kleur = {"GEVALIDEERD": "C6EFCE", "CONCEPT": "FFF2CC", "OPNIEUW VALIDEREN": "F8CBAD",
             "BRONREGEL NIET GEVALIDEERD": "F8CBAD"}
    for r in uit:
        rij = []
        for k in kolommen:
            v = r[k]
            if isinstance(v, float) and v.is_integer():
                v = int(v)
            rij.append(v)
        ws.append(rij)
        st = ws.cell(ws.max_row, kolommen.index("status") + 1)
        st.fill = PatternFill("solid", fgColor=kleur[r["status"]])
    ws.freeze_panes = "D2"
    breed = {"indicatie": 40, "opmerking": 45, "bron_tekst": 80, "kf_url": 40, "stof": 24,
             "kf_indicatie": 30, "kf_doelgroep": 24, "giften": 14, "gevalideerd_door": 26,
             "advies": 42, "grenzen": 60, "waarschuwing": 60, "leeftijd": 22, "gewicht_mediaan_kg": 14,
             "mg_kg_per_gift": 13, "mg_kg_per_dag_bij_max": 13}
    from openpyxl.utils import get_column_letter
    for i, k in enumerate(kolommen, 1):
        ws.column_dimensions[get_column_letter(i)].width = breed.get(k, 11)
    wb.save(pad)


def main():
    ruw = json.loads((KF / "doseringen_ruw.json").read_text(encoding="utf-8"))
    uit = []
    for slug, kf_ind, route, doelgroep, v in REGELS:
        mono = ruw[slug]
        bron = [r for r in mono["regels"]
                if r["indicatie"].startswith(kf_ind) and r["route"] == route and r["doelgroep"] == doelgroep]
        if len(bron) != 1:
            raise SystemExit(f"Bronregel niet (eenduidig) gevonden: {slug} | {kf_ind} | {route} | {doelgroep}")
        b = bron[0]
        uit.append(dict(
            stof=NAMEN[slug], component=v.get("component", ""), indicatie=v["indicatie"], route=route,
            lft_min_mnd=v["lft"][0], lft_max_mnd=v["lft"][1],
            gew_min_kg=v.get("gew", ("", ""))[0], gew_max_kg=v.get("gew", ("", ""))[1],
            type=v["type"], dosis=v.get("dosis", ""), dosis_min=v.get("dmin", ""), dosis_max=v.get("dmax", ""),
            giften=v["giften"], max_per_gift_mg=v.get("max_gift", ""), max_per_dag_mg=v.get("max_dag", ""), max_per_dag_mg_kg=v.get("max_dag_kg", ""),
            behandelduur=v.get("duur", ""), opmerking=v.get("opm", ""),
            # Een vaste dosis in mg (bijv. 2,5 mg desloratadine) wordt niet afgerond; een dosis per kg
            # wel, ook als er geen range is (besluit AG 13-12-2026).
            afronden_0_5_ml="ja" if "/kg/" in v["type"] else "nee",
            status="CONCEPT", gevalideerd_door="", gevalideerd_op="", vingerafdruk="",
            kf_url=mono["url"], kf_indicatie=b["indicatie"], kf_doelgroep=b["doelgroep"],
            bron_tekst=" // ".join(b["dosering"])))
        r = uit[-1]
        r["nr"] = len(uit)
        r["vingerafdruk"] = vingerafdruk(r)
    validatie.pas_toe(uit, VALIDATIE_BESTAND, validatie.IDENTITEIT["doseertabel"])
    with open(KF / "doseertabel.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, KOLOMMEN)
        w.writeheader()
        w.writerows(uit)
    schrijf_excel(uit, KF / "doseertabel_ter_validatie.xlsx")
    telling = {}
    for r in uit:
        telling[r["status"]] = telling.get(r["status"], 0) + 1
    print(f"{len(uit)} regels, {len({r['stof'] for r in uit})} stoffen -> {KF / 'doseertabel.csv'}")
    print("status:", telling)


if __name__ == "__main__":
    main()
