"""Tests de « deploy.sh --preprod » et « --publier » sur une COPIE du dépôt, avec un faux Docker et un faux Render.

Le script testé est le vrai, sans aucune variable qui permette de sauter une étape : seuls sont remplacés le dépôt (copie
avec une suite de tests factice et une origine Git locale), la commande « docker » et l'adresse de Render.
"""
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent.parent
CLE = "CLE-SECRETE-DE-TEST"

FAUX_DOCKER = r'''#!/usr/bin/env bash
echo "$*" >> "$FAUX_ETAT/appels"
case "$1" in
  run)
    shift; port=""
    while [ $# -gt 0 ]; do
      case "$1" in
        -e) export "$2"; [ "${2%%=*}" = PORT ] && port=${2#*=}; shift ;;
      esac
      shift
    done
    API_CHANGE=0 nohup "$FAUX_PYTHON" "$FAUX_BOITE/matieres_premieres/python/serveur.py" --port "$port" >/dev/null 2>&1 &
    echo $! > "$FAUX_ETAT/pid" ;;
  rm) [ -f "$FAUX_ETAT/pid" ] && kill "$(cat "$FAUX_ETAT/pid")" 2>/dev/null; rm -f "$FAUX_ETAT/pid" ;;
esac
exit 0
'''

# Suite de tests factice de la copie : son comportement dépend d'un fichier versionné.
TEST_FACTICE = '''import pathlib, time, unittest
class Test(unittest.TestCase):
    def test_factice(self):
        ici = pathlib.Path(__file__).parent
        cas = (ici / "cas.txt").read_text().strip()
        if cas == "lent":
            pathlib.Path(__import__("os").environ["FAUX_ETAT"], "tests_en_cours").write_text("x")
            time.sleep(4)
        if cas == "modifie":
            (ici.parent / "ajoute_pendant_les_tests.txt").write_text("x")
        self.assertNotEqual(cas, "echec")
'''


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


class FauxRender(ThreadingHTTPServer):
    """Reçoit le hook et joue le site public. « publie » : le hook change la version annoncée par /sante."""

    def __init__(self, publie=True, code_hook=200):
        super().__init__(("127.0.0.1", 0), Gestion)
        self.publie, self.code_hook, self.version, self.appels = publie, code_hook, "ancienne", []


class Gestion(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def repondre(self, code, objet=None):
        corps = json.dumps(objet or {}).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def do_POST(self):
        self.server.appels.append(self.path)
        if self.server.code_hook == 200 and self.server.publie:
            self.server.version = self.path.split("ref=")[1]
        self.repondre(self.server.code_hook)

    def do_GET(self):
        if self.path == "/sante":
            return self.repondre(200, {"version": self.server.version})
        refuses = ("/.env", "/python/preparer.py", "/telecharger.sh", "/data/")
        self.repondre(404 if self.path in refuses else 200)


@unittest.skipIf(os.name == "nt" or not shutil.which("bash") or not shutil.which("git"),
                 "faux docker et signaux : Linux et macOS seulement")
class Boite(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.depot, self.etat, binaires = self.tmp / "depot", self.tmp / "etat", self.tmp / "bin"
        for d in (self.depot, self.etat, binaires):
            d.mkdir()
        (binaires / "docker").write_text(FAUX_DOCKER, encoding="utf-8")
        (binaires / "docker").chmod(0o755)
        for nom in ("deploy.sh", "outils.sh", "render.yaml", "requirements.txt", "python_portable.csv", "Dockerfile",
                    "matieres_premieres/python/serveur.py", "matieres_premieres/python/api_change.py",
                    "matieres_premieres/python/limiteur.py"):
            (self.depot / nom).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(RACINE / nom, self.depot / nom)
        mp = self.depot / "matieres_premieres"
        for nom in ("carte_mp.html", "carte_mp.css", "carte_mp.js", "dashboard_mp.html", "dashboard_mp.js",
                    "favicon.svg", "vendor/leaflet/leaflet.js"):
            (mp / nom).parent.mkdir(parents=True, exist_ok=True)
            (mp / nom).write_text("x", encoding="utf-8")
        (mp / "data" / "brut").mkdir(parents=True)      # ignoré par Git, comme dans le dépôt réel
        (mp / "data" / "mp.json").write_text('{"matieres":{"Copper":{}}}', encoding="utf-8")
        (mp / "data" / "brut" / "pays.geojson").write_text("{}", encoding="utf-8")
        (mp / "tests").mkdir()
        (mp / "tests" / "test_factice.py").write_text(TEST_FACTICE, encoding="utf-8")
        (self.depot / ".gitignore").write_text("data/\n__pycache__/\n.env\n.run/\n", encoding="utf-8")
        self.cas("ok", commit=False)
        self.git("init", "-q")
        self.git("checkout", "-q", "-b", "ameliorations")
        self.commit("depart")
        subprocess.run(["git", "init", "-q", "--bare", str(self.tmp / "origine.git")], check=True)
        self.git("remote", "add", "origin", str(self.tmp / "origine.git"))
        self.git("push", "-q", "origin", "ameliorations")
        self.addCleanup(self.tuer_le_faux_conteneur)
        self.port_preprod = port_libre()
        self.path = f"{binaires}{os.pathsep}{os.environ['PATH']}"

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                               *args], cwd=self.depot, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def cas(self, valeur, commit=True):
        (self.depot / "matieres_premieres" / "tests" / "cas.txt").write_text(valeur, encoding="utf-8")
        if commit:
            self.commit(valeur)
            self.git("push", "-q", "origin", "ameliorations")

    def tuer_le_faux_conteneur(self):
        f = self.etat / "pid"
        if f.exists():
            try:
                os.kill(int(f.read_text()), signal.SIGTERM)
            except OSError:
                pass

    def render(self, **options):
        serveur = FauxRender(**options)
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        self.addCleanup(serveur.server_close)
        self.addCleanup(serveur.shutdown)
        return serveur

    def environnement(self, render, **env):
        e = {k: v for k, v in os.environ.items() if not k.startswith(("RENDER_", "ATTENTE_", "PREPROD_", "DEPLOY_"))}
        adresse = f"http://127.0.0.1:{render.server_address[1]}" if render else ""
        e.update(PATH=self.path, FAUX_ETAT=str(self.etat), FAUX_PYTHON=sys.executable, FAUX_BOITE=str(self.depot),
                 RENDER_DEPLOY_HOOK=f"{adresse}/deploy/srv-test?key={CLE}", RENDER_URL=adresse,
                 PREPROD_PORT=str(self.port_preprod), ATTENTE_PRET="10", ATTENTE_PUBLICATION="10")
        e.update(env)
        return e

    def lancer(self, *args, render=None, **env):
        r = subprocess.run(["bash", str(self.depot / "deploy.sh"), *args], cwd=self.depot, capture_output=True, text=True,
                           env=self.environnement(render, **env), timeout=90)
        r.tout = r.stdout + r.stderr
        self.assertNotIn(CLE, r.tout, "le secret du hook a été affiché")
        return r

    def aucun_conteneur_restant(self):
        self.assertFalse((self.etat / "pid").exists(), "le conteneur de préproduction n'a pas été retiré")
        self.assertFalse(port_repond(self.port_preprod))


class TestPreprod(Boite):
    def test_reussie_avec_les_variables_de_render_et_nettoyee(self):
        r = self.lancer("--preprod")
        self.assertEqual(r.returncode, 0, r.tout)
        self.assertIn("préproduction : RÉUSSIE", r.stdout)
        appels = (self.etat / "appels").read_text()
        for variable in (f"PORT={self.port_preprod}", "ACTUALISER_HEURES=24", "API_CHANGE=1", "SANS_DONNEES=0",
                         f"RENDER_GIT_COMMIT={self.git('rev-parse', 'HEAD')}"):
            self.assertIn(variable, appels)
        self.aucun_conteneur_restant()

    def test_port_occupe(self):
        with socket.socket() as occupant:
            occupant.bind(("127.0.0.1", self.port_preprod))
            occupant.listen()
            r = self.lancer("--preprod")
        self.assertEqual(r.returncode, 3, r.tout)

    def test_controle_en_echec_retire_le_conteneur(self):
        (self.depot / "matieres_premieres" / "carte_mp.js").unlink()
        r = self.lancer("--preprod")
        self.assertEqual(r.returncode, 4, r.tout)
        self.aucun_conteneur_restant()

    def test_s_utilise_seul(self):
        for args in (("--preprod", "--sans-donnees"), ("stop", "--publier"), ("--publier", "--smoke")):
            self.assertEqual(self.lancer(*args).returncode, 2, args)


class TestPublier(Boite):
    def publier(self, render, **env):
        return self.lancer("--publier", render=render, **env)

    def test_publication_reussie(self):
        render = self.render()
        r = self.publier(render)
        self.assertEqual(r.returncode, 0, r.tout)
        self.assertIn("publication RÉUSSIE", r.stdout)
        sha = self.git("rev-parse", "HEAD")
        self.assertEqual(render.appels, [f"/deploy/srv-test?key={CLE}&ref={sha}"])     # « key » gardée, « ref » ajoutée
        self.aucun_conteneur_restant()

    def refus(self, code, message, **env):
        render = self.render()
        r = self.publier(render, **env)
        self.assertEqual(r.returncode, code, r.tout)
        self.assertIn(message, r.stderr)
        self.assertEqual(render.appels, [], "le hook ne devait pas être appelé")
        self.assertNotIn("RÉUSSIE", r.stdout.replace("préproduction : RÉUSSIE", ""))
        return r

    def test_tests_en_echec(self):
        self.cas("echec")
        self.refus(4, "tests en échec")

    def test_depot_modifie_pendant_les_tests(self):
        self.cas("modifie")
        self.refus(1, "non commités")

    def test_preproduction_en_echec(self):
        (self.depot / "matieres_premieres" / "data" / "mp.json").unlink()
        self.refus(4, "données non prêtes", ATTENTE_PRET="2")
        self.aucun_conteneur_restant()

    def test_autre_branche(self):
        self.git("checkout", "-q", "-b", "autre")
        self.refus(1, "branche courante")

    def test_changement_non_commite(self):
        (self.depot / "nouveau.txt").write_text("x", encoding="utf-8")
        self.refus(1, "non commités")

    def test_commit_non_pousse(self):
        (self.depot / "nouveau.txt").write_text("x", encoding="utf-8")
        self.commit("pas pousse")
        self.refus(1, "HEAD n'est pas origin/ameliorations")

    def test_hook_absent_ou_non_https(self):
        for hook in ("", f"http://example.org/deploy?key={CLE}", f'https://x/"\nurl = "http://example.org'):
            self.refus(1, "RENDER_DEPLOY_HOOK absent ou invalide", RENDER_DEPLOY_HOOK=hook)

    def test_hook_non_transmis_aux_programmes_lances(self):
        (self.depot / "matieres_premieres" / "tests" / "test_env.py").write_text(
            "import os, unittest\nclass T(unittest.TestCase):\n    def test_env(self):\n"
            "        self.assertNotIn('RENDER_DEPLOY_HOOK', os.environ)\n", encoding="utf-8")
        self.commit("env")
        self.git("push", "-q", "origin", "ameliorations")
        r = self.publier(self.render())
        self.assertEqual(r.returncode, 0, r.tout)

    def test_version_jamais_en_ligne(self):
        render = self.render(publie=False)
        r = self.publier(render, ATTENTE_PUBLICATION="2")
        self.assertEqual(r.returncode, 4, r.tout)
        self.assertEqual(len(render.appels), 1)
        self.assertIn("dernière version vue : ancienne", r.stderr)
        self.assertIn("version non confirmée", r.stderr)
        self.assertNotIn("publication RÉUSSIE", r.stdout)

    def test_hook_refuse_par_render(self):
        r = self.publier(self.render(code_hook=500))
        self.assertEqual(r.returncode, 4, r.tout)
        self.assertIn("HTTP 500", r.stderr)
        self.assertNotIn("publication RÉUSSIE", r.stdout)

    def interrompre(self, render, quand):
        p = subprocess.Popen(["bash", str(self.depot / "deploy.sh"), "--publier"], cwd=self.depot, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=self.environnement(render))
        limite = time.time() + 60
        while not quand() and p.poll() is None and time.time() < limite:
            time.sleep(0.05)
        self.assertIsNone(p.poll(), "le script s'est terminé avant l'interruption")
        p.send_signal(signal.SIGTERM)          # le script seul, pas la commande qu'il attend
        sortie, erreurs = p.communicate(timeout=60)
        self.assertNotEqual(p.returncode, 0, sortie + erreurs)
        self.assertNotIn("publication RÉUSSIE", sortie)
        return erreurs

    def test_interruption_pendant_les_tests(self):
        self.cas("lent")
        render = self.render()
        erreurs = self.interrompre(render, (self.etat / "tests_en_cours").exists)
        self.assertEqual(render.appels, [])
        self.assertIn("aucune publication demandée", erreurs)

    def test_interruption_pendant_l_attente_de_la_version(self):
        render = self.render(publie=False)
        erreurs = self.interrompre(render, lambda: bool(render.appels))
        self.assertEqual(len(render.appels), 1)
        self.assertIn("version non confirmée", erreurs)


if __name__ == "__main__":
    unittest.main()
