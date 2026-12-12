"""Tests de telecharger.sh : versions gardées, restauration et copie de secours. Sources locales (file://), aucun accès réseau."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "telecharger.sh"
BASH, CURL = shutil.which("bash"), shutil.which("curl")


@unittest.skipIf(BASH is None or CURL is None, "bash ou curl absent")
class TestVersions(unittest.TestCase):
    def setUp(self):
        self.dossier = Path(tempfile.mkdtemp())
        shutil.copy(SCRIPT, self.dossier / "telecharger.sh")       # le script écrit dans data/brut à côté de lui
        self.source = self.dossier / "source"
        self.source.mkdir()
        (self.source / "pays.geojson").write_text("{}", encoding="utf-8")
        (self.source / "page.html").write_text("pas de lien", encoding="utf-8")
        self.brut = self.dossier / "data" / "brut"

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def lancer(self, *args, usgs="v1"):
        if usgs is None:
            (self.source / "usgs.csv").unlink(missing_ok=True)      # source injoignable
        else:
            (self.source / "usgs.csv").write_text(usgs, encoding="utf-8")
        env = {**os.environ, "USGS_URL": (self.source / "usgs.csv").as_uri(),
               "PAYS_URL": (self.source / "pays.geojson").as_uri(), "PAGE_WB_URL": (self.source / "page.html").as_uri()}
        return subprocess.run([BASH, str(self.dossier / "telecharger.sh"), *args], capture_output=True, text=True,
                              env=env, timeout=60, encoding="utf-8", errors="replace")

    def versions(self):
        dossier = self.brut / "versions"
        return sorted(dossier.glob("usgs_mcs2026.csv.*")) if dossier.exists() else []

    def actuel(self):
        return (self.brut / "usgs_mcs2026.csv").read_text(encoding="utf-8")

    def test_journal_note_les_telechargements_et_les_echecs(self):
        self.lancer()
        self.lancer(usgs=None)                                              # USGS injoignable (fichier déjà présent : « déjà présent »)
        (self.brut / "usgs_mcs2026.csv").unlink()
        self.lancer("--force", usgs=None)                                   # injoignable et rien de présent : échec noté
        journal = (self.dossier / "data" / "journal.txt").read_text(encoding="utf-8")
        self.assertRegex(journal, r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ telechargement : usgs_mcs2026.csv téléchargé")
        self.assertIn("telechargement : ÉCHEC usgs_mcs2026.csv", journal)

    def test_contenu_change_garde_l_ancienne_version(self):
        self.lancer()
        r = self.lancer("--force", usgs="v2")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.actuel(), "v2")
        self.assertEqual([v.read_text(encoding="utf-8") for v in self.versions()], ["v1"])

    def test_contenu_identique_pas_de_nouvelle_version(self):
        self.lancer()
        self.lancer("--force")
        self.assertEqual(self.versions(), [])

    def test_trois_versions_au_plus(self):
        for i in range(1, 7):
            self.lancer("--force", usgs=f"v{i}")
        self.assertEqual(len(self.versions()), 3)

    def test_restaurer_puis_annuler(self):
        self.lancer()
        self.lancer("--force", usgs="v2")
        r = self.lancer("--restaurer", usgs="v2")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.actuel(), "v1")
        self.lancer("--restaurer", usgs="v2")
        self.assertEqual(self.actuel(), "v2")

    def test_restaurer_sans_version(self):
        self.lancer()
        r = self.lancer("--restaurer")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Aucune version", r.stderr)

    def copie_de_secours(self):
        (self.dossier / "secours").mkdir()
        (self.dossier / "secours" / "usgs_mcs2026.csv").write_text("secours", encoding="utf-8")

    def test_source_injoignable_la_copie_de_secours_est_utilisee_et_la_suite_continue(self):
        self.copie_de_secours()
        r = self.lancer(usgs=None)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.actuel(), "secours")
        self.assertIn("copie de secours", r.stderr)
        self.assertTrue((self.brut / "pays.geojson").is_file(), "les fichiers suivants doivent être téléchargés")

    def test_la_copie_de_secours_ne_remplace_pas_un_fichier_present(self):
        self.copie_de_secours()
        self.lancer()
        r = self.lancer("--force", usgs=None)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.actuel(), "v1")

    def test_lien_banque_mondiale_introuvable_la_copie_de_secours_est_utilisee(self):
        self.copie_de_secours()
        (self.dossier / "secours" / "wb_prix_mensuels.xlsx").write_text("secours-wb", encoding="utf-8")
        r = self.lancer()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.dossier / "data" / "brut" / "wb_prix_mensuels.xlsx").read_text(encoding="utf-8"), "secours-wb")

    def test_fond_de_carte_injoignable_la_copie_de_secours_est_utilisee(self):
        (self.dossier / "secours").mkdir()
        (self.dossier / "secours" / "pays.geojson").write_text('{"secours": 1}', encoding="utf-8")
        (self.source / "pays.geojson").unlink()                     # source injoignable
        r = self.lancer()
        self.assertEqual((self.brut / "pays.geojson").read_text(encoding="utf-8"), '{"secours": 1}', r.stderr)
        self.assertIn("copie de secours", r.stderr)

    def test_source_injoignable_sans_copie_de_secours_echoue(self):
        r = self.lancer(usgs=None)
        self.assertEqual(r.returncode, 1)
        self.assertFalse((self.brut / "usgs_mcs2026.csv").exists())


class TestSecoursDuDepot(unittest.TestCase):
    def test_la_copie_versionnee_est_lue_par_la_preparation(self):
        sys.path.insert(0, str(SCRIPT.parent / "python"))
        import preparer

        resultats = preparer.lire_usgs(SCRIPT.parent / "secours" / "usgs_mcs2026.csv")
        self.assertTrue(all(resultats), "production, réserves, prix et minerais critiques doivent être non vides")

    def test_le_fond_de_carte_versionne_est_un_geojson_de_pays(self):
        geo = json.loads((SCRIPT.parent / "secours" / "pays.geojson").read_text(encoding="utf-8"))
        self.assertEqual(geo["type"], "FeatureCollection")
        self.assertGreater(len(geo["features"]), 150)
        self.assertTrue(all(f["properties"].get("NAME") for f in geo["features"]), "preparer.py relie les pays par NAME")


if __name__ == "__main__":
    unittest.main()
