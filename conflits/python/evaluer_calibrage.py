"""Compare le score de pertinence au classement manuel de l'échantillon de calibrage.

Utilisation : python3 python/evaluer_calibrage.py ANNOTATIONS.csv DOSSIER_ZIP_BRUTS [DOSSIER_ZONES]

DOSSIER_ZONES (facultatif) : fichiers consécutifs servant à mesurer la persistance des zones
(composante « zone » du score). Sans lui, cette composante vaut 0.

Le CSV doit contenir `event_id`, `Opinion` (y = pertinent, n = non pertinent) et, si besoin,
`opinion_revisee` (classement corrigé après relecture). Les événements sont retrouvés dans les
fichiers bruts par leur identifiant, pour recalculer le score avec les règles de regles.py.
"""
import csv
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import regles as R                       # noqa: E402
from gdelt_schema import lire_ligne      # noqa: E402


def lire_annotations(chemin):
    lignes = list(csv.DictReader(open(chemin, encoding="utf-8-sig"), delimiter=";"))
    return [l for l in lignes if l.get("event_id", "").strip()]


def retrouver(ids, dossier):
    trouves = {}
    for z in Path(dossier).glob("*.export.CSV.zip"):
        with zipfile.ZipFile(z) as f:
            for ligne in f.read(f.namelist()[0]).decode("utf-8", "replace").splitlines():
                if ligne.split("\t", 1)[0] in ids:
                    trouves[ligne.split("\t", 1)[0]] = lire_ligne(ligne)
    return trouves


def label(v):
    v = (v or "").strip().lower()
    return True if v.startswith("y") else False if v.startswith("n") else None


def parts_zone(dossier):
    """Part des jours où chaque zone a eu au moins un combat net (voir regles.compte_pour_zone)."""
    from collections import defaultdict
    jours, zones = set(), defaultdict(set)
    for z in Path(dossier).glob("*.export.CSV.zip"):
        with zipfile.ZipFile(z) as f:
            for ligne in f.read(f.namelist()[0]).decode("utf-8", "replace").splitlines():
                e = lire_ligne(ligne)
                e = R.nettoyer(e) if R.est_candidat(e) else None
                if e:
                    jours.add(e["DATEADDED"][:8])
                    if R.compte_pour_zone(e):
                        zones[R.cle_zone(e)].add(e["DATEADDED"][:8])
    return {k: len(v) / max(len(jours), 1) for k, v in zones.items()}


ZONES = {}


def evaluer(annot, evts, colonne):
    """Précision et rappel par seuil. Retourne les lignes du tableau."""
    paires = []
    for a in annot:
        e, lab = evts.get(a["event_id"]), label(a.get(colonne))
        if e is None or lab is None:
            continue
        e = R.nettoyer(e)
        s = R.score(e, ZONES.get(R.cle_zone(e), 0))[0] if e else -1   # -1 : retiré par un filtre
        paires.append((s, lab, a))
    pos = sum(l for _, l, _ in paires)
    lignes = []
    for seuil in (0, 30, 40, 50, 55, 60, 65, 70, 80):
        garde = [(s, l) for s, l, _ in paires if s >= seuil]
        vp = sum(l for _, l in garde)
        lignes.append([seuil, len(garde), vp, f"{100 * vp / len(garde):.0f} %" if garde else "-",
                       f"{100 * vp / pos:.0f} %" if pos else "-"])
    return paires, pos, lignes


if __name__ == "__main__":
    annot = lire_annotations(sys.argv[1])
    evts = retrouver({a["event_id"] for a in annot}, sys.argv[2])
    if len(sys.argv) > 3:
        ZONES.update(parts_zone(sys.argv[3]))
    print(f"{len(annot)} annotations, {len(evts)} évènements retrouvés, {len(ZONES)} zones mesurées")
    for col in ("Opinion", "opinion_revisee"):
        if col not in annot[0]:
            continue
        paires, pos, lignes = evaluer(annot, evts, col)
        print(f"\n== {col} : {pos} pertinents sur {len(paires)} ==")
        print("| Seuil | Gardés | Dont pertinents | Précision | Rappel |\n|---|---|---|---|---|")
        for l in lignes:
            print("| " + " | ".join(str(x) for x in l) + " |")
        print("\nPertinents et leur score :")
        for s, l, a in sorted(paires, key=lambda x: -x[0]):
            if l:
                print(f"  {s:6.1f}  n°{a['num']:>3} {a['code']:>4}  {a['url'][8:90]}")
        print("Non pertinents avec score >= 60 :")
        for s, l, a in sorted(paires, key=lambda x: -x[0]):
            if not l and s >= 60:
                print(f"  {s:6.1f}  n°{a['num']:>3} {a['code']:>4}  {a['url'][8:90]}")
