"""Tests du Python portable (outils.sh) : machine reconnue, fichier d'empreintes, téléchargement vérifié, installation atomique.

Aucun accès au réseau : un faux paquet .tar.gz (un script qui se comporte comme Python) est servi par une adresse file://.
"""
import csv
import hashlib
import io
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent.parent
OUTILS = RACINE / "outils.sh"
CSV = RACINE / "python_portable.csv"
BASH, CURL, TAR = shutil.which("bash"), shutil.which("curl"), shutil.which("tar")

FAUX_PYTHON = "#!/bin/sh\n# faux Python : répond à « -c … » sans erreur\nexit 0\n"
PYTHON_EN_PANNE = "#!/bin/sh\nexit 1\n"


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
        self.assertEqual(r.returncode, 1)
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
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.cible / "VERSION").read_text(encoding="utf-8").strip(), "3.11.18+test")
        self.assertFalse(Path(str(self.cible) + ".tmp").exists())          # rien ne traîne
        self.assertFalse(Path(str(self.cible) + ".tar.gz.part").exists())
        r = self.bash("trouver_python")
        self.assertEqual(r.stdout.strip(), (self.cible / "python" / "bin" / "python3").as_posix())

    def test_mauvaise_empreinte_refusee_sans_rien_extraire(self):
        self.ecrire_csv("0" * 64)
        r = self.installer()
        self.assertEqual(r.returncode, 4)
        self.assertIn("empreinte", r.stderr)
        self.assertFalse(self.cible.exists())
        self.assertFalse(Path(str(self.cible) + ".tmp").exists())
        self.assertFalse(Path(str(self.cible) + ".tar.gz.part").exists())

    def test_telechargement_impossible(self):
        self.ecrire_csv("0" * 64, adresse=(self.dossier / "absent.tar.gz").as_uri())
        r = self.installer()
        self.assertEqual(r.returncode, 4)
        self.assertIn("téléchargement impossible", r.stderr)
        self.assertFalse(self.cible.exists())

    def test_seul_https_par_defaut(self):
        r = self.installer(PYTHON_PORTABLE_PROTO="=https")                  # comme en usage réel : file:// interdit
        self.assertEqual(r.returncode, 4)
        self.assertFalse(self.cible.exists())

    def test_archive_sans_python_qui_fonctionne(self):
        self.ecrire_csv(faux_paquet(self.archive, PYTHON_EN_PANNE))
        r = self.installer()
        self.assertEqual(r.returncode, 4)
        self.assertFalse(self.cible.exists())
        self.assertFalse(Path(str(self.cible) + ".tmp").exists())

    def test_installation_interrompue_reprise_proprement(self):
        reste = Path(str(self.cible) + ".tmp") / "python" / "bin"
        reste.mkdir(parents=True)                                           # extraction coupée la fois précédente
        (reste / "python3").write_text("abîmé", encoding="utf-8")
        self.assertEqual(self.installer().returncode, 0)
        self.assertFalse(Path(str(self.cible) + ".tmp").exists())
        self.assertEqual(self.bash("python_portable").returncode, 0)

    def test_autre_version_installee_n_est_pas_utilisee(self):
        self.assertEqual(self.installer().returncode, 0)
        (self.cible / "VERSION").write_text("3.11.1+ancienne\n", encoding="utf-8")   # le CSV a changé de version depuis
        self.assertNotEqual(self.bash("python_portable").returncode, 0)

    # --------------------------------------------------------------------------------------- faux python3 (macOS)
    def test_faux_python_refuse(self):
        faux = self.dossier / "faux"
        faux.mkdir()
        for nom in ("python3", "python"):
            (faux / nom).write_text(PYTHON_EN_PANNE, encoding="utf-8")
            (faux / nom).chmod(0o755)
        chemin = f"{faux.as_posix()}{os.pathsep}{os.environ.get('PATH', '')}"
        r = self.bash("trouver_python", PATH=chemin)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("introuvable", r.stderr)


if __name__ == "__main__":
    unittest.main()
