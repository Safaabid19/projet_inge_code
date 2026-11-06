"""Exporte les événements retenus par le pipeline complet (avec les règles GKG proposées) pour la carte.

Utilisation :
    python3 python/exporter_carte.py DOSSIER_BRUTS DOSSIER_GKG DOSSIER_ZONES conflits_filtres.json

Règles appliquées : celles de docs/croisement_gkg.md (combinaison proposée) :
codes 18x gardés si acteur armé ou thème de conflit GKG, blogs et tribunes retirés, criminalité locale
(adresse ou titre GKG) retirée, relocalisation par les acteurs, limite États-Unis, score avec bonus/malus
thèmes GKG (±10) et bonus organisation armée (+10), seuil d'affichage regles.SEUIL_CORROBORE.
"""
import html
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import regles as R                       # noqa: E402
import evaluer_calibrage as E            # noqa: E402
import tester_gkg as G                   # noqa: E402
import tester_solutions as T             # noqa: E402
from gdelt_schema import lire_ligne      # noqa: E402

CONFIG = G.Config(codes="gkg", orgs=True, crime="url+titre")


def score_final(e, g, zones):
    """Score avec les bonus GKG (mêmes règles que tester_gkg.appliquer)."""
    s = R.score(e, zones.get(R.cle_zone(e), 0))[0]
    if g:
        s += G.BONUS_THEMES if any(T.THEMES_CONFLIT.match(t) for t in g["themes"]) else -G.BONUS_THEMES
        if R.categorie_acteurs(e) != "arme" and G.ORGS_ARMEES.search(g["orgs"]):
            s += G.BONUS_ORGS
    return round(s, 1)


def main():
    brut, dossier_gkg, dossier_zones, sortie = sys.argv[1:5]
    zones = E.parts_zone(dossier_zones)
    pool = []
    for z in sorted(Path(brut).glob("*.export.CSV.zip")):
        with zipfile.ZipFile(z) as f:
            for ligne in f.read(f.namelist()[0]).decode("utf-8", "replace").splitlines():
                e = lire_ligne(ligne)
                if R.est_candidat(e):
                    pool.append(e)
    gkg = G.lire_gkg_complet(dossier_gkg, {e["SOURCEURL"] for e in pool})

    points, vus = [], set()
    for e in pool:
        x = G.appliquer(e, CONFIG, gkg, zones)
        if x is None:
            continue
        cle = (x["SOURCEURL"], x["ActionGeo_Lat"], x["ActionGeo_Long"])
        if cle in vus:                      # un seul point par article et par lieu
            continue
        vus.add(cle)
        g = gkg.get(x["SOURCEURL"], {})
        points.append({
            "lat": float(x["ActionGeo_Lat"]), "lon": float(x["ActionGeo_Long"]),
            "lieu": x["ActionGeo_FullName"], "date": x["DATEADDED"][:8], "code": x["EventCode"],
            "famille": x["EventRootCode"], "score": score_final(x, g, zones),
            "titre": html.unescape(g.get("titre", "")) or x["SOURCEURL"], "url": x["SOURCEURL"],
            "relocalise": bool(x.get("lieu_corrige")), "acteurs": R.categorie_acteurs(x),
        })
    Path(sortie).write_text(json.dumps(points, ensure_ascii=False), encoding="utf-8")
    print(f"{len(pool)} candidats -> {len(points)} points (articles x lieux) -> {sortie}")


if __name__ == "__main__":
    main()
