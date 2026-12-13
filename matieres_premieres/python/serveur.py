"""Serveur HTTP restreint de la carte des matières premières, en bibliothèque standard (rien à installer).

  python3 python/serveur.py [--adresse 127.0.0.1] [--port 8001]

Port d'écoute : --port, sinon la variable PORT (fournie par les hébergeurs comme Render, 10000 par défaut chez lui),
sinon PORT_MP (réglage du projet), sinon 8001. Ni l'image Docker ni compose.yaml ne définissent PORT : en local, rien ne change.

Il remplace `python3 -m http.server`, qui exposait tout le dossier (scripts, code Python, fichiers temporaires) et
n'envoyait aucun en-tête de sécurité.

Ce qu'il sert : UNIQUEMENT une liste fermée de chemins (voir AUTORISES) ; tout le reste répond 404.
  /                       la page (carte_mp.html)
  /carte_mp.html, /carte_mp.css, /carte_mp.js, /favicon.svg (icône de l'onglet)
  /dashboard_mp.html, /dashboard_mp.css, /dashboard_mp.js   tableau de bord (sources, chiffres, évolution des prix)
  /vendor/leaflet/leaflet.js, /vendor/leaflet/leaflet.css   Leaflet 1.9.4 servi par la carte (pas besoin d'Internet)
  /data/mp.json           matières, pays, prix (écrit par python/preparer.py)
  /data/brut/pays.geojson frontières des pays
  /api/change             taux de change EUR/USD : le serveur appelle l'API Frankfurter (au plus une fois par heure, une
                          pause de 5 min après un échec) et garde la dernière réponse réussie ; c'est le seul endroit
                          où le navigateur reçoit des données d'une API externe
  /pret                   « prêt » (readiness) : 200 quand data/mp.json est lisible (JSON avec des matières) et que
                          data/brut/pays.geojson est présent ; sinon 503 et la raison. Au démarrage, le serveur répond avant
                          que les données soient prêtes : /sante dit « le serveur tourne », /pret dit « la carte a ses données »
  /sante                  réponse JSON 200 tant que le serveur tourne (contrôles de santé, scripts) ; indique aussi la date du
                          dernier téléchargement de chaque fichier source. Les pannes de l'API de change et les
                          téléchargements sont notés dans data/journal.txt

Sécurité :
  - seules les méthodes GET et HEAD sont acceptées (les autres reçoivent 501) ;
  - liste fermée de chemins : pas de liste de dossier, pas de `..`, pas d'accès à `.env`, `python/`, `data/brut/*.csv` ;
  - en-têtes : politique de contenu (CSP), nosniff, pas de référent, pas d'encadrement ;
  - les données JSON ne sont jamais mises en cache ;
  - écoute sur 127.0.0.1 par défaut : la carte n'est pas visible depuis le réseau tant qu'on ne passe pas --adresse 0.0.0.0 ;
  - sous Windows, un port déjà occupé provoque une erreur (au lieu de laisser deux serveurs se lier au même port) ;
  - arrêt propre sur Ctrl+C et sur SIGTERM.
"""
import argparse
import ipaddress
import json
import os
import re
import signal
import socket
import sys
import threading
import time
import traceback
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import api_change
import limiteur

DOSSIER = Path(__file__).resolve().parent.parent
PAGE = "/carte_mp.html"
AUTORISES = {PAGE, "/carte_mp.css", "/carte_mp.js", "/data/mp.json", "/data/brut/pays.geojson",
             "/vendor/leaflet/leaflet.js", "/vendor/leaflet/leaflet.css", "/favicon.svg",
             "/dashboard_mp.html", "/dashboard_mp.css", "/dashboard_mp.js", "/confidentialite.html"}
API = {"/api/change"}                                   # réponses calculées par le serveur (jamais un fichier du disque)
DONNEES = {"/data/mp.json", "/data/brut/pays.geojson"} | API
DUREE_TAUX = int(os.environ.get("CHANGE_DUREE", "3600"))        # secondes avant de redemander les taux à l'API
RETARD_ECHEC = int(os.environ.get("CHANGE_RETARD_ECHEC", "300"))  # pause après un échec de l'API, en secondes
# Identique à la balise <meta> de carte_mp.html. 'unsafe-inline' pour les styles seulement (Leaflet et la légende posent
# des attributs style) ; aucun script en ligne n'est autorisé.
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data:; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


class Taux:
    """Taux de change à jour, pour GET /api/change.

    Le navigateur ne parle qu'à ce serveur ; c'est lui qui appelle l'API externe (python/api_change.py), pour trois raisons :
    la politique de contenu n'autorise que `connect-src 'self'`, aucune clé ne passerait par le navigateur le jour où il en
    faudrait une, et le serveur limite les appels : au plus UN par `duree` (1 h par défaut) quel que soit le nombre de visiteurs,
    et après un échec une pause de `retard_echec` avant de réessayer. Un échec renvoie la dernière réponse réussie.
    Chaque changement d'état de l'API (panne, secours BCE, retour à la normale) est signalé une fois (`alerter`)."""

    def __init__(self, fichier, duree=DUREE_TAUX, retard_echec=RETARD_ECHEC, actualiser=api_change.mettre_a_jour,
                 horloge=time.time, alerter=partial(api_change.alerter, en_fond=True)):
        self.fichier = Path(fichier)
        self.duree, self.retard_echec, self.actualiser, self.horloge = duree, retard_echec, actualiser, horloge
        self.alerter = alerter
        self.etat = None                                # dernier état connu de l'API : ok, secours ou panne
        self.verrou = threading.Lock()                  # un seul appel d'API à la fois, les autres demandes attendent
        self.dernier_echec = None                       # heure du dernier échec de l'API (pause avant de réessayer)

    def _lire(self):
        try:
            return json.loads(self.fichier.read_text(encoding="utf-8")), self.fichier.stat().st_mtime
        except (OSError, ValueError):
            return None, None

    def lire(self):
        # Un seul appel d'API à la fois, mais sans bloquer les visiteurs : si un autre fil actualise déjà et qu'une dernière
        # réponse existe, elle est servie tout de suite. Sans aucune réponse, on attend celle de l'autre fil (rien à servir).
        if not self.verrou.acquire(blocking=False):
            donnees, ecrit = self._lire()
            if donnees is not None:
                return {**donnees, "age_secondes": max(0, int(self.horloge() - ecrit))}
            self.verrou.acquire()
        try:
            return self._lire_et_actualiser()
        finally:
            self.verrou.release()

    def _lire_et_actualiser(self):
        maintenant = self.horloge()
        donnees, ecrit = self._lire()
        # Un fichier d'avant les taux annuels (sans « annuel ») n'est pas « frais » : il serait gardé toute la durée sans jamais être refait
        frais = bool(donnees and donnees.get("disponible") and "annuel" in donnees) and maintenant - ecrit < self.duree
        pause = self.dernier_echec is not None and maintenant - self.dernier_echec < self.retard_echec
        essai = None
        if not frais and not pause:
            try:
                essai = self.actualiser(self.fichier)
            except Exception as e:                    # l'API ne doit jamais faire tomber la page
                essai = {"disponible": False, "raison": f"erreur interne ({type(e).__name__})"}
            self.dernier_echec = None if essai.get("disponible") else maintenant
            donnees, ecrit = self._lire()
            self._suivre(essai, donnees)
        if donnees is None:
            donnees = essai or {"disponible": False, "raison": "aucune donnée de change"}
            ecrit = None
        elif essai is not None and not essai.get("disponible") and donnees.get("disponible"):
            donnees = {**donnees, "actualisation": "échec, dernière réponse conservée : " + essai.get("raison", "")}
        return {**donnees, "age_secondes": None if ecrit is None else max(0, int(maintenant - ecrit))}

    def _suivre(self, essai, donnees):
        """Une alerte à chaque changement d'état de l'API, pas à chaque appel ; rien si l'appel est désactivé."""
        if str(essai.get("raison", "")).startswith("désactivé"):
            return
        if not essai.get("disponible"):
            repli = "dernière réponse conservée" if donnees and donnees.get("disponible") else "prix en dollars seulement"
            etat, message = "panne", f"API de change indisponible : {essai.get('raison', '')} ({repli})"
        elif essai.get("source") == api_change.SOURCE_SECOURS:
            etat, message = "secours", "Frankfurter indisponible : taux pris sur l'API de secours de la BCE"
        else:
            etat, message = "ok", "API de change rétablie"
        if etat != self.etat and not (self.etat is None and etat == "ok"):
            self.alerter(f"etat={etat} {message}")
        self.etat = etat


class Gestionnaire(SimpleHTTPRequestHandler):
    server_version = "carte-matieres-premieres"
    sys_version = ""
    timeout = 60                                          # ferme une connexion muette (comme nginx par défaut)

    def _chemin_url(self):
        chemin = self.path.split("?", 1)[0].split("#", 1)[0]
        return PAGE if chemin == "/" else chemin

    def send_head(self):
        chemin = self._chemin_url()
        attente = self.server.limiteur.demander(chemin, limiteur.adresse_client(
            self.server.mode_adresse, self.headers, self.client_address[0]))
        if attente:
            return self._json({"erreur": f"Trop de requêtes. Réessayez dans {attente} s."},
                              HTTPStatus.TOO_MANY_REQUESTS, {"Retry-After": str(attente)})
        if chemin == "/diagnostic-proxy":       # TEMPORAIRE : à retirer après le réglage d'ADRESSE_CLIENT
            return self._json(diagnostic_proxy(self.headers))
        if chemin == "/sante":
            return self._sante()
        if chemin == "/pret":
            pret, raison = etat_pret(self.directory)
            return self._json({"pret": pret, "raison": raison},
                              HTTPStatus.OK if pret else HTTPStatus.SERVICE_UNAVAILABLE)
        if chemin in API:
            return self._json(self.server.taux.lire())
        if chemin not in AUTORISES:
            self.send_error(HTTPStatus.NOT_FOUND, "Introuvable")
            return None
        fichier = Path(self.directory) / chemin.lstrip("/")
        if not fichier.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Introuvable")
            return None
        self.path = chemin
        return super().send_head()

    def list_directory(self, path):
        self.send_error(HTTPStatus.NOT_FOUND, "Introuvable")
        return None

    def _sante(self):
        fichier_mp = Path(self.directory) / "data" / "mp.json"
        fichier_geo = Path(self.directory) / "data" / "brut" / "pays.geojson"
        fichier_taux = Path(self.directory) / "data" / "change.json"

        # Vérifier l'API change
        api_change_ok = False
        api_change_date = None
        if fichier_taux.is_file():
            try:
                data = json.loads(fichier_taux.read_text(encoding="utf-8"))
                api_change_ok = data.get("disponible", False)
                api_change_date = data.get("interroge_a")
            except (OSError, ValueError):
                pass

        # Date du dernier téléchargement de chaque fichier source (date de dernière modification du fichier)
        brut = Path(self.directory) / "data" / "brut"
        telechargements = {}
        for nom in ("usgs_mcs2026.csv", "pays.geojson", "wb_prix_mensuels.xlsx"):
            f = brut / nom
            telechargements[nom] = (datetime.fromtimestamp(f.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                                    if f.is_file() else None)

        return self._json({
            "statut": "ok",
            # commit publié (variable fournie par Render) : permet de savoir quelle version répond
            "version": os.environ.get("RENDER_GIT_COMMIT") or "local",
            "derniers_telechargements": telechargements,
            "donnees_presentes": fichier_mp.is_file(),
            "fichiers": {
                "mp.json": fichier_mp.is_file(),
                "pays.geojson": fichier_geo.is_file(),
                "change.json": fichier_taux.is_file(),
            },
            "age_donnees_secondes": int(time.time() - fichier_mp.stat().st_mtime) if fichier_mp.is_file() else None,
            "api_change": {
                "disponible": api_change_ok,
                "dernier_appel": api_change_date,
            }
        })

    def _json(self, objet, statut=HTTPStatus.OK, entetes=None):
        corps = json.dumps(objet, ensure_ascii=False).encode("utf-8")
        self.send_response(statut)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        for nom, valeur in (entetes or {}).items():
            self.send_header(nom, valeur)
        self.end_headers()
        return BytesIO(corps)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", CSP)
        if self._chemin_url() in DONNEES or self._chemin_url() in ("/sante", "/pret"):
            self.send_header("Cache-Control", "no-store")
        else:   # page, styles, scripts : le navigateur revérifie à chaque chargement (sinon il garde une ancienne version après un redéploiement)
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def journaliser(self, format, *args):
        # Ni adresse IP, ni paramètres d'adresse, ni caractères de contrôle (voir confidentialite.html)
        message = re.sub(r"\?[^\s\"']*", "", format % args)
        sys.stderr.write("%s %s\n" % (self.log_date_time_string(), re.sub(r"[\x00-\x1f\x7f]", "", message)))

    log_message = journaliser               # nom attendu par http.server


class Serveur(ThreadingHTTPServer):
    """Sous Windows, SO_REUSEADDR (activé par défaut dans http.server) laisserait DEUX serveurs se lier au même port sans
    erreur : on le remplace par SO_EXCLUSIVEADDRUSE, et un port occupé provoque bien une erreur."""

    daemon_threads = True
    allow_reuse_address = os.name != "nt"

    def handle_error(self, request, client_address):      # la version d'origine écrit l'adresse du visiteur
        sys.stderr.write("erreur pendant une requête :\n" + traceback.format_exc())

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def etat_pret(dossier):
    """(prêt, raison) : la carte a-t-elle ses données ? mp.json doit être un JSON lisible avec au moins une matière (un
    fichier vide ou tronqué ne suffit pas), et le fond de carte pays.geojson doit être présent et non vide."""
    mp = Path(dossier) / "data" / "mp.json"
    geo = Path(dossier) / "data" / "brut" / "pays.geojson"
    try:
        if not mp.is_file() or mp.stat().st_size == 0:
            return False, "mp.json absent ou vide"
        donnees = json.loads(mp.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False, "mp.json illisible"
    if not isinstance(donnees, dict) or not isinstance(donnees.get("matieres"), dict) or not donnees["matieres"]:
        return False, "mp.json sans matières"
    try:
        if not geo.is_file() or geo.stat().st_size == 0:
            return False, "pays.geojson absent ou vide"
    except OSError:
        return False, "pays.geojson illisible"
    return True, "données prêtes"


def port_par_defaut(environ=os.environ):
    """Port d'écoute si --port n'est pas donné : PORT (hébergeur), sinon PORT_MP (projet), sinon 8001. Chaîne : argparse la
    convertit et refuse proprement une valeur qui n'est pas un nombre."""
    for nom in ("PORT", "PORT_MP"):
        valeur = (environ.get(nom) or "").strip()
        if valeur:
            return valeur
    return "8001"


def diagnostic_proxy(entetes, temoin="203.0.113.7"):
    """TEMPORAIRE. Comment le proxy transmet l'adresse du visiteur, SANS renvoyer aucune adresse : l'appelant envoie une
    adresse témoin (réservée à la documentation) et on dit seulement où elle se retrouve."""
    chaine = [v.strip() for v in (entetes.get("X-Forwarded-For") or "").split(",") if v.strip()]
    cf = (entetes.get("CF-Connecting-IP") or "").strip()

    def publique(v):
        try:
            return ipaddress.ip_address(v).is_global
        except ValueError:
            return None
    return {"xff_entrees": len(chaine), "xff_temoin_positions": [i for i, v in enumerate(chaine) if v == temoin],
            "xff_publiques": [publique(v) for v in chaine], "cf_present": bool(cf), "cf_est_le_temoin": cf == temoin,
            "cf_positions_dans_xff": [i for i, v in enumerate(chaine) if cf and v == cf]}


def creer_serveur(dossier=DOSSIER, adresse="127.0.0.1", port=8001, taux=None, limite=None):
    """Serveur prêt à l'emploi (port 0 : un port libre est choisi, utile pour les tests ; `taux` : Taux de remplacement)."""
    serveur = Serveur((adresse, port), partial(Gestionnaire, directory=str(dossier)))
    serveur.taux = taux or Taux(Path(dossier) / "data" / "change.json")
    serveur.limiteur = limite or limiteur.Limiteur()
    serveur.mode_adresse = limiteur.mode_adresse(os.environ)
    return serveur


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):          # console Windows en cp1252 : les messages contiennent des accents
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--adresse", default=os.environ.get("ADRESSE", "127.0.0.1"), help="adresse d'écoute (défaut : 127.0.0.1)")
    p.add_argument("--port", type=int, default=port_par_defaut(),
                   help="port (défaut : variable PORT, sinon PORT_MP, sinon 8001)")
    p.add_argument("--dossier", default=str(DOSSIER), help="dossier matieres_premieres (défaut : celui du script)")
    a = p.parse_args(argv)
    if not (Path(a.dossier) / PAGE.lstrip("/")).is_file():
        print(f"Erreur : {a.dossier}{PAGE} introuvable.", file=sys.stderr)
        return 2
    try:
        serveur = creer_serveur(a.dossier, a.adresse, a.port)
    except OSError as e:
        print(f"Erreur : impossible d'écouter sur {a.adresse}:{a.port} ({e}).", file=sys.stderr)
        return 3
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    print(f"Carte sur http://{a.adresse}:{serveur.server_address[1]}/ (Ctrl+C pour arrêter)", flush=True)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        serveur.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
