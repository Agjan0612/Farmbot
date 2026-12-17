"""Testgevallen nazendingen spoor 1 (gevalideerd door de projectapotheker, 17-12-2026)."""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/nazendingen"), str(ROOT / "scripts/mosadex")]

import spoor1  # noqa: E402
import zoekresultaat  # noqa: E402


def test_testgevallen_kloppen():
    assert spoor1.controleer_testgevallen() == []


def test_esomeprazol_niets_leverbaar():
    art = zoekresultaat.lees(ROOT / "tests/fixtures/mosadex/zoekresultaat_esomeprazol_20mg.xlsx")
    lijst = list(csv.DictReader(open(ROOT / "data/preferentie/preferent.csv", encoding="utf-8")))
    uit = spoor1.advies(dict(zi="17349737", etiketnaam="ESOMEPRAZOL SUN CAPSULE MSR 20MG"),
                        art, "2026-12-17", lijst)
    assert all(a.stap.startswith("6") for a in uit.values())


def test_beslisboom_gevalideerd():
    assert spoor1.status().startswith("GEVALIDEERD")
