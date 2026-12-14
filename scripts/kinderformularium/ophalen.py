"""Leest doseringen en de gewicht-naar-leeftijdtabel uit het Kinderformularium.

Gebruik:  python3 scripts/kinderformularium/ophalen.py

Uitvoer (data/kinderformularium/):
  doseringen_ruw.json      per stof alle doseerregels uit de monografie, per indicatie,
                           toedieningsweg en doelgroep, met de tekst zoals die er staat
  gewicht_naar_leeftijd.csv  mediane gewicht, lengte en lichaamsoppervlak naar leeftijd
                           (jongens en meisjes), van de pagina "Schatten van gewicht op
                           basis van leeftijd"
  bronnen.json             welke pagina's wanneer zijn opgehaald

Dit is ruwe brondata. De doseertabel waarmee Farmbot rekent (doseertabel.csv) wordt hieruit
samengesteld en door de apotheker gevalideerd. Het script haalt rustig (1 pagina per seconde)
alleen de monografieën op die in STOFFEN staan.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import re
import time
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
UIT = ROOT / "data/kinderformularium"
BASIS = "https://www.kinderformularium.nl"

# Prioriteit 1 uit docs/kinderdosering-focuslijst.md: (monografie-id, slug)
STOFFEN = [
    (7, "amoxicilline"),
    (307, "amoxicilline-clavulaanzuur"),
    (319, "flucloxacilline"),
    (318, "feneticilline"),
    (309, "azitromycine"),
    (311, "claritromycine"),
    (314, "cotrimoxazol-sulfamethoxazol-trimethoprim"),
    (328, "nitrofurantoine"),
    (336, "trimethoprim"),
    (30, "ondansetron"),
    (149, "prednisolon"),
    (18, "ibuprofen"),
    (21, "paracetamol"),
    # Prioriteit 2 (ids uit /geneesmiddelen.json, 14-12-2026)
    (39, "macrogol-3350electrolyten"),
    (38, "macrogol-4000"),
    (257, "desloratadine"),
    (373, "ferrofumaraat-ijzer-oraal"),
    (95, "nystatine"),
    (4387, "albendazol"),
    (99, "mebendazol"),
    (8, "cetirizine"),
    (145, "levocetirizine"),
    (40, "lactulose"),
    (521, "esomeprazol"),
    (98, "atovaquonproguanil"),
    (574, "mefloquine"),
    (16418, "ivermectine-oraal"),
    (3131, "ketotifen-oraal"),
]


def haal(pad: str) -> str:
    req = urllib.request.Request(BASIS + pad, headers={"User-Agent": "Mozilla/5.0 (Farmbot)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def tekst(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).replace(" .", ".").replace(" ,", ",").strip()


def lees_monografie(html: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    naam = tekst(soup.find("h1")) if soup.find("h1") else ""
    regels = []
    for tabel in soup.select("table.dosage"):
        indicatie = tekst(tabel.find("th"))
        for route_li in tabel.select("li:has(> strong[itemprop=administrationRoute])"):
            route = tekst(route_li.find("strong", itemprop="administrationRoute"))
            for sched in route_li.select('li[itemtype="http://schema.org/DoseSchedule"]'):
                doelgroep = tekst(sched.find(itemprop="targetPopulation")) if sched.find(itemprop="targetPopulation") else ""
                doses = []
                for li in sched.select(":scope > ul > li"):
                    t = tekst(li)
                    if t:
                        doses.append(t)
                regels.append(dict(indicatie=indicatie, route=route, doelgroep=doelgroep, dosering=doses))
    return dict(naam=naam, regels=regels)


def lees_gewichtstabel(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    rijen = []
    # De pagina heeft twee tabellen: eerst meisjes, dan jongens.
    for geslacht, tabel in zip(("meisje", "jongen"), soup.find_all("table")):
        for tr in tabel.find_all("tr"):
            cellen = [tekst(td) for td in tr.find_all(["td", "th"])]
            if len(cellen) < 4 or cellen[0].lower().startswith("leeftijd"):
                continue
            leeftijd, gewicht, lengte, lo = cellen[:4]
            m = re.match(r"(\d+)\s*(maand|maanden|jaar)", leeftijd)
            maanden = 0 if leeftijd.lower().startswith("pasgeb") else (
                int(m.group(1)) * (12 if m.group(2) == "jaar" else 1) if m else None)
            rijen.append(dict(geslacht=geslacht, leeftijd=leeftijd, leeftijd_maanden=maanden,
                              gewicht_kg=gewicht.replace(",", "."), lengte_cm=lengte.replace(",", "."),
                              lichaamsoppervlak_m2=lo.replace(",", ".")))
    return rijen


def main():
    UIT.mkdir(parents=True, exist_ok=True)
    nu = dt.datetime.now().isoformat(timespec="seconds")
    bronnen, ruw = [], {}

    pad = "/gewicht-naar-leeftijd?nolayout"
    rijen = lees_gewichtstabel(haal(pad))
    with open(UIT / "gewicht_naar_leeftijd.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(rijen[0]))
        w.writeheader()
        w.writerows(rijen)
    bronnen.append(dict(url=BASIS + pad.replace("?nolayout", ""), opgehaald=nu, rijen=len(rijen)))
    print(f"gewicht naar leeftijd: {len(rijen)} rijen")

    for mid, slug in STOFFEN:
        time.sleep(1)
        pad = f"/geneesmiddel/{mid}/{slug}"
        mono = lees_monografie(haal(pad + "?nolayout"))
        mono["url"] = BASIS + pad
        ruw[slug] = mono
        bronnen.append(dict(url=BASIS + pad, opgehaald=nu, regels=len(mono["regels"])))
        print(f"{slug}: {len(mono['regels'])} doseerregels")

    with open(UIT / "doseringen_ruw.json", "w", encoding="utf-8") as fh:
        json.dump(ruw, fh, ensure_ascii=False, indent=1)
    with open(UIT / "bronnen.json", "w", encoding="utf-8") as fh:
        json.dump(bronnen, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
