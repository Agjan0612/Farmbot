"""Overbrugging herhaalservice: rekenregels (gevalideerd 16-12-2026, zie validaties.json).

Gebruik:  python3 scripts/herhaalservice/overbrugging.py                  (rekent de testgevallen door)
          python3 scripts/herhaalservice/overbrugging.py --valideer "<naam>" [JJJJ-MM-DD]
                    (legt de validatie vast; alleen na expliciet akkoord van de projectapotheker)

Validatie: de vingerafdruk omvat deze docstring, de functie `bereken` en de testgevallen met hun
verwachte uitkomst (data/herhaalservice/validaties.json). Verandert een van die drie, dan wordt de
status OPNIEUW VALIDEREN.

Begrippen (projectapotheker, 16-12-2026):
  - synchronisatiedatum  = de volgende herhaaldatum van het PAH-profiel (de rest van de medicatie);
  - datum wijziging      = de datum van het recept;
  - oud gebruik          = de dosering in het herhaalprofiel;
  - nieuw gebruik        = het gebruik op het recept;
  - leverperiode         = standaard 90 of 84 dagen.

Rekenregels:
  1. Dagen tellen als verschil tussen twee datums. Verbruikt tot de wijziging
     = (datum wijziging - leverdatum) x oud gebruik.
  2. Voorraad bij de wijziging = geleverd - verbruikt. Is die negatief, dan klopt de invoer niet.
  3. De voorraad is op na voorraad / nieuw gebruik dagen. Datum op = datum wijziging + het hele
     aantal dagen (naar beneden afgerond): vanaf die dag is er niet genoeg voor een volle dag.
     Dat is de startdatum van het overbruggingsrecept.
  4. Overbruggen tot:
       - gebruik omhoog (voorraad op vóór de synchronisatiedatum): de synchronisatiedatum;
       - gebruik omlaag (voorraad op ná de synchronisatiedatum): de eerste herhaaldatum van de
         rest die op of na de datum op ligt (synchronisatiedatum + n x leverperiode). De
         herhaaldatum van deze regel schuift op; de overbrugging wordt geleverd als het op is.
  5. Overbrugging = (overbruggen tot - datum wijziging) x nieuw gebruik - voorraad,
     naar boven afgerond op hele tabletten (besluit AG). Gelijk aan: dagen vanaf datum op x nieuw
     gebruik, plus wat er op de dag zelf ontbreekt.
  6. Nieuw product (ook: andere sterkte = oude stoppen, nieuwe starten): datum wijziging =
     aanschrijfdatum, oud gebruik = 0, voorraad = geleverde hoeveelheid. Einddatum eerste levering
     = aanschrijfdatum + geleverd / daggebruik. Daarna regel 4 en 5.
  7. Zo-nodig-gebruik telt niet mee: de module rekent het niet.
  8. Wisselend schema: gemiddeld gebruik per dag.
"""

import datetime as dt
import hashlib
import inspect
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from datetime import date, timedelta
from fractions import Fraction
from math import ceil, floor


@dataclass
class Uitkomst:
    verbruikt: Fraction
    voorraad: Fraction
    datum_op: date
    situatie: str
    overbruggen_tot: date
    overbrugging: int
    stappen: list


def fmt(x) -> str:
    x = Fraction(x)
    if x.denominator == 1:
        return str(x.numerator)
    return f"{float(x):.2f}".rstrip("0").rstrip(".").replace(".", ",")


def d(x: date) -> str:
    return x.strftime("%d-%m-%Y")


def bereken(leverdatum, geleverd, oud_gebruik, datum_wijziging, nieuw_gebruik,
            synchronisatiedatum, leverperiode=90) -> Uitkomst:
    geleverd, oud, nieuw = Fraction(geleverd), Fraction(oud_gebruik), Fraction(nieuw_gebruik)
    if nieuw <= 0:
        raise ValueError("nieuw gebruik moet groter dan 0 zijn (zo-nodig telt niet mee)")
    if datum_wijziging < leverdatum:
        raise ValueError("datum wijziging ligt vóór de leverdatum")
    stappen = []
    dagen_oud = (datum_wijziging - leverdatum).days
    verbruikt = dagen_oud * oud
    voorraad = geleverd - verbruikt
    stappen.append(f"Verbruikt {d(leverdatum)} tot {d(datum_wijziging)}: {dagen_oud} d x {fmt(oud)} = {fmt(verbruikt)}")
    stappen.append(f"Voorraad op {d(datum_wijziging)}: {fmt(geleverd)} - {fmt(verbruikt)} = {fmt(voorraad)}")
    if voorraad < 0:
        raise ValueError("voorraad negatief: de invoer klopt niet")
    dagen_voorraad = voorraad / nieuw
    datum_op = datum_wijziging + timedelta(days=floor(dagen_voorraad))
    stappen.append(f"Voorraad gaat mee: {fmt(voorraad)} / {fmt(nieuw)} = {fmt(dagen_voorraad)} d -> op vanaf {d(datum_op)}")

    tot = synchronisatiedatum
    if datum_op < synchronisatiedatum:
        situatie = "voorraad op vóór de synchronisatiedatum: overbruggen tot de synchronisatiedatum"
    else:
        while tot < datum_op:
            tot += timedelta(days=leverperiode)
        situatie = ("voorraad op ná de synchronisatiedatum: herhaaldatum van deze regel verschuiven, "
                    f"overbruggen tot de eerstvolgende herhaaldatum van de rest ({leverperiode} d-ritme)")
    stappen.append(f"Situatie: {situatie}")
    dagen_tot = (tot - datum_wijziging).days
    nodig = dagen_tot * nieuw
    tekort = max(nodig - voorraad, Fraction(0))
    overbrugging = ceil(tekort)
    stappen.append(f"Nodig {d(datum_wijziging)} tot {d(tot)}: {dagen_tot} d x {fmt(nieuw)} = {fmt(nodig)}")
    stappen.append(f"Overbrugging: {fmt(nodig)} - {fmt(voorraad)} = {fmt(tekort)} -> {overbrugging} (hele tabletten, naar boven)")
    stappen.append(f"Overbruggingsrecept: startdatum {d(datum_op)}, {overbrugging} st, tot {d(tot)}")
    return Uitkomst(verbruikt, voorraad, datum_op, situatie, tot, overbrugging, stappen)


VOORBEELDEN = [
    ("A. Gebruik omhoog (schets: 90 st, dag 30 van 1x1 naar 2x1)",
     dict(leverdatum=date(2027, 1, 1), geleverd=90, oud_gebruik=1, datum_wijziging=date(2027, 1, 31),
          nieuw_gebruik=2, synchronisatiedatum=date(2027, 4, 1)),
     (60, date(2027, 3, 2), date(2027, 4, 1))),
    ("B. Gebruik omlaag (schets: 90 st, dag 30 van 1x1 naar 1x0,5)",
     dict(leverdatum=date(2027, 1, 1), geleverd=90, oud_gebruik=1, datum_wijziging=date(2027, 1, 31),
          nieuw_gebruik=Fraction(1, 2), synchronisatiedatum=date(2027, 4, 1)),
     (15, date(2027, 5, 31), date(2027, 6, 30))),
    ("C. Nieuw product (bedacht: 30 st 1x1 aangeschreven 31-01, synchronisatie 01-04)",
     dict(leverdatum=date(2027, 1, 31), geleverd=30, oud_gebruik=0, datum_wijziging=date(2027, 1, 31),
          nieuw_gebruik=1, synchronisatiedatum=date(2027, 4, 1)),
     (30, date(2027, 3, 2), date(2027, 4, 1))),
    ("D. Plan §4.3: metoprolol 50 mg (90 st 1 dec, per 1 jan 2 dd 1, herhaling 1 mrt)",
     dict(leverdatum=date(2026, 12, 1), geleverd=90, oud_gebruik=1, datum_wijziging=date(2027, 1, 1),
          nieuw_gebruik=2, synchronisatiedatum=date(2027, 3, 1)),
     (59, date(2027, 1, 30), date(2027, 3, 1))),
]

VALIDATIES = Path(__file__).resolve().parents[2] / "data/herhaalservice/validaties.json"


def vingerafdruk() -> str:
    inhoud = "\n".join([__doc__, inspect.getsource(bereken), repr(VOORBEELDEN)])
    return hashlib.sha256(inhoud.encode("utf-8")).hexdigest()[:12]


def status() -> str:
    val = json.loads(VALIDATIES.read_text(encoding="utf-8")) if VALIDATIES.exists() else {}
    if vingerafdruk() in val:
        v = val[vingerafdruk()]
        return f"GEVALIDEERD ({v['door']}, {v['op']})"
    return "OPNIEUW VALIDEREN" if val else "CONCEPT"


def controleer_testgevallen():
    fouten = []
    for titel, invoer, (aantal, start, tot) in VOORBEELDEN:
        u = bereken(**invoer)
        if (u.overbrugging, u.datum_op, u.overbruggen_tot) != (aantal, start, tot):
            fouten.append(titel)
    return fouten


def valideer(door: str, op: str):
    if controleer_testgevallen():
        raise SystemExit("testgevallen kloppen niet; validatie niet vastgelegd")
    val = json.loads(VALIDATIES.read_text(encoding="utf-8")) if VALIDATIES.exists() else {}
    val[vingerafdruk()] = {"door": door, "op": op,
                           "omschrijving": "rekenregels overbrugging herhaalservice + testgevallen A-D"}
    VALIDATIES.parent.mkdir(parents=True, exist_ok=True)
    VALIDATIES.write_text(json.dumps(val, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--valideer"]:
        valideer(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else dt.date.today().isoformat())
    for titel, invoer, _ in VOORBEELDEN:
        print(titel)
        for regel in bereken(**invoer).stappen:
            print("   ", regel)
        print()
    fouten = controleer_testgevallen()
    print("Testgevallen:", "FOUT in " + ", ".join(fouten) if fouten else "alle 4 kloppen")
    print("Status rekenregels:", status())
