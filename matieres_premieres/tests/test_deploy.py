"""Tests de deploy.sh : vrais lancements en mode local, sans téléchargement et sans Docker.

Chaque test utilise un port libre et un dossier d'exécution temporaire (DEPLOY_RUN) : il ne touche pas à un déploiement
éventuellement démarré par l'utilisateur.
"""
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent.parent
BASH = shutil.which("bash")


def port_libre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def port_repond(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return True
    except OSError:
        return False


@unittest.skipIf(BASH is None, "bash absent")
class TestDeploy(unittest.TestCase):
    def setUp(self):
        self.run_dir = tempfile.mkdtemp()
        self.port = port_libre()

    def tearDown(self):
        self.deploy("stop", "--local")      # sans --local, un déploiement Docker en cours serait arrêté et supprimé
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def deploy(self, *args, **env):
        e = {**os.environ, "PORT_MP": str(self.port), "DEPLOY_RUN": self.run_dir, **env}
        return subprocess.run([BASH, str(RACINE / "deploy.sh"), *args], capture_output=True, text=True, env=e,
                              cwd=str(RACINE), timeout=90, encoding="utf-8", errors="replace")

    def test_aide(self):
        r = self.deploy("--aide")
        self.assertEqual(r.returncode, 0)
        self.assertIn("./deploy.sh stop", r.stdout)

    def test_option_inconnue(self):
        r = self.deploy("--nimporte")
        self.assertEqual(r.returncode, 2)
        self.assertIn("option inconnue", r.stderr)

    def test_adresse_d_ecoute_precise(self):
        """Une adresse précise ne répond que sur elle-même : le contrôle de démarrage doit la viser, pas 127.0.0.1."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("192.0.2.1", 9))               # aucun paquet envoyé : donne seulement l'adresse de cette machine
                adresse = s.getsockname()[0]
        except OSError:
            self.skipTest("aucune adresse réseau sur cette machine")
        r = self.deploy("--local", "--smoke", "--sans-donnees", HOTE=adresse, ADRESSE="")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(f"carte démarrée : http://{adresse}:{self.port}/", r.stdout)
        self.assertIn("RÉUSSI", r.stdout)

    def test_port_invalide(self):
        r = self.deploy("--local", "--sans-donnees", PORT_MP="abc")
        self.assertEqual(r.returncode, 2)

    def test_docker_force_sans_docker_donne_une_erreur_claire(self):
        if shutil.which("docker"):
            self.skipTest("Docker présent : ce cas ne peut pas être testé ici")
        r = self.deploy("--docker", "--sans-donnees")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Docker n'est pas disponible", r.stderr)

    @unittest.skipIf(os.name == "nt", "faux « docker » en script Bash")
    def test_docker_echec_au_demarrage_retire_seulement_un_conteneur_jamais_demarre(self):
        faux = Path(self.run_dir) / "bin"
        faux.mkdir()
        journal = Path(self.run_dir) / "appels"
        (faux / "docker").write_text('#!/bin/sh\necho "$*" >> "$JOURNAL"\ncase "$*" in\n'
                                     '  "compose up"*) exit 1 ;;\n  *"--status created"*) echo "$CREE" ;;\nesac\n')
        (faux / "docker").chmod(0o755)
        for cree, retrait in (("abc123", True), ("", False)):
            journal.write_text("")
            r = self.deploy("--docker", "--sans-donnees", CREE=cree, JOURNAL=str(journal),
                            PATH=f"{faux}{os.pathsep}{os.environ['PATH']}")
            self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
            self.assertEqual("compose rm -f" in journal.read_text().splitlines(), retrait)

    def test_url_refusee(self):
        for args in (("--smoke", "--url", "http://example.org"), ("--smoke", "--url", "http://127.0.0.1@example.org"),
                     ("--smoke", "--url", "http://localhost.example.org"), ("--smoke", "--url", "https://hote/chemin"),
                     ("--smoke", "--url", "ftp://hote"), ("--smoke", "--url"), ("--smoke", "--url="),
                     ("--url", "https://example.org"), ("stop", "--smoke", "--url", "https://example.org")):
            self.assertEqual(self.deploy(*args).returncode, 2, args)

    def test_attente_pret_invalide(self):
        r = self.deploy("--smoke", "--url", "https://example.org", ATTENTE_PRET="abc")
        self.assertEqual(r.returncode, 2)
        self.assertIn("ATTENTE_PRET", r.stderr)

    def test_aide_decrit_url(self):
        self.assertIn("--smoke --url URL", self.deploy("--aide").stdout)

    def test_url_injoignable_donne_une_erreur_claire(self):
        r = self.deploy("--smoke", "--url", f"http://127.0.0.1:{port_libre()}", ATTENTE_PRET="1")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("serveur injoignable", r.stderr)

    def serveur_de_test(self, donnees):
        """Vrai serveur.py sur un dossier temporaire (pages factices), avec ou sans données."""
        d = Path(tempfile.mkdtemp())
        fichiers = ["carte_mp.html", "carte_mp.css", "carte_mp.js", "dashboard_mp.html", "dashboard_mp.js",
                    "vendor/leaflet/leaflet.js", "favicon.svg", "data/change.json"]
        if donnees:
            fichiers += ["data/mp.json", "data/brut/pays.geojson"]
        for nom in fichiers:
            (d / nom).parent.mkdir(parents=True, exist_ok=True)
            (d / nom).write_text('{"matieres":{"Copper":{}},"disponible":true,"annuel":{}}', encoding="utf-8")
        port = port_libre()
        p = subprocess.Popen([sys.executable, str(RACINE / "matieres_premieres" / "python" / "serveur.py"),
                              "--port", str(port), "--dossier", str(d)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env={**os.environ, "API_CHANGE": "0"})
        self.addCleanup(shutil.rmtree, d, True)
        self.addCleanup(p.wait, 10)
        self.addCleanup(p.terminate)
        for _ in range(100):
            if port_repond(port):
                return port
            time.sleep(0.1)
        self.fail("serveur de test non démarré")

    def test_smoke_distant_reussit_sans_rien_demarrer_ni_arreter(self):
        port = self.serveur_de_test(donnees=True)
        r = self.deploy("--smoke", "--url", f"http://127.0.0.1:{port}/", ATTENTE_PRET="20")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("application prête", r.stdout)
        self.assertIn("RÉUSSI", r.stdout)
        self.assertNotIn("démarrage du serveur", r.stdout)
        self.assertTrue(port_repond(port), "le serveur distant ne doit pas être arrêté")

    def test_smoke_distant_donnees_non_pretes(self):
        port = self.serveur_de_test(donnees=False)
        r = self.deploy("--smoke", "--url", f"http://127.0.0.1:{port}", ATTENTE_PRET="2")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("données non prêtes après 2 s : /pret -> 503 mp.json absent ou vide", r.stderr)

    def test_test_de_deploiement_local_reussit_et_libere_le_port(self):
        r = self.deploy("--local", "--smoke", "--sans-donnees")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("serveur joignable (/sante 200)", r.stdout)     # --smoke attend /pret avant de contrôler
        self.assertIn("RÉUSSI", r.stdout)
        self.assertFalse(port_repond(self.port), "le serveur tourne encore après le test de déploiement")

    def test_demarrer_statut_redemarrer_arreter(self):
        r = self.deploy("--local", "--sans-donnees")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(port_repond(self.port))
        self.assertIn("en marche", self.deploy("status", "--local").stdout)
        self.assertIn("déjà démarrée", self.deploy("--local", "--sans-donnees").stdout)      # pas de second serveur
        r = self.deploy("restart", "--local", "--sans-donnees")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(port_repond(self.port))
        self.assertEqual(self.deploy("stop", "--local").returncode, 0)
        self.assertFalse(port_repond(self.port))
        self.assertIn("arrêté", self.deploy("status", "--local").stdout)

    def test_port_occupe_par_un_autre_programme(self):
        occupant = socket.socket()
        occupant.bind(("127.0.0.1", self.port))
        occupant.listen()
        try:
            r = self.deploy("--local", "--sans-donnees")
        finally:
            occupant.close()
        self.assertEqual(r.returncode, 3)
        self.assertIn("déjà utilisé", r.stderr)

    def test_arreter_sans_rien_en_cours(self):
        r = self.deploy("stop", "--local")
        self.assertEqual(r.returncode, 0)
        self.assertIn("aucun serveur local", r.stdout)


@unittest.skipIf(BASH is None, "bash absent")
class TestEnvExample(unittest.TestCase):
    def test_copie_en_env_et_reglages_decommentes_sans_commentaire_dans_les_valeurs(self):
        # outils.sh prend pour valeur tout ce qui suit le « = » : un commentaire en fin de ligne en ferait partie
        texte = (RACINE / ".env.example").read_text(encoding="utf-8")
        tout_actif = re.sub(r"(?m)^# ?(?=[A-Z_]+=)", "", texte)         # chaque réglage proposé est décommenté
        noms = re.findall(r"(?m)^([A-Z_]+)=", tout_actif)
        self.assertIn("PORT_MP", noms)
        environnement = {k: v for k, v in os.environ.items() if k not in noms}      # le terminal l'emporterait sur .env
        script = '. "$1/outils/outils.sh"; charger_env "$2"; shift 2; for n in "$@"; do printf "%s=%s\\n" "$n" "${!n}"; done'
        with tempfile.TemporaryDirectory() as dossier:
            (Path(dossier) / ".env").write_bytes(tout_actif.encode("utf-8"))
            r = subprocess.run([BASH, "-c", script, "bash", RACINE.as_posix(), Path(dossier).as_posix(), *noms],
                               capture_output=True, text=True, env=environnement, timeout=30,
                               encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, 0, r.stderr)
        valeurs = dict(ligne.split("=", 1) for ligne in r.stdout.splitlines())
        fautives = {n: v for n, v in valeurs.items() if "#" in v or v != v.strip()}
        self.assertEqual(fautives, {})
        self.assertEqual((valeurs["PORT_MP"], valeurs["API_CHANGE"]), ("8001", "1"))


class TestScripts(unittest.TestCase):
    def scripts(self):
        return [RACINE / "deploy.sh", RACINE / "outils" / "outils.sh", RACINE / "docker" / "entrypoint.sh",
                *sorted((RACINE / "matieres_premieres").glob("*.sh"))]

    def test_shebang_et_fins_de_ligne_unix(self):
        for s in self.scripts():
            brut = s.read_bytes()
            self.assertTrue(brut.startswith(b"#!"), f"{s.name} : pas de shebang")
            self.assertNotIn(b"\r", brut, f"{s.name} : fins de ligne Windows")

    @unittest.skipIf(BASH is None, "bash absent")
    def test_syntaxe_bash(self):
        for s in self.scripts():
            r = subprocess.run([BASH, "-n", str(s)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f"{s.name} : {r.stderr}")

    def test_deploy_a_une_gestion_d_erreurs(self):
        d = (RACINE / "deploy.sh").read_text(encoding="utf-8")
        self.assertIn("set -euo pipefail", d)
        for code in ("echec 3", "echec 2", "echec 1", "echec 4"):
            self.assertIn(code, d)

    def test_deploy_ne_contient_aucun_secret_ni_chemin_de_machine(self):
        d = (RACINE / "deploy.sh").read_text(encoding="utf-8")
        for motif in ("C:\\", "/Users/", "/home/", "password", "token="):
            self.assertNotIn(motif, d)


if __name__ == "__main__":
    unittest.main()
