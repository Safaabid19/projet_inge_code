"""Analyse descriptive des fichiers GDELT bruts, pour construire et tester les règles de nettoyage.

Utilisation :
    python3 python/analyse_gdelt.py recent  data/analyse/recent  data/analyse/rapport_recent.md
    python3 python/analyse_gdelt.py mensuel data/analyse/mensuel data/analyse/rapport_mensuel.md

Mode 'recent'  : fichiers consécutifs (persistance des zones, récurrence des conflits).
Mode 'mensuel' : un jour par mois (stabilité des données et des règles dans le temps).

Étiquette faible : faute de classement manuel complet, l'adresse de l'article (URL) est
comparée à deux listes de mots-clés (conflit / fait divers). C'est un indicateur grossier,
utile pour comparer les règles entre elles, pas une vérité.
"""
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent))
import regles as R                       # noqa: E402
from gdelt_schema import lire_ligne      # noqa: E402

MOTS_CONFLIT = re.compile(r"(war|military|army|troops|soldier|airstrike|air-strike|strike|missile|drone|rebel|"
                          r"militant|insurg|jihad|terror|ceasefire|shelling|bomb|gaza|ukrain|russia|hamas|hezbollah|"
                          r"idf|israel|isis|iswap|boko|sudan|rsf|junta|offensive|frontline|houthi|sahel|myanmar|"
                          r"kashmir|attack|clash|militia|guerr|armee|conflict|invasion|raid)")
MOTS_FAIT_DIVERS = re.compile(r"(police|arrest|charged|court|sentenc|jail|prison|murder|homicide|stabb|robber|"
                              r"crash|accident|domestic|sheriff|trial|suspect|lawsuit|festival|film|movie|music|"
                              r"football|soccer|nba|nfl|golf|tennis|game|recipe|obituar|wedding|school-board|"
                              r"election|midterm|stock|earnings|deputy|kidnap|fire-|teen|student)")


def etiquette(url):
    """'conflit', 'fait_divers', 'mixte' ou 'inconnu' d'après les mots de l'adresse."""
    u = url.lower()
    c, f = bool(MOTS_CONFLIT.search(u)), bool(MOTS_FAIT_DIVERS.search(u))
    return "mixte" if c and f else "conflit" if c else "fait_divers" if f else "inconnu"


def lire(dossier):
    """Renvoie (nb lignes totales, nb erreurs de format, candidats [(fichier, évènement)])."""
    total, erreurs, candidats = 0, 0, []
    for z in sorted(Path(dossier).glob("*.export.CSV.zip")):
        with zipfile.ZipFile(z) as f:
            texte = f.read(f.namelist()[0]).decode("utf-8", "replace")
        for ligne in texte.splitlines():
            total += 1
            try:
                e = lire_ligne(ligne)
            except ValueError:
                erreurs += 1
                continue
            if R.est_candidat(e):
                candidats.append((z.name[:14], e))
    return total, erreurs, candidats


def pct(n, d):
    return f"{100 * n / d:.1f} %" if d else "-"


def tableau(titre_cols, lignes):
    out = ["| " + " | ".join(titre_cols) + " |", "|" + "---|" * len(titre_cols)]
    out += ["| " + " | ".join(str(x) for x in l) + " |" for l in lignes]
    return "\n".join(out)


def repartition(compteur, total, n=15, etiquettes=None):
    lignes = []
    for k, v in compteur.most_common(n):
        lignes.append([k or "(vide)", v, pct(v, total)] + ([etiquettes[k]] if etiquettes else []))
    return lignes


def nom_pays(evts):
    """Code FIPS -> nom de pays le plus fréquent (dernier segment du nom du lieu)."""
    noms = defaultdict(Counter)
    for e in evts:
        noms[e["ActionGeo_CountryCode"]][e["ActionGeo_FullName"].split(",")[-1].strip()] += 1
    return {k: c.most_common(1)[0][0] for k, c in noms.items()}


def composition(evts):
    """Répartition des étiquettes faibles d'une liste d'évènements, en texte court."""
    c = Counter(etiquette(e["SOURCEURL"]) for e in evts)
    n = len(evts)
    return f"conflit {pct(c['conflit'], n)} · fait divers {pct(c['fait_divers'], n)}"


def analyser(mode, dossier, sortie):
    total, erreurs, cand = lire(dossier)
    fichiers = sorted({f for f, _ in cand})
    evts = [e for _, e in cand]
    n = len(evts)
    pays = nom_pays(evts)
    r = [f"# Rapport d'analyse GDELT : {mode}", "",
         f"- Dossier : `{dossier}` ({len(list(Path(dossier).glob('*.zip')))} fichiers, "
         f"du {fichiers[0][:8] if fichiers else '?'} au {fichiers[-1][:8] if fichiers else '?'})",
         f"- Lignes lues : {total} ; lignes au mauvais format : {erreurs}",
         f"- Évènements candidats (familles 18/19/20, localisés) : {n} ({pct(n, total)} des lignes)", ""]

    # 1. Répartitions des variables
    r += ["## 1. Répartition des variables (candidats)", "", "### Famille et code CAMEO", ""]
    r += [tableau(["Famille", "Nombre", "Part"], repartition(Counter(e["EventRootCode"] for e in evts), n)), ""]
    codes = Counter(e["EventCode"] for e in evts)
    comp_code = {k: composition([e for e in evts if e["EventCode"] == k]) for k in codes}
    r += [tableau(["Code", "Nombre", "Part", "Étiquette faible"], repartition(codes, n, 20, comp_code)), ""]

    cats = Counter(R.categorie_acteurs(e) for e in evts)
    comp_cat = {k: composition([e for e in evts if R.categorie_acteurs(e) == k]) for k in cats}
    r += ["### Catégorie d'acteurs", "", tableau(["Catégorie", "Nombre", "Part", "Étiquette faible"],
                                                  repartition(cats, n, 10, comp_cat)), ""]
    types = Counter(t for e in evts for t in R.types_acteurs(e))
    r += ["### Types d'acteurs les plus fréquents (acteurs 1 et 2)", "",
          tableau(["Type", "Nombre", "Part des candidats"], repartition(types, n, 15)), ""]

    root = Counter(e["IsRootEvent"] for e in evts)
    comp_root = {k: composition([e for e in evts if e["IsRootEvent"] == k]) for k in root}
    r += ["### IsRootEvent", "", tableau(["Valeur", "Nombre", "Part", "Étiquette faible"],
                                         repartition(root, n, 3, comp_root)), ""]

    def tranche(v, bornes):
        v = int(v or 0)
        for b in bornes:
            if v <= b:
                return f"≤ {b}"
        return f"> {bornes[-1]}"
    for col, bornes in (("NumSources", [1, 2, 5]), ("NumArticles", [1, 2, 5, 10, 50])):
        c = Counter(tranche(e[col], bornes) for e in evts)
        r += [f"### {col}", "", tableau(["Tranche", "Nombre", "Part"], repartition(c, n, 10)), ""]

    geo = Counter(e["ActionGeo_Type"] for e in evts)
    r += ["### Précision du lieu (ActionGeo_Type : 1 pays, 2 état US, 3 ville US, 4 ville, 5 région)", "",
          tableau(["Type", "Nombre", "Part"], repartition(geo, n, 6)), ""]

    def tr_ecart(e):
        x = R.ecart_jours(e)
        if x is None:
            return "invalide"
        for b, lab in ((0, "0 j"), (1, "1 j"), (7, "2-7 j"), (30, "8-30 j"), (365, "31-365 j")):
            if x <= b:
                return lab
        return "> 1 an"
    ec = Counter(tr_ecart(e) for e in evts)
    r += ["### Écart entre date des faits et détection", "", tableau(["Écart", "Nombre", "Part"], repartition(ec, n, 8)), ""]

    gold = Counter(e["GoldsteinScale"] for e in evts)
    r += ["### GoldsteinScale", "", tableau(["Valeur", "Nombre", "Part"], repartition(gold, n, 6)), ""]

    us = sum(1 for e in evts if e["ActionGeo_CountryCode"] == "US")
    r += [f"- Part des candidats situés aux États-Unis : {pct(us, n)}", ""]

    # 2. Entonnoir des règles
    strict = [e for e in evts if R.passe_filtre_strict(e)]
    sans_blog = [e for e in strict if not R.est_blog(e)]
    sans_crime = [e for e in sans_blog if not R.est_crime_local(e)]
    filtre = [R.relocaliser(e) for e in sans_crime]
    nb_reloc = sum(1 for e in filtre if e.get("lieu_corrige"))
    jours = sorted({e["DATEADDED"][:8] for e in filtre})
    zone_jours = defaultdict(set)
    for e in filtre:
        if R.compte_pour_zone(e):
            zone_jours[R.cle_zone(e)].add(e["DATEADDED"][:8])
    nb_jours = max(len(jours), 1)
    part_zone = {k: len(v) / nb_jours for k, v in zone_jours.items()}
    if mode == "mensuel":           # jours non consécutifs : la persistance n'a pas de sens
        part_zone = {}
    notes = [(R.score(e, part_zone.get(R.cle_zone(e), 0))[0], e) for e in filtre]
    nv, co = R.SEUIL_NON_VERIFIE, R.SEUIL_CORROBORE

    r += ["## 2. Entonnoir des règles", "",
          tableau(["Étape", "Évènements", "Part des candidats", "Étiquette faible"], [
              ["Candidats (18/19/20 localisés)", n, "100 %", composition(evts)],
              ["Après filtre strict (codes de faits divers retirés)", len(strict), pct(len(strict), n), composition(strict)],
              ["Après retrait des blogs et tribunes", len(sans_blog), pct(len(sans_blog), n), composition(sans_blog)],
              ["Après retrait de la criminalité locale (titre)", len(sans_crime), pct(len(sans_crime), n), composition(sans_crime)],
              [f"Score ≥ {nv} (`non_verifie` ou mieux)", sum(1 for s, _ in notes if s >= nv),
               pct(sum(1 for s, _ in notes if s >= nv), n), composition([e for s, e in notes if s >= nv])],
              [f"Score ≥ {co} (`corrobore`, affiché)", sum(1 for s, _ in notes if s >= co),
               pct(sum(1 for s, _ in notes if s >= co), n), composition([e for s, e in notes if s >= co])],
              ["Score ≥ 60 (haute confiance)", sum(1 for s, _ in notes if s >= 60),
               pct(sum(1 for s, _ in notes if s >= 60), n), composition([e for s, e in notes if s >= 60])],
          ]), ""]
    r += [f"- Évènements relocalisés (situés aux États-Unis, acteur étranger) : {nb_reloc} ({pct(nb_reloc, len(filtre))} des évènements gardés)",
          "- Attention : l'étiquette faible repose sur des mots du titre proches de ceux du filtre « criminalité locale » ;"
          " elle surestime donc l'effet de ce filtre. Voir l'évaluation sur le classement manuel.", ""]
    bins = Counter(min(int(s // 10) * 10, 90) for s, _ in notes)
    r += ["### Distribution du score (après filtre strict)", "",
          tableau(["Score", "Évènements", "Étiquette faible"],
                  [[f"{b}-{b + 9}", bins[b], composition([e for s, e in notes if min(int(s // 10) * 10, 90) == b])]
                   for b in range(0, 100, 10)]), ""]

    # Exemples pour contrôle à la main
    top = sorted(notes, key=lambda x: -x[0])
    r += ["### Exemples (pour contrôle à la main)", "", "Meilleurs scores :", ""]
    r += [f"- {s} · {e['EventCode']} · {e['ActionGeo_FullName']} · {e['SOURCEURL'][:110]}" for s, e in top[:8]]
    r += ["", f"Scores entre {nv} et {co - 1} :", ""]
    r += [f"- {s} · {e['EventCode']} · {e['ActionGeo_FullName']} · {e['SOURCEURL'][:110]}"
          for s, e in [x for x in top if nv <= x[0] < co][:8]]
    r += [""]

    # 3. Récurrence des conflits (zones et pays)
    armes = [e for e in filtre if R.categorie_acteurs(e) == "arme"]
    r += ["## 3. Récurrence des conflits armés", "",
          f"Évènements avec un acteur armé après filtre strict : {len(armes)}. Jours couverts : {nb_jours}.", ""]
    par_pays = Counter(e["ActionGeo_CountryCode"] for e in armes)
    jours_pays = defaultdict(set)
    for e in armes:
        jours_pays[e["ActionGeo_CountryCode"]].add(e["DATEADDED"][:8] if mode == "recent" else e["DATEADDED"][:6])
    unite = "jours" if mode == "recent" else "mois"
    nb_unites = nb_jours if mode == "recent" else len({e["DATEADDED"][:6] for e in filtre})
    r += [tableau(["Pays (FIPS)", "Nom", "Évènements armés", f"{unite.capitalize()} présents / {nb_unites}"],
                  [[k, pays.get(k, "?"), v, len(jours_pays[k])] for k, v in par_pays.most_common(25)]), ""]
    if mode == "recent":
        regions = sorted(zone_jours.items(), key=lambda x: (-len(x[1]), x[0]))[:20]
        noms_reg = {}
        for e in filtre:
            noms_reg.setdefault(R.cle_zone(e), e["ActionGeo_FullName"])
        r += ["### Régions (ADM1) les plus persistantes (combats nets, hors États-Unis)", "",
              tableau(["Région", "Exemple de lieu", f"Jours / {nb_jours}"],
                      [[k, noms_reg.get(k, "?")[:45], len(v)] for k, v in regions]), ""]
        actives = sum(1 for v in part_zone.values() if v >= R.SEUIL_ZONE_ACTIVE)
        r += [f"- Régions « actives » (combats nets au moins {int(R.SEUIL_ZONE_ACTIVE * 100)} % des jours) : {actives}", ""]

    # 4. Sources
    def domaine(u):
        return urlparse(u).netloc.replace("www.", "")
    r += ["## 4. Sources les plus fréquentes", "",
          tableau(["Acteurs armés : domaine", "Nb"], Counter(domaine(e["SOURCEURL"]) for e in armes).most_common(10)), "",
          tableau(["Faits divers (police, crime, civils) : domaine", "Nb"],
                  Counter(domaine(e["SOURCEURL"]) for e in evts if R.categorie_acteurs(e) == "fait_divers").most_common(10)), ""]

    # 5. Par mois (mode mensuel)
    if mode == "mensuel":
        par_mois = defaultdict(list)
        for f, e in cand:
            par_mois[f[:6]].append(e)
        lignes = []
        for m in sorted(par_mois):
            es = par_mois[m]
            fl = [x for x in (R.nettoyer(e) for e in es) if x]
            ar = [e for e in fl if R.categorie_acteurs(e) == "arme"]
            sc = [R.score(e)[0] for e in fl]
            top3 = ", ".join(pays.get(k, k) for k, _ in Counter(e["ActionGeo_CountryCode"] for e in ar).most_common(3))
            lignes.append([m, len(es), pct(len(fl), len(es)), pct(len(ar), len(fl)),
                           pct(sum(1 for e in es if e["IsRootEvent"] == "1"), len(es)),
                           pct(sum(1 for s in sc if s >= R.SEUIL_CORROBORE), len(fl)), top3])
        r += ["## 5. Évolution mois par mois (1er du mois, 4 fichiers)", "",
              tableau(["Mois", "Candidats", "Après filtre", "Dont armés", "IsRoot = 1", f"Score ≥ {R.SEUIL_CORROBORE}", "Pays armés en tête"],
                      lignes), ""]

    Path(sortie).write_text("\n".join(r), encoding="utf-8")
    print(f"{mode} : {total} lignes, {n} candidats, rapport -> {sortie}")


if __name__ == "__main__":
    analyser(sys.argv[1], sys.argv[2], sys.argv[3])
