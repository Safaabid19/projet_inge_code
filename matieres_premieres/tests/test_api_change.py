"""Tests du client de l'API de change (matieres_premieres/python/api_change.py). Aucun appel réseau : réponses simulées."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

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


class TestApiChange(unittest.TestCase):
    def setUp(self):
        self.dossier = Path(tempfile.mkdtemp())
        self.fichier = self.dossier / "change.json"

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def test_adresse_couvre_14_mois(self):
        self.assertIn("2025-09-01..2026-11-07", A.adresse(date(2026, 11, 7)))
        self.assertIn("base=USD", A.adresse(date(2026, 11, 7)))

    def test_premier_du_mois_en_debut_d_annee(self):
        self.assertEqual(A.premier_du_mois(date(2026, 2, 15), 14), date(2024, 12, 1))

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


if __name__ == "__main__":
    unittest.main()
