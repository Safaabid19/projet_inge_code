"""Tire un échantillon d'événements GDELT à classer à la main, pour calibrer le score.

Entrée : fichiers bruts GDELT (export.CSV.zip) dans un dossier.
Sortie : un CSV (séparateur ;) avec une colonne `classement` vide à remplir :
         « conflit » ou « fait_divers » (fait divers ou hors sujet).

Hypothèses :
- on garde les familles CAMEO 18, 19 et 20 avec des coordonnées (avant tout filtre),
  pour pouvoir juger aussi les règles qu'on envisage (retrait de 18, IsRootEvent…) ;
- un seul événement par article, pour lire 100 articles différents ;
- graine fixe : le même tirage est reproductible.

Utilisation : python3 python/echantillon_calibrage.py DOSSIER_ZIP SORTIE.csv [N]
"""
import csv
import io
import random
import sys
import urllib.request
import zipfile
from pathlib import Path

GRAINE = 42
URL_CODES = "https://www.gdeltproject.org/data/lookups/CAMEO.eventcodes.txt"
URL_TYPES = "https://www.gdeltproject.org/data/lookups/CAMEO.type.txt"

# Colonnes GDELT utiles (numéro de colonne - 1)
ID, DAY, A1NOM, A1GRP, A1T1, A1T2 = 0, 1, 6, 8, 12, 13
A2NOM, A2GRP, A2T1, A2T2 = 16, 18, 22, 23
ROOT, CODE, FAMILLE, GOLD, NSRC, NART = 25, 26, 28, 30, 32, 33
GEOTYPE, LIEU, PAYS, LAT, LON, AJOUT, URL = 51, 52, 53, 56, 57, 59, 60


def lire_table(url):
    """Télécharge une table CAMEO (code<TAB>libellé) et la renvoie en dictionnaire."""
    with urllib.request.urlopen(url) as r:
        lignes = r.read().decode("utf-8", "replace").splitlines()[1:]
    return dict(l.split("\t", 1) for l in lignes if "\t" in l)


def lire_evenements(dossier):
    """Lit tous les zip GDELT du dossier et renvoie les événements candidats (listes de 61 champs)."""
    candidats = []
    for z in sorted(Path(dossier).glob("*.export.CSV.zip")):
        with zipfile.ZipFile(z) as f:
            texte = f.read(f.namelist()[0]).decode("utf-8", "replace")
        for ligne in texte.splitlines():
            c = ligne.split("\t")
            if len(c) != 61:
                sys.exit(f"Format inattendu dans {z.name} : {len(c)} colonnes au lieu de 61")
            if c[FAMILLE] in ("18", "19", "20") and c[LAT]:
                candidats.append(c)
    return candidats


def main():
    dossier, sortie = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 100

    codes, types = lire_table(URL_CODES), lire_table(URL_TYPES)
    candidats = lire_evenements(dossier)

    # Un événement par article, tiré au hasard avec la graine fixe
    rng = random.Random(GRAINE)
    rng.shuffle(candidats)
    vus, echantillon = set(), []
    for c in candidats:
        if c[URL] not in vus:
            vus.add(c[URL])
            echantillon.append(c)
        if len(echantillon) == n:
            break

    def acteur(nom, grp, t1, t2):
        roles = " / ".join(f"{t} ({types.get(t, '?')})" for t in (t1, t2) if t)
        return " - ".join(x for x in (nom, grp and f"groupe {grp}", roles) if x)

    with open(sortie, "w", newline="", encoding="utf-8-sig") as f:   # BOM : lisible par Excel
        w = csv.writer(f, delimiter=";")
        w.writerow(["num", "event_id", "date_event", "date_detection", "code", "action",
                    "acteur1", "acteur2", "lieu", "pays_fips", "geo_type", "is_root",
                    "nb_articles", "nb_sources", "goldstein", "url", "classement", "commentaire"])
        for i, c in enumerate(echantillon, 1):
            w.writerow([i, c[ID], c[DAY], c[AJOUT], c[CODE], codes.get(c[CODE], "?").strip(),
                        acteur(c[A1NOM], c[A1GRP], c[A1T1], c[A1T2]),
                        acteur(c[A2NOM], c[A2GRP], c[A2T1], c[A2T2]),
                        c[LIEU], c[PAYS], c[GEOTYPE], c[ROOT], c[NART], c[NSRC], c[GOLD],
                        c[URL], "", ""])

    print(f"{len(candidats)} événements candidats, {len(echantillon)} tirés (graine {GRAINE}) -> {sortie}")


if __name__ == "__main__":
    main()
