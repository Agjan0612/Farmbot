"""Legt de validatie van regels uit de doseertabel vast.

Gebruik:  python3 scripts/kinderformularium/valideer.py "<naam>" <regels> [datum]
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


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    door, regels = sys.argv[1], nummers(sys.argv[2])
    op = sys.argv[3] if len(sys.argv) > 3 else dt.date.today().isoformat()
    tabel = {int(r["nr"]): r for r in csv.DictReader(open(KF / "doseertabel.csv", encoding="utf-8"))}
    onbekend = [n for n in regels if n not in tabel]
    if onbekend:
        raise SystemExit(f"Regels bestaan niet: {onbekend}")
    pad = KF / "validaties.json"
    val = json.loads(pad.read_text(encoding="utf-8")) if pad.exists() else {}
    for n in regels:
        val[str(n)] = {"door": door, "op": op, "vingerafdruk": tabel[n]["vingerafdruk"],
                       "stof": tabel[n]["stof"], "indicatie": tabel[n]["indicatie"]}
    pad.write_text(json.dumps(dict(sorted(val.items(), key=lambda kv: int(kv[0]))), ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    print(f"{len(regels)} regels gevalideerd door {door} op {op}")
    subprocess.run([sys.executable, str(Path(__file__).with_name("doseertabel_concept.py"))], check=True)


if __name__ == "__main__":
    main()
