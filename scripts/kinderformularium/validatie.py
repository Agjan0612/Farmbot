"""Validaties van de kindertabellen, gekoppeld aan de inhoud van een regel (niet aan het regelnummer).

Een validatie legt de vingerafdruk (hash) van een regel vast. Een regel is GEVALIDEERD als zijn
huidige vingerafdruk gevalideerd is. Zo blijft een validatie geldig als regelnummers verschuiven
(er komt een regel bij), en vervalt hij zodra de inhoud verandert.

  status  GEVALIDEERD        de inhoud is precies zo gevalideerd
          OPNIEUW VALIDEREN  dezelfde regel (zelfde stof, vorm/indicatie en doelgroep) was eerder
                             gevalideerd, maar de inhoud is veranderd
          CONCEPT            nieuwe regel, nooit gevalideerd

Bestandsformaat (json): {"<vingerafdruk>": {"door", "op", "identiteit", "stof", "omschrijving", "nr"}}
"""

import hashlib
import json


IDENTITEIT = {
    "doseertabel": lambda r: "|".join(str(r[k]) for k in (
        "stof", "indicatie", "route", "lft_min_mnd", "lft_max_mnd", "gew_min_kg", "gew_max_kg")),
    "vaste_dosis": lambda r: "|".join(str(r[k]) for k in (
        "stof", "route", "toedieningsvorm", "lft_min_mnd", "lft_max_mnd")),
}


def vingerafdruk(regel, velden):
    return hashlib.sha256("|".join(str(regel[k]) for k in velden).encode("utf-8")).hexdigest()[:12]


def laad(pad):
    if not pad.exists():
        return {}
    return json.loads(pad.read_text(encoding="utf-8"))


def bewaar(pad, val):
    items = sorted(val.items(), key=lambda kv: (kv[1].get("op", ""), int(kv[1].get("nr", 0))))
    pad.write_text(json.dumps(dict(items), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def pas_toe(rijen, pad, identiteit):
    """Zet status, gevalideerd_door en gevalideerd_op op elke rij (rij['vingerafdruk'] moet er zijn)."""
    val = laad(pad)
    eerder = {v.get("identiteit") for v in val.values()}
    for r in rijen:
        v = val.get(r["vingerafdruk"])
        if v:
            r["status"], r["gevalideerd_door"], r["gevalideerd_op"] = "GEVALIDEERD", v["door"], v["op"]
        else:
            r["status"] = "OPNIEUW VALIDEREN" if identiteit(r) in eerder else "CONCEPT"
            r["gevalideerd_door"], r["gevalideerd_op"] = "", ""
