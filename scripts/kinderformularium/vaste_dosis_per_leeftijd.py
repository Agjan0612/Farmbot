"""Leidt een tabel met vaste doseringen per leeftijdscategorie af (paracetamol, ibuprofen).

Gebruik:  python3 scripts/kinderformularium/vaste_dosis_per_leeftijd.py

Keuze AG (13-12-2026, projectapotheker): in de eerste lijn werken we bij paracetamol en ibuprofen
met een vaste dosis per leeftijd. Noch het Kinderformularium noch de NHG-Standaard Pijn geeft zo'n
tabel; beide doseren op gewicht. Farmbot leidt de tabel daarom af (optie a):

  1. Grenzen per gift en per dag komen uit de doseertabel (Kinderformularium, met de AG-keuze voor
     ibuprofen max 1200 mg/dag uit de NHG-Standaard Pijn). Het script leest ze uit doseertabel.csv,
     dus een wijziging daar werkt hier door.
  2. Per leeftijdspunt uit de TNO/LUMC-tabel neemt het script het mediane gewicht van meisjes en
     jongens. De dosis moet voor BEIDE gewichten binnen de grenzen vallen.
  3. Kandidaten: elke sterkte uit sterktes_eerste_lijn.csv (zetpil/tablet: 1 stuk, en een halve
     tablet als `halveren` = ja; drank: stappen van 0,5 ml). Een kandidaat is geldig als
       - mg/kg per gift tussen min en max ligt (lichtste én zwaarste mediaan),
       - de dosis niet boven het maximum per gift komt,
       - er een aantal giften per dag is (uit de toegestane set) waarbij het dagmaximum (per kg bij
         het lichtste gewicht, en absoluut) niet wordt overschreden.
     Paracetamol oraal: past binnen de KF-range (10-15 mg/kg/gift) niets, dan geldt de NHG-grens:
     tot 20 mg/kg/gift bij max 3 giften per dag (gemarkeerd met NHG-GRENS; besluit AG 13-12-2026).
     Het minimum is zacht: past er binnen de range niets, dan mag de dosis tot 10% onder het
     minimum per gift (gemarkeerd met LET OP). Het maximum is altijd hard.
  4. Keuze: de geldige kandidaat met mg/kg per gift (bij het gemiddelde van beide medianen) het
     dichtst bij het midden van de range. Dus niet naar het maximum toe (spelregel KF). Het aantal
     giften is het hoogste toegestane aantal dat binnen het dagmaximum blijft ("zo nodig max N x").
  5. Opeenvolgende leeftijdspunten met dezelfde uitkomst worden samengevoegd tot één categorie.
     Een leeftijdspunt geldt van die leeftijd tot het volgende punt; "4 t/m 6 mnd" betekent dus
     4, 5 of 6 maanden oud (tot 9 maanden, het volgende punt in de TNO/LUMC-tabel is 9 maanden:
     zie lft_min_mnd en lft_max_mnd, max exclusief).

Uitvoer: data/kinderformularium/vaste_dosis_per_leeftijd.csv en .xlsx. Validatie gaat zoals bij de
doseertabel: python3 scripts/kinderformularium/valideer.py --tabel vaste_dosis "<naam>" <regels>
"""

import csv
from pathlib import Path

import validatie

ROOT = Path(__file__).resolve().parents[2]
KF = ROOT / "data/kinderformularium"

# Welke doseertabelregel (nr) levert de grenzen per stof en route, en welke toedieningsvormen.
PRODUCTEN = [
    # stof, route, doseertabel-nr, toedieningsvormen, toegestane giften per dag, vanaf/tot leeftijd (mnd)
    ("paracetamol", "Rectaal", 39, ["zetpil"], (3, 4), 1, 13 * 12),
    ("paracetamol", "Oraal", 38, ["drank", "tablet"], (3, 4), 1, 13 * 12),
    ("ibuprofen", "Oraal", 36, ["drank", "tablet"], (3, 4), 3, 12 * 12),
]

# Minimale leeftijd per toedieningsvorm (maanden). Tabletten pas vanaf 6 jaar: jongere kinderen
# krijgen alleen drank of een zetpil (besluit AG 13-12-2026).
VORM_MIN_LEEFTIJD = {"tablet": 6 * 12}

# Ruimere bovengrens per gift als binnen de KF-range niets past (besluit AG 13-12-2026):
# paracetamol oraal volgens de NHG-Standaard Pijn tabel 4: 60 mg/kg/dag in 3-4 giften, dus bij
# maximaal 3 giften per dag tot 20 mg/kg per gift (Kinderformularium: 15 mg/kg per gift).
UITBREIDING = {
    ("paracetamol", "Oraal"): dict(dmax=20, giften=(3,), bron="NHG-Standaard Pijn M106 tabel 4"),
}
# Bij ibuprofen rectaal geen vaste tabel: volgens de NHG alleen bij uitzondering (magistraal).

# Bekende afwijkingen van de bijsluiter: (stof, vorm, leeftijd in maanden) -> opmerking. Geldt voor
# de categorie waar die leeftijd in valt. Besluit AG 14-12-2026: bij 8 jaar de NHG-grens volgen.
AFWIJKING_BIJSLUITER = {
    ("paracetamol", "tablet", 8 * 12): "Bij 8 jaar wijkt dit af van de bijsluiter (Teva 500 mg: ½ tablet bij "
                                       "6-9 jaar); Farmbot volgt de NHG-grens (besluit AG 14-12-2026).",
}

WAARSCHUWINGEN = {
    "paracetamol": "Niet combineren of afwisselen met een NSAID (NHG-Standaard Pijn).",
    "ibuprofen": "Geen NSAID bij waterpokken of gordelroos; niet combineren of afwisselen met "
                 "paracetamol (NHG-Standaard Pijn). Bij voorkeur max 3 dagen.",
    ("paracetamol", "drank"): "Sinaspril stroop niet bij < 5 jaar; Sanias drank en Daro stroop wel (NHG).",
}

KOLOMMEN = [
    "nr", "stof", "route", "toedieningsvorm", "sterkte", "leeftijd", "lft_min_mnd", "lft_max_mnd",
    "gewicht_mediaan_kg", "dosis_per_gift_mg", "volume_ml", "max_giften_per_dag", "advies",
    "mg_kg_per_gift", "mg_kg_per_dag_bij_max", "grenzen", "waarschuwing", "doseertabel_nr",
    "doseertabel_status", "status", "gevalideerd_door", "gevalideerd_op", "vingerafdruk",
]


def getal(x):
    return float(x) if x not in ("", None) else None


def fmt(x):
    return f"{x:.1f}".replace(".", ",").replace(",0", "") if x is not None else ""


def lees_gewicht():
    punten = {}
    for r in csv.DictReader(open(KF / "gewicht_naar_leeftijd.csv", encoding="utf-8")):
        m = int(r["leeftijd_maanden"])
        punten.setdefault(m, {"label": r["leeftijd"], "kg": []})["kg"].append(float(r["gewicht_kg"]))
    return [(m, punten[m]["label"], min(punten[m]["kg"]), max(punten[m]["kg"])) for m in sorted(punten)]


def kandidaten(stof, vormen):
    for r in csv.DictReader(open(KF / "sterktes_eerste_lijn.csv", encoding="utf-8")):
        if r["stof"] != stof or r["toedieningsvorm"] not in vormen:
            continue
        mg = float(r["sterkte_mg"])
        if r["per_ml"] == "ml":
            for stap in range(1, 81):  # 0,5 tot 40 ml
                ml = stap / 2
                yield r["toedieningsvorm"], f"{fmt(mg)} mg/ml", mg * ml, ml
        else:
            yield r["toedieningsvorm"], f"{fmt(mg)} mg", mg, None
            if r.get("halveren") == "ja":
                yield r["toedieningsvorm"], f"{fmt(mg)} mg", mg / 2, "½"


ZACHTE_ONDERGRENS = 0.9  # mag tot 10% onder het minimum per gift, alleen als niets binnen de range past


def kies(regel, giften_set, vorm_kandidaten, licht, zwaar, uitbreiding=None):
    """Geeft (score, vorm, sterkte, mg, ml, max_giften, markering) of None.

    Stappen, de eerste die iets oplevert wint:
      1. binnen de range van de doseertabel (Kinderformularium);
      2. alleen als er een UITBREIDING is: tot de ruimere bovengrens per gift van die bron, met
         minder giften per dag (markering "NHG");
      3. zachte ondergrens: tot 10% onder het minimum per gift (markering "ONDER").
    Het dagmaximum (per kg en absoluut) en het maximum per gift in mg zijn altijd hard.
    """
    dmin, dmax = getal(regel["dosis_min"]), getal(regel["dosis_max"])
    max_gift = getal(regel["max_per_gift_mg"])
    max_dag = getal(regel["max_per_dag_mg"])
    max_dag_kg = getal(regel["max_per_dag_mg_kg"])
    midden = (dmin + dmax) / 2
    gem = (licht + zwaar) / 2
    stappen = [(dmin, dmax, giften_set, "")]
    if uitbreiding:
        stappen.append((dmin, uitbreiding["dmax"], uitbreiding["giften"], "NHG"))
    stappen.append((dmin * ZACHTE_ONDERGRENS, dmax, giften_set, "ONDER"))
    for ondergrens, bovengrens, giften, markering in stappen:
        beste = None
        for vorm, sterkte, mg, ml in vorm_kandidaten:
            if mg / zwaar < ondergrens - 1e-9 or mg / licht > bovengrens + 1e-9:
                continue
            if max_gift and mg > max_gift:
                continue
            n_ok = [n for n in giften
                    if (not max_dag_kg or n * mg / licht <= max_dag_kg + 1e-9) and (not max_dag or n * mg <= max_dag)]
            if not n_ok:
                continue
            score = abs(mg / gem - midden)
            if beste is None or score < beste[0]:
                m = markering
                if markering == "ONDER" and mg / zwaar >= dmin:
                    m = ""
                if markering == "NHG" and mg / licht <= dmax:
                    m = ""
                beste = (score, vorm, sterkte, mg, ml, max(n_ok), m)
        if beste:
            return beste
    return None


def leeftijd_label(van, tot):
    """van inclusief, tot exclusief (maanden) -> '4 t/m 6 mnd', '2 t/m 3 jaar', '9 mnd t/m 5 jaar'."""
    if tot <= 24:
        return f"{van} mnd" if tot - van == 1 else f"{van} t/m {tot - 1} mnd"
    laatste_jaar = tot // 12 - 1
    if van < 24:
        return f"{van} mnd t/m {laatste_jaar} jaar"
    eerste = van // 12
    return f"{eerste} jaar" if eerste == laatste_jaar else f"{eerste} t/m {laatste_jaar} jaar"


def vingerafdruk(r):
    velden = [k for k in KOLOMMEN if k not in ("nr", "status", "gevalideerd_door", "gevalideerd_op", "vingerafdruk",
                                                "doseertabel_status")]
    return validatie.vingerafdruk(r, velden)


def main():
    dt = {int(r["nr"]): r for r in csv.DictReader(open(KF / "doseertabel.csv", encoding="utf-8"))}
    punten = lees_gewicht()
    uit = []
    for stof, route, nr, vormen, giften_set, lft_van, lft_tot in PRODUCTEN:
        regel = dt[nr]
        grenzen = (f"{fmt(getal(regel['dosis_min']))}–{fmt(getal(regel['dosis_max']))} mg/kg/gift; "
                   f"max {fmt(getal(regel['max_per_dag_mg_kg']))} mg/kg/dag"
                   + (f"; max {fmt(getal(regel['max_per_gift_mg']))} mg/gift" if regel["max_per_gift_mg"] else "")
                   + (f"; max {fmt(getal(regel['max_per_dag_mg']))} mg/dag" if regel["max_per_dag_mg"] else "")
                   + f" (doseertabel #{nr})")
        for vorm in vormen:
            cands = [c for c in kandidaten(stof, [vorm])]
            groepen = []
            for i, (m, label, licht, zwaar) in enumerate(punten):
                if m < max(lft_van, VORM_MIN_LEEFTIJD.get(vorm, 0)) or m >= lft_tot:
                    continue
                volgende = punten[i + 1][0] if i + 1 < len(punten) else 18 * 12
                b = kies(regel, giften_set, cands, licht, zwaar, UITBREIDING.get((stof, route)))
                sleutel = (b[2], b[3], b[5], b[6]) if b else None
                if groepen and groepen[-1]["sleutel"] == sleutel:
                    g = groepen[-1]
                    g["tot"], g["tot_label"] = volgende, label
                    g["licht"], g["zwaar"] = min(g["licht"], licht), max(g["zwaar"], zwaar)
                else:
                    groepen.append(dict(sleutel=sleutel, b=b, van=m, tot=volgende, van_label=label,
                                        tot_label=label, licht=licht, zwaar=zwaar))
            for g in groepen:
                b = g["b"]
                leeftijd = leeftijd_label(g["van"], g["tot"])
                r = dict(stof=stof.capitalize(), route=route, toedieningsvorm=vorm, leeftijd=leeftijd,
                         lft_min_mnd=g["van"], lft_max_mnd=g["tot"],
                         gewicht_mediaan_kg=f"{fmt(g['licht'])}–{fmt(g['zwaar'])}", grenzen=grenzen,
                         doseertabel_nr=nr, doseertabel_status=regel["status"],
                         waarschuwing=" ".join(w for w in (
                             WAARSCHUWINGEN.get(stof), WAARSCHUWINGEN.get((stof, vorm)),
                             *(t for (st, vo, m), t in AFWIJKING_BIJSLUITER.items()
                               if st == stof and vo == vorm and g["van"] <= m < g["tot"])) if w))
                if b:
                    _, _, sterkte, mg, ml, n, markering = b
                    if ml == "½":
                        eenheid, ml = f"½ {vorm} {sterkte} ({fmt(mg)} mg)", None
                    else:
                        eenheid = f"{fmt(ml)} ml ({fmt(mg)} mg)" if ml else f"1 {vorm} {fmt(mg)} mg"
                    advies = f"{eenheid}, zo nodig max {n}x per dag"
                    if markering == "NHG":
                        u = UITBREIDING[(stof, route)]
                        advies += (f" | NHG-GRENS: bij {fmt(g['licht'])} kg {fmt(mg / g['licht'])} mg/kg/gift, boven het "
                                   f"KF-maximum van {fmt(getal(regel['dosis_max']))}; toegestaan tot {fmt(u['dmax'])} "
                                   f"mg/kg/gift bij max {max(u['giften'])}x per dag ({u['bron']})")
                    if markering == "ONDER":
                        advies += (f" | LET OP: bij {fmt(g['zwaar'])} kg {fmt(mg / g['zwaar'])} mg/kg/gift, net onder "
                                   f"het minimum van {fmt(getal(regel['dosis_min']))} (max 10% eronder; geen sterkte past binnen de range)")
                    r.update(sterkte=sterkte, dosis_per_gift_mg=fmt(mg), volume_ml=fmt(ml),
                             max_giften_per_dag=n, advies=advies,
                             mg_kg_per_gift=f"{fmt(mg / g['zwaar'])}–{fmt(mg / g['licht'])}",
                             mg_kg_per_dag_bij_max=f"{fmt(n * mg / g['zwaar'])}–{fmt(n * mg / g['licht'])}")
                else:
                    r.update(sterkte="", dosis_per_gift_mg="", volume_ml="", max_giften_per_dag="",
                             advies=f"GEEN passende {vorm}: doseer op gewicht of kies een andere vorm",
                             mg_kg_per_gift="", mg_kg_per_dag_bij_max="")
                uit.append(r)

    for i, r in enumerate(uit, 1):
        r["nr"] = i
        r["vingerafdruk"] = vingerafdruk(r)
    validatie.pas_toe(uit, KF / "validaties_vaste_dosis.json", validatie.IDENTITEIT["vaste_dosis"])
    for r in uit:
        # Een vaste dosis is alleen bruikbaar als de bronregel in de doseertabel ook gevalideerd is.
        if r["status"] == "GEVALIDEERD" and r["doseertabel_status"] != "GEVALIDEERD":
            r["status"] = "BRONREGEL NIET GEVALIDEERD"

    with open(KF / "vaste_dosis_per_leeftijd.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, KOLOMMEN)
        w.writeheader()
        w.writerows(uit)
    from doseertabel_concept import schrijf_excel
    schrijf_excel(uit, KF / "vaste_dosis_per_leeftijd.xlsx", KOLOMMEN)
    telling = {}
    for r in uit:
        telling[r["status"]] = telling.get(r["status"], 0) + 1
    print(f"{len(uit)} regels -> {KF / 'vaste_dosis_per_leeftijd.csv'}; status: {telling}")
    for r in uit if "-v" in __import__("sys").argv else []:
        print(f"{r['nr']:>2} {r['stof']:11} {r['toedieningsvorm']:7} {r['leeftijd']:24} {r['gewicht_mediaan_kg']:>10} kg  "
              f"{r['advies']:45} {r['mg_kg_per_gift']:>10} mg/kg/gift  {r['mg_kg_per_dag_bij_max']:>9} mg/kg/dag")


if __name__ == "__main__":
    main()
