"""Appel à l'API REST Frankfurter (taux de change de la Banque centrale européenne) : combien d'euros pour 1 dollar ?

  python3 python/api_change.py [FICHIER_SORTIE]          # défaut : data/change.json

Pourquoi : les prix des matières premières (Banque mondiale, USGS) sont en dollars et la page les affiche en euros. Ce
module récupère les taux EUR/USD depuis 2021 (plus vieux prix annuel) et en fait une moyenne par mois (AAAAMmm, comme les
prix mensuels) et par année terminée (AAAA, comme les prix annuels) : chaque prix est converti au taux de sa période.

Bon usage de l'API (https://frankfurter.dev) : aucune clé, une seule requête par lancement, délai maximal de 30 s,
en-tête User-Agent honnête. Secours : si Frankfurter échoue (erreur HTTP, connexion refusée, réponse
inattendue, délai dépassé), une seule requête part vers l'API officielle de la BCE (mêmes cours de référence). La page
affiche la carte sans attendre cette réponse. Un échec n'est PAS une erreur du lancement : la page garde les prix en
dollars, et la dernière réponse réussie est conservée dans le fichier.
Variables d'environnement : API_CHANGE=0 désactive l'appel ; CHANGE_API_URL et CHANGE_SECOURS_URL changent les adresses.
"""
import csv
import io
import json
import os
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

URL = os.environ.get("CHANGE_API_URL") or "https://api.frankfurter.dev/v1"      # vide = non réglée (compose.yaml)
URL_SECOURS = os.environ.get("CHANGE_SECOURS_URL") or "https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A"
SOURCE = "API Frankfurter (Banque centrale européenne)"
SOURCE_SECOURS = "Banque centrale européenne, portail de données (secours)"
DEBUT = date(2021, 1, 1)                 # année du plus vieux prix annuel de l'USGS affiché
DELAI = 30
AGENT = "carte-matieres-premieres/0.1 (projet etudiant de deploiement)"


class ApiIndisponible(Exception):
    """Le service n'a pas répondu utilement (réseau, code HTTP, réponse inattendue)."""

    def __init__(self, message, delai_depasse=False):
        super().__init__(message)
        self.delai_depasse = delai_depasse


def adresse(aujourdhui):
    return f"{URL}/{DEBUT.isoformat()}..{aujourdhui.isoformat()}?" + urllib.parse.urlencode({"base": "USD", "symbols": "EUR"})


def adresse_secours(aujourdhui):
    return f"{URL_SECOURS}?" + urllib.parse.urlencode(
        {"startPeriod": DEBUT.isoformat(), "endPeriod": aujourdhui.isoformat(), "format": "csvdata"})


def _ouvrir_http(url):
    # La BCE répond en JSON (SDMX) si on annonce application/json, même quand l'adresse demande du CSV
    accept = "text/csv" if "format=csvdata" in url else "application/json"
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=DELAI) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise ApiIndisponible(f"erreur HTTP {e.code}") from e
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        depasse = isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError)
        raise ApiIndisponible(f"réseau indisponible ({e})", delai_depasse=depasse) from e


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


def moyennes_annuelles(reponse, aujourdhui):
    """{"AAAA": taux moyen} pour les années terminées seulement : pas de moyenne d'une année en cours."""
    par_annee = defaultdict(list)
    for jour, valeurs in reponse["rates"].items():
        try:
            valeur, annee = float(valeurs["EUR"]), int(jour[:4])
        except (KeyError, TypeError, ValueError):
            continue
        if valeur > 0 and DEBUT.year <= annee < aujourdhui.year:
            par_annee[str(annee)].append(valeur)
    return {a: round(sum(v) / len(v), 5) for a, v in sorted(par_annee.items())}


def taux_bce(brut):
    """Réponse CSV de la BCE (dollars pour 1 euro) -> même forme que Frankfurter (euros pour 1 dollar)."""
    taux = {}
    for ligne in csv.DictReader(io.StringIO(brut.decode("utf-8", "replace"))):
        try:
            valeur, jour = float(ligne["OBS_VALUE"]), ligne["TIME_PERIOD"]
            date.fromisoformat(jour)
        except (KeyError, TypeError, ValueError):
            continue
        if valeur > 0:
            taux[jour] = {"EUR": round(1 / valeur, 5)}
    if not taux:
        raise ApiIndisponible("réponse inattendue (pas de taux)")
    return {"rates": taux}


def _frankfurter(aujourdhui, ouvrir):
    brut = ouvrir(adresse(aujourdhui))
    try:
        reponse = json.loads(brut.decode("utf-8", "replace"))
    except ValueError as e:
        raise ApiIndisponible("réponse qui n'est pas du JSON") from e
    return reponse, moyennes_mensuelles(reponse)


def interroger(aujourdhui=None, ouvrir=_ouvrir_http):
    aujourdhui = aujourdhui or date.today()
    source = SOURCE
    try:
        reponse, mensuel = _frankfurter(aujourdhui, ouvrir)
    except ApiIndisponible as e:
        try:
            reponse = taux_bce(ouvrir(adresse_secours(aujourdhui)))
            mensuel, source = moyennes_mensuelles(reponse), SOURCE_SECOURS
        except ApiIndisponible as s:
            raise ApiIndisponible(f"{e} ; secours BCE : {s}", delai_depasse=s.delai_depasse) from s
    # Dernier jour dont le taux est lisible (les jours mal formés sont ignorés partout, comme dans moyennes_mensuelles)
    valides = {}
    for jour, valeurs in reponse["rates"].items():
        try:
            valeurs_eur = float(valeurs["EUR"])
        except (KeyError, TypeError, ValueError):
            continue
        if valeurs_eur > 0:
            valides[jour] = valeurs_eur
    if not valides:
        raise ApiIndisponible("réponse inattendue (taux illisibles)")
    dernier_jour = max(valides)
    return {"disponible": True, "raison": "", "source": source, "mensuel": mensuel,
            "annuel": moyennes_annuelles(reponse, aujourdhui),
            "dernier": {"date": dernier_jour, "taux": valides[dernier_jour]}}


JOURNAL_MAX = 1_000_000                 # octets : au-delà, l'ancien journal devient journal.txt.1 (un seul exemplaire gardé)


def noter(dossier, message):
    """Ajoute « date message » à journal.txt, dans le dossier des données (ignoré par Git, gardé par le volume Docker).
    Ne lève jamais d'exception : le journal ne doit pas empêcher le travail."""
    try:
        fichier = Path(dossier) / "journal.txt"
        if fichier.exists() and fichier.stat().st_size > JOURNAL_MAX:
            os.replace(fichier, fichier.with_name("journal.txt.1"))
        heure = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(fichier, "a", encoding="utf-8") as f:
            f.write(f"{heure} {' '.join(str(message).split())}\n")
    except OSError:
        pass


def envoyer_alerte(url, message):
    """POST du message en texte brut (format de ntfy.sh). L'adresse n'est jamais écrite dans le journal."""
    req = urllib.request.Request(url, data=message.encode("utf-8"), method="POST",
                                 headers={"Content-Type": "text/plain; charset=utf-8", "User-Agent": AGENT})
    try:
        with urllib.request.urlopen(req, timeout=5):
            return True
    except (urllib.error.URLError, OSError, ValueError) as e:
        print(f"[alerte] envoi au webhook impossible ({type(e).__name__})", file=sys.stderr, flush=True)
        return False


def alerter(message, en_fond=False, journal=True):
    """Ligne « [alerte] heure message » dans le journal, et envoi au webhook ALERTE_URL s'il est réglé."""
    if journal:
        heure = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        print(f"[alerte] {heure} {message}", file=sys.stderr, flush=True)
    url = os.environ.get("ALERTE_URL", "")
    if url and en_fond:
        threading.Thread(target=envoyer_alerte, args=(url, message), daemon=True).start()
    elif url:
        envoyer_alerte(url, message)


def mettre_a_jour(fichier, ouvrir=_ouvrir_http, aujourdhui=None, maintenant=None):
    """Écrit le fichier des taux. Si l'appel échoue, la dernière réponse réussie est conservée. Ne lève pas d'exception."""
    if os.environ.get("API_CHANGE", "1") == "0":
        return {"disponible": False, "raison": "désactivé (API_CHANGE=0)"}
    fichier = Path(fichier)
    maintenant = maintenant or datetime.now(timezone.utc)
    base = {"source": SOURCE, "devise": "EUR pour 1 USD",
            "interroge_a": maintenant.strftime("%Y-%m-%dT%H:%M:%SZ")}
    try:
        resultat = {**base, **interroger(aujourdhui, ouvrir)}
    except ApiIndisponible as e:
        resultat = {**base, "disponible": False, "raison": str(e)}
        noter(fichier.parent, f"api_change : ÉCHEC : {e}")
        if fichier.exists():
            try:
                if json.loads(fichier.read_text(encoding="utf-8")).get("disponible"):
                    return resultat                      # on garde la dernière bonne réponse
            except (OSError, ValueError):
                pass
    fichier.parent.mkdir(parents=True, exist_ok=True)
    if resultat["disponible"]:
        noter(fichier.parent, f"api_change : taux mis à jour ({resultat['source']}), dernier jour {resultat['dernier']['date']}")
    tmp = fichier.with_suffix(".tmp")
    tmp.write_text(json.dumps(resultat, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, fichier)
    return resultat


if __name__ == "__main__":
    r = mettre_a_jour(sys.argv[1] if len(sys.argv) > 1 else "data/change.json")
    if r["disponible"]:
        secours = r["source"] == SOURCE_SECOURS
        print(f"API de change : {len(r['mensuel'])} mois, dernier taux {r['dernier']['taux']} EUR/USD ({r['dernier']['date']})"
              + (" ; secours BCE, Frankfurter indisponible" if secours else ""))
        if secours:
            alerter("etat=secours Frankfurter indisponible : taux pris sur l'API de secours de la BCE", journal=False)
    else:
        print(f"API de change indisponible : {r['raison']} (les prix restent en dollars)", file=sys.stderr)
        if not r["raison"].startswith("désactivé"):
            alerter(f"etat=panne API de change indisponible : {r['raison']}", journal=False)
        sys.exit(2)
