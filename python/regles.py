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

    On ne retient que des combats nets : acteurs armés ou deux pays, code de conflit (ou 190),
    lieu précis (ville ou région) et hors États-Unis. Sinon Washington ou New York, où se tiennent
    les déclarations sur les guerres, apparaissent comme des « zones actives ».
    """
    return (categorie_acteurs(e) in ("arme", "pays")
            and (e["EventCode"] in CODES_CONFLIT or e["EventCode"] == "190")
            and e["ActionGeo_CountryCode"] != "US"
            and e["ActionGeo_Type"] in ("4", "5"))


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
