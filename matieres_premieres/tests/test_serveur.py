"""Tests du serveur restreint (python/serveur.py) et de la sécurité statique de la page. Serveur réel sur un port libre."""
import base64
import hashlib
import http.client
import json
import re
import shutil
import socket
import sys
import tempfile
import threading
import unittest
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

    def test_donnees_jamais_en_cache(self):
        for chemin in ("/data/mp.json", "/api/change", "/sante"):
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
            self.assertIn("src=", m.group(1))
            self.assertEqual(m.group(2).strip(), "")

    def test_leaflet_local_avec_empreinte_exacte(self):
        balises = re.findall(r"<(?:script|link)\b[^>]*vendor/leaflet/[^>]*>", self.html, re.S)
        self.assertEqual(len(balises), 2)
        for balise in balises:
            chemin = re.search(r'(?:src|href)="([^"]+)"', balise).group(1)
            attendu = re.search(r'integrity="sha256-([A-Za-z0-9+/=]+)"', balise).group(1)
            calcule = base64.b64encode(hashlib.sha256((DOSSIER_MP / chemin).read_bytes()).digest()).decode()
            self.assertEqual(calcule, attendu, chemin)
        self.assertNotIn("unpkg.com", self.html)

    def test_politique_de_contenu_identique_au_serveur(self):
        meta = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', self.html).group(1)
        self.assertEqual(meta, S.CSP.replace("; frame-ancestors 'none'", ""))   # frame-ancestors n'existe pas en <meta>

    def test_toutes_les_ressources_locales_sont_servies(self):
        for lien in re.findall(r'(?:src|href)="([^":]+)"', self.html):
            self.assertIn("/" + lien, S.AUTORISES, lien)
        for lien in re.findall(r"fetch\('([^']+)'\)|json\('([^']+)'\)", self.js):
            chemin = "/" + (lien[0] or lien[1])
            self.assertTrue(chemin in S.AUTORISES or chemin in S.API, chemin)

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
        self.assertIn("Prix et évolution", self.js)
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
        self.assertEqual(len(re.findall(r'^  \["[^"]+", -?[\d.]+, -?[\d.]+, [01]\],?$', self.js, re.M)), 29)   # 29 zones, source Natural Earth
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


if __name__ == "__main__":
    unittest.main()
