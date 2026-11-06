"""Construit la table des pays : code CAMEO (3 lettres), code FIPS (2 lettres), nom, centre.

Utilisation : python3 python/construire_ref_pays.py DOSSIER_ZIP ref/pays.csv

GDELT n'utilise pas les mêmes codes pour le pays d'un acteur (CAMEO, proche de l'ISO à 3 lettres)
et pour un lieu (FIPS à 2 lettres). La correspondance est déduite des données : pour chaque code
CAMEO, on retient le code FIPS le plus fréquent parmi les lieux associés à l'acteur. Le centre du
pays est la position que GDELT donne aux lieux de niveau « pays » (Geo_Type = 1) ; à défaut, la
médiane des lieux connus dans ce pays.
"""
import csv
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gdelt_schema import lire_ligne      # noqa: E402

MIN_OCCURRENCES = 5     # en dessous, la correspondance CAMEO -> FIPS est jugée trop incertaine
PART_MIN = 0.2         # part minimale du code FIPS le plus fréquent (ex. RDC : 39 % CG, 27 % Congo-Brazzaville)


def construire(dossier):
    assoc = defaultdict(Counter)          # CAMEO -> Counter(FIPS)
    centres, noms = {}, {}
    points = defaultdict(list)            # FIPS -> [(lat, lon, nom du pays)] pour la médiane
    for z in sorted(Path(dossier).glob("*.export.CSV.zip")):
        with zipfile.ZipFile(z) as f:
            for ligne in f.read(f.namelist()[0]).decode("utf-8", "replace").splitlines():
                e = lire_ligne(ligne)
                for a in ("1", "2"):
                    pays, geo = e[f"Actor{a}CountryCode"], e[f"Actor{a}Geo_CountryCode"]
                    if pays and geo:
                        assoc[pays][geo] += 1
                for p in ("Actor1Geo", "Actor2Geo", "ActionGeo"):
                    if e[f"{p}_Lat"] and len(points[e[f"{p}_CountryCode"]]) < 500:
                        points[e[f"{p}_CountryCode"]].append(
                            (float(e[f"{p}_Lat"]), float(e[f"{p}_Long"]), e[f"{p}_FullName"].split(",")[-1].strip()))
                    if e[f"{p}_Type"] == "1" and e[f"{p}_Lat"]:
                        centres[e[f"{p}_CountryCode"]] = (e[f"{p}_Lat"], e[f"{p}_Long"])
                        noms[e[f"{p}_CountryCode"]] = e[f"{p}_FullName"]
    from statistics import median
    for fips, pts in points.items():
        if fips not in centres and len(pts) >= 3:
            centres[fips] = (round(median(p[0] for p in pts), 4), round(median(p[1] for p in pts), 4))
            noms[fips] = Counter(p[2] for p in pts).most_common(1)[0][0]
    lignes = []
    for cameo, c in sorted(assoc.items()):
        fips, n = c.most_common(1)[0]
        if n >= MIN_OCCURRENCES and fips in centres and n / sum(c.values()) >= PART_MIN:
            lignes.append([cameo, fips, noms[fips], *centres[fips], n])
    return lignes


if __name__ == "__main__":
    lignes = construire(sys.argv[1])
    with open(sys.argv[2], "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["cameo", "fips", "nom", "lat", "lon", "occurrences"])
        w.writerows(lignes)
    print(f"{len(lignes)} pays -> {sys.argv[2]}")
