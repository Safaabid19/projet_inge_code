"""Pages d'erreur, erreur 500, signalement des erreurs JavaScript et états de chargement des pages."""
import contextlib
import http.client
import io
import json
import re
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

DOSSIER_MP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DOSSIER_MP / "python"))
import limiteur as L   # noqa: E402
import serveur as S    # noqa: E402


def lire(nom):
    return (DOSSIER_MP / nom).read_text(encoding="utf-8")


class Base(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "carte_mp.html").write_text("la carte", encoding="utf-8")
        self.serveur = S.creer_serveur(d, "127.0.0.1", 0, limite=L.Limiteur())
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.addCleanup(self.serveur.server_close)
        self.addCleanup(self.serveur.shutdown)

    def requete(self, chemin, methode="GET", corps=None, entetes=None):
        c = http.client.HTTPConnection("127.0.0.1", self.serveur.server_address[1], timeout=5)
        try:
            c.request(methode, chemin, body=corps, headers=entetes or {})
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read().decode("utf-8", "replace")
        finally:
            c.close()

    @contextlib.contextmanager
    def journal(self):
        # d'autres tests font taire log_message : on remet la vraie journalisation
        with mock.patch.object(S.Gestionnaire, "log_message", S.Gestionnaire.journaliser), \
                contextlib.redirect_stderr(io.StringIO()) as sortie:
            yield sortie
            time.sleep(0.2)


class TestPagesErreur(Base):
    def test_404_en_francais_avec_lien_vers_la_carte(self):
        statut, entetes, corps = self.requete("/nimporte")
        self.assertEqual(statut, 404)
        self.assertIn("Page introuvable", corps)
        self.assertIn('href="/"', corps)
        self.assertIn("Content-Security-Policy", entetes)
        self.assertEqual(self.requete("/nimporte", "HEAD")[::2], (404, ""))

    def test_500_sans_detail_technique(self):
        def casser(_):
            raise RuntimeError("secret-interne /chemin/prive")
        with mock.patch.object(S.Gestionnaire, "_sante", casser), self.journal() as sortie:
            statut, _, corps = self.requete("/sante")
        self.assertEqual(statut, 500)
        self.assertIn("Erreur du serveur", corps)
        for interdit in ("Traceback", "RuntimeError", "secret-interne"):
            self.assertNotIn(interdit, corps)
        self.assertIn("RuntimeError", sortie.getvalue())              # la trace reste dans les journaux

    def test_erreur_apres_les_entetes_connexion_fermee(self):
        def casser(*_):
            raise RuntimeError("en plein envoi")
        with mock.patch.object(S.Gestionnaire, "copyfile", casser), self.journal() as sortie:
            with self.assertRaises(http.client.IncompleteRead):
                self.requete("/")
        self.assertIn("en plein envoi", sortie.getvalue())
        self.assertNotIn("500", sortie.getvalue().split("Traceback")[0].replace("200", ""))


class TestSignalement(Base):
    def setUp(self):
        super().setUp()
        silence = contextlib.redirect_stderr(io.StringIO())      # sinon les faux signalements s'affichent pendant les tests
        silence.__enter__()
        self.addCleanup(silence.__exit__, None, None, None)

    def envoyer(self, corps, **options):
        brut = corps if isinstance(corps, (bytes, str)) else json.dumps(corps)
        return self.requete("/api/erreur", "POST", brut, options.get("entetes", {"Content-Type": "application/json"}))

    def test_erreur_recue_nettoyee_et_sans_adresse(self):
        with self.journal() as sortie:
            statut = self.envoyer({"message": "x is undefined pour a@b.fr\n[erreur-js] faux", "ligne": 12,
                                   "fichier": "https://h/carte_mp.js?jeton=secret1", "page": "/carte_mp.html?q=secret2"})[0]
        texte = sortie.getvalue()
        self.assertEqual(statut, 204)
        ligne = next(l for l in texte.splitlines() if l.startswith("[erreur-js]"))
        recu = json.loads(ligne.split(" ", 2)[2])
        self.assertEqual(recu["fichier"], "https://h/carte_mp.js")
        self.assertEqual((recu["page"], recu["ligne"]), ("/carte_mp.html", 12))
        self.assertIn("[adresse]", recu["message"])
        for interdit in ("secret1", "secret2", "a@b.fr", "127.0.0.1"):
            self.assertNotIn(interdit, texte)
        self.assertEqual(sum(l.startswith("[erreur-js]") for l in texte.splitlines()), 1)     # pas de ligne forgée

    def test_refus(self):
        self.assertEqual(self.envoyer({"message": "x" * 3000})[0], 413)
        self.assertEqual(self.envoyer("pas du json")[0], 400)
        self.assertEqual(self.envoyer([1])[0], 400)
        self.assertEqual(self.envoyer({"message": 5})[0], 400)
        for longueur in ("abc", "-1", "\xb2"):
            entetes = {"Content-Length": longueur, "Content-Type": "application/json"}
            self.assertEqual(self.requete("/api/erreur", "POST", None, entetes)[0], 400, longueur)
        self.assertEqual(self.requete("/carte_mp.html", "POST", "x")[0], 501)
        self.assertEqual(self.requete("/api/erreur")[0], 404)          # en lecture, la route n'existe pas

    def test_autre_type_de_contenu_refuse(self):
        # ce qu'une page d'un autre site pourrait envoyer sans autorisation du navigateur
        for type_ in ("text/plain", "application/x-www-form-urlencoded", "multipart/form-data"):
            self.assertEqual(self.envoyer({"message": "m"}, entetes={"Content-Type": type_})[0], 415, type_)

    def test_ligne_de_journal_impossible_a_couper(self):
        with self.journal() as sortie:
            self.assertEqual(self.envoyer({"message": "a\u2028[erreur-js] faux\u0085x\u202e"})[0], 204)
        lignes = sortie.getvalue().splitlines()
        self.assertEqual(sum(l.startswith("[erreur-js]") for l in lignes), 1)
        self.assertFalse(any(c in sortie.getvalue() for c in "\u2028\u0085\u202e"))

    def test_json_tres_imbrique(self):
        self.assertEqual(self.envoyer("[" * 2000)[0], 400)

    def test_fichier_des_taux_abime_sans_erreur_500(self):
        data = Path(self.serveur.taux.fichier).parent
        data.mkdir(exist_ok=True)
        for contenu in ("[1]", '"x"', "12", "{"):
            (data / "change.json").write_text(contenu, encoding="utf-8")
            with mock.patch.dict("os.environ", {"API_CHANGE": "0"}):
                self.assertEqual((self.requete("/sante")[0], self.requete("/api/change")[0]), (200, 200), contenu)

    def test_validation_stricte(self):
        for corps in ({"message": "m", "autre": "x"}, {"message": "   "}, {"message": "m", "ligne": "3"},
                      {"message": "m", "ligne": -1}, {"message": "m", "ligne": True}, {"message": "m", "ligne": 10**9},
                      {"message": "m", "fichier": {}}, {"message": "m", "page": 3}, {}, "null"):
            self.assertEqual(self.envoyer(corps)[0], 400, corps)

    def test_le_signalement_du_navigateur_est_accepte(self):
        self.assertEqual(self.envoyer({"message": "m", "fichier": "", "ligne": 0, "page": "/carte_mp.html"})[0], 204)

    def test_journaux_non_consultables(self):
        for chemin in ("/api/erreur", "/.run/serveur.log", "/logs", "/data/journal.txt"):
            self.assertEqual(self.requete(chemin)[0], 404, chemin)

    def test_limite_de_dix_par_minute(self):
        statuts = [self.envoyer({"message": "m"})[0] for _ in range(12)]
        self.assertEqual((statuts.count(204), statuts.count(429)), (10, 2))


class TestPages(unittest.TestCase):
    def test_signalement_charge_avant_tout_autre_script(self):
        for page in ("carte_mp.html", "dashboard_mp.html"):
            h = lire(page)
            scripts = re.findall(r'<script src="([^"]+)"([^>]*)>', h, re.S)
            self.assertEqual(scripts[0][0], "erreurs.js", page)
            self.assertNotIn("defer", scripts[0][1], page)
            ordre = [s for s, _ in scripts]
            self.assertLess(ordre.index("chargement.js"), ordre.index(page.replace(".html", ".js")), page)
        js = lire("erreurs.js")
        for attendu in ("envois >= 5", "vus.has(cle)", "'/api/erreur'", "unhandledrejection", "fichier non chargé", "}, true);"):
            self.assertIn(attendu, js)

    def test_les_pages_utilisent_le_chargeur_commun(self):
        for page, script in (("carte_mp.html", "carte_mp.js"), ("dashboard_mp.html", "dashboard_mp.js")):
            h, js = lire(page), lire(script)
            for attendu in ('id="chargement"', 'id="btn-reessayer"', 'role="alert"'):
                self.assertIn(attendu, h, page)
            for attendu in ("creerChargeur({", "AucuneDonnee", "chargeur.reessayer()", "chargeur.charger()"):
                self.assertIn(attendu, js, script)
            self.assertNotIn("const json =", js)                       # une seule façon de lire les réponses

    def test_petit_ecran_banniere_contenue_et_bouton_tactile(self):
        self.assertIn("min-width: min(320px, calc(100vw - 24px))", lire("carte_mp.css"))
        self.assertIn("#btn-reessayer { min-height: 44px;", lire("dashboard_mp.css"))

    def test_carte_sans_leaflet_le_dit(self):
        js = lire("carte_mp.js")
        self.assertIn("typeof L === 'undefined'", js)
        self.assertLess(js.index("typeof L === 'undefined'"), js.index("L.map("))


if __name__ == "__main__":
    unittest.main()
