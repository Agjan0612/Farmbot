"""Leest een Mosadex-zoekresultaat ("Excel versie") en koppelt het aan de preferentielijsten.

Gebruik:  python3 scripts/mosadex/zoekresultaat.py <zoekresultaat.xlsx> [--peildatum JJJJ-MM-DD]

Het Mosadex-portaal (Assortiment raadplegen) levert per zoekopdracht een Excel-bestand met de
kolommen: Art.nr., Status, Omschrijving, Inhoud, Voorraad, Categorie, Leverancier, KNMP nr.,
Minikaartnr., Verw. leverdat.

Let op: in de Excel-versie is de kolom Status leeg. De P (preferent) van de website komt niet
mee. Farmbot bepaalt de preferentie daarom zelf via het KNMP-nummer (= ZI-nummer) en
data/preferentie/preferent.csv, en dan ook per verzekeraar.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[2]
PREFERENT = ROOT / "data/preferentie/preferent.csv"
VERZEKERAARS = {"menzis": "Menzis", "vgz": "VGZ", "zk": "Zilveren Kruis"}
# Kolom Voorraad (bevestigd 13-12-2026): J = leverbaar, N = niet leverbaar. Een andere of lege
# waarde is "onbekend": Farmbot gaat er dan niet van uit dat het artikel leverbaar is.
LEVERBAAR = {"J": True, "N": False}


def datum(s) -> str:
    """'28/12/2026' -> '2026-12-28'."""
    if not s:
        return ""
    if isinstance(s, (dt.date, dt.datetime)):
        return s.strftime("%Y-%m-%d")
    d, m, j = str(s).strip().split("/")
    return f"{j}-{int(m):02d}-{int(d):02d}"


def lees(pad) -> list[dict]:
    ws = openpyxl.load_workbook(pad, read_only=True, data_only=True).worksheets[0]
    rijen = list(ws.iter_rows(values_only=True))
    kop = [str(c or "").strip().lower() for c in rijen[0]]

    def k(naam):
        return kop.index(naam)

    uit = []
    for r in rijen[1:]:
        if not r or not r[k("art.nr.")]:
            continue
        voorraad = str(r[k("voorraad")] or "").strip()
        uit.append(dict(
            artikelnummer=str(r[k("art.nr.")]).strip(),
            omschrijving=" ".join(str(r[k("omschrijving")] or "").split()),
            inhoud=str(r[k("inhoud")] or "").strip(),
            voorraad=voorraad,
            leverbaar=LEVERBAAR.get(voorraad.upper()),  # True / False / None (onbekende waarde)
            categorie=str(r[k("categorie")] or "").strip(),
            leverancier=str(r[k("leverancier")] or "").strip(),
            zi=str(r[k("knmp nr.")] or "").strip().zfill(8),
            verwachte_leverdatum=datum(r[k("verw. leverdat.")]),
        ))
    return uit


def preferent_bij(zi: str, peildatum: str, lijst=None) -> list[str]:
    """Bij welke verzekeraars is dit ZI-nummer op de peildatum preferent?"""
    lijst = lijst if lijst is not None else list(csv.DictReader(open(PREFERENT, encoding="utf-8")))
    return sorted({VERZEKERAARS[r["verzekeraar"]] for r in lijst
                   if r["zi"] == zi and r["ingang"] <= peildatum <= (r["einde"] or "9999")})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bestand")
    ap.add_argument("--peildatum", default=dt.date.today().isoformat())
    a = ap.parse_args()
    lijst = list(csv.DictReader(open(PREFERENT, encoding="utf-8")))
    for r in lees(a.bestand):
        pref = preferent_bij(r["zi"], a.peildatum, lijst)
        print(f"{r['zi']}  {r['omschrijving']:<32} {r['inhoud']:<6} "
              f"{ {True: 'leverbaar', False: 'NIET leverbaar', None: 'ONBEKEND'}[r['leverbaar']]:<15} "
              f"verwacht {r['verwachte_leverdatum'] or '-':<10}  preferent: {', '.join(pref) or '-'}")


if __name__ == "__main__":
    main()
