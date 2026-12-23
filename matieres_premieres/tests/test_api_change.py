"""Tests du client de l'API de change (matieres_premieres/python/api_change.py). Aucun appel réseau : réponses simulées."""
import contextlib
import http.server
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
import api_change as A   # noqa: E402

REPONSE = {"base": "USD", "rates": {
    "2026-09-01": {"EUR": 0.80}, "2026-09-02": {"EUR": 0.90},
    "2026-10-01": {"EUR": 0.85}, "2025-10-01": {"EUR": 0.86}}}


def faux(corps):
    return lambda url: corps if isinstance(corps, bytes) else json.dumps(corps).encode("utf-8")


def en_panne(message="coupé"):
    def f(url):
        raise A.ApiIndisponible(message)
    return f


CSV_BCE = (b"KEY,FREQ,CURRENCY,CURRENCY_DENOM,EXR_TYPE,EXR_SUFFIX,TIME_PERIOD,OBS_VALUE\n"
           b"EXR.D.USD.EUR.SP00.A,D,USD,EUR,SP00,A,2026-10-01,1.25\n"
           b"EXR.D.USD.EUR.SP00.A,D,USD,EUR,SP00,A,2026-10-02,1.0\n"
           b"EXR.D.USD.EUR.SP00.A,D,USD,EUR,SP00,A,2026-11-03,1.1014\n")


def frankfurter_en_panne(appels, erreur=None):
    """Frankfurter échoue (erreur donnée, sinon HTTP 502) ; la BCE répond CSV_BCE. Note chaque adresse appelée."""
    def f(url):
        appels.append(url)
        if "ecb.europa.eu" in url:
            return CSV_BCE
        raise erreur or A.ApiIndisponible("erreur HTTP 502")
    return f


class TestApiChange(unittest.TestCase):
    def setUp(self):
        self.dossier = Path(tempfile.mkdtemp())
        self.fichier = self.dossier / "change.json"

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def test_adresse_couvre_depuis_2021(self):
        self.assertIn("2021-01-01..2026-11-07", A.adresse(date(2026, 11, 7)))
        self.assertIn("base=USD", A.adresse(date(2026, 11, 7)))

    def test_moyennes_annuelles_des_annees_terminees_seulement(self):
        self.assertEqual(A.moyennes_annuelles(REPONSE, date(2026, 11, 7)), {"2025": 0.86})

    def test_moyenne_par_mois(self):
        m = A.moyennes_mensuelles(REPONSE)
        self.assertEqual(m["2026M09"], 0.85)
        self.assertEqual(m["2026M10"], 0.85)
        self.assertEqual(m["2025M10"], 0.86)

    def test_reponse_sans_taux(self):
        for mauvaise in ({}, {"rates": {}}, [], {"rates": {"2026-01-01": {"USD": 1}}}):
            with self.assertRaises(A.ApiIndisponible):
                A.moyennes_mensuelles(mauvaise)

    def test_valeurs_aberrantes_ignorees(self):
        m = A.moyennes_mensuelles({"rates": {"2026-01-01": {"EUR": "abc"}, "2026-01-02": {"EUR": -1},
                                             "2026-01-03": {"EUR": 0.9}}})
        self.assertEqual(m, {"2026M01": 0.9})

    def test_dernier_jour_mal_forme_ignore_sans_exception(self):
        corps = {"rates": {"2026-01-02": {"EUR": 0.9}, "2026-01-03": {"USD": 1}}}     # le jour le plus récent n'a pas de taux EUR
        r = A.interroger(date(2026, 1, 10), faux(corps))
        self.assertEqual(r["dernier"], {"date": "2026-01-02", "taux": 0.9})

    def test_journal_note_les_succes_et_les_echecs(self):
        A.mettre_a_jour(self.fichier, ouvrir=faux(REPONSE), aujourdhui=date(2026, 11, 5))
        A.mettre_a_jour(self.fichier, ouvrir=en_panne("coupé"), aujourdhui=date(2026, 11, 5))
        lignes = (self.dossier / "journal.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lignes), 2)
        self.assertRegex(lignes[0], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ api_change : taux mis à jour \(API Frankfurter")
        self.assertIn("ÉCHEC", lignes[1])
        self.assertIn("coupé", lignes[1])

    def test_journal_ne_leve_pas_d_exception_et_garde_une_ligne_par_message(self):
        A.noter(self.dossier / "absent" / "dossier", "x")              # dossier inexistant : sans effet, sans exception
        A.noter(self.dossier, "deux\nlignes")
        self.assertEqual((self.dossier / "journal.txt").read_text(encoding="utf-8").count("\n"), 1)

    def test_journal_tourne_quand_il_est_trop_gros(self):
        (self.dossier / "journal.txt").write_text("x" * (A.JOURNAL_MAX + 1), encoding="utf-8")
        A.noter(self.dossier, "nouveau")
        self.assertTrue((self.dossier / "journal.txt.1").exists())
        self.assertEqual((self.dossier / "journal.txt").read_text(encoding="utf-8").count("\n"), 1)

    def test_succes_ecrit_le_fichier(self):
        r = A.mettre_a_jour(self.fichier, faux(REPONSE), date(2026, 11, 7))
        self.assertTrue(r["disponible"])
        ecrit = json.loads(self.fichier.read_text(encoding="utf-8"))
        self.assertEqual(ecrit["dernier"], {"date": "2026-10-01", "taux": 0.85})

    def test_reponse_pas_json(self):
        r = A.mettre_a_jour(self.fichier, faux(b"<html>erreur</html>"), date(2026, 11, 7))
        self.assertFalse(r["disponible"])
        self.assertFalse(json.loads(self.fichier.read_text(encoding="utf-8"))["disponible"])

    def test_panne_garde_la_derniere_bonne_reponse(self):
        A.mettre_a_jour(self.fichier, faux(REPONSE), date(2026, 11, 7))
        avant = self.fichier.read_text(encoding="utf-8")
        r = A.mettre_a_jour(self.fichier, en_panne(), date(2026, 11, 8))
        self.assertFalse(r["disponible"])
        self.assertEqual(self.fichier.read_text(encoding="utf-8"), avant)

    def test_panne_sans_ancienne_reponse_ecrit_l_indisponibilite(self):
        r = A.mettre_a_jour(self.fichier, en_panne("erreur HTTP 503"))
        self.assertFalse(r["disponible"])
        self.assertIn("503", json.loads(self.fichier.read_text(encoding="utf-8"))["raison"])

    def test_desactivation(self):
        os.environ["API_CHANGE"] = "0"
        try:
            r = A.mettre_a_jour(self.fichier, faux(REPONSE))
        finally:
            del os.environ["API_CHANGE"]
        self.assertFalse(r["disponible"])
        self.assertFalse(self.fichier.exists())

    def test_secours_bce_quand_frankfurter_echoue(self):
        appels = []
        r = A.mettre_a_jour(self.fichier, frankfurter_en_panne(appels), date(2026, 11, 7))
        self.assertTrue(r["disponible"])
        self.assertEqual(r["source"], A.SOURCE_SECOURS)
        self.assertEqual(r["mensuel"], {"2026M10": 0.9, "2026M11": 0.90794})
        self.assertEqual(r["dernier"], {"date": "2026-11-03", "taux": 0.90794})
        self.assertEqual(len(appels), 2)

    def test_secours_aussi_apres_un_delai_depasse(self):
        appels = []
        lent = A.ApiIndisponible("réseau indisponible (timed out)", delai_depasse=True)
        r = A.mettre_a_jour(self.fichier, frankfurter_en_panne(appels, lent), date(2026, 11, 7))
        self.assertTrue(r["disponible"])
        self.assertEqual(r["source"], A.SOURCE_SECOURS)
        self.assertEqual(len(appels), 2)

    def test_csv_bce_illisible(self):
        with self.assertRaises(A.ApiIndisponible):
            A.taux_bce(b"<html>erreur</html>")

    def test_alerte_envoyee_au_webhook(self):
        recu = []

        class Recepteur(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                recu.append(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
                self.send_response(200)
                self.end_headers()

            def log_message(self, *args):
                pass

        serveur = http.server.HTTPServer(("127.0.0.1", 0), Recepteur)
        threading.Thread(target=serveur.handle_request, daemon=True).start()
        try:
            with mock.patch.dict(os.environ, {"ALERTE_URL": f"http://127.0.0.1:{serveur.server_address[1]}/"}):
                A.alerter("etat=panne essai", journal=False)
        finally:
            serveur.server_close()
        self.assertEqual(recu, ["etat=panne essai"])

    def test_webhook_injoignable_sans_exception_ni_adresse_dans_le_journal(self):
        sortie = io.StringIO()
        with contextlib.redirect_stderr(sortie):
            self.assertFalse(A.envoyer_alerte("http://127.0.0.1:9/sujet-prive", "essai"))
        self.assertNotIn("sujet-prive", sortie.getvalue())


class TestAdressesReglables(unittest.TestCase):
    def test_variable_vide_garde_l_adresse_par_defaut(self):
        """compose.yaml transmet une chaîne vide quand la variable n'est pas réglée."""
        dossier = str(Path(A.__file__).parent)
        code = "import api_change as a; print(a.URL); print(a.URL_SECOURS)"
        for valeur, debut in (("", "https://api.frankfurter.dev"), ("https://example.org/v1", "https://example.org/v1")):
            r = subprocess.run([sys.executable, "-c", code], cwd=dossier, capture_output=True, text=True, timeout=30,
                               env={**os.environ, "CHANGE_API_URL": valeur, "CHANGE_SECOURS_URL": ""})
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(r.stdout.startswith(debut), r.stdout)
            self.assertIn("https://data-api.ecb.europa.eu/", r.stdout)


if __name__ == "__main__":
    unittest.main()
