"""Overbrugging herhaalservice: teksten voor de medewerker (CONCEPT, nog niet gevalideerd).

Gebruik:  python3 scripts/herhaalservice/uitvoer.py      (toont de teksten voor de testgevallen)

De getallen komen uit overbrugging.bereken (gevalideerde rekenregels). Dit bestand maakt er alleen
tekst van. Per casus vier blokken:
  1. Checklist herhaalprofiel (Sanday)
  2. Overbruggingsrecept (handmatig recept)
  3. Bewijslast voor de apotheker (de berekening)
  4. Notitie in de receptcommunicatie (patiënt informeren)

Besluit AG 16-12-2026: bij gebruik omlaag zet de medewerker de herhaaldatum van de regel op de
datum dat de voorraad op is.
"""

from datetime import date

from overbrugging import VOORBEELDEN, bereken, d, fmt

VOORBEHOUD = "Voorstel Farmbot – controle door apotheker vereist."


def teksten(artikel, oud_dosering, nieuw_dosering, invoer):
    u = bereken(**invoer)
    omhoog = u.datum_op < invoer["synchronisatiedatum"]
    nieuw_product = invoer["oud_gebruik"] == 0
    wijzig = d(invoer["datum_wijziging"])

    checklist = [f"Regel {artikel}:"]
    if nieuw_product:
        checklist.append(f"[ ] Regel toevoegen aan het herhaalprofiel met dosering {nieuw_dosering}, ingangsdatum {wijzig}")
    else:
        checklist.append(f"[ ] Dosering wijzigen van {oud_dosering} naar {nieuw_dosering}, nieuwe ingangsdatum {wijzig} (zelfde regel)")
    if omhoog:
        checklist.append(f"[ ] Herhaaldatum blijft {d(u.overbruggen_tot)} (gelijk met de rest)")
    else:
        checklist.append(f"[ ] Herhaaldatum van deze regel op {d(u.datum_op)} zetten (datum voorraad op)")
        checklist.append(f"[ ] Na de overbrugging op {d(u.datum_op)}: herhaaldatum van deze regel op {d(u.overbruggen_tot)} zetten (weer gelijk met de rest)")
    checklist.append("[ ] Recept als bewijslast bij de wijziging")
    checklist.append("[ ] Controle (C) laten afhandelen door de apotheker")

    if u.overbrugging:
        recept = [
            f"Product:     {artikel}",
            f"Gebruik:     {nieuw_dosering}",
            f"Hoeveelheid: {u.overbrugging} st",
            f"Startdatum:  {d(u.datum_op)}",
            f"Overbrugt tot de herhaaldatum {d(u.overbruggen_tot)}",
        ]
    else:
        recept = ["Geen overbrugging nodig: de voorraad loopt precies tot de herhaaldatum."]

    bewijslast = [f"Overbrugging {artikel} – berekening"] + [f"  {s}" for s in u.stappen] + [
        "  Rekenregels gevalideerd door de projectapotheker op 16-12-2026."]

    if nieuw_product:
        notitie = (f"Gestart per {wijzig} met {nieuw_dosering}. Eerste levering is op vanaf {d(u.datum_op)}; "
                   f"overbrugging {u.overbrugging} st vanaf {d(u.datum_op)}. Daarna mee met de herhaalservice "
                   f"op {d(u.overbruggen_tot)}.")
    elif omhoog:
        notitie = (f"Dosering per {wijzig} gewijzigd naar {nieuw_dosering}. Voorraad is op vanaf {d(u.datum_op)}; "
                   f"overbrugging {u.overbrugging} st vanaf {d(u.datum_op)}. Daarna weer mee met de herhaalservice "
                   f"op {d(u.overbruggen_tot)}.")
    else:
        notitie = (f"Dosering per {wijzig} gewijzigd naar {nieuw_dosering}. Voorraad gaat langer mee, tot "
                   f"{d(u.datum_op)}. Dan overbrugging {u.overbrugging} st tot {d(u.overbruggen_tot)}; "
                   f"daarna weer mee met de herhaalservice.")

    return {
        "1. Checklist herhaalprofiel (Sanday)": checklist,
        "2. Overbruggingsrecept (handmatig)": recept,
        "3. Bewijslast voor de apotheker": bewijslast,
        "4. Notitie receptcommunicatie": [notitie],
    }


# Productnamen en doseringen voor de testgevallen (bedacht, behalve metoprolol uit het plan)
NAMEN = {
    "A": ("Middel A tablet", "1D1T", "2D1T"),
    "B": ("Middel B tablet", "1D1T", "1D0,5T"),
    "C": ("Middel C tablet", "", "1D1T"),
    "D": ("Metoprolol 50 mg tablet", "1D1T", "2D1T"),
}

if __name__ == "__main__":
    for titel, invoer, _ in VOORBEELDEN:
        artikel, oud, nieuw = NAMEN[titel[0]]
        print("=" * 80)
        print(titel)
        for kop, regels in teksten(artikel, oud, nieuw, invoer).items():
            print(f"\n{kop}")
            for r in regels:
                print("  " + r)
        print(f"\n  {VOORBEHOUD}\n")
