"""Teste chaque filtre du pipeline, seul et croisé avec le GKG, sur l'échantillon classé à la main.

Utilisation :
    python3 python/tester_gkg.py ANNOTATIONS.csv DOSSIER_BRUTS DOSSIER_GKG DOSSIER_ZONES

1. Contribution de chaque filtre : on part du pipeline complet et on retire un filtre à la fois.
2. Variantes croisées avec le GKG :
   - criminalité détectée sur le vrai titre (<PAGE_TITLE>) au lieu de l'adresse ;
   - relocalisation d'après les lieux cités dans l'article (V2Locations) ;
   - malus pour un article à thèmes de crime sans thème de conflit ;
   - bonus si l'article cite une organisation armée (Hamas, RSF, Houthis…).
Mesures : précision, rappel, F1 (échantillon) ; volume et événements aux États-Unis (24 h).
"""
import re
import sys
import zipfile
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import regles as R                       # noqa: E402
import evaluer_calibrage as E            # noqa: E402
import tester_solutions as T             # noqa: E402
from gdelt_schema import lire_ligne      # noqa: E402

BONUS_THEMES = 10
MALUS_CRIME = 10
BONUS_ORGS = 10
ORGS_ARMEES = re.compile(
    r"(hamas|hezbollah|houthi|ansar allah|taliban|al-shabaab|al shabaab|boko haram|iswap|islamic state|isis|daesh|"
    r"rapid support forces|\brsf\b|wagner|africa corps|m23|jnim|tehrik|\bttp\b|pkk|"
    r"armed forces|army|military|idf|defense forces|defence forces|revolutionary guard|irgc|militia|rebels?)")


def lire_gkg_complet(dossier, urls):
    """URL -> dict(titre, themes, lieux [(fips, type, lat, lon, nom)], orgs) pour les URL utiles."""
    infos = {}
    for z in sorted(Path(dossier).glob("*.gkg.csv.zip")):
        try:
            with zipfile.ZipFile(z) as f:
                texte = f.read(f.namelist()[0]).decode("utf-8", "replace")
        except zipfile.BadZipFile:
            continue
        for ligne in texte.splitlines():
            c = ligne.split("\t")
            if len(c) < 27 or c[4] not in urls:
                continue
            t = re.search(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>", c[26])
            lieux = []
            for l in c[9].split(";"):                      # V2Locations : type#nom#pays#adm1#adm2#lat#lon#id#position
                p = l.split("#")
                if len(p) >= 7 and p[2] and p[5]:
                    lieux.append((p[2], p[0], p[5], p[6], p[1], p[3]))
            orgs = " ; ".join({x.split(",")[0] for x in c[13].split(";") if x} |
                              {x.split(",")[0] for x in c[11].split(";") if x}).lower()
            infos[c[4]] = {"titre": t.group(1) if t else "",
                           "themes": {x.split(",")[0] for x in c[8].split(";") if x} or set(c[7].split(";")) - {""},
                           "lieux": lieux, "orgs": orgs}
    return infos


@dataclass(frozen=True)
class Config:
    codes: str = "strict"       # codes de faits divers : "strict", "" (aucun), "gkg" (18x gardés si thème de conflit GKG)
    blog: bool = True           # blogs et tribunes
    crime: str = "url"          # criminalité locale : "", "url", "titre", "url+titre"
    reloc: str = "acteurs"      # relocalisation : "", "acteurs", "gkg", "acteurs+gkg"
    us: bool = True             # solution 3 : limiter les États-Unis
    themes: bool = True         # solution 4 : bonus/malus thèmes de conflit GKG
    malus_crime: bool = False   # malus thèmes de crime GKG
    orgs: bool = False          # bonus organisation armée citée (GKG)
    seuil: bool = True          # score >= seuil d'affichage


def crime_titre(titre):
    t = re.sub(r"\s+", "-", titre.lower())
    return bool(R.MOTS_CRIME.search(t)) and not R.MOTS_CONFLIT_ARME.search(t)


def reloc_gkg(e, g):
    """Si l'événement est aux États-Unis : déplacer vers le pays non américain le plus cité dans l'article."""
    if e["ActionGeo_CountryCode"] != "US" or not g:
        return e
    pays = Counter(l[0] for l in g["lieux"] if l[0] != "US")
    if not pays:
        return e
    fips, _ = pays.most_common(1)[0]
    lieu = next(l for l in sorted(g["lieux"], key=lambda l: l[1] not in ("4", "5")) if l[0] == fips)
    e = dict(e)
    e.update({"ActionGeo_CountryCode": fips, "ActionGeo_Type": lieu[1], "ActionGeo_Lat": lieu[2],
              "ActionGeo_Long": lieu[3], "ActionGeo_FullName": lieu[4], "ActionGeo_ADM1Code": lieu[5] or fips,
              "lieu_corrige": "1"})
    return e


def appliquer(e, cfg, gkg, zones):
    """Renvoie l'événement gardé (éventuellement relocalisé) ou None."""
    g = gkg.get(e["SOURCEURL"])
    if cfg.codes and not R.passe_filtre_strict(e):
        conflit_gkg = bool(g) and any(T.THEMES_CONFLIT.match(t) for t in g["themes"])
        if cfg.codes == "strict" or not conflit_gkg:
            return None
    if cfg.blog and R.est_blog(e):
        return None
    if "url" in cfg.crime and R.est_crime_local(e):
        return None
    if "titre" in cfg.crime and g and crime_titre(g["titre"]):
        return None
    if "acteurs" in cfg.reloc:
        e = R.relocaliser(e)
    if "gkg" in cfg.reloc:
        e = reloc_gkg(e, g)
    if cfg.us and not T.s3_hors_us(e, gkg):
        return None
    if not cfg.seuil:
        return e
    s = R.score(e, zones.get(R.cle_zone(e), 0))[0]
    if g:
        conflit = any(T.THEMES_CONFLIT.match(t) for t in g["themes"])
        if cfg.themes:
            s += BONUS_THEMES if conflit else -BONUS_THEMES
        if cfg.malus_crime and not conflit and any(T.THEMES_CRIME.match(t) for t in g["themes"]):
            s -= MALUS_CRIME
        if cfg.orgs and R.categorie_acteurs(e) != "arme" and ORGS_ARMEES.search(g["orgs"]):
            s += BONUS_ORGS
    return e if s >= R.SEUIL_CORROBORE else None


def main():
    annot = E.lire_annotations(sys.argv[1])
    evts = E.retrouver({a["event_id"] for a in annot}, sys.argv[2])
    zones = E.parts_zone(sys.argv[4])
    pool = []
    for z in sorted(Path(sys.argv[2]).glob("*.export.CSV.zip")):
        with zipfile.ZipFile(z) as f:
            for ligne in f.read(f.namelist()[0]).decode("utf-8", "replace").splitlines():
                e = lire_ligne(ligne)
                if R.est_candidat(e):
                    pool.append(e)
    gkg = lire_gkg_complet(sys.argv[3], {e["SOURCEURL"] for e in pool})
    print(f"Échantillon : {len(annot)} événements, {sum(a['opinion_revisee'] == 'y' for a in annot)} pertinents ; "
          f"pool : {len(pool)} candidats (24 h) ; articles du pool trouvés dans le GKG : "
          f"{100 * sum(e['SOURCEURL'] in gkg for e in pool) / len(pool):.0f} % ; "
          f"avec titre : {100 * sum(bool(gkg.get(e['SOURCEURL'], {}).get('titre')) for e in pool) / len(pool):.0f} %\n")

    def mesurer(cfg):
        m = T.mesures([(a["opinion_revisee"] == "y", appliquer(evts[a["event_id"]], cfg, gkg, zones) is not None)
                       for a in annot])
        gardes = [x for x in (appliquer(e, cfg, gkg, zones) for e in pool) if x]
        return m, len(gardes), sum(x["ActionGeo_CountryCode"] == "US" for x in gardes), \
            sum(1 for x in gardes if x.get("lieu_corrige"))

    def tableau(titre, configs):
        print(f"### {titre}\n")
        print("| Configuration | Gardés | Pertinents | Précision | Rappel | F1 | Gardés (24 h) | Dont US | Relocalisés |")
        print("|---|---|---|---|---|---|---|---|---|")
        for nom, cfg in configs:
            (n, vp, p, r, f1), ng, nus, nrel = mesurer(cfg)
            print(f"| {nom} | {n} | {vp} | {100 * p:.0f} % | {100 * r:.0f} % | {f1:.2f} | {ng} | {nus} | {nrel} |")
        print()

    complet = Config()
    tableau("1. Contribution de chaque filtre (on retire un filtre à la fois)", [
        ("Pipeline complet (codes, blogs, criminalité, relocalisation, États-Unis, thèmes GKG, score ≥ 50)", complet),
        ("sans filtre des codes", replace(complet, codes="")),
        ("sans filtre blogs et tribunes", replace(complet, blog=False)),
        ("sans filtre criminalité locale", replace(complet, crime="")),
        ("sans relocalisation", replace(complet, reloc="")),
        ("sans limite États-Unis", replace(complet, us=False)),
        ("sans bonus/malus thèmes GKG", replace(complet, themes=False)),
        ("sans seuil de score", replace(complet, seuil=False)),
    ])
    tableau("2. Variantes croisées avec le GKG", [
        ("Pipeline complet (référence)", complet),
        ("criminalité sur le titre GKG au lieu de l'adresse", replace(complet, crime="titre")),
        ("criminalité sur l'adresse ou le titre GKG", replace(complet, crime="url+titre")),
        ("relocalisation par les lieux GKG au lieu des acteurs", replace(complet, reloc="gkg")),
        ("relocalisation par les acteurs, puis les lieux GKG", replace(complet, reloc="acteurs+gkg")),
        ("codes 18x gardés si thème de conflit GKG", replace(complet, codes="gkg")),
        ("+ malus thèmes de crime GKG (−10)", replace(complet, malus_crime=True)),
        ("+ bonus organisation armée citée (GKG, +10)", replace(complet, orgs=True)),
    ])
    meilleur = replace(complet, codes="gkg", orgs=True)
    tableau("3. Combinaison proposée", [
        ("Pipeline complet (référence)", complet),
        ("codes 18x si thème GKG + bonus organisation armée", meilleur),
        ("idem + criminalité sur l'adresse ou le titre GKG", replace(meilleur, crime="url+titre")),
    ])


if __name__ == "__main__":
    main()
