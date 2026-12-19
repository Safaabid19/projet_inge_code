"""Tests de la limitation de débit, des journaux sans adresse et de la page de confidentialité."""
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


class Horloge:
    t = 1000.0

    def __call__(self):
        return self.t


class TestLimiteur(unittest.TestCase):
    def setUp(self):
        self.h = Horloge()

    def limiteur(self, **options):
        return L.Limiteur(horloge=self.h, **options)

    def accepte(self, limite, n, chemin="/", adresse=None):
        return sum(1 for _ in range(n) if limite.demander(chemin, adresse) == 0)

    def test_par_adresse_puis_deblocage(self):
        l = self.limiteur(par_adresse=(3, 60))
        self.assertEqual(self.accepte(l, 5, adresse="a"), 3)
        self.assertEqual(l.demander("/", "a"), 60)
        self.assertEqual(self.accepte(l, 5, adresse="b"), 3)          # un autre visiteur n'est pas touché
        self.h.t += 61
        self.assertEqual(l.demander("/", "a"), 0)

    def test_route_sensible_pour_une_adresse_et_pour_tous(self):
        l = self.limiteur(par_route={"/api/change": (5, 60)}, par_adresse_et_route={"/api/change": (2, 60)})
        self.assertEqual(self.accepte(l, 9, "/api/change", "a"), 2)
        self.assertEqual(self.accepte(l, 9, "/api/change"), 3)        # sans adresse : la limite de la route reste
        self.assertEqual(l.demander("/", "a"), 0)

    def test_globale_mais_jamais_sante_ni_pret(self):
        l = self.limiteur(globale=(2, 10))
        self.assertEqual(self.accepte(l, 5), 2)
        self.assertEqual(self.accepte(l, 50, "/sante"), 50)
        self.assertEqual(self.accepte(l, 50, "/pret"), 50)

    def test_refus_non_comptes(self):
        l = self.limiteur(par_adresse=(1, 10))
        l.demander("/", "a")
        for _ in range(100):
            l.demander("/", "a")
        self.h.t += 11
        self.assertEqual(l.demander("/", "a"), 0)

    def test_vingt_chargements_simultanes_passent(self):
        l = self.limiteur()
        self.assertEqual(sum(self.accepte(l, 14, adresse=f"v{i}") for i in range(20)), 280)

    def test_acces_simultanes(self):
        l = self.limiteur(par_adresse=(100, 60))
        acceptees = []
        fils = [threading.Thread(target=lambda: acceptees.append(self.accepte(l, 50, adresse="a"))) for _ in range(10)]
        for f in fils:
            f.start()
        for f in fils:
            f.join()
        self.assertEqual(sum(acceptees), 100)

    def test_adresses_bornees_et_oubliees(self):
        l = self.limiteur(max_adresses=10)
        for i in range(50):
            l.demander("/", f"v{i}")
        self.assertEqual(len(l.adresses), 10)
        self.h.t += 3600
        l.demander("/", "nouvelle")
        self.assertEqual(list(l.adresses), ["nouvelle"])


class TestAdresseDuVisiteur(unittest.TestCase):
    def test_mode(self):
        self.assertEqual(L.mode_adresse({}), "connexion")
        self.assertEqual(L.mode_adresse({"RENDER_GIT_COMMIT": "x"}), "cf-connecting-ip")
        self.assertEqual(L.mode_adresse({"ADRESSE_CLIENT": "cf-connecting-ip", "RENDER_GIT_COMMIT": "x"}), "cf-connecting-ip")
        self.assertEqual(L.mode_adresse({"ADRESSE_CLIENT": "faute"}), "aucune")

    def test_jamais_la_premiere_valeur_ecrite_par_le_visiteur(self):
        entetes = {"X-Forwarded-For": "1.1.1.1, 2.2.2.2", "CF-Connecting-IP": "3.3.3.3"}
        self.assertEqual(L.adresse_client("xff-dernier", entetes, "10.0.0.1"), "2.2.2.2")
        self.assertEqual(L.adresse_client("cf-connecting-ip", entetes, "10.0.0.1"), "3.3.3.3")
        self.assertEqual(L.adresse_client("connexion", entetes, "10.0.0.1"), "10.0.0.1")
        self.assertIsNone(L.adresse_client("aucune", entetes, "10.0.0.1"))


class TestNormalisation(unittest.TestCase):
    def test_ipv6_limite_par_bloc_et_valeurs_invalides(self):
        self.assertEqual(L.normaliser("2001:db8:1:2:aaaa::1"), L.normaliser("2001:db8:1:2:bbbb::2"))
        self.assertNotEqual(L.normaliser("2001:db8:1:2::1"), L.normaliser("2001:db8:1:3::1"))
        self.assertEqual(L.normaliser("::ffff:198.51.100.7"), "198.51.100.7")
        self.assertEqual(L.normaliser(" 198.51.100.7 "), "198.51.100.7")
        for invalide in ("", None, "abc", "198.51.100.7, 1.1.1.1", "x" * 500):
            self.assertIsNone(L.normaliser(invalide), invalide)


class TestPlusieursVisiteursDerriereLeProxy(unittest.TestCase):
    def test_chaque_visiteur_a_sa_limite(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "carte_mp.html").write_text("x", encoding="utf-8")
        with mock.patch.dict("os.environ", {"ADRESSE_CLIENT": "cf-connecting-ip"}):
            serveur = S.creer_serveur(d, "127.0.0.1", 0, limite=L.Limiteur(par_adresse=(2, 60)))
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        self.addCleanup(serveur.server_close)
        self.addCleanup(serveur.shutdown)

        def appel(chemin, **entetes):
            c = http.client.HTTPConnection("127.0.0.1", serveur.server_address[1], timeout=5)
            c.request("GET", chemin, headers={k.replace("_", "-"): v for k, v in entetes.items()})
            r = c.getresponse()
            corps = r.read()
            c.close()
            return r.status, corps

        a, b = "198.51.100.1", "198.51.100.2"
        self.assertEqual([appel("/", CF_Connecting_IP=a)[0] for _ in range(3)], [200, 200, 429])
        self.assertEqual(appel("/", CF_Connecting_IP=b)[0], 200)
        # X-Forwarded-For est ignoré dans ce mode : le changer ne débloque rien
        self.assertEqual(appel("/", CF_Connecting_IP=a, X_Forwarded_For="203.0.113.9")[0], 429)
        self.assertEqual(json.loads(appel("/sante")[1])["adresse_client"], "cf-connecting-ip")


class TestServeurLimite(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "carte_mp.html").write_text("x", encoding="utf-8")
        shutil.copy(DOSSIER_MP / "confidentialite.html", d)
        self.serveur = S.creer_serveur(d, "127.0.0.1", 0, limite=L.Limiteur(par_adresse=(2, 60)))
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.addCleanup(self.serveur.server_close)
        self.addCleanup(self.serveur.shutdown)

    def requete(self, chemin, methode="GET"):
        c = http.client.HTTPConnection("127.0.0.1", self.serveur.server_address[1], timeout=5)
        try:
            c.request(methode, chemin)
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            c.close()

    def test_429_avec_retry_after_et_message_francais(self):
        for _ in range(2):
            self.assertEqual(self.requete("/")[0], 200)
        statut, entetes, corps = self.requete("/")
        self.assertEqual(statut, 429)
        self.assertGreater(int(entetes["Retry-After"]), 0)
        self.assertIn("Trop de requêtes", json.loads(corps)["erreur"])
        self.assertIn("Content-Security-Policy", entetes)
        statut, _, corps = self.requete("/", "HEAD")
        self.assertEqual((statut, corps), (429, b""))
        self.assertEqual(self.requete("/sante")[0], 200)

    def test_page_de_confidentialite_servie(self):
        statut, _, corps = self.requete("/confidentialite.html")
        self.assertEqual(statut, 200)
        texte = corps.decode("utf-8")
        for attendu in ("ne dépose pas de cookie", "stockage local", "pas votre adresse IP",
                        "ne signifie pas que rien n'est traité", "il journalise les requêtes HTTP", "Finalité", "7 jours", "Render", "Cloudflare",
                        "ne fait pas l'objet d'une vérification juridique", "Contact : par souci de confidentialité"):
            self.assertIn(attendu, texte)
        self.assertNotIn("UptimeRobot", texte)
        self.assertNotIn("@", texte.split("<h2>Contact</h2>")[1])      # aucune adresse publiée sans décision
        self.assertEqual(self.requete("/diagnostic-proxy")[0] in (404, 429), True)
        meta = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', texte).group(1)
        self.assertEqual(meta, S.CSP.replace("; frame-ancestors 'none'", ""))

    def test_journal_sans_adresse_ni_parametres(self):
        # d'autres tests font taire log_message : on remet la vraie journalisation le temps de celui-ci
        with mock.patch.object(S.Gestionnaire, "log_message", S.Gestionnaire.journaliser), \
                contextlib.redirect_stderr(io.StringIO()) as journal:
            self.requete("/?jeton=secret123&nom=x")
            self.requete("/inconnu?jeton=secret123")
            time.sleep(0.2)
        texte = journal.getvalue()
        self.assertIn('"GET / HTTP/1.1" 200', texte)
        self.assertNotIn("127.0.0.1", texte)
        self.assertNotIn("secret123", texte)


if __name__ == "__main__":
    unittest.main()
