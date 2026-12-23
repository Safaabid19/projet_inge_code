"""Contrôles statiques de la mise en conteneur (Dockerfile, compose.yaml, entrypoint, .dockerignore).

Ces tests lisent les fichiers : ils NE construisent PAS l'image et ne lancent PAS de conteneur (Docker n'est pas nécessaire
pour les exécuter). Ils attrapent les erreurs courantes : exécution en root, secret copié dans l'image, fichier référencé
qui n'existe pas, fins de ligne Windows dans un script, port incohérent entre les fichiers.
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent.parent


def lire(chemin):
    return (RACINE / chemin).read_bytes().decode("utf-8")


class TestDockerfile(unittest.TestCase):
    def setUp(self):
        self.d = lire("Dockerfile")
        self.lignes = [l.strip() for l in self.d.splitlines() if l.strip() and not l.strip().startswith("#")]

    def test_image_de_base_avec_version(self):
        base = next(l for l in self.lignes if l.startswith("FROM "))
        self.assertRegex(base, r"FROM python:3\.\d+(-slim)?$")          # jamais « latest »

    def test_ne_tourne_pas_en_root(self):
        utilisateurs = [l.split()[1] for l in self.lignes if l.startswith("USER ")]
        self.assertTrue(utilisateurs)
        self.assertNotIn(utilisateurs[-1], ("root", "0"))

    def test_controle_de_sante(self):
        self.assertTrue(any(l.startswith("HEALTHCHECK") for l in self.lignes))
        self.assertIn("/sante", self.d)

    def test_controle_de_sante_vise_le_bon_port(self):
        # On évalue l'adresse telle qu'écrite dans le Dockerfile : sans parenthèses, elle devenait « :None » sans PORT
        adresse = re.search(r"urlopen\((.*), timeout=3\)", self.d).group(1)
        for variables, port in (({}, "8001"), ({"PORT_MP": "8011"}, "8011"), ({"PORT": "10000", "PORT_MP": "8001"}, "10000")):
            faux_os = type("os", (), {"environ": variables})
            self.assertEqual(eval(adresse, {"os": faux_os}), f"http://127.0.0.1:{port}/sante", variables)

    def test_entrypoint_et_port(self):
        self.assertTrue(any(l.startswith("ENTRYPOINT") and "docker/entrypoint.sh" in l for l in self.lignes))
        self.assertTrue(any(l == "EXPOSE 8001" for l in self.lignes))

    def test_les_fichiers_copies_existent(self):
        for l in self.lignes:
            if l.startswith("COPY "):
                sources = [m for m in l.split()[1:-1] if not m.startswith("--")]
                for s in sources:
                    self.assertTrue((RACINE / s).exists(), f"COPY d'un chemin absent : {s}")

    def test_aucun_secret_copie(self):
        for l in self.lignes:
            if l.startswith(("COPY ", "ADD ")):
                self.assertNotRegex(l, r"\.env|secret|\.pem|\.key")

    def test_pas_de_cache_apt_laisse(self):
        if "apt-get install" in self.d:
            self.assertIn("--no-install-recommends", self.d)
            self.assertIn("rm -rf /var/lib/apt/lists", self.d)


class TestCompose(unittest.TestCase):
    def setUp(self):
        self.c = lire("compose.yaml")

    def test_fichier_nomme_comme_la_consigne(self):
        self.assertTrue((RACINE / "compose.yaml").is_file())

    def test_port_publie_vers_8001_sur_la_machine_locale_par_defaut(self):
        self.assertIn('"${HOTE:-127.0.0.1}:${PORT_MP:-8001}:8001"', self.c)

    def test_durcissement(self):
        for exigence in ("read_only: true", "no-new-privileges:true", "cap_drop:", "- ALL", "init: true"):
            self.assertIn(exigence, self.c)

    def test_redemarrage_volume_et_sante(self):
        self.assertIn("restart: unless-stopped", self.c)
        self.assertIn("/app/matieres_premieres/data", self.c)
        self.assertIn("healthcheck:", self.c)

    def test_aucun_secret_en_dur(self):
        for mot in ("password", "token", "api_key", "secret"):
            self.assertNotIn(mot, self.c.lower())

    def test_variables_connues_de_l_application(self):
        env_exemple = lire(".env.example")
        for var in re.findall(r'^\s+([A-Z_]+): "\$\{', self.c, re.M):
            self.assertIn(var, env_exemple, f"{var} n'est pas documentée dans .env.example")


class TestRender(unittest.TestCase):
    def setUp(self):
        self.r = lire("render.yaml")

    def test_service_docker_en_europe_controle_par_sante(self):
        for ligne in ("runtime: docker", "region: frankfurt", "plan: free", "branch: main", "healthCheckPath: /sante",
                      'autoDeployTrigger: "off"'):
            self.assertRegex(self.r, rf"(?m)^\s+{re.escape(ligne)}(\s|$)")

    def test_aucun_secret_ni_port_impose(self):
        sans_commentaires = "\n".join(l.split("#")[0] for l in self.r.splitlines()).lower()
        for mot in ("password", "token", "api_key", "secret", "sync: false", "alerte_url", "key: port"):
            self.assertNotIn(mot, sans_commentaires)

    def test_variables_connues_de_l_application(self):
        env_exemple = lire(".env.example")
        variables = re.findall(r"- key: ([A-Z_]+)", self.r)
        self.assertTrue(variables)
        for var in variables:
            self.assertIn(var, env_exemple)

    def test_controle_distant_lance_a_la_main_seulement(self):
        w = lire(".github/workflows/controle-distant.yml").replace("\r\n", "\n")     # checkout Windows : fins de ligne CRLF
        declencheurs = w.split("\non:\n")[1].split("\npermissions:")[0]
        self.assertIn("workflow_dispatch:", declencheurs)
        for auto in ("push:", "pull_request:", "schedule:"):
            self.assertNotIn(auto, declencheurs)
        self.assertIn('--smoke --url "$URL_CARTE"', w)          # la saisie n'est jamais collée dans le script


class TestEntrypointEtContexte(unittest.TestCase):
    def test_script_en_lf_avec_shebang(self):
        brut = (RACINE / "docker/entrypoint.sh").read_bytes()
        self.assertNotIn(b"\r", brut)
        self.assertTrue(brut.startswith(b"#!/usr/bin/env bash"))

    def test_syntaxe_bash(self):
        bash = shutil.which("bash")        # chemin complet : sous Windows, le nom seul lance le bash de WSL (System32), qui échoue
        if not bash:
            self.skipTest("bash absent")
        r = subprocess.run([bash, "-n", str(RACINE / "docker/entrypoint.sh")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_le_serveur_demarre_avant_les_telechargements(self):
        s = lire("docker/entrypoint.sh")
        self.assertLess(s.index("travail_de_fond &"), s.index("exec python python/serveur.py"))

    def test_les_scripts_appeles_existent(self):
        s = lire("docker/entrypoint.sh")
        for chemin in ("telecharger.sh", "python/preparer.py", "python/api_change.py", "python/serveur.py"):
            self.assertIn(chemin, s)
            self.assertTrue((RACINE / "matieres_premieres" / chemin).is_file(), chemin)

    @unittest.skipIf(os.name == "nt" or not shutil.which("bash"), "faux « python » en script Bash")
    def test_delai_d_actualisation(self):
        cas = [({}, 86400), ({"ACTUALISER_HEURES": "2"}, 7200), ({"ACTUALISER_HEURES": "08"}, 28800), ({"ACTUALISER_HEURES": "0"}, 0),
               ({"ACTUALISER_HEURES": "24", "ACTUALISER_MINUTES": "30"}, 1800),
               ({"ACTUALISER_MINUTES": "30", "ACTUALISER_SECONDES": "90"}, 90),
               ({"ACTUALISER_HEURES": "0.5"}, 86400), ({"ACTUALISER_MINUTES": "abc"}, 86400)]
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "python").write_text("#!/bin/sh\necho serveur lancé\n", encoding="utf-8")
            (Path(d) / "python").chmod(0o755)
            propre = {k: v for k, v in os.environ.items() if not k.startswith("ACTUALISER_")}
            for reglages, attendu in cas:
                r = subprocess.run(["bash", str(RACINE / "docker/entrypoint.sh")], capture_output=True, text=True, timeout=30,
                                   env={**propre, "SANS_DONNEES": "1", "PATH": f"{d}{os.pathsep}{os.environ['PATH']}", **reglages})
                self.assertIn(f"actualisation des données : {attendu} s", r.stdout, (reglages, r.stderr))
                self.assertIn("serveur lancé", r.stdout, reglages)          # un réglage invalide n'empêche pas le démarrage

    def test_compose_transmet_les_reglages_documentes(self):
        c = lire("compose.yaml")
        for nom in ("CHANGE_API_URL", "CHANGE_SECOURS_URL", "ADRESSE_CLIENT", "ACTUALISER_MINUTES"):
            self.assertIn(f"{nom}: \"${{{nom}:-}}\"", c)
            self.assertIn(f"# {nom}=", lire(".env.example"))

    def test_dockerignore_exclut_secrets_donnees_et_autres_projets(self):
        lignes = {l.strip() for l in lire(".dockerignore").splitlines() if l.strip() and not l.startswith("#")}
        for attendu in (".env", ".git", "data", "matieres_premieres/data", "matieres_premieres/tests"):
            self.assertIn(attendu, lignes)

    def test_gitattributes_force_lf_pour_les_scripts_et_conteneur(self):
        ga = lire(".gitattributes")
        for motif in ("*.sh", "Dockerfile", "compose.yaml"):
            self.assertIn(motif, ga)


class TestWorkflow(unittest.TestCase):
    """Le workflow GitHub Actions est la seule façon de tester Docker sans l'installer : il doit couvrir les points non vérifiés."""

    def setUp(self):
        self.w = lire(".github/workflows/carte-matieres-premieres.yml")

    def test_trois_systemes_pour_les_tests(self):
        for os_ in ("ubuntu-latest", "macos-latest", "windows-latest"):
            self.assertIn(os_, self.w)

    def test_points_non_verifies_localement_sont_couverts(self):
        for point in ("docker compose build", "--wait", "id -u", "touch /app/interdit", "ReadonlyRootfs",
                      "docker compose restart", "docker compose stop", "actualisation périodique", "/api/change"):
            self.assertIn(point, self.w, point)

    def test_un_seul_systeme_a_chaque_envoi_les_trois_a_la_main(self):
        self.assertIn("workflow_dispatch' && '[\"ubuntu-latest\",\"macos-latest\",\"windows-latest\"]' || '[\"ubuntu-latest\"]'", self.w)

    def test_publication_seulement_apres_tests_et_docker(self):
        job = self.w[self.w.index("\n  publier:"):]
        for ligne in ("needs: [tests, docker]", "github.ref == 'refs/heads/main'", "github.event_name == 'push'",
                      "RENDER_DEPLOY_HOOK: ${{ secrets.RENDER_DEPLOY_HOOK }}", "publication non tentée", "./deploy.sh --publier"):
            self.assertIn(ligne, job)
        self.assertNotIn("continue-on-error", job)
        self.assertNotIn("always()", job)

    def test_le_telechargement_reseau_ne_bloque_pas_le_reste(self):
        bloc = self.w[self.w.index("\n  telechargement:"):self.w.index("\n  sans-python:")]
        self.assertIn("continue-on-error: true", bloc)


if __name__ == "__main__":
    unittest.main()
