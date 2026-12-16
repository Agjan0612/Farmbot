"""Testgevallen overbrugging herhaalservice (gevalideerd door de projectapotheker, 16-12-2026)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/herhaalservice"))

import overbrugging  # noqa: E402
import uitvoer  # noqa: E402


def test_testgevallen_kloppen():
    assert overbrugging.controleer_testgevallen() == []


def test_rekenregels_gevalideerd():
    assert overbrugging.status().startswith("GEVALIDEERD")


def test_teksten_gevalideerd():
    assert uitvoer.status().startswith("GEVALIDEERD")
