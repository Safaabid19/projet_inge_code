"""Règles de nettoyage et score de pertinence des événements GDELT (voir docs/info_var.md).

Les poids et seuils sont regroupés ici pour être réglés sans toucher au reste du code.
Chaque fonction prend un événement sous forme de dictionnaire (noms de gdelt_schema.py).
"""
import math

# --- Codes CAMEO -------------------------------------------------------------
FAMILLES_CANDIDATES = {"18", "19", "20"}
CODES_CONFLIT = {"183", "1831", "1832", "1833", "184", "191", "192", "194", "195", "196",
                 "20", "200", "201", "202", "203", "204", "2041", "2042"}
CODES_AMBIGUS = {"19", "190", "193"}          # gardés, score réduit
# Tout le reste de la famille 18 (180-182, 185, 186…) est retiré : fait divers ou trop ambigu.

# --- Types d'acteurs ---------------------------------------------------------
ACTEURS_ARMES = {"MIL", "REB", "INS", "SEP", "UAF", "IMG"}
ACTEURS_ETAT = {"GOV", "SPY", "OPP", "PKO"}
ACTEURS_FAIT_DIVERS = {"COP", "CRM", "CVL"}

# --- Poids du score (total 100) et seuils -------------------------------------
POIDS = {"acteurs": 30, "action": 20, "couverture": 20, "importance": 10, "lieu": 10, "zone": 10}
MALUS_ANCIENNETE = 15
JOURS_ANCIENNETE = 7
SEUIL_ZONE_ACTIVE = 0.3          # part des jours avec événements armés au-delà de laquelle la zone est active
SEUIL_CORROBORE = 50          # calibrage du 03/11/2026 : meilleur équilibre précision / rappel
SEUIL_NON_VERIFIE = 40
# Lieu : 4 ville hors US, 5 région hors US, 1 centre d'un pays, 2 et 3 = états et villes des États-Unis.
# Analyse du 03/11/2026 : les évènements situés aux États-Unis sont à 43 % des faits divers (8 % de conflits).
PRECISION_LIEU = {"4": 1.0, "5": 0.6, "1": 0.5, "2": 0.0, "3": 0.0}
# IsRootEvent ne distingue pas les conflits (analyse du 03/11/2026) : composante neutre
# en attendant la confiance d'extraction de la table Mentions.
IMPORTANCE_NEUTRE = 0.5


def types_acteurs(e):
    """Ensemble des codes de type des deux acteurs (3 types chacun)."""
    return {e[f"Actor{a}Type{t}Code"] for a in (1, 2) for t in (1, 2, 3)} - {""}


def groupe_connu(e):
    return bool(e["Actor1KnownGroupCode"] or e["Actor2KnownGroupCode"])


def categorie_acteurs(e):
    """Catégorie des acteurs, de la plus à la moins liée à un conflit armé :

    'arme'        : armée, rebelles, insurgés, milices… ;
    'pays'        : deux acteurs de pays différents, sans type (ex. RUSSIA contre UKRAINE) ;
    'etat'        : gouvernement, renseignement, opposition, casques bleus, groupe connu ;
    'autre'       : autres rôles non armés (presse, justice, entreprises, éducation…) ;
    'fait_divers' : seulement police, criminels ou civils ;
    'vide'        : aucun acteur identifié.
    """
    types = types_acteurs(e)
    if types & ACTEURS_ARMES:
        return "arme"
    p1, p2 = e["Actor1CountryCode"], e["Actor2CountryCode"]
    if p1 and p2 and p1 != p2 and not types:
        return "pays"
    if types & ACTEURS_ETAT or groupe_connu(e):
        return "etat"
    if types and types <= ACTEURS_FAIT_DIVERS:
        return "fait_divers"
    if types:
        return "autre"
    return "vide"


SCORE_ACTEURS = {"arme": 1.0, "pays": 0.7, "etat": 0.5, "autre": 0.2, "fait_divers": 0.0, "vide": 0.0}


def est_candidat(e):
    """Événement de conflit localisé (avant tout nettoyage)."""
    return e["EventRootCode"] in FAMILLES_CANDIDATES and e["ActionGeo_Lat"] != ""


def passe_filtre_strict(e):
    """Retire les faits divers évidents : famille 18, sauf attentats (183x), boucliers humains (184)
    et agressions commises par ou contre un acteur armé (calibrage du 03/11/2026 : une frappe de
    l'armée birmane était codée 182 « agression physique »)."""
    if e["EventCode"] in CODES_CONFLIT or e["EventCode"] in CODES_AMBIGUS:
        return True
    return e["EventRootCode"] == "18" and categorie_acteurs(e) == "arme"


def cle_zone(e):
    """Région de l'évènement (ADM1), ou pays si la région est inconnue."""
    return e["ActionGeo_ADM1Code"] or e["ActionGeo_CountryCode"]


def compte_pour_zone(e):
    """Vrai si l'évènement sert à mesurer la persistance d'une zone de conflit.

    On ne retient que des combats nets : acteur armé avec un code de conflit ou 190, ou deux pays
    avec un code de conflit (pas 190) ; lieu précis (ville ou région) et hors États-Unis. Sinon Washington ou New York, où se tiennent
    les déclarations sur les guerres, apparaissent comme des « zones actives ».
    """
    cat = categorie_acteurs(e)
    code_ok = (cat == "arme" and (e["EventCode"] in CODES_CONFLIT or e["EventCode"] == "190")) or \
              (cat == "pays" and e["EventCode"] in CODES_CONFLIT)
    # Deux pays avec le code vague 190 ne suffisent pas (04/11/2026) : le différend commercial
    # Canada / États-Unis faisait de Toronto une « zone active ».
    return code_ok and e["ActionGeo_CountryCode"] != "US" and e["ActionGeo_Type"] in ("4", "5")


def ecart_jours(e):
    """Jours entre la date supposée des faits et la détection (None si date invalide)."""
    try:
        from datetime import date
        d = e["Day"]; a = e["DATEADDED"]
        return (date(int(a[:4]), int(a[4:6]), int(a[6:8])) - date(int(d[:4]), int(d[4:6]), int(d[6:8]))).days
    except (ValueError, KeyError):
        return None


def score(e, part_zone=0.0):
    """Score de pertinence sur 100, et détail par composante.

    part_zone : part des jours de la fenêtre où la région (ADM1) a eu un événement armé (0 à 1).
    """
    cat = categorie_acteurs(e)
    c = {
        "acteurs": SCORE_ACTEURS[cat],
        "action": 1.0 if e["EventCode"] in CODES_CONFLIT else 0.5 if e["EventCode"] in CODES_AMBIGUS else 0.0,
        "couverture": min(math.log1p(int(e["NumArticles"] or 0)) / math.log(11), 1.0),
        "importance": IMPORTANCE_NEUTRE,
        "lieu": PRECISION_LIEU.get(e["ActionGeo_Type"], 0.0),
        "zone": min(part_zone, 1.0),
    }
    total = sum(POIDS[k] * v for k, v in c.items())
    ecart = ecart_jours(e)
    if ecart is not None and ecart > JOURS_ANCIENNETE and part_zone < SEUIL_ZONE_ACTIVE:
        total -= MALUS_ANCIENNETE
    return round(total, 1), c


def statut(total):
    if total >= SEUIL_CORROBORE:
        return "corrobore"
    if total >= SEUIL_NON_VERIFIE:
        return "non_verifie"
    return "rejete"


# =============================================================================
# Filtres sur la source et le titre (04/11/2026)
# =============================================================================
import csv as _csv
import re as _re
from pathlib import Path as _Path
from urllib.parse import urlparse as _urlparse

# Blogs, tribunes et pages de liste : ce ne sont pas des comptes rendus de faits.
# Les « live-blogs » des médias (fils en direct sur Gaza, l'Ukraine…) sont gardés : ce sont des faits.
PLATEFORMES_BLOG = _re.compile(r"(^|\.)(blogspot|wordpress|substack|medium|tumblr|livejournal|over-blog)\.")
# « /category/ » n'est pas retenu : certains médias y rangent leurs articles (ex. /category/world/).
CHEMINS_BLOG = _re.compile(r"/(blogs?|columns?|columnists?|commentary|editorials?|op-?eds?|tag|tags)/")
LIVE_BLOG = _re.compile(r"live-?blog|liveblog")

# Faits divers et criminalité locale, repérés dans le titre (adresse de l'article).
MOTS_CRIME = _re.compile(
    r"(plead|guilty|sexual|sex-|rape|porn|abus|murder|homicide|stabb|robber|burglar|theft|stolen|"
    r"arrest|charged|sentenc|jail|prison|inmate|court|trial|jury|lawsuit|suspect|manhunt|"
    r"police-say|sheriff|deputy|gang|cartel|narco|drug|traffick|smuggl|kidnap|domestic|"
    r"suffocat|strangl|carjack|shooting-suspect|crash|accident|overturn|obituar)")
# Mots qui signalent un conflit armé : s'ils sont présents, le filtre précédent ne s'applique pas.
MOTS_CONFLIT_ARME = _re.compile(
    r"(war|military|army|troops|soldier|airstrike|air-strike|missile|drone|rebel|militant|insurg|"
    r"jihad|terror|ceasefire|cease-fire|shelling|bomb|idf|hamas|hezbollah|houthi|isis|iswap|boko|"
    r"al-shabaab|rsf|junta|militia|invasion|frontline|offensive|occupied|occupation|gaza|ukrain|"
    r"genocide|massacre|coup|armed)")


def _tokens_url(url):
    """Domaine et chemin de l'adresse, en minuscules."""
    u = _urlparse(url.lower())
    return u.netloc.replace("www.", ""), u.path


def est_blog(e):
    """Vrai pour un blog, une tribune, un éditorial ou une page de liste (tag, catégorie)."""
    domaine, chemin = _tokens_url(e["SOURCEURL"])
    if LIVE_BLOG.search(chemin):
        return False
    return bool(PLATEFORMES_BLOG.search(domaine) or domaine.startswith("blog.") or CHEMINS_BLOG.search(chemin))


def est_crime_local(e):
    """Vrai si le titre parle de criminalité locale (procès, agression, gang…) sans mot de conflit armé."""
    _, chemin = _tokens_url(e["SOURCEURL"])
    return bool(MOTS_CRIME.search(chemin)) and not MOTS_CONFLIT_ARME.search(chemin)


def passe_filtres_source(e):
    """Filtres sur la source : ni blog ni tribune, ni criminalité locale."""
    return not est_blog(e) and not est_crime_local(e)


# =============================================================================
# Relocalisation : placer le conflit là où il a lieu, pas là où il est commenté (04/11/2026)
# =============================================================================
FICHIER_PAYS = _Path(__file__).resolve().parent.parent / "ref" / "pays.csv"
_PAYS = None


def table_pays():
    """Code CAMEO (3 lettres) -> dict(fips, nom, lat, lon), lu dans ref/pays.csv."""
    global _PAYS
    if _PAYS is None:
        _PAYS = {}
        if FICHIER_PAYS.exists():
            for l in _csv.DictReader(open(FICHIER_PAYS, encoding="utf-8")):
                _PAYS[l["cameo"]] = l
    return _PAYS


def localiser(e):
    """Lieu à afficher pour l'évènement : dict(lat, lon, pays, nom, type, corrige).

    GDELT place souvent un évènement à l'endroit où il est commenté : « l'armée iranienne abat
    un drone américain » est situé à Washington. Si le lieu est aux États-Unis alors qu'un acteur
    est étranger, on déplace l'évènement :
      1. vers le lieu de cet acteur cité dans l'article, s'il est hors des États-Unis ;
      2. sinon vers le centre de son pays (ref/pays.csv), avec la précision « pays » (type 1).
    """
    lieu = {"lat": e["ActionGeo_Lat"], "lon": e["ActionGeo_Long"], "pays": e["ActionGeo_CountryCode"],
            "nom": e["ActionGeo_FullName"], "type": e["ActionGeo_Type"], "corrige": False}
    if lieu["pays"] != "US":
        return lieu
    etrangers = [a for a in ("1", "2") if e[f"Actor{a}CountryCode"] not in ("", "USA")]
    if not etrangers:
        return lieu
    for a in etrangers:                                   # 1. lieu de l'acteur étranger dans l'article
        g = f"Actor{a}Geo"
        if e[f"{g}_CountryCode"] not in ("", "US") and e[f"{g}_Lat"]:
            return {"lat": e[f"{g}_Lat"], "lon": e[f"{g}_Long"], "pays": e[f"{g}_CountryCode"],
                    "nom": e[f"{g}_FullName"], "type": e[f"{g}_Type"], "adm1": e[f"{g}_ADM1Code"], "corrige": True}
    for a in etrangers:                                   # 2. centre du pays de l'acteur
        p = table_pays().get(e[f"Actor{a}CountryCode"])
        if p and p["fips"] != "US":
            return {"lat": p["lat"], "lon": p["lon"], "pays": p["fips"], "nom": p["nom"], "type": "1", "corrige": True}
    return lieu


def relocaliser(e):
    """Renvoie une copie de l'évènement dont les champs ActionGeo_* sont remplacés par le lieu corrigé."""
    lieu = localiser(e)
    if not lieu["corrige"]:
        return e
    e = dict(e)
    e.update({"ActionGeo_Lat": lieu["lat"], "ActionGeo_Long": lieu["lon"], "ActionGeo_CountryCode": lieu["pays"],
              "ActionGeo_FullName": lieu["nom"], "ActionGeo_Type": lieu["type"],
              "ActionGeo_ADM1Code": lieu.get("adm1") or lieu["pays"],
              "lieu_corrige": "1"})
    return e


def nettoyer(e):
    """Applique les filtres puis la relocalisation. Renvoie l'évènement corrigé, ou None s'il est écarté."""
    if not passe_filtre_strict(e) or not passe_filtres_source(e):
        return None
    return relocaliser(e)
