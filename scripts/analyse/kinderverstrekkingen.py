"""Welke kindermiddelen verdienen een plek in de module Kinderdosering?

Gebruik:  python3 scripts/analyse/kinderverstrekkingen.py <verstrekkingen.xlsx>

Invoer: een Sanday-export van verstrekkingen aan kinderen (kolommen o.a. Patiëntnummer,
Leeftijd, Uitgiftetype, Productnaam, ATC, Dosering). Gebruik een geanonimiseerde export en
zet die NIET in de repository.

Uitvoer: per stofgroep het aantal verstrekkingen, kinderen, eerste uitgiften, leeftijden en de
meest gebruikte producten, gesorteerd op prioriteit. Er worden geen patiëntgegevens getoond.
"""

import sys

import pandas as pd

# (stofgroep, prioriteit, ATC-patroon, optioneel patroon op productnaam)
# Prioriteit 1: gewichts-/leeftijdsafhankelijk, vloeibaar, acute eerstelijns kuur.
# Prioriteit 2: wel leeftijds- of gewichtsafhankelijk, maar eenvoudiger of minder vaak.
# Overig: vaste dosering of door specialist ingesteld; geen rekenhulp nodig.
GROEPEN = [
    ("Amoxicilline", 1, r"^J01CA04", None),
    ("Amoxicilline/clavulaanzuur", 1, r"^J01CR02", None),
    ("Flucloxacilline", 1, r"^J01CF05", None),
    ("Feneticilline", 1, r"^J01CE05", None),
    ("Azitromycine", 1, r"^J01FA10", None),
    ("Claritromycine", 1, r"^J01FA09", None),
    ("Cotrimoxazol", 1, r"^J01EE01", None),
    ("Nitrofurantoïne", 1, r"^J01XE01", None),
    ("Trimethoprim", 1, r"^J01EA01", None),
    ("Ondansetron", 1, r"^A04AA01", None),
    ("Prednisolon (drank)", 1, r"^H02AB06", None),
    ("Ibuprofen", 1, r"^M01AE01", None),
    ("Paracetamol", 1, r"^N02BE01", None),
    ("Macrogol (± elektrolyten)", 2, r"^(A06AD15|A06AD65|Z$)", r"MACROGOL|FORLAX|MOVICOLON|MOLAXOLE"),
    ("Desloratadine", 2, r"^R06AX27", None),
    ("IJzer (ferrofumaraat)", 2, r"^B03AA02", None),
    ("Nystatine suspensie", 2, r"^A07AA02", None),
    ("Albendazol/mebendazol", 2, r"^P02CA0[13]", None),
    ("Cetirizine/levocetirizine", 2, r"^R06AE0[79]", None),
    ("Lactulose", 2, r"^A06AD11", None),
    ("Esomeprazol granulaat", 2, r"^A02BC05", None),
    ("Malariaprofylaxe", 2, r"^P01B", None),
    ("Ivermectine", 2, r"^P02CF01", None),
    ("Ketotifen", 2, r"^R06AX17", None),
    ("Salbutamol (inhalatie)", 3, r"^R03AC02", None),
    ("Inhalatiecorticosteroïden", 3, r"^R03BA", None),
    ("Methylfenidaat e.d.", 3, r"^N06BA", None),
    ("Anti-epileptica", 3, r"^N03", None),
    ("Benzodiazepinen/midazolam", 3, r"^(N05BA|N05CD08)", None),
]


def main(pad):
    df = pd.read_excel(pad, dtype=str)
    df["Leeftijd"] = df["Leeftijd"].astype(int)
    # "IMM" = direct gebruik (ampullen voor de dokterstas/praktijk), geen patiëntdosering.
    df = df[df["Dosering"].fillna("") != "IMM"]
    rijen = []
    for naam, prio, atc, pn in GROEPEN:
        m = df["ATC"].fillna("").str.match(atc)
        if pn:
            m &= df["Productnaam"].str.contains(pn, regex=True)
        d = df[m]
        if d.empty:
            continue
        rijen.append(dict(
            prioriteit=prio, stofgroep=naam, verstrekkingen=len(d), kinderen=d["Patiëntnummer"].nunique(),
            eerste_uitgifte=int((d["Uitgiftetype"] == "EU").sum()),
            leeftijd=f"{d['Leeftijd'].min()}–{d['Leeftijd'].max()}", onder_6_jaar=int((d["Leeftijd"] < 6).sum()),
            producten="; ".join(d["Productnaam"].value_counts().index[:4])))
    out = pd.DataFrame(rijen).sort_values(["prioriteit", "verstrekkingen"], ascending=[True, False])
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 120)
    print(f"{len(df)} verstrekkingen (excl. IMM), {df['Patiëntnummer'].nunique()} kinderen")
    for p in (1, 2, 3):
        print(f"prioriteit {p}: {out[out.prioriteit == p].verstrekkingen.sum()} verstrekkingen")
    print(out.to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
