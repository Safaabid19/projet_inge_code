"""Accessibilité et chargement : ce qui se vérifie sans navigateur (le parcours au clavier a été essayé à la main)."""
import re
import unittest
from pathlib import Path

DOSSIER_MP = Path(__file__).resolve().parent.parent


def lire(nom):
    return (DOSSIER_MP / nom).read_text(encoding="utf-8")


def contraste(a, b):
    def lum(c):
        r, g, bl = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
        f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
        return .2126 * f(r) + .7152 * f(g) + .0722 * f(bl)
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


class TestAccessibilite(unittest.TestCase):
    def test_textes_discrets_assez_contrastes(self):
        for nom in ("carte_mp.css", "dashboard_mp.css"):
            couleur = re.search(r"--texte-3:\s*(#[0-9a-f]{6})", lire(nom)).group(1)
            for fond in ("#0f1522", "#161d2e", "#1b2336"):          # page et panneaux
                self.assertGreaterEqual(contraste(couleur, fond), 4.5, (nom, fond))

    def test_le_panneau_est_atteint_avant_les_pays_qui_restent_au_clavier(self):
        h, js = lire("carte_mp.html"), lire("carte_mp.js")
        for avant in ('id="controle"', 'id="vers-tableau"'):
            self.assertLess(h.index(avant), h.index('id="carte"'), avant)
        self.assertNotIn("'tabindex', '-1'", js)          # retirer les pays du clavier supprimait leur fenêtre
        self.assertIn("forme.setAttribute('role', 'button')", js)
        self.assertIn("forme.setAttribute('aria-label'", js)

    def test_echap_ferme_la_fenetre_d_un_pays(self):
        self.assertIn("carte.closePopup(); deselectionner();", lire("carte_mp.js"))

    def test_selection_des_classements_annoncee(self):
        for nom in ("carte_mp.js", "dashboard_mp.js"):
            self.assertIn('aria-pressed="${', lire(nom), nom)

    def test_reperes_libelles_francais_et_focus_visible(self):
        h, js = lire("carte_mp.html"), lire("carte_mp.js")
        self.assertRegex(h, r'<div id="carte" role="main" aria-label="[^"]+"')
        self.assertRegex(h, r'<div id="controle" class="panneau" role="complementary" aria-label="[^"]+"')
        self.assertIn("zoomInTitle: 'Zoomer', zoomOutTitle: 'Dézoomer'", js)
        self.assertIn("zoomControl: false", js)
        for nom in ("carte_mp.css", "dashboard_mp.css"):
            self.assertIn(":focus-visible", lire(nom), nom)

    def test_focus_conserve_apres_reconstruction_des_listes(self):
        self.assertIn("if (meme) meme.focus();", lire("carte_mp.js"))
        self.assertIn("if (b.dataset.pays === actif) b.focus();", lire("dashboard_mp.js"))

    def test_leaflet_ne_bloque_pas_l_affichage(self):
        h = lire("carte_mp.html")
        self.assertRegex(h, r'<script defer src="vendor/leaflet/leaflet\.js')
        ordre = [h.index(s) for s in ("erreurs.js", "vendor/leaflet/leaflet.js", "chargement.js", "carte_mp.js\"")]
        self.assertEqual(ordre, sorted(ordre))           # « defer » garde l'ordre d'exécution


if __name__ == "__main__":
    unittest.main()
