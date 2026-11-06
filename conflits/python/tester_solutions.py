"""Teste les solutions de la partie 1 de docs/solutions-filtrage-donnees.md.

Utilisation :
    python3 python/tester_solutions.py ANNOTATIONS.csv DOSSIER_BRUTS DOSSIER_GKG DOSSIER_ZONES

Chaque solution est un filtre (garder / écarter) mesuré de deux façons :
- « seule »   : appliquée aux candidats bruts (familles 18/19/20 localisées) ;
- « ajoutée » : appliquée en plus du pipeline actuel (regles.nettoyer puis score >= seuil d'affichage).

Mesures :
- sur l'échantillon classé à la main (colonne opinion_revisee) : précision, rappel, F1 ;
- sur tous les candidats des fichiers bruts (24 h) : volume gardé et événements aux États-Unis.
"""
import csv
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent))
import regles as R                       # noqa: E402
import evaluer_calibrage as E            # noqa: E402
from gdelt_schema import lire_ligne      # noqa: E402

# --- Solution 4 : thèmes GKG ---------------------------------------------------
THEMES_CONFLIT = re.compile(r"^(ARMEDCONFLICT|MILITARY|TERROR|REBELLION|CEASEFIRE|PEACEKEEPING|"
                            r"TAX_FNCACT_SOLDIERS?|TAX_FNCACT_MILITANTS?|TAX_FNCACT_INSURGENTS?)")
THEMES_CONFLIT_LARGE = re.compile(THEMES_CONFLIT.pattern[:-1] + r"|KILL|WB_2433_CONFLICT_AND_VIOLENCE|SECURITY_SERVICES)")
THEMES_CRIME = re.compile(r"^(CRIME_|ARREST|TAX_FNCACT_POLICE)")

# --- Solution 5 : médias internationaux ---------------------------------------
MEDIAS_INTERNATIONAUX = {
    "reuters.com", "apnews.com", "afp.com", "france24.com", "bbc.com", "bbc.co.uk", "aljazeera.com",
    "dw.com", "theguardian.com", "nytimes.com", "washingtonpost.com", "cnn.com", "aa.com.tr",
    "timesofisrael.com", "jpost.com", "kyivindependent.com", "kyivpost.com", "middleeasteye.net",
    "arabnews.com", "english.aawsat.com", "thenationalnews.com", "rferl.org", "voanews.com",
    "euronews.com", "lemonde.fr", "rfi.fr", "allafrica.com", "english.news.cn", "scmp.com",
    "foreignpolicy.com", "theconversation.com", "hindustantimes.com", "dawn.com", "ynetnews.com",
}


def lire_gkg(dossier, urls):
    """URL -> ensemble des thèmes, limité aux URL utiles (pour ne pas tout charger en mémoire)."""
    themes = {}
    for z in sorted(Path(dossier).glob("*.gkg.csv.zip")):
        try:
            with zipfile.ZipFile(z) as f:
                texte = f.read(f.namelist()[0]).decode("utf-8", "replace")
        except zipfile.BadZipFile:
            continue
        for ligne in texte.splitlines():
            c = ligne.split("\t")
            if len(c) > 8 and c[4] in urls:
                v2 = {x.split(",")[0] for x in c[8].split(";") if x}
                themes[c[4]] = v2 or ({x for x in c[7].split(";") if x})
    return themes


# --- Les filtres ---------------------------------------------------------------
def s1_acteurs(e, _):
    """Solution 1 : un acteur armé, un groupe connu, ou un gouvernement face à un autre pays ou à un acteur armé."""
    types = R.types_acteurs(e)
    if types & R.ACTEURS_ARMES or R.groupe_connu(e):
        return True
    p1, p2 = e["Actor1CountryCode"], e["Actor2CountryCode"]
    return "GOV" in types and bool(p1 and p2 and p1 != p2)


CODES_GARDES = {"183", "1831", "1832", "1833", "184", "186", "191", "192", "194", "195", "196",
                "20", "200", "201", "202", "203", "204", "2041", "2042"}
CODES_SI_ARME = {"18", "180", "181", "182", "1821", "1822", "1823", "185", "19", "190", "193"}


def s2_codes(e, _):
    """Solution 2 : codes de conflit gardés ; codes vagues seulement avec un acteur armé."""
    if e["EventCode"] in CODES_GARDES:
        return True
    return e["EventCode"] in CODES_SI_ARME and bool(R.types_acteurs(e) & R.ACTEURS_ARMES)


def s3_hors_us(e, _):
    """Solution 3 : écarter les événements situés aux États-Unis, sauf acteur armé avec un code de conflit."""
    if e["ActionGeo_CountryCode"] != "US":
        return True
    return bool(R.types_acteurs(e) & R.ACTEURS_ARMES) and e["EventCode"] in R.CODES_CONFLIT


def s4_gkg(motif):
    def f(e, gkg):
        """Solution 4 : garder si l'article a un thème de conflit ; inconnu du GKG = gardé."""
        th = gkg.get(e["SOURCEURL"])
        if th is None:
            return True
        return any(motif.match(t) for t in th)
    return f


def s5_medias(e, _):
    """Solution 5 : ne garder que les médias internationaux de la liste."""
    d = urlparse(e["SOURCEURL"]).netloc.lower().replace("www.", "")
    return d in MEDIAS_INTERNATIONAUX


SOLUTIONS = [
    ("1. Type d'acteurs", s1_acteurs),
    ("2. Codes CAMEO affinés", s2_codes),
    ("3. Limiter les États-Unis", s3_hors_us),
    ("4a. Thèmes GKG (conflit strict)", s4_gkg(THEMES_CONFLIT)),
    ("4b. Thèmes GKG (conflit large)", s4_gkg(THEMES_CONFLIT_LARGE)),
    ("5. Médias internationaux", s5_medias),
]


def mesures(paires):
    """paires = [(pertinent, gardé)] -> (gardés, vrais positifs, précision, rappel, F1)."""
    pos = sum(p for p, _ in paires)
    g = [p for p, k in paires if k]
    vp = sum(g)
    prec = vp / len(g) if g else 0
    rap = vp / pos if pos else 0
    f1 = 2 * prec * rap / (prec + rap) if prec + rap else 0
    return len(g), vp, prec, rap, f1


def main():
    annot = E.lire_annotations(sys.argv[1])
    evts = E.retrouver({a["event_id"] for a in annot}, sys.argv[2])
    E.ZONES.update(E.parts_zone(sys.argv[4]))

    pool = []
    for z in sorted(Path(sys.argv[2]).glob("*.export.CSV.zip")):
        with zipfile.ZipFile(z) as f:
            for ligne in f.read(f.namelist()[0]).decode("utf-8", "replace").splitlines():
                e = lire_ligne(ligne)
                if R.est_candidat(e):
                    pool.append(e)
    gkg = lire_gkg(sys.argv[3], {e["SOURCEURL"] for e in pool})
    couverture = sum(1 for e in pool if e["SOURCEURL"] in gkg) / len(pool)

    def pipeline(e):
        x = R.nettoyer(e)
        if x is None:
            return None
        return x if R.score(x, E.ZONES.get(R.cle_zone(x), 0))[0] >= R.SEUIL_CORROBORE else None

    def lignes(mode):
        out = []
        base_ech = [(a["opinion_revisee"] == "y", evts[a["event_id"]]) for a in annot]
        base_pool = pool
        if mode == "ajoutee":
            base_ech = [(p, pipeline(e)) for p, e in base_ech]
            base_pool = [x for x in (pipeline(e) for e in pool) if x]
            ref = mesures([(p, e is not None) for p, e in base_ech])
            out.append(("Pipeline actuel (référence)", ref, len(base_pool),
                        sum(e["ActionGeo_CountryCode"] == "US" for e in base_pool)))
        else:
            ref = mesures([(p, True) for p, _ in base_ech])
            out.append(("Aucun filtre (candidats bruts)", ref, len(pool),
                        sum(e["ActionGeo_CountryCode"] == "US" for e in pool)))
        for nom, f in SOLUTIONS:
            m = mesures([(p, e is not None and f(e, gkg)) for p, e in base_ech])
            gardes = [e for e in base_pool if f(e, gkg)]
            out.append((nom, m, len(gardes), sum(e["ActionGeo_CountryCode"] == "US" for e in gardes)))
        return out

    print(f"Échantillon : {len(annot)} événements, {sum(a['opinion_revisee'] == 'y' for a in annot)} pertinents. "
          f"Pool : {len(pool)} candidats (24 h). Couverture GKG du pool : {100 * couverture:.0f} %.\n")
    for mode, titre in (("seule", "Solution seule (sur les candidats bruts)"),
                        ("ajoutee", "Solution ajoutée au pipeline actuel (nettoyage + score ≥ 50)")):
        print(f"### {titre}\n")
        print("| Filtre | Gardés (échantillon) | Pertinents gardés | Précision | Rappel | F1 | Gardés (24 h) | Dont aux États-Unis |")
        print("|---|---|---|---|---|---|---|---|")
        for nom, (n, vp, p, r, f1), npool, nus in lignes(mode):
            print(f"| {nom} | {n} | {vp} | {100 * p:.0f} % | {100 * r:.0f} % | {f1:.2f} | {npool} | {nus} |")
        print()

    # Combinaisons retenues : solution 3 + thèmes GKG, en filtre strict ou en bonus/malus dans le score
    print("### Combinaisons (ajoutées au pipeline actuel)\n")
    print("| Combinaison | Gardés (échantillon) | Pertinents gardés | Précision | Rappel | F1 | Gardés (24 h) | Dont aux États-Unis |")
    print("|---|---|---|---|---|---|---|---|")
    s4 = s4_gkg(THEMES_CONFLIT)

    def score_gkg(x, bonus):
        s = R.score(x, E.ZONES.get(R.cle_zone(x), 0))[0]
        th = gkg.get(x["SOURCEURL"])
        if th is not None and bonus:
            s += bonus if any(THEMES_CONFLIT.match(t) for t in th) else -bonus
        return s

    variantes = [("3 + 4a en filtre strict", lambda x: s3_hors_us(x, gkg) and s4(x, gkg)
                  and score_gkg(x, 0) >= R.SEUIL_CORROBORE)]
    for b in (5, 10, 15):
        variantes.append((f"3 + 4 en score (±{b} points)", lambda x, b=b: s3_hors_us(x, gkg)
                          and score_gkg(x, b) >= R.SEUIL_CORROBORE))
    propres_pool = [x for x in (R.nettoyer(e) for e in pool) if x]
    for nom, garder in variantes:
        m = mesures([(a["opinion_revisee"] == "y", (lambda x: x is not None and garder(x))(R.nettoyer(evts[a["event_id"]])))
                     for a in annot])
        g = [x for x in propres_pool if garder(x)]
        n, vp, p_, r, f1 = m
        print(f"| {nom} | {n} | {vp} | {100 * p_:.0f} % | {100 * r:.0f} % | {f1:.2f} | {len(g)} | "
              f"{sum(x['ActionGeo_CountryCode'] == 'US' for x in g)} |")
    print()


if __name__ == "__main__":
    main()
