"""Référencement, aperçu de partage et comptage des pages ouvertes."""
import contextlib
import http.client
import io
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

DOSSIER_MP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DOSSIER_MP / "python"))
sys.path.insert(0, str(DOSSIER_MP.parent / "outils"))
import serveur as S          # noqa: E402
import statistiques          # noqa: E402

URL = "https://carte-matieres-premieres.onrender.com"


def lire(nom):
    return (DOSSIER_MP / nom).read_text(encoding="utf-8")


class TestReferencement(unittest.TestCase):
    def test_robots_et_plan_du_site(self):
        robots = lire("robots.txt")
        self.assertIn("User-agent: *", robots)
        self.assertNotRegex(robots, r"(?m)^Disallow: /$")
        self.assertIn(f"Sitemap: {URL}/sitemap.xml", robots)
        adresses = [e.text for e in ET.fromstring(lire("sitemap.xml").encode()).iter() if e.tag.endswith("loc")]
        self.assertEqual(adresses, [URL + "/", URL + "/dashboard_mp.html", URL + "/confidentialite.html"])
        for a in adresses:
            chemin = a[len(URL):]
            self.assertIn(S.PAGE if chemin == "/" else chemin, S.AUTORISES)

    def test_balises_des_pages(self):
        for nom, chemin in (("carte_mp.html", "/"), ("dashboard_mp.html", "/dashboard_mp.html")):
            h = lire(nom)
            self.assertIn(f'<link rel="canonical" href="{URL}{chemin}">', h)
            self.assertIn(f'<meta property="og:image" content="{URL}/og.png">', h)
            description = re.search(r'<meta name="description" content="([^"]+)">', h).group(1)
            self.assertLessEqual(len(description), 170, nom)

    def test_donnees_structurees(self):
        bloc = re.search(r'<script type="application/ld\+json">(.*?)</script>', lire("carte_mp.html"), re.S).group(1)
        donnees = json.loads(bloc)
        self.assertEqual((donnees["@type"], donnees["url"]), ("Dataset", URL + "/"))

    def test_image_de_partage(self):
        entete = (DOSSIER_MP / "og.png").read_bytes()[:24]
        self.assertEqual(entete[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", entete[16:24]), (1200, 630))


class TestPagesVues(unittest.TestCase):
    NAVIGATEUR = "Mozilla/5.0 (Macintosh) Safari"

    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        for nom in ("carte_mp.html", "dashboard_mp.html", "carte_mp.js"):
            (d / nom).write_text("x", encoding="utf-8")
        self.serveur = S.creer_serveur(d, "127.0.0.1", 0)
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.addCleanup(self.serveur.server_close)
        self.addCleanup(self.serveur.shutdown)

    def vues(self, chemin, agent, methode="GET", etag=None):
        with contextlib.redirect_stderr(io.StringIO()) as journal:
            c = http.client.HTTPConnection("127.0.0.1", self.serveur.server_address[1], timeout=5)
            entetes = {"User-Agent": agent, **({"If-None-Match": etag} if etag else {})}
            c.request(methode, chemin, headers=entetes)
            r = c.getresponse()
            r.read()
            c.close()
            time.sleep(0.1)
        return r, [l for l in journal.getvalue().splitlines() if l.startswith("[page-vue]")]

    def test_une_ligne_par_page_demandee_avec_son_type(self):
        r, lignes = self.vues("/", self.NAVIGATEUR)
        self.assertRegex(lignes[0], r"^\[page-vue\] \d{4}-\d{2}-\d{2}T[\d:]{8}Z page=carte type=navigateur$")
        self.assertEqual(len(self.vues("/", self.NAVIGATEUR, etag=r.getheader("ETag"))[1]), 1)     # 304 : page rouverte
        self.assertIn("page=tableau", self.vues("/dashboard_mp.html?matiere=x", self.NAVIGATEUR)[1][0])

    def test_aucune_ligne_pour_les_ressources_head_ou_404(self):
        for chemin, methode in (("/carte_mp.js", "GET"), ("/robots.txt", "GET"), ("/og.png", "GET"), ("/sante", "GET"),
                                ("/", "HEAD"), ("/inconnu", "GET")):
            self.assertEqual(self.vues(chemin, self.NAVIGATEUR, methode)[1], [], (chemin, methode))

    def test_robots_apercus_et_scripts_classes_a_part(self):
        cas = {"Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)": "robot",
               "facebookexternalhit/1.1": "robot", "WhatsApp/2.23": "robot", "Twitterbot/1.0": "robot",
               "Slackbot-LinkExpanding 1.0": "robot", "Mozilla/5.0 (Macintosh) HeadlessChrome/120": "robot",
               "Mozilla/5.0 Chrome-Lighthouse": "robot", "Mozilla/5.0 (compatible; ChatGPT-User/1.0)": "robot",
               "curl/8.7.1": "autre", "python-urllib/3.11": "autre", "": "autre",
               "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Safari/604.1": "navigateur",
               "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/150": "navigateur"}
        for agent, attendu in cas.items():
            self.assertEqual(S.type_de_demande(agent), attendu, agent)

    def test_prechargement_reconnu_par_les_en_tetes_reels(self):
        with contextlib.redirect_stderr(io.StringIO()) as journal:
            for entetes in ({"Sec-Purpose": "prefetch;prerender"}, {"X-Moz": "prefetch"}, {}):
                c = http.client.HTTPConnection("127.0.0.1", self.serveur.server_address[1], timeout=5)
                c.request("GET", "/", headers={"User-Agent": self.NAVIGATEUR, **entetes})
                c.getresponse().read()
                c.close()
            time.sleep(0.1)
        types = [l.rsplit("type=", 1)[1] for l in journal.getvalue().splitlines() if l.startswith("[page-vue]")]
        self.assertEqual(types, ["autre", "autre", "navigateur"])

    def test_le_journal_ne_garde_ni_agent_ni_parametre(self):
        with contextlib.redirect_stderr(io.StringIO()) as journal, \
                mock.patch.object(S.Gestionnaire, "log_message", S.Gestionnaire.journaliser):
            c = http.client.HTTPConnection("127.0.0.1", self.serveur.server_address[1], timeout=5)
            c.request("GET", "/?secret=abc123", headers={"User-Agent": "Mozilla/5.0 AgentTemoin", "Referer": "https://temoin.example/x",
                                                        "Cookie": "session=temoin", "X-Forwarded-For": "203.0.113.9"})
            c.getresponse().read()
            c.close()
            time.sleep(0.1)
        texte = journal.getvalue()
        for interdit in ("abc123", "AgentTemoin", "temoin.example", "session=", "203.0.113.9", "127.0.0.1"):
            self.assertNotIn(interdit, texte)
        self.assertIn("[page-vue]", texte)


class TestPrechargementsEtRobots(unittest.TestCase):
    NAVIGATEUR = "Mozilla/5.0 (Macintosh) Chrome/150 Safari/537.36"

    def test_page_prechargee_non_comptee_comme_ouverte(self):
        for entete in ("prefetch", "prefetch;prerender", "preview", "Prefetch"):
            self.assertEqual(S.type_de_demande(self.NAVIGATEUR, entete), "autre", entete)
        self.assertEqual(S.type_de_demande(self.NAVIGATEUR, "   "), "navigateur")

    def test_robots_sans_le_mot_bot(self):
        for agent in ("Mozilla/5.0 (compatible; CensysInspect/1.1)", "Mozilla/5.0 zgrab/0.x", "Mozilla/5.0 (compatible; Barkrowler/0.9)",
                      "Mozilla/5.0 (Linux) Google-Read-Aloud", "Mozilla/5.0 (compatible; UnOutilInconnu/1.0)"):
            self.assertEqual(S.type_de_demande(agent), "robot", agent)
        self.assertEqual(S.type_de_demande("Mozilla/5.0 (compatible; MSIE 10.0; Windows NT 6.2)"), "navigateur")


class TestFichiersServisDuDepot(unittest.TestCase):
    """Les vrais fichiers du dépôt, demandés en HTTP (et non seulement présents dans la liste autorisée)."""

    def setUp(self):
        self.serveur = S.creer_serveur(DOSSIER_MP, "127.0.0.1", 0)
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.addCleanup(self.serveur.server_close)
        self.addCleanup(self.serveur.shutdown)

    def test_les_trois_fichiers_de_referencement(self):
        for chemin, type_ in (("/robots.txt", "text/plain"), ("/sitemap.xml", "xml"), ("/og.png", "image/png")):
            with contextlib.redirect_stderr(io.StringIO()):
                c = http.client.HTTPConnection("127.0.0.1", self.serveur.server_address[1], timeout=5)
                c.request("GET", chemin)
                r = c.getresponse()
                corps = r.read()
                c.close()
            self.assertEqual((r.status, corps), (200, (DOSSIER_MP / chemin[1:]).read_bytes()), chemin)
            self.assertIn(type_, r.getheader("Content-Type"), chemin)


class TestOutils(unittest.TestCase):
    def test_image_dessinee_dans_un_fichier_choisi(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        mp = {"matieres": {"Copper": {"pays": {"Chile": {"production": 5300}, "India": {"production": 23}}}}}
        (d / "mp.json").write_text(json.dumps(mp), encoding="utf-8")
        r = subprocess.run([sys.executable, str(DOSSIER_MP.parent / "outils" / "creer_image_partage.py"), str(d / "mp.json"),
                            "Copper", str(d / "essai.png")], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(struct.unpack(">II", (d / "essai.png").read_bytes()[16:24]), (1200, 630))

    def test_statistiques_depuis_le_presse_papiers(self):
        r = subprocess.run([sys.executable, str(DOSSIER_MP.parent / "outils" / "statistiques.py")], capture_output=True,
                           input="[page-vue] 2026-12-13T10:00:00Z page=carte type=navigateur\n", text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("2026-12-13  carte", r.stdout)

    def test_le_fichier_des_totaux_ne_bloque_pas_la_publication(self):
        ignores = (DOSSIER_MP.parent / ".gitignore").read_text(encoding="utf-8").split()
        self.assertIn("statistiques.csv", ignores)


class TestStatistiques(unittest.TestCase):
    JOURNAUX = ("13/Dec 10:00 [page-vue] 2026-12-13T10:00:00Z page=carte type=navigateur\n"
                "[page-vue] 2026-12-13T11:00:00Z page=carte type=navigateur\n"
                "[page-vue] 2026-12-13T11:00:01Z page=carte type=robot\n"
                "[page-vue] 2026-12-14T09:00:00Z page=tableau type=autre\n[erreur-js] rien\n")

    def test_comptes_connus(self):
        comptes = statistiques.compter(self.JOURNAUX)
        self.assertEqual(dict(comptes), {("2026-12-13", "carte", "navigateur"): 2, ("2026-12-13", "carte", "robot"): 1,
                                         ("2026-12-14", "tableau", "autre"): 1})
        self.assertIn("total", statistiques.tableau(comptes))
        self.assertIn("aucune ligne", statistiques.tableau(statistiques.compter("rien")))

    def test_fichier_garde_sans_doubler(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "j.txt").write_text(self.JOURNAUX, encoding="utf-8")
        cible = d / "s.csv"
        for _ in range(3):
            with contextlib.redirect_stdout(io.StringIO()):
                statistiques.main([str(d / "j.txt"), "--csv", str(cible)])
        self.assertEqual(statistiques.lire_csv(cible), statistiques.compter(self.JOURNAUX))
        (d / "j.txt").write_text("[page-vue] 2026-12-20T09:00:00Z page=carte type=navigateur\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            statistiques.main([str(d / "j.txt"), "--csv", str(cible)])       # les anciens jours, effacés chez Render, restent
        self.assertEqual(sum(statistiques.lire_csv(cible).values()), 5)


if __name__ == "__main__":
    unittest.main()
