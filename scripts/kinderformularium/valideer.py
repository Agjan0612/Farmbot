"""Legt de validatie van regels uit de doseertabel vast.

Gebruik:  python3 scripts/kinderformularium/valideer.py [--tabel vaste_dosis] "<naam>" <regels> [datum]
  --tabel: doseertabel (standaard) of vaste_dosis (vaste dosis per leeftijd)
  regels: bijvoorbeeld 1-37 of 1-5,8,10-12
  datum:  JJJJ-MM-DD, standaard vandaag

Neemt per regel de huidige vingerafdruk uit doseertabel.csv over in validaties.json en draait
daarna doseertabel_concept.py opnieuw. Draai eerst doseertabel_concept.py, zodat de csv actueel is.
"""

import csv
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KF = ROOT / "data/kinderformularium"


def nummers(tekst):
    uit = set()
    for deel in tekst.split(","):
        a, _, b = deel.partition("-")
        uit.update(range(int(a), int(b or a) + 1))
    return sorted(uit)


TABELLEN = {
    "doseertabel": ("doseertabel.csv", "validaties.json", "doseertabel_concept.py"),
    "vaste_dosis": ("vaste_dosis_per_leeftijd.csv", "validaties_vaste_dosis.json", "vaste_dosis_per_leeftijd.py"),
}


def main():
    args = sys.argv[1:]
    naam_tabel = "doseertabel"
    if args[:1] == ["--tabel"]:
        naam_tabel, args = args[1], args[2:]
    if len(args) < 2 or naam_tabel not in TABELLEN:
        raise SystemExit(__doc__)
    csv_naam, val_naam, script = TABELLEN[naam_tabel]
    door, regels = args[0], nummers(args[1])
    op = args[2] if len(args) > 2 else dt.date.today().isoformat()
    tabel = {int(r["nr"]): r for r in csv.DictReader(open(KF / csv_naam, encoding="utf-8"))}
    onbekend = [n for n in regels if n not in tabel]
    if onbekend:
        raise SystemExit(f"Regels bestaan niet: {onbekend}")
    pad = KF / val_naam
    val = json.loads(pad.read_text(encoding="utf-8")) if pad.exists() else {}
    for n in regels:
        val[str(n)] = {"door": door, "op": op, "vingerafdruk": tabel[n]["vingerafdruk"], "stof": tabel[n]["stof"],
                       "omschrijving": tabel[n].get("indicatie") or f"{tabel[n]['toedieningsvorm']} {tabel[n]['leeftijd']}"}
    pad.write_text(json.dumps(dict(sorted(val.items(), key=lambda kv: int(kv[0]))), ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    print(f"{len(regels)} regels gevalideerd door {door} op {op}")
    subprocess.run([sys.executable, str(Path(__file__).with_name(script))], check=True)


if __name__ == "__main__":
    main()
