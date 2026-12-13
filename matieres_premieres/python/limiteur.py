"""Limitation de débit en mémoire (fenêtres glissantes), pour UNE seule instance du serveur.

Trois limites, toutes à respecter :
  - globale : protège contre un pic de trafic ;
  - par route : protège une route sensible (API), quel que soit le visiteur ;
  - par adresse : freine l'abus d'un seul visiteur, seulement quand son adresse est fiable.
Elle ne protège PAS contre une attaque distribuée (DDoS), et tout est oublié au redémarrage.
"""
import ipaddress
import math
import threading
import time
from collections import OrderedDict, deque

GLOBALE = (600, 10)                       # requêtes, secondes : environ 60/s, mais un pic de 20 chargements passe
PAR_ROUTE = {"/api/change": (120, 60), "/api/erreur": (60, 60)}
PAR_ADRESSE = (300, 60)                   # un chargement de la carte fait environ 12 requêtes
PAR_ADRESSE_ET_ROUTE = {"/api/change": (30, 60), "/api/erreur": (10, 60)}
EXEMPTES = {"/sante", "/pret"}            # contrôle de santé de Render et publication : jamais bloqués
MODES = ("connexion", "aucune", "cf-connecting-ip", "xff-dernier")


def mode_adresse(environ):
    """D'où vient l'adresse du visiteur (variable ADRESSE_CLIENT). Sur Render (RENDER_GIT_COMMIT présent), la connexion vient
    du proxy : on lit CF-Connecting-IP. Diagnostic du 13/12/2026 sur le site en ligne : Cloudflare y met l'adresse réelle et
    refuse (403) un visiteur qui l'envoie lui-même ; la dernière valeur de X-Forwarded-For est une adresse interne."""
    demande = (environ.get("ADRESSE_CLIENT") or "").strip().lower()
    if demande:
        return demande if demande in MODES else "aucune"
    return "cf-connecting-ip" if environ.get("RENDER_GIT_COMMIT") else "connexion"


def normaliser(adresse):
    """Clé de limitation, ou None si ce n'est pas une adresse. En IPv6 un visiteur dispose d'un bloc /64 entier et pourrait
    changer d'adresse à chaque requête : on limite le bloc."""
    try:
        ip = ipaddress.ip_address((adresse or "").strip())
    except ValueError:
        return None
    if ip.version == 6:
        if ip.ipv4_mapped:
            return str(ip.ipv4_mapped)
        return str(ipaddress.ip_network((int(ip) >> 64 << 64, 64)))
    return str(ip)


def adresse_client(mode, entetes, connexion):
    """Adresse à limiter, ou None. On ne prend JAMAIS la première valeur de X-Forwarded-For : le visiteur peut l'écrire."""
    if mode == "connexion":
        return normaliser(connexion)
    if mode == "cf-connecting-ip":
        return normaliser(entetes.get("CF-Connecting-IP"))
    if mode == "xff-dernier":
        return normaliser((entetes.get("X-Forwarded-For") or "").split(",")[-1])
    return None


class Limiteur:
    def __init__(self, globale=GLOBALE, par_route=PAR_ROUTE, par_adresse=PAR_ADRESSE,
                 par_adresse_et_route=PAR_ADRESSE_ET_ROUTE, max_adresses=5000, horloge=time.monotonic):
        self.globale, self.par_route = globale, par_route
        self.par_adresse, self.par_adresse_et_route = par_adresse, par_adresse_et_route
        self.max_adresses, self.horloge = max_adresses, horloge
        self.verrou = threading.Lock()
        self.communes = {}                    # limites globale et par route
        self.adresses = OrderedDict()         # adresse -> {route ou None: instants}, les plus anciennes d'abord
        self.prochain_menage = 0.0

    def demander(self, chemin, adresse=None):
        """0 si la requête est acceptée (et comptée), sinon le nombre de secondes à attendre."""
        if chemin in EXEMPTES:
            return 0
        with self.verrou:
            maintenant = self.horloge()
            self._menage(maintenant)
            regles = [(self.communes.setdefault(None, deque()), self.globale)]
            if chemin in self.par_route:
                regles.append((self.communes.setdefault(chemin, deque()), self.par_route[chemin]))
            if adresse:
                files = self.adresses.setdefault(adresse, {})
                self.adresses.move_to_end(adresse)
                while len(self.adresses) > self.max_adresses:
                    self.adresses.popitem(last=False)
                regles.append((files.setdefault(None, deque()), self.par_adresse))
                if chemin in self.par_adresse_et_route:
                    regles.append((files.setdefault(chemin, deque()), self.par_adresse_et_route[chemin]))
            attente = 0.0
            for instants, (maximum, fenetre) in regles:
                while instants and instants[0] <= maintenant - fenetre:
                    instants.popleft()
                if len(instants) >= maximum:
                    attente = max(attente, instants[0] + fenetre - maintenant)
            if attente > 0:
                return max(1, math.ceil(attente))     # refusée : non comptée, sinon le blocage ne finirait jamais
            for instants, _ in regles:
                instants.append(maintenant)
            return 0

    def _menage(self, maintenant):
        """Une fois par minute : oublie les adresses sans requête récente."""
        if maintenant < self.prochain_menage:
            return
        self.prochain_menage = maintenant + 60
        for adresse, files in list(self.adresses.items()):
            if all(not f or f[-1] <= maintenant - self.par_adresse[1] for f in files.values()):
                del self.adresses[adresse]
