"""Tests du serveur restreint (python/serveur.py) et de la sécurité statique de la page. Serveur réel sur un port libre."""
import base64
import hashlib
import http.client
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import threading
import unittest
from unittest import mock
import urllib.request
from pathlib import Path

DOSSIER_MP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DOSSIER_MP / "python"))
import serveur as S   # noqa: E402

S.Gestionnaire.log_message = lambda *a, **k: None      # pas de bruit dans la sortie des tests


class TestServeur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dossier = Path(tempfile.mkdtemp())
        d = cls.dossier
        for chemin, contenu in {
            "carte_mp.html": "<html>carte</html>", "carte_mp.css": "body{}", "carte_mp.js": "var a=1;",
            "data/mp.json": '{"matieres":{}}', "vendor/leaflet/leaflet.js": "var L={};",
            "data/brut/pays.geojson": '{"features":[]}',
            "data/brut/usgs_mcs2026.csv": "brut", "data/mp.tmp": "temporaire", ".env": "SECRET=1",
            "python/preparer.py": "print('code')", "lancer_mp.sh": "#!/bin/bash",
        }.items():
            f = d / chemin
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(contenu, encoding="utf-8")
        cls.serveur = S.creer_serveur(d, "127.0.0.1", 0, S.Taux(d / "data" / "change.json", actualiser=FauxChange()))
        cls.port = cls.serveur.server_address[1]
        cls.fil = threading.Thread(target=cls.serveur.serve_forever, daemon=True)
        cls.fil.start()

    @classmethod
    def tearDownClass(cls):
        cls.serveur.shutdown()
        cls.serveur.server_close()
        shutil.rmtree(cls.dossier, ignore_errors=True)

    def requete(self, chemin, methode="GET"):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.request(methode, chemin)
        r = c.getresponse()
        corps = r.read()
        c.close()
        return r.status, dict(r.getheaders()), corps

    def test_chemins_autorises(self):
        for chemin in ("/", "/carte_mp.html", "/carte_mp.css", "/carte_mp.js", "/data/mp.json",
                       "/data/brut/pays.geojson", "/vendor/leaflet/leaflet.js"):
            self.assertEqual(self.requete(chemin)[0], 200, chemin)

    def test_la_racine_sert_la_page(self):
        self.assertEqual(self.requete("/")[2], b"<html>carte</html>")

    def test_tout_le_reste_est_refuse(self):
        for chemin in ("/.env", "/python/preparer.py", "/python/", "/lancer_mp.sh", "/data/", "/data/mp.tmp",
                       "/data/brut/usgs_mcs2026.csv", "/data/brut/", "/inconnu", "/vendor/", "/vendor/leaflet/LICENSE"):
            self.assertEqual(self.requete(chemin)[0], 404, chemin)

    def test_pas_de_sortie_du_dossier(self):
        for chemin in ("/../.env", "/data/../.env", "/%2e%2e/.env", "/data/%2e%2e/.env", "//etc/passwd",
                       "/data/mp.json/../../x"):
            self.assertNotEqual(self.requete(chemin)[0], 200, chemin)

    def test_parametres_de_requete_ignores_pour_le_routage(self):
        self.assertEqual(self.requete("/data/mp.json?t=123")[0], 200)
        self.assertEqual(self.requete("/.env?/carte_mp.html")[0], 404)

    def test_entetes_de_securite(self):
        _, h, _ = self.requete("/carte_mp.html")
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertEqual(h["Referrer-Policy"], "no-referrer")
        self.assertEqual(h["X-Frame-Options"], "DENY")
        self.assertIn("script-src 'self';", h["Content-Security-Policy"])
        self.assertNotIn("unpkg", h["Content-Security-Policy"])                                   # Leaflet est servi par la carte
        self.assertNotIn("'unsafe-inline'", h["Content-Security-Policy"].split("style-src")[0])   # aucun script en ligne

    def test_connexion_muette_fermee(self):
        ancien, S.Gestionnaire.timeout = S.Gestionnaire.timeout, 1    # 60 s en vrai ; 1 s pour le test
        try:
            with socket.create_connection(("127.0.0.1", self.port), timeout=5) as s:
                self.assertEqual(s.recv(1), b"")                       # le serveur ferme sans rien recevoir
        finally:
            S.Gestionnaire.timeout = ancien
        self.assertEqual(ancien, 60)

    def test_donnees_toujours_reverifiees(self):
        # fichier de données : gardé par le navigateur mais revérifié à chaque fois ; réponses calculées : jamais gardées
        self.assertEqual(self.requete("/data/mp.json")[1].get("Cache-Control"), "no-cache")
        for chemin in ("/api/change", "/sante"):
            self.assertEqual(self.requete(chemin)[1].get("Cache-Control"), "no-store", chemin)

    def test_page_revalidee_a_chaque_chargement(self):
        # Sans cette consigne, un navigateur garde l'ancien carte_mp.js après un redéploiement (cache heuristique)
        for chemin in ("/", "/carte_mp.html", "/carte_mp.css", "/carte_mp.js"):
            self.assertEqual(self.requete(chemin)[1].get("Cache-Control"), "no-cache", chemin)

    def test_sante(self):
        statut, _, corps = self.requete("/sante")
        self.assertEqual(statut, 200)
        info = json.loads(corps)
        self.assertEqual(info["statut"], "ok")
        self.assertTrue(info["donnees_presentes"])
        self.assertEqual(set(info["derniers_telechargements"]), {"usgs_mcs2026.csv", "pays.geojson", "wb_prix_mensuels.xlsx"})

    def test_sante_annonce_le_commit_publie(self):
        sans = {k: v for k, v in os.environ.items() if k != "RENDER_GIT_COMMIT"}
        with mock.patch.dict(os.environ, sans, clear=True):
            self.assertEqual(json.loads(self.requete("/sante")[2])["version"], "local")
        with mock.patch.dict(os.environ, {"RENDER_GIT_COMMIT": "abc123"}):
            self.assertEqual(json.loads(self.requete("/sante")[2])["version"], "abc123")

    def test_sante_date_du_dernier_telechargement(self):
        dossier = Path(tempfile.mkdtemp())
        try:
            (dossier / "data" / "brut").mkdir(parents=True)
            (dossier / "carte_mp.html").write_text("x", encoding="utf-8")
            (dossier / "data" / "brut" / "pays.geojson").write_text("{}", encoding="utf-8")
            serveur = S.creer_serveur(dossier, "127.0.0.1", 0)
            threading.Thread(target=serveur.serve_forever, daemon=True).start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{serveur.server_address[1]}/sante", timeout=5) as r:
                    info = json.loads(r.read())
            finally:
                serveur.shutdown(); serveur.server_close()
            self.assertRegex(info["derniers_telechargements"]["pays.geojson"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
            self.assertIsNone(info["derniers_telechargements"]["usgs_mcs2026.csv"])   # fichier absent : pas de date inventée
        finally:
            shutil.rmtree(dossier, ignore_errors=True)

    def test_methodes(self):
        self.assertEqual(self.requete("/carte_mp.html", "HEAD")[0], 200)
        for m in ("POST", "PUT", "DELETE"):
            self.assertEqual(self.requete("/carte_mp.html", m)[0], 501, m)

    def test_pas_de_version_python_dans_la_reponse(self):
        _, h, _ = self.requete("/carte_mp.html")
        self.assertNotIn("Python", h.get("Server", ""))

    def test_port_occupe_provoque_une_erreur(self):
        with self.assertRaises(OSError):
            S.creer_serveur(self.dossier, "127.0.0.1", self.port)

    def test_donnee_manquante_donne_404(self):
        (self.dossier / "data" / "mp.json").rename(self.dossier / "data" / "mp.bak")
        try:
            self.assertEqual(self.requete("/data/mp.json")[0], 404)
        finally:
            (self.dossier / "data" / "mp.bak").rename(self.dossier / "data" / "mp.json")

    def test_api_change_via_http(self):
        statut, h, corps = self.requete("/api/change")
        self.assertEqual(statut, 200)
        self.assertTrue(h["Content-Type"].startswith("application/json"))
        self.assertEqual(json.loads(corps)["mensuel"]["2026M10"], 0.89)

    def test_api_change_refuse_les_autres_methodes(self):
        self.assertEqual(self.requete("/api/change", "POST")[0], 501)

    def test_anciens_chemins_de_donnees_de_change_refuses(self):
        self.assertEqual(self.requete("/data/change.json")[0], 404)


class FauxChange:
    """Remplace api_change.mettre_a_jour : compte les appels et écrit (ou non) le fichier."""

    def __init__(self, reussit=True):
        self.appels, self.reussit = 0, reussit

    def __call__(self, fichier):
        self.appels += 1
        if not self.reussit:
            return {"disponible": False, "raison": "réseau indisponible"}
        fichier.parent.mkdir(parents=True, exist_ok=True)
        resultat = {"source": "API test", "disponible": True, "raison": "", "mensuel": {"2026M10": 0.89}, "annuel": {"2025": 0.89},
                    "dernier": {"date": "2026-10-30", "taux": 0.89}}
        fichier.write_text(json.dumps(resultat), encoding="utf-8")
        return resultat


class TestTaux(unittest.TestCase):
    """Cache de l'API : au plus un appel par durée, pause après un échec, dernière bonne réponse conservée."""

    def setUp(self):
        self.dossier = Path(tempfile.mkdtemp())
        self.fichier = self.dossier / "change.json"
        self.maintenant = [1_000_000.0]
        self.horloge = lambda: self.maintenant[0]
        self.alertes = []

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def taux(self, faux, **kw):
        kw.setdefault("alerter", self.alertes.append)
        return S.Taux(self.fichier, duree=3600, retard_echec=300, actualiser=faux, horloge=self.horloge, **kw)

    def test_un_seul_appel_pour_plusieurs_visiteurs(self):
        faux = FauxChange()
        t = self.taux(faux)
        for _ in range(5):
            self.assertTrue(t.lire()["disponible"])
        self.assertEqual(faux.appels, 1)

    def test_visiteur_non_bloque_pendant_une_actualisation(self):
        self.fichier.write_text(json.dumps({"disponible": True, "source": "ancienne", "mensuel": {}, "annuel": {}}), encoding="utf-8")
        t = self.taux(FauxChange())
        t.verrou.acquire()                              # un autre fil est en train d'appeler l'API
        try:
            r = t.lire()                                # ne doit pas attendre : renvoie la dernière réponse
        finally:
            t.verrou.release()
        self.assertEqual(r["source"], "ancienne")

    def test_fichier_sans_taux_annuels_est_refait_sans_attendre(self):
        self.fichier.write_text(json.dumps({"disponible": True, "source": "ancien", "mensuel": {"2026M10": 0.89}}), encoding="utf-8")
        faux = FauxChange()
        r = S.Taux(self.fichier, duree=3600, retard_echec=300, actualiser=faux).lire()
        self.assertEqual(faux.appels, 1)
        self.assertIn("annuel", r)

    def test_nouvel_appel_quand_la_reponse_est_trop_vieille(self):
        faux = FauxChange()
        t = S.Taux(self.fichier, duree=3600, retard_echec=300, actualiser=faux)     # horloge réelle
        t.lire()
        import os
        vieux = os.path.getmtime(self.fichier) - 7200
        os.utime(self.fichier, (vieux, vieux))
        t.lire()
        self.assertEqual(faux.appels, 2)

    def test_echec_sans_donnee_renvoie_indisponible_sans_exception(self):
        faux = FauxChange(reussit=False)
        r = self.taux(faux).lire()
        self.assertFalse(r["disponible"])
        self.assertIn("réseau", r["raison"])
        self.assertIsNone(r["age_secondes"])

    def test_pause_apres_un_echec(self):
        faux = FauxChange(reussit=False)
        t = self.taux(faux)
        t.lire()
        self.maintenant[0] += 60                       # moins de 5 minutes plus tard : pas de nouvel appel
        t.lire()
        self.assertEqual(faux.appels, 1)
        self.maintenant[0] += 300                      # la pause est finie : on réessaie
        t.lire()
        self.assertEqual(faux.appels, 2)

    def test_derniere_bonne_reponse_conservee_en_cas_de_panne(self):
        t = self.taux(FauxChange())
        t.lire()
        import os
        vieux = os.path.getmtime(self.fichier) - 7200
        os.utime(self.fichier, (vieux, vieux))
        t.actualiser = FauxChange(reussit=False)
        t.horloge = lambda: vieux + 7200 + 1000
        r = t.lire()
        self.assertTrue(r["disponible"])
        self.assertEqual(r["mensuel"]["2026M10"], 0.89)
        self.assertIn("échec", r["actualisation"])
        self.assertGreaterEqual(r["age_secondes"], 7000)

    def test_une_exception_inattendue_ne_fait_pas_tomber_la_page(self):
        def casse(fichier):
            raise RuntimeError("bug")
        r = self.taux(casse).lire()
        self.assertFalse(r["disponible"])
        self.assertIn("RuntimeError", r["raison"])

    def test_une_alerte_par_changement_d_etat(self):
        self.maintenant[0] = 4e9                          # bien après l'écriture du fichier : jamais « frais » avec duree=0
        t = S.Taux(self.fichier, duree=0, retard_echec=300, actualiser=FauxChange(), horloge=self.horloge,
                   alerter=self.alertes.append)
        t.lire()                                          # premier appel réussi : pas d'alerte
        t.actualiser = FauxChange(reussit=False)
        for _ in range(2):                                # deux échecs, après la pause : une seule alerte
            self.maintenant[0] += 400
            t.lire()
        t.actualiser = FauxChange()
        self.maintenant[0] += 400
        t.lire()
        self.assertEqual(len(self.alertes), 2, self.alertes)
        self.assertIn("etat=panne", self.alertes[0])
        self.assertIn("dernière réponse conservée", self.alertes[0])
        self.assertIn("etat=ok", self.alertes[1])

    def test_alerte_quand_le_secours_prend_le_relais(self):
        self.taux(lambda fichier: {"disponible": True, "raison": "", "source": S.api_change.SOURCE_SECOURS}).lire()
        self.assertEqual(len(self.alertes), 1)
        self.assertIn("etat=secours", self.alertes[0])

    def test_pas_d_alerte_si_l_appel_est_desactive(self):
        self.taux(lambda fichier: {"disponible": False, "raison": "désactivé (API_CHANGE=0)"}).lire()
        self.assertEqual(self.alertes, [])


class TestPageStatique(unittest.TestCase):
    """La page et ses fichiers respectent les règles de sécurité annoncées."""

    def setUp(self):
        self.html = (DOSSIER_MP / "carte_mp.html").read_text(encoding="utf-8")
        self.js = (DOSSIER_MP / "carte_mp.js").read_text(encoding="utf-8")

    def test_aucun_script_en_ligne(self):
        for m in re.finditer(r"<script\b([^>]*)>(.*?)</script>", self.html, re.S):
            if 'type="application/ld+json"' in m.group(1):          # données structurées, jamais exécutées
                json.loads(m.group(2))
                continue
            self.assertIn("src=", m.group(1))
            self.assertEqual(m.group(2).strip(), "")

    def test_leaflet_local_avec_empreinte_exacte(self):
        balises = re.findall(r"<(?:script|link)\b[^>]*vendor/leaflet/[^>]*>", self.html, re.S)
        self.assertEqual(len(balises), 2)
        for balise in balises:
            chemin, version = re.search(r'(?:src|href)="([^"?]+)\?v=([0-9a-f]+)"', balise).groups()
            # l'adresse porte l'empreinte du fichier : sans la mettre à jour, le cache d'une semaine garderait l'ancien
            self.assertEqual(version, hashlib.sha256((DOSSIER_MP / chemin).read_bytes()).hexdigest()[:16], chemin)
            attendu = re.search(r'integrity="sha256-([A-Za-z0-9+/=]+)"', balise).group(1)
            calcule = base64.b64encode(hashlib.sha256((DOSSIER_MP / chemin).read_bytes()).digest()).decode()
            self.assertEqual(calcule, attendu, chemin)
        self.assertNotIn("unpkg.com", self.html)

    def test_politique_de_contenu_identique_au_serveur(self):
        meta = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', self.html).group(1)
        self.assertEqual(meta, S.CSP.replace("; frame-ancestors 'none'", ""))   # frame-ancestors n'existe pas en <meta>

    def test_toutes_les_ressources_locales_sont_servies(self):
        for lien in re.findall(r'(?:src|href)="([^":?]+)(?:\?v=[0-9a-f]+)?"', self.html):
            self.assertIn("/" + lien, S.AUTORISES, lien)
        for lien in re.findall(r"fetch\('([^']+)'\)|json\('([^']+)'\)", self.js):
            chemin = "/" + (lien[0] or lien[1])
            self.assertTrue(chemin in S.AUTORISES or chemin in S.API or chemin == "/pret", chemin)    # /pret : route du serveur

    def test_aucun_secret_dans_le_code_de_la_page(self):
        for mot in ("api_key", "apikey", "token", "secret", "password", "ACLED_KEY"):
            self.assertNotIn(mot.lower(), (self.html + self.js).lower(), mot)

    def test_noms_des_pays_sur_la_carte(self):
        css = (DOSSIER_MP / "carte_mp.css").read_text(encoding="utf-8")
        self.assertIn('id="noms-pays"', self.html)
        self.assertRegex(self.html, r'<input type="checkbox" id="noms-pays" checked>')   # affichés par défaut
        self.assertIn("getElementById('noms-pays')", self.js)
        self.assertIn("nom_fr", self.js)                        # noms français du lexique
        self.assertIn("NAME_FR", self.js)                       # sinon ceux des frontières
        self.assertIn("interactive: false", self.js)            # ne gênent ni l'infobulle ni la fiche du pays
        self.assertIn(".nom-pays", css)
        self.assertIn("pointer-events: none", css)

    def test_prix_en_euros_au_taux_de_la_periode_et_carte_sans_attendre(self):
        self.assertIn("change.mensuel : change.annuel", self.js)       # taux du mois ou de l'année du prix
        self.assertIn("v * p.facteur_t * tauxDe(d)", self.js)          # la courbe aussi est en euros
        self.assertIn("Promise.all([json('data/mp.json'), json('data/brut/pays.geojson')])", self.js)   # sans l'API de change
        self.assertIn("majPrix()", self.js)

    def test_bloc_classement_barres_concentration_et_lien_vers_la_carte(self):
        self.assertIn("function blocClassement(m, mesure, unite)", self.js)
        self.assertIn("const NB_CLASSEMENT = 5", self.js)
        self.assertIn("m.reserves_monde != null ? m.base_parts_reserves : null", self.js)   # pas de part de réserves sans total publié
        self.assertIn("Absence de données sur les réserves disponibles", self.js)
        self.assertIn("Voir le classement complet", self.js)
        self.assertIn("couchesPays[f.properties.NAME] = l", self.js)                        # lien classement vers carte
        self.assertIn("p.sur_carte !== false", self.js)                                    # ligne inactive si le pays n'est pas sur la carte
        self.assertNotIn("<table>", self.js)                                               # ancien tableau remplacé

    def test_mobile_panneau_pleine_largeur_replie_et_legende_en_bas(self):
        css = (DOSSIER_MP / "carte_mp.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 599px)", css)
        self.assertRegex(css, r"#controle \{[^}]*width: auto !important")      # la largeur en ligne de la poignée ne l'emporte pas
        self.assertIn("matchMedia('(max-width: 599px)')", self.js)               # replié au chargement
        self.assertIn("poignee.addEventListener('pointerdown'", self.js)         # poignée conservée sur grand écran
        self.assertIn("style-src 'self' 'unsafe-inline'", self.html)             # politique inchangée
        self.assertNotIn("display: flex !important", css)                        # sinon la légende reste visible sous la bannière d'erreur
        self.assertIn("legende').style.display = ''", self.js)

    def test_zoom_minimal_montre_le_monde_entier(self):
        self.assertIn("carte.getBoundsZoom(MONDE, false)", self.js)       # largeur ET hauteur, pas seulement la largeur
        self.assertIn("zoomSnap: 0.25", self.js)
        self.assertNotIn("Math.ceil(Math.log2", self.js)                  # ancien calcul : monde plus large que la fenêtre

    def test_ci_sans_doublon_push_et_pull_request(self):
        flux = (DOSSIER_MP.parent / ".github" / "workflows" / "carte-matieres-premieres.yml").read_text(encoding="utf-8")
        self.assertIn("concurrency:", flux)
        self.assertIn("cancel-in-progress: true", flux)
        self.assertIn("github.head_ref || github.ref_name", flux)         # même groupe pour push et pull_request d'une branche

    def test_selection_du_classement_se_leve_par_clic_carte_ou_echap(self):
        self.assertIn("carte.on('click', deselectionner)", self.js)
        self.assertIn("e.key === 'Escape'", self.js)

    def test_infobulle_unique_voisins_periodes_et_libelles(self):
        self.assertIn("l.on('tooltipopen'", self.js)                       # une seule infobulle quand un pays est sélectionné
        self.assertIn("couchePopup", self.js)
        self.assertIn("const MARGE_VOISINS = 3", self.js)                  # un nom lisible entraîne ses voisins non minuscules
        self.assertEqual(self.js.count("\"Océan Atlantique\""), 1)          # un seul nom par océan
        self.assertEqual(self.js.count("\"Océan Pacifique\""), 1)
        self.assertIn("p.replace(/^(\\d{4})M(\\d{2})$/, '$2-$1')", self.js)   # 2026M10 s'affiche 10-2026
        self.assertIn("' (Pink Sheet)'", self.js)                          # retiré à l'affichage seulement
        self.assertIn("'Banque centrale européenne', 'BCE'", self.js)
        self.assertIn("<h1>Cartographie des ressources stratégiques</h1>", self.html)

    def test_bloc_production_mondiale_production_ou_reserves(self):
        self.assertIn("function blocProduction(m, mesure, unite)", self.js)
        self.assertIn("const total = prod ? m.monde : m.reserves_monde", self.js)   # jamais le total de production en réserves
        self.assertIn("Total mondial non publié", self.js)
        self.assertIn("m.reserves_annee", self.js)                                 # année des réserves, pas toujours 2025
        self.assertIn('id="bloc-production"', self.js)
        self.assertNotIn("Total mondial : <b>", self.js)                          # ancienne ligne remplacée par le bloc

    def test_fonctions_appelees_par_afficher_presentes(self):
        for nom in ("enteteMatiere", "blocProduction", "blocPrix", "brancherCourbe", "majPrix", "courbe", "variationHtml"):
            self.assertIn(f"function {nom}(", self.js, nom)

    def test_bloc_prix_courbe_survolee_et_cas_limites(self):
        self.assertIn("function brancherCourbe()", self.js)
        self.assertIn("pointermove", self.js)                                     # valeur de la période survolée
        self.assertIn("Évolution du prix", self.js)
        self.assertIn("Historique insuffisant pour tracer une courbe", self.js)
        self.assertIn("Pas de prix disponible", self.js)
        self.assertIn("non disponible", self.js)                                  # variation absente

    def test_aucun_fond_de_carte_externe(self):
        html = (DOSSIER_MP / "carte_mp.html").read_text(encoding="utf-8")
        nginx = (DOSSIER_MP / "nginx.conf").read_text(encoding="utf-8")
        self.assertNotIn("tileLayer", self.js)                      # plus de tuiles
        self.assertIn("maxZoom: 10", self.js)                       # le zoom maximal ne vient plus des tuiles
        for texte in (self.js, html, nginx, S.CSP):
            self.assertNotIn("arcgisonline", texte)                 # aucun domaine externe autorisé ni appelé
        self.assertIn("img-src 'self' data:;", S.CSP)
        self.assertIn('add_header Cache-Control "no-cache" always;', nginx)   # nginx revalide la page comme python/serveur.py
        self.assertNotIn("(?<=", self.js)                           # pas de lookbehind : Safari avant 16.4 ne charge plus le script

    def test_noms_de_pays_en_majuscules_petits_et_dans_la_frontiere(self):
        css = (DOSSIER_MP / "carte_mp.css").read_text(encoding="utf-8")
        regle = re.search(r"\.nom-pays span \{[^}]*\}", css).group(0)
        self.assertIn("text-transform: uppercase", regle)
        self.assertIn("font-size: 9px", regle)
        self.assertIn("Avenir Next", regle)                         # police proche de celle des fonds de carte usuels (Esri)
        self.assertIn("nomDansPays(e, d, z)", self.js)              # le nom doit tenir dans le contour du pays
        self.assertIn("d.largeur", self.js)                         # largeur mesurée, pas estimée
        self.assertIn("function dispositions", self.js)             # nom long : retour à la ligne pour tenir dans le pays

    def test_mers_et_terre_opaques_et_noms_francais_des_mers(self):
        css = (DOSSIER_MP / "carte_mp.css").read_text(encoding="utf-8")
        self.assertIn("COULEUR_MER", self.js)                      # mer opaque, dessinée par l'application
        self.assertIn("pane: 'mer'", self.js)
        for nom in ("Océan Atlantique", "Océan Pacifique", "Océan Indien", "Mer Méditerranée", "Mer Rouge", "Golfe Persique"):
            self.assertIn(f'"{nom}"', self.js)
        self.assertEqual(len(re.findall(r'^  \["[^"]+", -?[\d.]+, -?[\d.]+, [01]\],?$', self.js, re.M)), 27)   # 27 noms (un seul par océan), source Natural Earth
        self.assertIn("ZOOM_MERS", self.js)                        # mers et golfes seulement en zoomant
        self.assertIn(".nom-mer", css)
        for regle in re.findall(r"\.nom-(?:pays|mer)[^{]*\{[^}]*\}", css):
            self.assertNotIn("text-shadow", regle)                  # pas de halo blanc autour des noms

    def test_ruban_legende_et_noms_de_pays_en_zoomant(self):
        css = (DOSSIER_MP / "carte_mp.css").read_text(encoding="utf-8")
        for absent in ("reinitialiser", "Réinitialiser"):
            for texte in (self.html, self.js, css):
                self.assertNotIn(absent, texte, absent)               # bouton « Réinitialiser les filtres » supprimé
        bouton = re.search(r'<button id="replier"[^>]*>([^<]*)</button>', self.html)
        self.assertEqual(bouton.group(1), "▲")                        # le bouton replier reste : une flèche seule (état du commit f9ceb60)
        self.assertIn("e.clair = !!c", self.js)                      # pays colorés : nom en blanc, jamais en noir
        self.assertIn("Absence de données", self.js)                 # légende
        self.assertNotIn("pas de donnée</div>", self.js)
        self.assertIn("z > carte.getMinZoom()", self.js)             # aucun nom de pays en vue du monde entier
        self.assertIn("nomsPays[f.properties.NAME]", self.js)        # même nom français partout (infobulle, fiche, carte)



class TestTableauDeBord(unittest.TestCase):
    """Le tableau de bord suit les mêmes règles que la carte, et la carte y renvoie (encart d'un pays, période partagée)."""

    def setUp(self):
        self.html = (DOSSIER_MP / "dashboard_mp.html").read_text(encoding="utf-8")
        self.js = (DOSSIER_MP / "dashboard_mp.js").read_text(encoding="utf-8")
        self.carte = (DOSSIER_MP / "carte_mp.js").read_text(encoding="utf-8")
        self.nginx = (DOSSIER_MP / "nginx.conf").read_text(encoding="utf-8")

    def test_aucun_script_en_ligne_et_meme_politique(self):
        for m in re.finditer(r"<script([^>]*)>(.*?)</script>", self.html, re.S):
            self.assertIn("src=", m.group(1))
            self.assertEqual(m.group(2).strip(), "")
        meta = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', self.html).group(1)
        self.assertEqual(meta, S.CSP.replace("; frame-ancestors 'none'", ""))

    def test_ressources_servies_par_python_et_par_nginx(self):
        for lien in re.findall(r'(?:src|href)="([^":?]+)(?=["?])', self.html):     # adresses locales, pas « https: »
            self.assertIn("/" + lien, S.AUTORISES, lien)
        for lien in re.findall(r"json\('([^']+)'\)", self.js):
            self.assertTrue("/" + lien in S.AUTORISES or "/" + lien in S.API, lien)
        for chemin in ("/dashboard_mp.html", "/dashboard_mp.css", "/dashboard_mp.js"):
            self.assertIn(f"location = {chemin}", self.nginx)

    def test_aucun_secret(self):
        for mot in ("api_key", "apikey", "token", "secret", "password"):
            self.assertNotIn(mot, (self.html + self.js).lower(), mot)

    def test_periode_partagee_et_liens_entre_les_pages(self):
        for texte in (self.js, self.carte):
            self.assertIn("localStorage.getItem('periode_mp')", texte)       # même mémoire de période
            self.assertIn("periode-debut", texte)
        self.assertIn("dashboard_mp.html?", self.carte)                      # encart d'un pays -> tableau de bord
        self.assertIn("carte_mp.html?", self.js)                             # retour à la carte, même matière et période
        self.assertIn("function encartPays(", self.carte)
        self.assertIn("Prix de référence du marché", self.carte)            # le prix n'est pas propre au pays

    def test_sources_et_table_de_donnees(self):
        self.assertIn('rel="noopener noreferrer"', self.js)                 # liens externes sans fuite de l'adresse
        self.assertIn("Voir les données du graphique", self.html)           # données lisibles sans le graphique
        self.assertIn("pointermove", self.js)                               # valeur survolée


class TestPortParDefaut(unittest.TestCase):
    def test_port_puis_port_mp_puis_8001(self):
        self.assertEqual(S.port_par_defaut({"PORT": "10000", "PORT_MP": "8001"}), "10000")    # hébergeur (Render)
        self.assertEqual(S.port_par_defaut({"PORT_MP": "8011"}), "8011")                      # réglage du projet
        self.assertEqual(S.port_par_defaut({"PORT": "  ", "PORT_MP": ""}), "8001")            # vide : ignoré
        self.assertEqual(S.port_par_defaut({}), "8001")

    def test_healthcheck_docker_et_entrypoint_suivent_le_meme_ordre(self):
        racine = DOSSIER_MP.parent
        docker = (racine / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("os.environ.get('PORT') or os.environ.get('PORT_MP','8001')", docker)
        self.assertNotRegex(docker, r"(?m)^(ENV\s+|\s+)PORT=")              # PORT vient de l'hébergeur seulement
        self.assertIn("${PORT:-${PORT_MP:-8001}}", (racine / "docker" / "entrypoint.sh").read_text(encoding="utf-8"))
        self.assertIn('serveur.py" --port "$PORT"', (racine / "deploy.sh").read_text(encoding="utf-8"))


class TestPret(unittest.TestCase):
    """/pret : 503 tant que les données manquent ou sont illisibles, 200 ensuite ; /sante ne change pas."""
    BON = '{"matieres":{"Copper":{}}}'

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        (self.d / "data" / "brut").mkdir(parents=True)
        (self.d / "carte_mp.html").write_text("x", encoding="utf-8")
        self.serveur = S.creer_serveur(self.d, "127.0.0.1", 0)
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()

    def tearDown(self):
        self.serveur.shutdown()
        self.serveur.server_close()
        shutil.rmtree(self.d, ignore_errors=True)

    def requete(self, chemin="/pret", methode="GET"):
        c = http.client.HTTPConnection("127.0.0.1", self.serveur.server_address[1], timeout=5)
        c.request(methode, chemin)
        r = c.getresponse()
        corps = r.read()
        c.close()
        return r.status, dict(r.getheaders()), corps

    def ecrire(self, mp=None, geo=None):
        for chemin, contenu in (("data/mp.json", mp), ("data/brut/pays.geojson", geo)):
            f = self.d / chemin
            f.unlink(missing_ok=True)
            if contenu is not None:
                f.write_text(contenu, encoding="utf-8")

    def test_503_tant_que_les_donnees_ne_sont_pas_la(self):
        for mp, geo in ((None, None), ("", "{}"), ('{"matieres":{"Cop', "{}"), ('{"matieres":{}}', "{}"),
                        ("[]", "{}"), (self.BON, None), (self.BON, "")):
            self.ecrire(mp, geo)
            statut, _, corps = self.requete()
            self.assertEqual(statut, 503, (mp, geo))
            self.assertFalse(json.loads(corps)["pret"])
            self.assertTrue(json.loads(corps)["raison"])
            self.assertEqual(self.requete("/sante")[0], 200)      # le serveur tourne : /sante reste 200

    def test_200_quand_les_donnees_sont_la(self):
        self.ecrire(self.BON, "{}")
        statut, entetes, corps = self.requete()
        self.assertEqual(statut, 200)
        self.assertTrue(json.loads(corps)["pret"])
        self.assertEqual(entetes["Cache-Control"], "no-store")

    def test_head_et_entetes_de_securite(self):
        statut, entetes, corps = self.requete(methode="HEAD")
        self.assertEqual((statut, corps), (503, b""))
        self.assertEqual(entetes["Cache-Control"], "no-store")
        for nom in ("Content-Security-Policy", "X-Content-Type-Options", "X-Frame-Options", "Referrer-Policy"):
            self.assertIn(nom, entetes)
        self.ecrire(self.BON, "{}")
        self.assertEqual(self.requete(methode="HEAD")[0], 200)

if __name__ == "__main__":
    unittest.main()
