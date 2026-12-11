"""Tests du lexique anglais -> français (lexique_fr.csv) et de son application par python/preparer.py. Aucun réseau."""
import csv
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

DOSSIER_MP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DOSSIER_MP / "python"))
import preparer as P   # noqa: E402

CATEGORIES = {"pays", "matiere", "unite", "libelle", "prix"}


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


class TestUnitePrix(unittest.TestCase):
    def test_manganese_prix_par_unite_de_tonne(self):
        detail = "Price, average, manganese content, cost, insurance, and freight, China, dollars per metric ton unit"
        self.assertEqual(P.unite_du_prix(detail, "dollars per metric ton"), "dollars per metric ton unit")

    def test_les_autres_unites_ne_changent_pas(self):
        self.assertEqual(P.unite_du_prix("Price, average, dollars per pound", "dollars per pound"), "dollars per pound")
        self.assertEqual(P.unite_du_prix("… dollars per dry metric ton unit of tungsten trioxide", "dollars per dry metric ton unit"),
                         "dollars per dry metric ton unit")


class TestPrixEtParts(unittest.TestCase):
    def test_facteurs_vers_dollars_par_tonne(self):
        for unite, attendu in (("$/mt", 1), ("dollars per kilogram", 1000), ("dollars per pound", 2204.62262),
                               ("cents per pound", 22.0462262), ("dollars per short ton", 1.10231131),
                               ("$/troy oz", 32150.7466), ("dollars per metric ton unit", 100), ("$/dmtu", 1)):
            self.assertAlmostEqual(P.infos_prix("", unite)["facteur_t"] / attendu, 1, places=6, msg=unite)

    def test_indice_non_converti_et_contenu_repere(self):
        self.assertIsNone(P.infos_prix("Producer price index", "index")["facteur_t"])
        self.assertTrue(P.infos_prix("dollars per kilogram of contained beryllium", "dollars per kilogram")["contenu"])
        self.assertFalse(P.infos_prix("Price, average, dollars per pound", "dollars per pound")["contenu"])

    def test_prix_du_meme_produit_que_la_production(self):
        series = {("… : Ball clay", "u"): {}, ("… : Bentonite", "u"): {}}
        self.assertEqual(P.choisir_prix("Clays", series)[0][0], "… : Bentonite")
        self.assertEqual(P.choisir_prix("Autre", series)[0][0], "… : Ball clay")

    def test_pas_de_variation_entre_annees_non_consecutives(self):
        self.assertEqual(P.variation_annuelle([("2024", 100.0), ("2025", 110.0)]), 10.0)
        self.assertIsNone(P.variation_annuelle([("2022", 100.0), ("2025", 110.0)]))

    def test_parts_jamais_au_dessus_de_100(self):
        parts = P.parts_mondiales({"Chine": 900000, "Russie": 6000, "Japon": 3000}, None, 900000)   # gallium
        self.assertEqual(parts, {"Chine": 99.0, "Russie": 0.7, "Japon": 0.3})
        self.assertEqual(P.parts_mondiales({"A": 20}, 30, 100), {"A": 20.0})

    def test_annee_des_reserves_lue_dans_le_fichier(self):
        annees = P.annees_reserves(DOSSIER_MP / "secours" / "usgs_mcs2026.csv")
        self.assertEqual(annees["Scandium"], "2023")
        self.assertEqual(annees["Chromium"], "2024–2025")
        self.assertEqual(annees["Copper"], "2025")

    def test_total_des_reserves_repli_sur_la_ligne_arrondie(self):
        lr = {"World total": (None, "t"), "World total (rounded)": (5.0, "t")}
        self.assertEqual(next((lr[c][0] for c in ("World total", "World total (rounded)") if c in lr and lr[c][0] is not None), None), 5.0)

    def test_base_des_parts_exacte(self):
        self.assertEqual(P.base_parts({"Chine": 900000, "Russie": 6000, "Japon": 3000}, None, 900000), 909000)   # gallium
        self.assertEqual(P.base_parts({"A": 20}, 30, 100), 100)
        self.assertEqual(P.base_parts({"A": 20}, None, None), 20)

    def test_preparation_sans_le_fichier_de_la_banque_mondiale(self):
        with tempfile.TemporaryDirectory() as d:       # données versionnées : le test tourne aussi en CI
            shutil.copy(DOSSIER_MP / "secours" / "usgs_mcs2026.csv", d)
            (Path(d) / "pays.geojson").write_text('{"features": []}', encoding="utf-8")
            r = subprocess.run([sys.executable, str(DOSSIER_MP / "python" / "preparer.py"), d, str(Path(d) / "mp.json")],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("wb_prix_mensuels.xlsx absent", r.stderr)
            self.assertTrue((Path(d) / "mp.json").exists())


if __name__ == "__main__":
    unittest.main()
