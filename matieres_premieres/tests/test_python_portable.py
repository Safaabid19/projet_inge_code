"""Tests du Python portable (outils/outils.sh) : machine reconnue, fichier d'empreintes, téléchargement vérifié, installation atomique.

Aucun accès au réseau : un faux paquet .tar.gz (un script qui se comporte comme Python) est servi par une adresse file://.
"""
import csv
import hashlib
import io
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent.parent
OUTILS = RACINE / "outils" / "outils.sh"
CSV = RACINE / "outils" / "python_portable.csv"
BASH, CURL, TAR = shutil.which("bash"), shutil.which("curl"), shutil.which("tar")

FAUX_PYTHON = "#!/bin/sh\n# faux Python : répond à « -c … » sans erreur\nexit 0\n"
PYTHON_EN_PANNE = "#!/bin/sh\nexit 1\n"


def sortie(r):
    """Sortie complète d'un script, jointe aux messages d'échec (sans elle, la CI n'affiche que « 4 != 0 »)."""
    return f"\n--- sortie ---\n{r.stdout}\n--- erreurs ---\n{r.stderr}"


def faux_paquet(chemin, contenu=FAUX_PYTHON, nom="python/bin/python3"):
    """Archive au format « install_only » : un dossier python/ avec l'exécutable."""
    with tarfile.open(chemin, "w:gz") as t:
        donnees = contenu.encode("utf-8")
        info = tarfile.TarInfo(nom)
        info.size, info.mode = len(donnees), 0o755
        t.addfile(info, io.BytesIO(donnees))
    return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()


@unittest.skipIf(BASH is None or CURL is None or TAR is None, "bash, curl ou tar absent")
class TestPythonPortable(unittest.TestCase):
    def setUp(self):
        self.dossier = Path(tempfile.mkdtemp())
        self.cible = self.dossier / "projet" / ".python"
        self.cible.parent.mkdir()
        self.archive = self.dossier / "paquet.tar.gz"
        self.csv = self.dossier / "python_portable.csv"
        self.ecrire_csv(faux_paquet(self.archive))

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def ecrire_csv(self, empreinte, adresse=None, version="3.11.18+test"):
        adresse = adresse or self.archive.as_uri()
        self.csv.write_text("systeme,processeur,version,taille_octets,sha256,adresse\n"
                            f"linux,x86_64,{version},2000000,{empreinte},{adresse}\n", encoding="utf-8")

    def bash(self, commande, systeme="Linux", processeur="x86_64", **env):
        e = {**os.environ, "PYTHON_PORTABLE_DIR": str(self.cible), "PYTHON_PORTABLE_CSV": str(self.csv),
             "PYTHON_PORTABLE_PROTO": "=https,file", "PP_UNAME_S": systeme, "PP_UNAME_M": processeur, **env}
        return subprocess.run([BASH, "-c", f'. "{OUTILS.as_posix()}"; {commande}'], capture_output=True, text=True,
                              env=e, timeout=60, encoding="utf-8", errors="replace")

    def installer(self, **env):
        return self.bash("installer_python_portable", **env)

    # --------------------------------------------------------------------------------------- machine reconnue
    def test_plateformes_reconnues(self):
        for systeme, processeur, attendu in [("Darwin", "arm64", "macos,aarch64"), ("Darwin", "x86_64", "macos,x86_64"),
                                             ("Linux", "aarch64", "linux,aarch64"), ("Linux", "x86_64", "linux,x86_64"),
                                             ("MINGW64_NT-10.0-19045", "x86_64", "windows,x86_64"),
                                             ("MSYS_NT-10.0", "x86_64", "windows,x86_64")]:
            r = self.bash("plateforme_python", systeme, processeur)
            self.assertEqual(r.stdout.strip(), attendu, (systeme, processeur))

    def test_plateforme_inconnue_refusee(self):
        for systeme, processeur in [("SunOS", "x86_64"), ("Linux", "riscv64")]:
            self.assertNotEqual(self.bash("plateforme_python", systeme, processeur).returncode, 0)
        r = self.installer(PP_UNAME_S="FreeBSD")
        self.assertEqual(r.returncode, 1, sortie(r))
        self.assertIn("non pris en charge", r.stderr)
        self.assertFalse(self.cible.exists())

    # --------------------------------------------------------------------------------------- fichier d'empreintes
    def test_fichier_d_empreintes_du_depot(self):
        with CSV.open(encoding="utf-8", newline="") as f:
            lignes = list(csv.DictReader(f))
        self.assertEqual({(l["systeme"], l["processeur"]) for l in lignes},
                         {("macos", "aarch64"), ("macos", "x86_64"), ("linux", "aarch64"), ("linux", "x86_64"),
                          ("windows", "x86_64")})
        self.assertEqual(len(lignes), 5)                                      # une seule ligne par machine
        triplets = {("macos", "aarch64"): "aarch64-apple-darwin", ("macos", "x86_64"): "x86_64-apple-darwin",
                    ("linux", "aarch64"): "aarch64-unknown-linux-gnu", ("linux", "x86_64"): "x86_64-unknown-linux-gnu",
                    ("windows", "x86_64"): "x86_64-pc-windows-msvc"}
        self.assertEqual(len({l["version"] for l in lignes}), 1)            # même version partout
        for l in lignes:
            self.assertRegex(l["version"], r"^3\.11\.\d+\+\d{8}$")          # Python 3.11, comme le Dockerfile et la CI
            self.assertRegex(l["sha256"], r"^[0-9a-f]{64}$")
            self.assertTrue(l["adresse"].startswith("https://github.com/astral-sh/python-build-standalone/releases/download/"))
            nom = l["adresse"].rsplit("/", 1)[1].replace("%2B", "+")
            self.assertEqual(nom, f"cpython-{l['version']}-{triplets[(l['systeme'], l['processeur'])]}-install_only.tar.gz")
            self.assertGreater(int(l["taille_octets"]), 10_000_000)

    # --------------------------------------------------------------------------------------- installation
    def test_bonne_empreinte_installe_et_trouver_python_le_prefere(self):
        r = self.installer()
        self.assertEqual(r.returncode, 0, sortie(r))
        self.assertEqual((self.cible / "VERSION").read_text(encoding="utf-8").strip(), "3.11.18+test")
        self.assertFalse(Path(str(self.cible) + ".tmp").exists())          # rien ne traîne
        self.assertFalse(Path(str(self.cible) + ".tar.gz.part").exists())
        r = self.bash("trouver_python")
        # Comparaison indépendante de « / » ou « \\ » : sous Windows, le chemin renvoyé mélange les deux
        self.assertTrue(r.stdout.strip().replace("\\", "/").endswith("/.python/python/bin/python3"), sortie(r))

    def test_empreinte_d_un_fichier_au_nom_avec_barre_oblique_inverse(self):
        # Régression (CI Windows, 11/12/2026) : sha256sum préfixait l'empreinte d'un « \ » pour un chemin contenant « \ »
        dossier = self.dossier / "a\\b" if os.name != "nt" else self.dossier / "a" / "b"
        dossier.mkdir(parents=True)
        fichier = dossier / "f.bin"
        fichier.write_bytes(b"carte des matieres premieres")
        chemin = str(fichier) if os.name == "nt" else fichier.as_posix()
        r = self.bash(f'empreinte_sha256 "{chemin}"')
        self.assertEqual(r.stdout.strip(), hashlib.sha256(b"carte des matieres premieres").hexdigest())

    def test_mauvaise_empreinte_refusee_sans_rien_extraire(self):
        self.ecrire_csv("0" * 64)
        r = self.installer()
        self.assertEqual(r.returncode, 4, sortie(r))
        self.assertIn("empreinte", r.stderr)
        self.assertFalse(self.cible.exists())
        self.assertFalse(Path(str(self.cible) + ".tmp").exists())
        self.assertFalse(Path(str(self.cible) + ".tar.gz.part").exists())

    def test_telechargement_impossible(self):
        self.ecrire_csv("0" * 64, adresse=(self.dossier / "absent.tar.gz").as_uri())
        r = self.installer()
        self.assertEqual(r.returncode, 4, sortie(r))
        self.assertIn("téléchargement impossible", r.stderr)
        self.assertFalse(self.cible.exists())

    def test_seul_https_par_defaut(self):
        r = self.installer(PYTHON_PORTABLE_PROTO="=https")                  # comme en usage réel : file:// interdit
        self.assertEqual(r.returncode, 4, sortie(r))
        self.assertFalse(self.cible.exists())

    def test_archive_sans_python_qui_fonctionne(self):
        self.ecrire_csv(faux_paquet(self.archive, PYTHON_EN_PANNE))
        r = self.installer()
        self.assertEqual(r.returncode, 4, sortie(r))
        self.assertFalse(self.cible.exists())
        self.assertFalse(Path(str(self.cible) + ".tmp").exists())

    def test_installation_interrompue_reprise_proprement(self):
        reste = Path(str(self.cible) + ".tmp") / "python" / "bin"
        reste.mkdir(parents=True)                                           # extraction coupée la fois précédente
        (reste / "python3").write_text("abîmé", encoding="utf-8")
        r = self.installer()
        self.assertEqual(r.returncode, 0, sortie(r))
        self.assertFalse(Path(str(self.cible) + ".tmp").exists())
        r = self.bash("python_portable")
        self.assertEqual(r.returncode, 0, sortie(r))

    def test_un_dossier_qui_n_est_pas_python_portable_n_est_jamais_supprime(self):
        autre = self.dossier / "mes_documents"                         # ni « .python » ni fichier VERSION
        autre.mkdir()
        (autre / "important.txt").write_text("à garder", encoding="utf-8")
        r = self.installer(PYTHON_PORTABLE_DIR=str(autre))
        self.assertEqual(r.returncode, 4, sortie(r))
        self.assertTrue((autre / "important.txt").exists())

    def test_autre_version_installee_n_est_pas_utilisee(self):
        r = self.installer()
        self.assertEqual(r.returncode, 0, sortie(r))
        (self.cible / "VERSION").write_text("3.11.1+ancienne\n", encoding="utf-8")   # le CSV a changé de version depuis
        r = self.bash("python_portable")
        self.assertNotEqual(r.returncode, 0, sortie(r))

    # --------------------------------------------------------------------------------------- faux python3 (macOS)
    def test_faux_python_refuse(self):
        faux = self.dossier / "faux"
        faux.mkdir()
        for nom in ("python3", "python"):
            (faux / nom).write_text(PYTHON_EN_PANNE, encoding="utf-8")
            (faux / nom).chmod(0o755)
        chemin = f"{faux.as_posix()}{os.pathsep}{os.environ.get('PATH', '')}"
        r = self.bash("trouver_python", PATH=chemin)
        self.assertNotEqual(r.returncode, 0, sortie(r))
        self.assertIn("introuvable", r.stderr)


def port_libre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


@unittest.skipIf(BASH is None or CURL is None or TAR is None, "bash, curl ou tar absent")
class TestDeploySansPython(unittest.TestCase):
    """deploy.sh sur une machine « sans Python » : de faux python3 et python qui échouent sont placés en tête du PATH.
    Le « Python portable » installé est un petit script qui relance le Python des tests : la carte démarre vraiment."""

    def setUp(self):
        self.dossier = Path(tempfile.mkdtemp())
        self.cible = self.dossier / ".python"
        faux = self.dossier / "faux"
        faux.mkdir()
        for nom in ("python3", "python"):
            (faux / nom).write_text(PYTHON_EN_PANNE, encoding="utf-8")
            (faux / nom).chmod(0o755)
        self.path = f"{faux.as_posix()}{os.pathsep}{os.environ.get('PATH', '')}"
        archive = self.dossier / "paquet.tar.gz"
        relais = f'#!/bin/sh\nexec "{Path(sys.executable).as_posix()}" "$@"\n'
        empreinte = faux_paquet(archive, relais)
        self.csv = self.dossier / "python_portable.csv"
        self.csv.write_text("systeme,processeur,version,taille_octets,sha256,adresse\n"
                            f"linux,x86_64,3.11.18+test,27000000,{empreinte},{archive.as_uri()}\n", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def deploy(self, *args, **env):
        e = {**os.environ, "PATH": self.path, "PORT_MP": str(port_libre()), "DEPLOY_RUN": str(self.dossier / "run"),
             "PYTHON_PORTABLE_DIR": str(self.cible), "PYTHON_PORTABLE_CSV": str(self.csv),
             "PYTHON_PORTABLE_PROTO": "=https,file", "PP_UNAME_S": "Linux", "PP_UNAME_M": "x86_64", **env}
        return subprocess.run([BASH, str(RACINE / "deploy.sh"), *args], capture_output=True, text=True, env=e,
                              stdin=subprocess.DEVNULL, timeout=120, encoding="utf-8", errors="replace")

    def test_sans_terminal_ni_option_rien_n_est_telecharge(self):
        r = self.deploy("--local", "--sans-donnees")
        self.assertEqual(r.returncode, 1, sortie(r))
        self.assertIn("--installer-python", r.stderr)
        self.assertIn("python.org", r.stderr)                          # comment l'installer soi-même
        self.assertFalse(self.cible.exists())

    def test_la_question_posee_dans_un_terminal(self):
        # Vraie question lue dans un terminal : « script » (macOS, Linux) donne un pseudo-terminal à deploy.sh
        script = shutil.which("script")
        if script is None or sys.platform.startswith(("win", "cygwin", "msys")):
            self.skipTest("commande « script » absente ou système sans pseudo-terminal")
        e = {**os.environ, "PATH": self.path, "PORT_MP": str(port_libre()), "DEPLOY_RUN": str(self.dossier / "run"),
             "PYTHON_PORTABLE_DIR": str(self.cible), "PYTHON_PORTABLE_CSV": str(self.csv), "PP_UNAME_S": "Linux", "PP_UNAME_M": "x86_64"}
        commande = [script, "-q", "/dev/null", BASH, str(RACINE / "deploy.sh"), "--local", "--sans-donnees"]
        if sys.platform.startswith("linux"):
            commande = [script, "-q", "-c", f'{BASH} {RACINE / "deploy.sh"} --local --sans-donnees', "/dev/null"]
        r = subprocess.run(commande, input="non\n", capture_output=True, text=True, env=e, timeout=60, encoding="utf-8", errors="replace")
        self.assertIn("autorisez-vous le téléchargement de Python ? (oui/non)", r.stdout, sortie(r))
        self.assertIn("Python n'est pas installé", r.stdout + r.stderr, sortie(r))
        self.assertFalse(self.cible.exists())

    def test_reponse_oui_avec_espace_ou_majuscule_et_reponse_incomprise(self):
        for reponse in ("oui ", " Oui.", "OUI"):
            r = self.deploy("--local", "--sans-donnees", "--smoke", DEPLOY_REPONSE=reponse)
            self.assertEqual(r.returncode, 0, f"{reponse!r}" + sortie(r))
            shutil.rmtree(self.cible, ignore_errors=True)
        r = self.deploy("--local", "--sans-donnees", DEPLOY_REPONSE="peut-etre")
        self.assertEqual(r.returncode, 1, sortie(r))
        self.assertIn("réponse non comprise", r.stderr)
        self.assertFalse(self.cible.exists())

    def test_reponse_non(self):
        r = self.deploy("--local", "--sans-donnees", DEPLOY_REPONSE="n")
        self.assertEqual(r.returncode, 1, sortie(r))
        self.assertIn("Python n'est pas installé", r.stderr)
        self.assertFalse(self.cible.exists())

    def test_reponse_oui_installe_puis_la_carte_demarre(self):
        r = self.deploy("--local", "--sans-donnees", "--smoke", DEPLOY_REPONSE="oui")
        self.assertEqual(r.returncode, 0, sortie(r))
        self.assertIn("Python portable utilisé", r.stdout)
        self.assertIn("test de déploiement : RÉUSSI", r.stdout)
        self.assertTrue((self.cible / "VERSION").exists())

    def test_option_installer_python_puis_deuxieme_lancement_sans_question(self):
        r = self.deploy("--local", "--sans-donnees", "--smoke", "--installer-python")
        self.assertEqual(r.returncode, 0, sortie(r))
        self.assertTrue((self.cible / "VERSION").exists())
        r = self.deploy("--local", "--sans-donnees", "--smoke")     # pas de terminal, pas d'option : le Python portable suffit
        self.assertEqual(r.returncode, 0, sortie(r))
        self.assertNotIn("Téléchargement de Python", r.stderr)

    def test_mauvaise_empreinte_code_4(self):
        lignes = self.csv.read_text(encoding="utf-8").splitlines()
        champs = lignes[1].split(",")
        champs[4] = "0" * 64
        self.csv.write_text(lignes[0] + "\n" + ",".join(champs) + "\n", encoding="utf-8")
        r = self.deploy("--local", "--sans-donnees", "--installer-python")
        self.assertEqual(r.returncode, 4, sortie(r))
        self.assertFalse(self.cible.exists())

    def test_status_et_stop_ne_posent_pas_la_question(self):
        for commande in ("status", "stop"):
            r = self.deploy(commande, "--local")
            self.assertEqual(r.returncode, 0, sortie(r))
            self.assertNotIn("(oui/non)", r.stderr)
        self.assertFalse(self.cible.exists())

    def test_lancer_mp_renvoie_vers_deploy(self):
        e = {**os.environ, "PATH": self.path, "PYTHON_PORTABLE_DIR": str(self.cible), "PYTHON_PORTABLE_CSV": str(self.csv)}
        r = subprocess.run([BASH, str(RACINE / "matieres_premieres" / "lancer_mp.sh")], capture_output=True, text=True,
                           env=e, stdin=subprocess.DEVNULL, timeout=60, encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, 1, sortie(r))
        self.assertIn("bash deploy.sh", r.stderr)


class TestIntegrationContinue(unittest.TestCase):
    def test_job_ci_sans_python_sur_les_trois_systemes(self):
        flux = (RACINE / ".github" / "workflows" / "carte-matieres-premieres.yml").read_text(encoding="utf-8")
        job = flux[flux.index("  sans-python:"):]
        self.assertIn("os: [ubuntu-latest, macos-latest, windows-latest]", job)
        self.assertIn('echo "$faux" >> "$GITHUB_PATH"', job)                       # faux Python en tête du PATH
        self.assertIn("bash deploy.sh --local --installer-python --smoke --sans-donnees", job)
        self.assertIn("ubuntu:24.04", job)                                          # vraie machine sans Python
        self.assertIn("continue-on-error: true", job)                               # téléchargement réel


class TestFichiersIgnores(unittest.TestCase):
    def test_python_portable_hors_de_git_et_de_l_image(self):
        for fichier in (".gitignore", ".dockerignore"):
            contenu = (RACINE / fichier).read_text(encoding="utf-8")
            self.assertRegex(contenu, r"(?m)^\.python/?$", fichier)


if __name__ == "__main__":
    unittest.main()
