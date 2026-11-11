"""Appel à l'API REST Frankfurter (taux de change de la Banque centrale européenne) : combien d'euros pour 1 dollar ?

  python3 python/api_change.py [FICHIER_SORTIE]          # défaut : data/change.json

Pourquoi : les prix des matières premières (Banque mondiale, USGS) sont en dollars. Une hausse « en dollars » peut être
nulle ou négative « en euros » si le dollar a bougé. Ce module récupère les taux EUR/USD des 14 derniers mois, en fait
une moyenne par mois (même format que les prix : AAAAMmm) et la page affiche le prix et sa variation sur un an en euros.

Bon usage de l'API (https://frankfurter.dev) : aucune clé, une seule requête par lancement, délai maximal de 30 s,
en-tête User-Agent honnête. Un échec (réseau coupé, service en panne, réponse inattendue) n'est PAS une erreur du
lancement : la page garde les prix en dollars, et la dernière réponse réussie est conservée dans le fichier.
Variables d'environnement : API_CHANGE=0 désactive l'appel ; CHANGE_API_URL change l'adresse du service.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

URL = os.environ.get("CHANGE_API_URL", "https://api.frankfurter.dev/v1")
MOIS_DEPART = 14                         # le dernier prix mensuel date d'au moins un mois ; il faut 12 mois de plus
DELAI = 30
AGENT = "carte-matieres-premieres/0.1 (projet etudiant de deploiement)"


class ApiIndisponible(Exception):
    """Le service n'a pas répondu utilement (réseau, code HTTP, réponse inattendue)."""


def premier_du_mois(aujourdhui, retour):
    """Premier jour du mois situé `retour` mois avant `aujourdhui`."""
    total = aujourdhui.year * 12 + aujourdhui.month - 1 - retour
    return date(total // 12, total % 12 + 1, 1)


def adresse(aujourdhui):
    debut = premier_du_mois(aujourdhui, MOIS_DEPART)
    return f"{URL}/{debut.isoformat()}..{aujourdhui.isoformat()}?" + urllib.parse.urlencode({"base": "USD", "symbols": "EUR"})


def _ouvrir_http(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=DELAI) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise ApiIndisponible(f"erreur HTTP {e.code}") from e
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        raise ApiIndisponible(f"réseau indisponible ({e})") from e


def moyennes_mensuelles(reponse):
    """{"AAAAMmm": taux moyen EUR pour 1 USD} à partir de la réponse de l'API, ou ApiIndisponible."""
    taux = reponse.get("rates") if isinstance(reponse, dict) else None
    if not isinstance(taux, dict) or not taux:
        raise ApiIndisponible("réponse inattendue (pas de taux)")
    par_mois = defaultdict(list)
    for jour, valeurs in taux.items():
        try:
            valeur = float(valeurs["EUR"])
            annee, mois = jour[:4], jour[5:7]
            int(annee), int(mois)
        except (KeyError, TypeError, ValueError):
            continue
        if valeur > 0:
            par_mois[f"{annee}M{mois}"].append(valeur)
    if not par_mois:
        raise ApiIndisponible("réponse inattendue (taux illisibles)")
    return {m: round(sum(v) / len(v), 5) for m, v in sorted(par_mois.items())}


def interroger(aujourdhui=None, ouvrir=_ouvrir_http):
    aujourdhui = aujourdhui or date.today()
    brut = ouvrir(adresse(aujourdhui))
    try:
        reponse = json.loads(brut.decode("utf-8", "replace"))
    except ValueError as e:
        raise ApiIndisponible("réponse qui n'est pas du JSON") from e
    mensuel = moyennes_mensuelles(reponse)
    dernier_jour = max(reponse["rates"])
    return {"disponible": True, "raison": "", "mensuel": mensuel,
            "dernier": {"date": dernier_jour, "taux": float(reponse["rates"][dernier_jour]["EUR"])}}


def mettre_a_jour(fichier, ouvrir=_ouvrir_http, aujourdhui=None, maintenant=None):
    """Écrit le fichier des taux. Si l'appel échoue, la dernière réponse réussie est conservée. Ne lève pas d'exception."""
    if os.environ.get("API_CHANGE", "1") == "0":
        return {"disponible": False, "raison": "désactivé (API_CHANGE=0)"}
    fichier = Path(fichier)
    maintenant = maintenant or datetime.now(timezone.utc)
    base = {"source": "API Frankfurter (Banque centrale européenne)", "devise": "EUR pour 1 USD",
            "interroge_a": maintenant.strftime("%Y-%m-%dT%H:%M:%SZ")}
    try:
        resultat = {**base, **interroger(aujourdhui, ouvrir)}
    except ApiIndisponible as e:
        resultat = {**base, "disponible": False, "raison": str(e)}
        if fichier.exists():
            try:
                if json.loads(fichier.read_text(encoding="utf-8")).get("disponible"):
                    return resultat                      # on garde la dernière bonne réponse
            except (OSError, ValueError):
                pass
    fichier.parent.mkdir(parents=True, exist_ok=True)
    tmp = fichier.with_suffix(".tmp")
    tmp.write_text(json.dumps(resultat, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, fichier)
    return resultat


if __name__ == "__main__":
    r = mettre_a_jour(sys.argv[1] if len(sys.argv) > 1 else "data/change.json")
    if r["disponible"]:
        print(f"API de change : {len(r['mensuel'])} mois, dernier taux {r['dernier']['taux']} EUR/USD ({r['dernier']['date']})")
    else:
        print(f"API de change indisponible : {r['raison']} (les prix restent en dollars)", file=sys.stderr)
        sys.exit(2)
