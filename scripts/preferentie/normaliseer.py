"""Zet de opgehaalde preferentielijsten om naar één uniforme tabel.

Gebruik:  python3 scripts/preferentie/normaliseer.py [--peildatum JJJJ-MM-DD]

Invoer:   data/preferentie/bron/*.xlsx|xlsm   (zie ophalen.mjs)
Uitvoer:  data/preferentie/preferent.csv               alle verzekeraars, huidige en komende lijst
          data/preferentie/zk-vervangend.csv           Zilveren Kruis: tijdelijk aangewezen vervangers
          data/preferentie/menzis-leveringsproblemen.csv  Menzis: gemelde leveringsproblemen (nieuwste)
          data/preferentie/overzicht.json              welke bestanden zijn gebruikt, en als wat

Per verzekeraar wordt per soort lijst de nieuwste lijst gekozen die op de peildatum geldt
("huidig") en de eerstvolgende lijst die daarna ingaat ("komend"). Elke regel houdt daarnaast
zijn eigen ingangs- en einddatum, zodat Farmbot per datum kan bepalen wat preferent is.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[2]
BRON = ROOT / "data/preferentie/bron"
UIT = ROOT / "data/preferentie"

MAANDEN = {m: i + 1 for i, m in enumerate(
    "januari februari maart april mei juni juli augustus september oktober november december".split())}

KOLOMMEN = ["verzekeraar", "lijst", "lijst_geldig_vanaf", "stof", "sterkte", "toedieningsweg",
            "artikelnaam", "zi", "leverancier", "ingang", "einde", "prk", "atc", "opmerking", "bronbestand"]


# ---------- hulpfuncties ----------

def schoon(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return re.sub(r"\s+", " ", str(v)).strip()


def datum(v) -> str:
    """Zet datetime, '01.01.2026', '01-01-2027' of '1 januari 2027' om naar JJJJ-MM-DD."""
    if v is None or v == "":
        return ""
    if isinstance(v, (dt.datetime, dt.date)):
        return v.strftime("%Y-%m-%d")
    s = schoon(v).lower()
    m = re.search(r"(\d{1,2})[.\-/](\d{1,2})[.\-/](\d{4})", s)
    if m:
        d, mnd, j = map(int, m.groups())
        return f"{j:04d}-{mnd:02d}-{d:02d}"
    m = re.search(r"(\d{1,2})\s+([a-z]+)\s+(\d{4})", s)
    if m and m.group(2) in MAANDEN:
        return f"{int(m.group(3)):04d}-{MAANDEN[m.group(2)]:02d}-{int(m.group(1)):02d}"
    return ""


def zi_nummers(v) -> list[str]:
    """'16975553/15276783' -> ['16975553', '15276783']; altijd 8 cijfers.
    Een plaatshouder als 99999999 ("nog niet bekend") wordt weggelaten."""
    return [n.zfill(8) for n in re.findall(r"\d{6,8}", schoon(v)) if n != "99999999"]


def zi_of_leeg(v, stof) -> list[str]:
    """Zoals zi_nummers, maar levert één lege ZI op als er wel een stof is maar (nog) geen ZI."""
    return zi_nummers(v) or ([""] if schoon(stof) else [])


def rijen(ws):
    return [list(r) for r in ws.iter_rows(values_only=True)]


def kop_index(rows, test) -> int:
    for i, r in enumerate(rows[:30]):
        cellen = [schoon(c).lower() for c in r]
        if test(cellen):
            return i
    return -1


def kolom(kop: list[str], *namen) -> int:
    for naam in namen:
        for i, c in enumerate(kop):
            if c.startswith(naam):
                return i
    return -1


def cel(r, i):
    return r[i] if 0 <= i < len(r) else None


def kopteksten(rows, tot: int) -> str:
    return " ".join(schoon(c) for r in rows[:tot] for c in r if c is not None)


# ---------- lezers per bronsoort ----------

def lees_menzis_preferent(rows, k, bestand):
    kop = [schoon(c).lower() for c in rows[k]]
    i = dict(stof=kolom(kop, "werkzame stof"), weg=kolom(kop, "toedieningsweg"), sterkte=kolom(kop, "sterkte"),
             lev=kolom(kop, "preferente leverancier"), zi=kolom(kop, "z-indexnummer"), begin=kolom(kop, "ingangsdatum"),
             eind=kolom(kop, "einddatum"), opm=kolom(kop, "bijzonderheden", "opmerking"))
    for r in rows[k + 1:]:
        for zi in zi_of_leeg(cel(r, i["zi"]), cel(r, i["stof"])):
            yield dict(stof=schoon(cel(r, i["stof"])), sterkte=schoon(cel(r, i["sterkte"])),
                       toedieningsweg=schoon(cel(r, i["weg"])), artikelnaam="", zi=zi,
                       leverancier=schoon(cel(r, i["lev"])), ingang=datum(cel(r, i["begin"])),
                       einde=datum(cel(r, i["eind"])), prk="", atc="", opmerking=schoon(cel(r, i["opm"])))


def lees_vgz(rows, k, bestand):
    kop = [schoon(c).lower() for c in rows[k]]
    i = dict(zi=kolom(kop, "zi-nummer", "artikel-nummer"), naam=kolom(kop, "zi-omschrijving", "artikelnaam"),
             cond=kolom(kop, "conditie"), lev=kolom(kop, "fabrikant"),
             stof=kolom(kop, "cluster id-omschrijving", "werkzame stof"), begin=kolom(kop, "ingangsdatum"),
             eind=kolom(kop, "einddatum"), atc=kolom(kop, "atc"), prk=kolom(kop, "prk-code", "geclusterde prk"))
    for r in rows[k + 1:]:
        for zi in zi_of_leeg(cel(r, i["zi"]), cel(r, i["stof"])):
            cond = schoon(cel(r, i["cond"]))
            yield dict(stof=schoon(cel(r, i["stof"])), sterkte="", toedieningsweg="",
                       artikelnaam=schoon(cel(r, i["naam"])), zi=zi, leverancier=schoon(cel(r, i["lev"])),
                       ingang=datum(cel(r, i["begin"])), einde=datum(cel(r, i["eind"])),
                       prk=schoon(cel(r, i["prk"])), atc=schoon(cel(r, i["atc"])),
                       opmerking=f"voetnoot {cond} (zie lijst)" if cond else "")


def lees_zk_preferent(rows, k, bestand):
    kop = [schoon(c).lower() for c in rows[k]]
    i = dict(stof=kolom(kop, "stof"), sterkte=kolom(kop, "sterkte"), weg=kolom(kop, "toepassing"),
             lev=kolom(kop, "leverancier"), zi=kolom(kop, "zi nummer"), begin=kolom(kop, "begin"),
             eind=kolom(kop, "eind"), atc=kolom(kop, "atc"), prk=kolom(kop, "prk1"), naam=kolom(kop, "naam artikel"))
    for r in rows[k + 1:]:
        for zi in zi_of_leeg(cel(r, i["zi"]), cel(r, i["stof"])):
            naam = schoon(cel(r, i["naam"]))
            yield dict(stof=schoon(cel(r, i["stof"])), sterkte=schoon(cel(r, i["sterkte"])),
                       toedieningsweg=schoon(cel(r, i["weg"])), artikelnaam="" if naam.lower() == "n.n.b." else naam, zi=zi,
                       leverancier=schoon(cel(r, i["lev"])), ingang=datum(cel(r, i["begin"])),
                       einde=datum(cel(r, i["eind"])), prk=schoon(cel(r, i["prk"])), atc=schoon(cel(r, i["atc"])),
                       opmerking="")


def geldig_vanaf(verzekeraar, soort, tekst, bestand) -> str:
    t = tekst.lower()
    pogingen = [
        r"(?:lijst\s+)?per\s+(\d{1,2}\s+[a-z]+\s+\d{4})",   # Menzis: "Lijst per 1 December 2026"
        r"vanaf\s+(\d{2}-\d{2}-\d{4})",                     # VGZ 2027: "vanaf 01-01-2027"
        r"d\.d\.\s+(\d{2}-\d{2}-\d{4})",                    # ZK: "d.d. 22-10-2026"
        r"vanaf\s+(\d{1,2}\s+[a-z]+\s+\d{4})",              # VGZ: "vanaf 1 januari 2025"
    ]
    for p in pogingen:
        m = re.search(p, re.sub(r"\s+", " ", t))
        if m and datum(m.group(1)):
            d = datum(m.group(1))
            # ZK publiceert de lijst voor een volgend jaar vooraf ("2027 e.v."): die geldt vanaf 1 januari.
            j = re.search(r"zilveren kruis (\d{4}) e\.v\.", t)
            if j and int(j.group(1)) > int(d[:4]):
                return f"{j.group(1)}-01-01"
            return d
    # Anders: maand en jaar uit de bestandsnaam ("...-december-2026.xlsx" -> 2026-12-01).
    for m in re.finditer(r"([a-z]+)-(\d{4})", bestand.lower()):
        if m.group(1) in MAANDEN:
            return datum(f"1 {m.group(1)} {m.group(2)}")
    return ""


# ---------- hoofdprogramma ----------

def herken(bestand: Path):
    """Geeft (verzekeraar, soort, rows, kopregel) of None."""
    verzekeraar = bestand.name.split("__")[0]
    ws = openpyxl.load_workbook(bestand, read_only=True, data_only=True).worksheets[0]
    rows = rijen(ws)
    tests = [
        ("menzis-leveringsproblemen", lambda c: c and c[0].startswith("werkzame stof") and any("verwachte leveringsperiode" in x for x in c)),
        ("menzis-preferent", lambda c: c and c[0].startswith("werkzame stof") and any(x.startswith("z-indexnummer") for x in c)),
        ("vgz-preferent", lambda c: c and c[0].startswith("status") and "fabrikant" in c),
        ("zk-vervangend", lambda c: c and c[0].startswith("z-indexnummer preferent middel")),
        ("zk-preferent", lambda c: "stof" in c and "leverancier" in c and "zi nummer" in c),
    ]
    for soort, test in tests:
        k = kop_index(rows, test)
        if k >= 0 and soort.startswith(verzekeraar):
            return verzekeraar, soort, rows, k
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--peildatum", default=dt.date.today().isoformat())
    peil = ap.parse_args().peildatum

    gevonden = []
    for f in sorted(BRON.glob("*.xls*")):
        h = herken(f)
        if not h:
            print(f"overgeslagen (niet herkend): {f.name}")
            continue
        verzekeraar, soort, rows, k = h
        gevonden.append(dict(verzekeraar=verzekeraar, soort=soort, bestand=f.name, rows=rows, kop=k,
                             vanaf=geldig_vanaf(verzekeraar, soort, kopteksten(rows, k), f.name)))

    # Kies per soort de huidige en de komende lijst.
    overzicht, gekozen = [], {}
    for soort in sorted({g["soort"] for g in gevonden}):
        lijsten = sorted((g for g in gevonden if g["soort"] == soort), key=lambda g: g["vanaf"])
        huidig = [g for g in lijsten if g["vanaf"] and g["vanaf"] <= peil]
        if not huidig and not soort.endswith("preferent"):
            huidig = lijsten[-1:]  # hulplijsten zonder datum: neem de nieuwste
        komend = [g for g in lijsten if g["vanaf"] > peil]
        if huidig:
            gekozen[(soort, "huidig")] = huidig[-1]
        if komend and soort.endswith("preferent"):
            gekozen[(soort, "komend")] = komend[0]
        for g in lijsten:
            rol = next((r for (s, r), x in gekozen.items() if x is g), "niet gebruikt")
            overzicht.append(dict(bestand=g["bestand"], verzekeraar=g["verzekeraar"], soort=soort,
                                  geldig_vanaf=g["vanaf"], rol=rol))

    lezers = {"menzis-preferent": lees_menzis_preferent, "vgz-preferent": lees_vgz, "zk-preferent": lees_zk_preferent}
    uit, losse_opmerkingen = [], {}
    for (soort, rol), g in sorted(gekozen.items()):
        if soort not in lezers:
            continue
        for r in lezers[soort](g["rows"], g["kop"], g["bestand"]):
            # Regels zonder ZI-nummer én zonder ingangsdatum zijn voetnoten of losse opmerkingen
            # onderaan de lijst (bijvoorbeeld "bicalutamide 150 mg wordt niet vergoed").
            if not r["zi"] and not r["ingang"]:
                tekst = " ".join(x for x in (r["stof"], r["sterkte"], r["toedieningsweg"], r["opmerking"]) if x)
                losse_opmerkingen.setdefault(g["bestand"], []).append(tekst)
                continue
            uit.append(dict(verzekeraar=g["verzekeraar"], lijst=rol, lijst_geldig_vanaf=g["vanaf"],
                            bronbestand=g["bestand"], **r))
    with open(UIT / "preferent.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, KOLOMMEN)
        w.writeheader()
        w.writerows(uit)

    # Zilveren Kruis: vervangende middelen bij niet-leverbaarheid.
    g = gekozen.get(("zk-vervangend", "huidig"))
    if g:
        rows, k = g["rows"], g["kop"]
        with open(UIT / "zk-vervangend.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["zi_preferent", "omschrijving_preferent", "zi_vervanger", "omschrijving_vervanger",
                        "ingang", "einde", "mutatiedatum"])
            for r in rows[k + 1:]:
                zp, zv = zi_nummers(cel(r, 0)), zi_nummers(cel(r, 2))
                if zp and zv:
                    w.writerow([zp[0], schoon(cel(r, 1)), zv[0], schoon(cel(r, 3)), datum(cel(r, 4)),
                                datum(cel(r, 5)), datum(cel(r, 7))])

    # Menzis: nieuwste lijst leveringsproblemen.
    g = gekozen.get(("menzis-leveringsproblemen", "huidig"))
    if g:
        rows, k = g["rows"], g["kop"]
        kop = [schoon(c).lower() for c in rows[k]]
        with open(UIT / "menzis-leveringsproblemen.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["stof_of_artikel", "toedieningsweg", "sterkte", "leverancier", "zi", "ingang_preferent",
                        "einde_preferent", "verwachte_levering", "opmerking", "bronbestand"])
            for r in rows[k + 1:]:
                for zi in zi_nummers(cel(r, kolom(kop, "ziinummer", "zi-nummer", "z-index"))):
                    w.writerow([schoon(cel(r, 0)), schoon(cel(r, 1)), schoon(cel(r, 2)), schoon(cel(r, 3)), zi,
                                datum(cel(r, 5)), datum(cel(r, 6)), schoon(cel(r, 7)), schoon(cel(r, 8)), g["bestand"]])

    with open(UIT / "overzicht.json", "w", encoding="utf-8") as fh:
        json.dump(dict(peildatum=peil, bestanden=overzicht, losse_opmerkingen=losse_opmerkingen), fh,
                  ensure_ascii=False, indent=1)

    print(f"peildatum {peil}")
    for o in overzicht:
        print(f"  {o['rol']:<13} {o['soort']:<26} vanaf {o['geldig_vanaf'] or '?':<10}  {o['bestand']}")
    tel = {}
    for r in uit:
        tel[(r["verzekeraar"], r["lijst"])] = tel.get((r["verzekeraar"], r["lijst"]), 0) + 1
    for (v, l), n in sorted(tel.items()):
        print(f"  {v:<7} {l:<7} {n:>5} regels")


if __name__ == "__main__":
    main()
