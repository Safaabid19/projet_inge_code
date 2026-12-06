"""Tests du lexique anglais -> français (lexique_fr.csv) et de son application par python/preparer.py. Aucun réseau."""
import csv
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

DOSSIER_MP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DOSSIER_MP / "python"))
import preparer as P   # noqa: E402

CATEGORIES = {"pays", "matiere", "unite", "libelle"}


def lignes():
    with open(P.LEXIQUE, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


class TestFichier(unittest.TestCase):
    def test_colonnes_categories_et_doublons(self):
        l = lignes()
        self.assertEqual(list(l[0].keys()), ["categorie", "anglais", "francais", "valide", "source"])
        self.assertTrue({x["categorie"] for x in l} <= CATEGORIES)
        cles = [(x["categorie"], x["anglais"]) for x in l]
        self.assertEqual(len(cles), len(set(cles)), "une clé (catégorie, anglais) en double")
        for x in l:
            self.assertIn(x["valide"], ("", "oui"), x)
            if x["valide"] == "oui":
                self.assertTrue(x["francais"].strip(), f"ligne validée sans traduction : {x}")
                self.assertTrue(x["source"].strip(), f"ligne validée sans source : {x}")

    def test_chaque_pays_du_fichier_usgs_a_une_traduction_validee(self):
        # Tous les pays de la copie versionnée du fichier USGS, y compris ceux des détails non retenus par la carte
        prod, reserves, _, _ = P.lire_usgs(DOSSIER_MP / "secours" / "usgs_mcs2026.csv")
        pays = {P.PAYS_USGS.get(p, p) for d in prod.values() for ps in d.values() for p in ps}
        pays |= {P.PAYS_USGS.get(p, p) for ps in reserves.values() for p in ps}
        pays -= P.HORS_PAYS
        lexique = P.lire_lexique()
        self.assertEqual(sorted(p for p in pays if ("pays", p) not in lexique), [])
        self.assertEqual(len(pays), 114)

    def test_chine_s_affiche_chine(self):
        self.assertEqual(P.lire_lexique()[("pays", "China")], "Chine")


class TestApplication(unittest.TestCase):
    def setUp(self):
        self.dossier = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def ecrire(self, texte):
        chemin = self.dossier / "lexique.csv"
        chemin.write_text("categorie;anglais;francais;valide;source\n" + texte, encoding="utf-8")
        return chemin

    def test_seules_les_lignes_validees_sont_appliquees(self):
        lex = P.lire_lexique(self.ecrire("pays;Chile;Chili;oui;essai\npays;Peru;Pérou;;essai\npays;Mali;;oui;essai\n"))
        self.assertEqual(lex, {("pays", "Chile"): "Chili"})

    def test_terme_sans_traduction_garde_l_anglais_et_est_signale(self):
        manquants = set()
        lex = {("pays", "Chile"): "Chili"}
        self.assertEqual(P.traduire(lex, "pays", "Chile", manquants), "Chili")
        self.assertEqual(P.traduire(lex, "pays", "Atlantis", manquants), "Atlantis")
        self.assertEqual(manquants, {"Atlantis"})

    def test_lexique_absent(self):
        self.assertEqual(P.lire_lexique(self.dossier / "absent.csv"), {})


def matieres_affichees():
    """Matières que la préparation retient dans mp.json (au moins 3 pays producteurs), d'après la copie versionnée du fichier USGS."""
    prod, _, _, _ = P.lire_usgs(DOSSIER_MP / "secours" / "usgs_mcs2026.csv")
    retenues = []
    for m, details in sorted(prod.items()):
        d = P.choisir_detail(details)
        pays = {p for p, (v, _) in details[d].items() if v is not None and p not in P.HORS_PAYS}
        if len(pays) >= 3:
            retenues.append(m)
    return retenues


# Mots identiques en français et en anglais (le lexique les valide tels quels)
IDENTIQUES = {"Arsenic", "Bauxite", "Bismuth", "Cadmium", "Cobalt", "Diatomite", "Gallium", "Indium", "Lithium", "Nickel",
              "Palladium", "Perlite", "Strontium", "Vanadium", "Vermiculite", "Wollastonite", "Zinc", "Zirconium"}


class TestMatieres(unittest.TestCase):
    def test_chaque_matiere_affichee_a_une_traduction_validee(self):
        retenues, lexique = matieres_affichees(), P.lire_lexique()
        self.assertEqual(len(retenues), 75)
        self.assertEqual([m for m in retenues if ("matiere", m) not in lexique], [])

    def test_le_nom_affiche_differe_de_la_cle_anglaise_sauf_mots_identiques(self):
        lexique, manquants = P.lire_lexique(), set()
        noms = {m: P.traduire(lexique, "matiere", m, manquants) for m in matieres_affichees()}
        self.assertEqual(manquants, set())
        self.assertEqual({m for m, n in noms.items() if n == m}, IDENTIQUES)

    def test_noms_fr_supprime(self):
        self.assertFalse(hasattr(P, "NOMS_FR"))


if __name__ == "__main__":
    unittest.main()
