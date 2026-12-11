"""Tests de la section 5 : qui peut atteindre la carte (réseau), pare-feu, droits des fichiers.

Les tests réseau sont réels : ils se connectent à l'adresse du réseau local de la machine, comme le ferait un autre poste
qui atteindrait cette interface. Sans adresse réseau (machine hors ligne), ils sont ignorés.
"""
import http.client
import os
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

MP = Path(__file__).resolve().parent.parent
RACINE = MP.parent
sys.path.insert(0, str(MP / "python"))
import serveur as S   # noqa: E402

S.Gestionnaire.log_message = lambda *a, **k: None      # pas de bruit dans la sortie des tests

BASH = shutil.which("bash")
# Écouter sur 0.0.0.0 fait apparaître sous Windows une fenêtre du pare-feu : on ne le fait pas à la main, seulement en CI.
OUVRIR_AU_RESEAU = os.name != "nt" or bool(os.environ.get("CI"))


def adresse_reseau():
    """Adresse IPv4 de l'interface réseau principale (pas la boucle locale), ou None."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))          # aucun paquet n'est envoyé : on lit seulement l'interface choisie
        ip = s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()
    return None if ip.startswith("127.") or ip == "0.0.0.0" else ip


def repond(ip, port):
    try:
        c = http.client.HTTPConnection(ip, port, timeout=3)
        c.request("GET", "/sante")
        ok = c.getresponse().status == 200
        c.close()
        return ok
    except OSError:
        return False


class TestExposition(unittest.TestCase):
    def setUp(self):
        self.ip = adresse_reseau()
        if not self.ip:
            self.skipTest("aucune adresse réseau sur cette machine")
        self.dossier = Path(tempfile.mkdtemp())
        (self.dossier / "carte_mp.html").write_text("<html></html>", encoding="utf-8")
        (self.dossier / "data").mkdir()
        self.serveurs = []

    def tearDown(self):
        for s in self.serveurs:
            s.shutdown()
            s.server_close()
        shutil.rmtree(self.dossier, ignore_errors=True)

    def lancer(self, adresse):
        s = S.creer_serveur(self.dossier, adresse, 0)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.serveurs.append(s)
        return s.server_address[1]

    def test_par_defaut_la_carte_n_est_pas_joignable_depuis_le_reseau(self):
        port = self.lancer("127.0.0.1")
        self.assertTrue(repond("127.0.0.1", port), "la carte doit répondre en local")
        self.assertFalse(repond(self.ip, port), f"la carte répond sur {self.ip}:{port} alors qu'elle écoute en local seulement")

    @unittest.skipUnless(OUVRIR_AU_RESEAU, "ouvre le port au réseau : évité sur un poste Windows hors CI")
    def test_en_ecoutant_sur_toutes_les_adresses_elle_est_joignable_depuis_le_reseau(self):
        port = self.lancer("0.0.0.0")
        self.assertTrue(repond(self.ip, port), f"la carte ne répond pas sur {self.ip}:{port}")

    def test_les_valeurs_par_defaut_du_projet_n_ouvrent_pas_le_reseau(self):
        compose = (RACINE / "compose.yaml").read_text(encoding="utf-8")
        self.assertIn("${HOTE:-127.0.0.1}", compose)
        env = (RACINE / ".env.example").read_text(encoding="utf-8")
        self.assertNotRegex(env, r"(?m)^(HOTE|ADRESSE)=0\.0\.0\.0")     # l'ouverture au réseau est un choix explicite


@unittest.skipIf(BASH is None, "bash absent")
class TestPareFeu(unittest.TestCase):
    def lancer(self, *args, path=None):
        env = {**os.environ}
        if path:
            env["PATH"] = path + os.pathsep + env["PATH"]
        return subprocess.run([BASH, str(MP / "pare_feu.sh"), *args], capture_output=True, text=True, env=env,
                              encoding="utf-8", errors="replace", timeout=30)

    def test_simulation_par_defaut_ne_modifie_rien(self):
        # un faux « ufw » enregistre ses appels : la simulation ne doit pas l'appeler
        dossier = Path(tempfile.mkdtemp())
        journal = dossier / "appels.txt"
        faux = dossier / "ufw"
        faux.write_text(f'#!/bin/sh\necho "$@" >> "{journal.as_posix()}"\n', encoding="utf-8", newline="\n")
        faux.chmod(faux.stat().st_mode | stat.S_IEXEC)
        try:
            r = self.lancer("--reseau", "192.168.1.0/24", path=str(dossier))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("simulation", r.stdout)
            self.assertFalse(journal.exists(), "la simulation a appelé ufw")
        finally:
            shutil.rmtree(dossier, ignore_errors=True)

    def test_ssh_est_autorise_avant_l_activation(self):
        out = self.lancer("--reseau", "192.168.1.0/24").stdout
        self.assertLess(out.index("ufw allow 22/tcp"), out.index("ufw --force enable"))

    def test_refus_par_defaut_et_ouverture_limitee_au_reseau(self):
        out = self.lancer("--reseau", "10.0.0.0/8", "--port", "8011").stdout
        self.assertIn("ufw default deny incoming", out)
        self.assertIn("ufw allow from 10.0.0.0/8 to any port 8011 proto tcp", out)
        self.assertNotIn("ufw allow 8011", out)                       # jamais ouvert à tout le monde

    def test_entrees_invalides_refusees(self):
        for args in (["--reseau"], [], ["--reseau", "0.0.0.0/0"], ["--reseau", "10.0.0.0/0"], ["--reseau", "10.0.0.0/7"], ["--reseau", "999.1.1.1/24"], ["--reseau", "10.0.0.0/33"],
                     ["--reseau", "1.1.1.1/24; rm -rf /"], ["--reseau", "$(id)/8"], ["--reseau", "10.0.0.0/8", "--port", "99999"],
                     ["--reseau", "10.0.0.0/8", "--port", "80;ls"], ["--reseau", "10.0.0.0/8", "--appliquer", "--retirer"],
                     ["--inconnue"]):
            r = self.lancer(*args)
            self.assertEqual(r.returncode, 2, f"{args} : code {r.returncode}")

    def test_appliquer_exige_ufw_et_les_droits_administrateur(self):
        r = self.lancer("--reseau", "10.0.0.0/8", "--appliquer")
        self.assertEqual(r.returncode, 1)
        self.assertRegex(r.stderr, r"ufw n'est pas installé|droits administrateur")

    def test_retirer_agit_vraiment_donc_exige_ufw_et_les_droits(self):
        r = self.lancer("--reseau", "10.0.0.0/8", "--retirer")          # pas de simulation pour --retirer
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("simulation", r.stdout)


@unittest.skipIf(BASH is None, "bash absent")
class TestDroitsEtAnnonces(unittest.TestCase):
    def setUp(self):
        self.run_dir = tempfile.mkdtemp()
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        self.port = s.getsockname()[1]
        s.close()

    def tearDown(self):
        self.deploy("stop", "--local")      # sans --local, un déploiement Docker en cours serait arrêté et supprimé
        shutil.rmtree(self.run_dir, ignore_errors=True)

    def deploy(self, *args, **env):
        e = {**os.environ, "PORT_MP": str(self.port), "DEPLOY_RUN": self.run_dir, **env}
        return subprocess.run([BASH, str(RACINE / "deploy.sh"), *args], capture_output=True, text=True, env=e,
                              cwd=str(RACINE), timeout=90, encoding="utf-8", errors="replace")

    @unittest.skipIf(os.name == "nt", "pas de droits Unix sous Windows")
    def test_avertit_si_env_est_lisible_par_tous(self):
        env = Path(self.run_dir) / "env_test"
        env.write_text("PORT_MP=1\n", encoding="utf-8")
        env.chmod(0o644)
        r = self.deploy("--local", "--sans-donnees", DEPLOY_ENV=str(env))
        self.assertIn("lisible par tous", r.stderr)
        self.assertIn("chmod 600", r.stderr)

    @unittest.skipIf(os.name == "nt", "pas de droits Unix sous Windows")
    def test_silencieux_si_env_est_prive(self):
        env = Path(self.run_dir) / "env_test"
        env.write_text("PORT_MP=1\n", encoding="utf-8")
        env.chmod(0o600)
        r = self.deploy("--local", "--sans-donnees", DEPLOY_ENV=str(env))
        self.assertNotIn("lisible par tous", r.stderr)

    @unittest.skipIf(os.name == "nt", "pas de droits Unix sous Windows")
    def test_dossier_d_execution_prive(self):
        self.deploy("--local", "--sans-donnees")
        self.assertEqual(stat.S_IMODE(os.stat(self.run_dir).st_mode), 0o700)

    def test_annonce_locale_par_defaut(self):
        r = self.deploy("--local", "--sans-donnees", HOTE="127.0.0.1", ADRESSE="127.0.0.1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("cet ordinateur seulement", r.stdout)

    @unittest.skipUnless(OUVRIR_AU_RESEAU, "ouvre le port au réseau : évité sur un poste Windows hors CI")
    def test_annonce_et_adresse_quand_on_ouvre_au_reseau(self):
        r = self.deploy("--local", "--sans-donnees", ADRESSE="0.0.0.0", HOTE="0.0.0.0")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("visible depuis le réseau", r.stderr)
        self.assertIn("pare_feu.sh", r.stderr)


class TestScriptPareFeu(unittest.TestCase):
    def test_fins_de_ligne_et_syntaxe(self):
        brut = (MP / "pare_feu.sh").read_bytes()
        self.assertTrue(brut.startswith(b"#!/usr/bin/env bash"))
        self.assertNotIn(b"\r", brut)
        if BASH:
            self.assertEqual(subprocess.run([BASH, "-n", str(MP / "pare_feu.sh")], capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
