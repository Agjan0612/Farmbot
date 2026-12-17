"""Nazendingen spoor 1: alternatief binnen dezelfde stof, per verzekeraar (beslisboom en T1-T6 gevalideerd 17-12-2026).

Gebruik:  python3 scripts/nazendingen/spoor1.py      (rekent de testgevallen door)
          python3 scripts/nazendingen/spoor1.py --valideer "<naam>" [JJJJ-MM-DD]
                    (legt de validatie vast; alleen na expliciet akkoord van de projectapotheker)

Validatie: de vingerafdruk omvat deze docstring, de functie `advies` en de testgevallen met hun
verwachte uitkomst (data/nazendingen/validaties.json).

Invoer
  - het product met het tekort: ZI-nummer en etiketnaam (uit de nazendingenlijst van Sanday of
    ingetoetst). De etiketnaam bepaalt of het een MSR-, MGA- of retardvorm is (niet te halveren);
  - het Mosadex-zoekresultaat op de stofnaam (alle sterktes en vormen), zie
    scripts/mosadex/zoekresultaat.py. Uit de omschrijving komt de sterkte, uit de inhoud de vorm
    (bijv. 90ca = 90 capsules, 100tb = 100 tabletten);
  - de preferentielijsten (data/preferentie/preferent.csv) en de aangewezen vervangers van Zilveren
    Kruis (zk-vervangend.csv), op de peildatum.

Beslisboom per verzekeraar (Menzis, VGZ, Zilveren Kruis), het eerste leverbare antwoord wint:
  1. Preferent, zelfde sterkte en vorm, leverbaar (ander artikel of andere verpakking).
  2. Preferent, halve sterkte, zelfde vorm, leverbaar: 2 x zoveel, nieuwe dosering.
  3. Preferent, dubbele sterkte, tablet, leverbaar, en het product is geen MSR/MGA/retard:
     halveren, nieuwe dosering. Altijd met: halveerbaarheid zelf controleren (besluit AG).
  4. Preferent, zelfde sterkte, andere vorm, leverbaar (bijv. capsule <-> tablet): controleren of
     die vorm prettig is voor de patiënt.
  5. Uitzonderingsregel van de verzekeraar (data/preferentie/README.md):
       - Zilveren Kruis: de aangewezen vervanger als die leverbaar is, anders een ander leverbaar
         merk van dezelfde sterkte en vorm (geen spécialité). Declaratie: "Logistieke Noodzaak".
       - VGZ: het voorgaande preferente middel (VGZ-regel met einddatum vóór de peildatum), anders
         een ander leverbaar merk van dezelfde sterkte en vorm; kies het goedkoopste (prijs staat niet
         in Mosadex: controleren in Sanday).
       - Menzis: overgeslagen. Nooit uitwijken naar een ander merk (afspraak apotheek).
  6. Niets gevonden: overleg met de voorschrijver (spoor 2: andere werkzame stof).
Overige verzekeraars: geen preferentiecheck; stap 1-4 met elk leverbaar merk.

Altijd erbij: de verwachte leverdatum van het product met het tekort, alleen ter informatie. Farmbot
stelt niet actief "wachten" voor: de leverdatum is onvoorspelbaar en het doel is een alternatief
(besluit AG 17-12-2026). Daarnaast
en een waarschuwing voor preferente artikelen die niet in het zoekresultaat staan.
Leverbaar = Voorraad J. Een onbekende waarde telt als niet leverbaar.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import inspect
import json
import re
import sys
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/mosadex"))
from zoekresultaat import VERZEKERAARS, preferent_bij  # noqa: E402

ZK_VERVANGEND = ROOT / "data/preferentie/zk-vervangend.csv"
NIET_HALVEREN = re.compile(r"\b(MSR|MGA|RETARD|MVA|CR|XR|ZR|SR|XL|LA|OROS)\b", re.I)


# ---------------------------------------------------------------- uitlezen van een artikel
def sterkte(omschrijving: str):
    """'esomeprazol 20mg  sp' -> (Fraction(20), 'mg'); combinaties ('50/12,5mg') -> (None, tekst)."""
    m = re.search(r"(\d+(?:[.,]\d+)?(?:/\d+(?:[.,]\d+)?)*)\s*(mg|mcg|microg|g|ie|ml)\b", omschrijving, re.I)
    if not m:
        return None, ""
    getal, eenheid = m.group(1).replace(",", "."), m.group(2).lower()
    if "/" in getal:
        return None, f"{getal}{eenheid}"
    return Fraction(getal), eenheid


def vorm(inhoud: str) -> str:
    """'90ca' -> 'ca'."""
    return re.sub(r"[\d\s.,]", "", inhoud or "").lower()


def kenmerken(a: dict) -> dict:
    s, e = sterkte(a["omschrijving"])
    return dict(a, sterkte=s, eenheid=e, vorm=vorm(a["inhoud"]))


def tekst(a) -> str:
    return f"{a['omschrijving']} {a['inhoud']} (ZI {a['zi']}, {a['leverancier']})"


# ---------------------------------------------------------------- beslisboom
@dataclass
class Advies:
    verzekeraar: str
    stap: str
    keuze: list = field(default_factory=list)
    toelichting: list = field(default_factory=list)


def _zk_vervangers(zi: str, peildatum: str, rijen=None) -> set:
    rijen = rijen if rijen is not None else list(csv.DictReader(open(ZK_VERVANGEND, encoding="utf-8")))
    return {r["zi_vervanger"] for r in rijen
            if r["zi_preferent"] == zi and r["ingang"] <= peildatum <= (r["einde"] or "9999")}


def _vgz_voorgaand(zi_set: set, peildatum: str, lijst) -> set:
    return {r["zi"] for r in lijst if r["verzekeraar"] == "vgz" and r["zi"] in zi_set
            and r["einde"] and r["einde"] < peildatum}


def advies(tekort: dict, artikelen: list, peildatum: str, lijst, zk_rijen=None) -> dict:
    """tekort = {zi, etiketnaam}. artikelen = zoekresultaat.lees(...). Geeft {verzekeraar: Advies}."""
    art = [kenmerken(a) for a in artikelen]
    t = next((a for a in art if a["zi"] == tekort["zi"]), None)
    if t is None:
        raise ValueError(f"ZI {tekort['zi']} staat niet in het Mosadex-zoekresultaat; zoek op ZI-nummer")
    if t["sterkte"] is None:
        raise ValueError("sterkte niet te bepalen (combinatiepreparaat?): spoor 1 alleen voor enkelvoudige sterkte")
    niet_halveren = bool(NIET_HALVEREN.search(tekort.get("etiketnaam", "")))
    lev = [a for a in art if a["leverbaar"] is True and a["eenheid"] == t["eenheid"]]
    zelfde = lambda a: a["sterkte"] == t["sterkte"] and a["vorm"] == t["vorm"]  # noqa: E731

    info = [f"Tekort: {tekort.get('etiketnaam') or tekst(t)}; Mosadex: "
            f"{ {True: 'leverbaar', False: 'niet leverbaar', None: 'onbekend'}[t['leverbaar']] }"
            + (f", verwacht {t['verwachte_leverdatum']}" if t["verwachte_leverdatum"] else "")]

    uit = {}
    for code, naam in list(VERZEKERAARS.items()) + [("overig", "Overige verzekeraars")]:
        pref = (lambda a: True) if code == "overig" else (lambda a, n=naam: n in preferent_bij(a["zi"], peildatum, lijst))
        kand = [a for a in lev if pref(a)]
        stappen = [
            ("1. Zelfde sterkte en vorm", [a for a in kand if zelfde(a)], []),
            ("2. Halve sterkte, 2 x zoveel", [a for a in kand if a["vorm"] == t["vorm"] and a["sterkte"] == t["sterkte"] / 2],
             ["Dosering aanpassen: 2 stuks per gift; hoeveelheid x 2."]),
            ("3. Dubbele sterkte, halveren", [] if niet_halveren or t["vorm"] != "tb" else
             [a for a in kand if a["vorm"] == "tb" and a["sterkte"] == t["sterkte"] * 2],
             ["Dosering aanpassen: 1/2 stuk per gift; hoeveelheid / 2.", "Halveerbaarheid zelf controleren."]),
            ("4. Zelfde sterkte, andere vorm", [a for a in kand if a["sterkte"] == t["sterkte"] and a["vorm"] != t["vorm"]],
             ["Controleren of deze vorm prettig is voor de patiënt."]),
        ]
        gekozen = next(((s, k, tl) for s, k, tl in stappen if k), None)
        if gekozen is None and code == "zk":
            zv = _zk_vervangers(t["zi"], peildatum, zk_rijen)
            k = [a for a in lev if a["zi"] in zv] or [a for a in lev if zelfde(a) and "special" not in a["categorie"].lower()]
            if k:
                gekozen = ("5. Uitzondering ZK" + (": aangewezen vervanger" if any(a["zi"] in zv for a in k) else ": ander merk"),
                           k, ['Declaratie: "Logistieke Noodzaak".'])
        if gekozen is None and code == "vgz":
            vg = _vgz_voorgaand({a["zi"] for a in lev if zelfde(a)}, peildatum, lijst)
            k = [a for a in lev if a["zi"] in vg] or [a for a in lev if zelfde(a)]
            if k:
                gekozen = ("5. Uitzondering VGZ" + (": voorgaand preferent" if vg else ": ander merk"), k,
                           [] if vg else ["Kies het goedkoopste; prijs controleren in Sanday."])
        if gekozen is None:
            gekozen = ("6. Overleg met de voorschrijver (andere werkzame stof, spoor 2)", [],
                       (["Menzis: nooit uitwijken naar een ander merk."] if code == "menzis" else []))
        s, k, tl = gekozen
        extra = []
        if code != "overig":
            ontbreekt = sorted({r["zi"] for r in lijst if VERZEKERAARS.get(r["verzekeraar"]) == naam and r["zi"]
                                and r["ingang"] <= peildatum <= (r["einde"] or "9999")
                                and r["stof"].lower().split()[0] == t["omschrijving"].split()[0].lower()}
                               - {a["zi"] for a in art})
            if ontbreekt:
                extra.append("Preferent maar niet in het zoekresultaat (zoek op ZI): " + ", ".join(ontbreekt))
        uit[naam] = Advies(naam, s, k, info + tl + extra)
    return uit


# ---------------------------------------------------------------- testgevallen
def _a(zi, oms, inhoud, voorraad, lev="fabrikant", verw=""):
    return dict(artikelnummer=zi[-5:], omschrijving=oms, inhoud=inhoud, voorraad=voorraad,
                leverbaar={"J": True, "N": False}.get(voorraad), categorie="generiek",
                leverancier=lev, zi=zi, verwachte_leverdatum=verw)


def _p(verz, zi, stof="voorbeeldstof", ingang="2026-01-01", einde="2027-12-31"):
    return dict(verzekeraar=verz, zi=zi, stof=stof, ingang=ingang, einde=einde)


PEIL = "2026-12-17"
# Bedachte artikelen van een bedachte stof (geen echte producten), zodat de test los staat van de
# echte lijsten. Fabrikanten A, B, C. ZI-nummers fictief.
TESTGEVALLEN = [
    ("T1 Ander artikel van hetzelfde preferente product",
     dict(zi="00000011", etiketnaam="VOORBEELDSTOF A TABLET 20MG"),
     [_a("00000011", "voorbeeldstof 20mg a", "30tb", "N", "A", "2027-01-10"),
      _a("00000012", "voorbeeldstof 20mg a", "90tb", "J", "A"),
      _a("00000021", "voorbeeldstof 20mg b", "30tb", "J", "B")],
     [_p("menzis", "00000011"), _p("menzis", "00000012"), _p("vgz", "00000011"), _p("vgz", "00000012"),
      _p("zk", "00000011"), _p("zk", "00000012")]),
    ("T2 Preferent alleen in halve sterkte leverbaar",
     dict(zi="00000011", etiketnaam="VOORBEELDSTOF A TABLET 20MG"),
     [_a("00000011", "voorbeeldstof 20mg a", "30tb", "N", "A"),
      _a("00000013", "voorbeeldstof 10mg a", "30tb", "J", "A"),
      _a("00000021", "voorbeeldstof 20mg b", "30tb", "J", "B")],
     [_p(v, z) for v in ("menzis", "vgz", "zk") for z in ("00000011", "00000013")]),
    ("T3 Preferent alleen in dubbele sterkte leverbaar (tablet, geen MSR)",
     dict(zi="00000011", etiketnaam="VOORBEELDSTOF A TABLET 20MG"),
     [_a("00000011", "voorbeeldstof 20mg a", "30tb", "N", "A"),
      _a("00000014", "voorbeeldstof 40mg a", "30tb", "J", "A")],
     [_p(v, z) for v in ("menzis", "vgz", "zk") for z in ("00000011", "00000014")]),
    ("T4 Zelfde, maar MSR-tablet: niet halveren",
     dict(zi="00000011", etiketnaam="VOORBEELDSTOF A TABLET MSR 20MG"),
     [_a("00000011", "voorbeeldstof 20mg a", "30tb", "N", "A"),
      _a("00000014", "voorbeeldstof 40mg a", "30tb", "J", "A")],
     [_p(v, z) for v in ("menzis", "vgz", "zk") for z in ("00000011", "00000014")]),
    ("T5 Preferent niet leverbaar, ander merk wel",
     dict(zi="00000011", etiketnaam="VOORBEELDSTOF A TABLET 20MG"),
     [_a("00000011", "voorbeeldstof 20mg a", "30tb", "N", "A", "2027-02-01"),
      _a("00000021", "voorbeeldstof 20mg b", "30tb", "J", "B"),
      _a("00000031", "voorbeeldstof 20mg c", "30tb", "J", "C")],
     [_p("menzis", "00000011"), _p("zk", "00000011"),
      _p("vgz", "00000011", ingang="2026-07-01"), _p("vgz", "00000031", ingang="2025-01-01", einde="2026-06-30")]),
    ("T6 Preferent alleen als andere vorm leverbaar (capsule)",
     dict(zi="00000011", etiketnaam="VOORBEELDSTOF A TABLET 20MG"),
     [_a("00000011", "voorbeeldstof 20mg a", "30tb", "N", "A"),
      _a("00000015", "voorbeeldstof 20mg a", "30ca", "J", "A")],
     [_p(v, z) for v in ("menzis", "vgz", "zk") for z in ("00000011", "00000015")]),
]
ZK_TEST = [dict(zi_preferent="00000011", zi_vervanger="00000031", ingang="2026-01-01", einde="")]

# Verwachte uitkomst per testgeval: stap per verzekeraar (eerste teken) en gekozen ZI's
VERWACHT = {
    "T1": {"Menzis": ("1", ["00000012"]), "VGZ": ("1", ["00000012"]), "Zilveren Kruis": ("1", ["00000012"]),
           "Overige verzekeraars": ("1", ["00000012", "00000021"])},
    "T2": {"Menzis": ("2", ["00000013"]), "VGZ": ("2", ["00000013"]), "Zilveren Kruis": ("2", ["00000013"]),
           "Overige verzekeraars": ("1", ["00000021"])},
    "T3": {"Menzis": ("3", ["00000014"]), "VGZ": ("3", ["00000014"]), "Zilveren Kruis": ("3", ["00000014"]),
           "Overige verzekeraars": ("3", ["00000014"])},
    "T4": {"Menzis": ("6", []), "VGZ": ("6", []), "Zilveren Kruis": ("6", []), "Overige verzekeraars": ("6", [])},
    "T5": {"Menzis": ("6", []), "VGZ": ("5", ["00000031"]), "Zilveren Kruis": ("5", ["00000031"]),
           "Overige verzekeraars": ("1", ["00000021", "00000031"])},
    "T6": {"Menzis": ("4", ["00000015"]), "VGZ": ("4", ["00000015"]), "Zilveren Kruis": ("4", ["00000015"]),
           "Overige verzekeraars": ("4", ["00000015"])},
}


def controleer_testgevallen():
    fouten = []
    for titel, tekort, artikelen, lijst in TESTGEVALLEN:
        uit = advies(tekort, artikelen, PEIL, lijst, ZK_TEST)
        for verz, (stap, zis) in VERWACHT[titel[:2]].items():
            a = uit[verz]
            if (a.stap[0], sorted(x["zi"] for x in a.keuze)) != (stap, zis):
                fouten.append(f"{titel[:2]} {verz}: {a.stap} {[x['zi'] for x in a.keuze]}")
    return fouten


VALIDATIES = ROOT / "data/nazendingen/validaties.json"


def vingerafdruk() -> str:
    inhoud = "\n".join([__doc__, inspect.getsource(advies), repr(TESTGEVALLEN), repr(ZK_TEST), repr(VERWACHT)])
    return hashlib.sha256(inhoud.encode("utf-8")).hexdigest()[:12]


def status() -> str:
    val = json.loads(VALIDATIES.read_text(encoding="utf-8")) if VALIDATIES.exists() else {}
    if vingerafdruk() in val:
        v = val[vingerafdruk()]
        return f"GEVALIDEERD ({v['door']}, {v['op']})"
    return "OPNIEUW VALIDEREN" if val else "CONCEPT"


def valideer(door: str, op: str):
    if controleer_testgevallen():
        raise SystemExit("testgevallen kloppen niet; validatie niet vastgelegd")
    val = json.loads(VALIDATIES.read_text(encoding="utf-8")) if VALIDATIES.exists() else {}
    val[vingerafdruk()] = {"door": door, "op": op, "omschrijving": "beslisboom spoor 1 + testgevallen T1-T6"}
    VALIDATIES.parent.mkdir(parents=True, exist_ok=True)
    VALIDATIES.write_text(json.dumps(val, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--valideer"]:
        valideer(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else dt.date.today().isoformat())
    for titel, tekort, artikelen, lijst in TESTGEVALLEN:
        print(titel)
        for verz, a in advies(tekort, artikelen, PEIL, lijst, ZK_TEST).items():
            print(f"   {verz:<21} {a.stap}: " + ("; ".join(tekst(x) for x in a.keuze) or "-"))
        print()
    f = controleer_testgevallen()
    print("Testgevallen:", "FOUT: " + " | ".join(f) if f else "alle kloppen")
    print("Status beslisboom:", status())
