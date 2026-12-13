"""Compte les chargements de pages par jour à partir des journaux copiés depuis Render (lignes « [page-vue] »).

    pbpaste | python3 outils/statistiques.py --csv statistiques.csv      relève et ajoute au fichier gardé
    python3 outils/statistiques.py journaux.txt                          affiche seulement

Ce sont des chargements de pages, pas des visiteurs : sans adresse ni identifiant, on ne peut pas les distinguer.
« navigateur » est une estimation des pages ouvertes par des personnes (un robot qui se fait passer pour un navigateur y
entre) ; « robot » : robots et aperçus qui se déclarent ; « autre » : curl, scripts de contrôle.

Avec --csv, le fichier garde, pour chaque jour, page et type, le PLUS GRAND nombre relevé : recopier deux fois les mêmes
journaux ne double rien. En contrepartie, deux copies de deux moitiés d'une même journée ne s'additionnent pas : relever
des journées entières.
"""
import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

LIGNE = re.compile(r"\[page-vue\] (\d{4}-\d{2}-\d{2})T[\d:]+Z page=([a-z]+) type=([a-z]+)")
COLONNES = ["jour", "page", "type", "chargements"]
TYPES = ["navigateur", "robot", "autre"]


def compter(texte):
    """{(jour, page, type): nombre}."""
    return Counter(LIGNE.findall(texte))


def lire_csv(chemin):
    if not Path(chemin).exists():
        return Counter()
    with open(chemin, encoding="utf-8", newline="") as f:
        return Counter({(l["jour"], l["page"], l["type"]): int(l["chargements"]) for l in csv.DictReader(f)})


def fusionner(anciens, nouveaux):
    """Le plus grand des deux pour chaque clé : un même relevé importé deux fois ne compte qu'une fois."""
    return Counter({cle: max(anciens[cle], nouveaux[cle]) for cle in set(anciens) | set(nouveaux)})


def ecrire_csv(chemin, comptes):
    provisoire = Path(str(chemin) + ".tmp")
    with open(provisoire, "w", encoding="utf-8", newline="") as f:
        ecrivain = csv.writer(f)
        ecrivain.writerow(COLONNES)
        for cle in sorted(comptes):
            ecrivain.writerow([*cle, comptes[cle]])
    provisoire.replace(chemin)               # jamais de fichier à moitié écrit


def tableau(comptes):
    if not comptes:
        return "aucune ligne « [page-vue] » trouvée"
    lignes = ["jour        page             " + "".join(f"{t:>12}" for t in TYPES)]
    for jour, page in sorted({(j, p) for j, p, _ in comptes}):
        lignes.append(f"{jour}  {page:<17}" + "".join(f"{comptes[(jour, page, t)]:>12}" for t in TYPES))
    lignes.append(f"{'total':<29}" + "".join(f"{sum(n for (_, _, u), n in comptes.items() if u == t):>12}" for t in TYPES))
    return "\n".join(lignes)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("journaux", nargs="?", help="fichier de journaux copiés (sinon : l'entrée standard)")
    p.add_argument("--csv", help="fichier où garder les comptes d'un relevé à l'autre")
    a = p.parse_args(argv)
    texte = Path(a.journaux).read_text(encoding="utf-8", errors="replace") if a.journaux else sys.stdin.read()
    comptes = compter(texte)
    if a.csv:
        comptes = fusionner(lire_csv(a.csv), comptes)
        ecrire_csv(a.csv, comptes)
    print(tableau(comptes))


if __name__ == "__main__":
    main()
