"""Comportement réel de chargement.js (messages par situation, bouton, essais), exécuté par un moteur JavaScript :
« node » (présent sur GitHub Actions) ou « jsc » (fourni avec macOS). Sans moteur, ces tests sont ignorés."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

DOSSIER_MP = Path(__file__).resolve().parent.parent
JSC = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc")
MOTEUR = shutil.which("node") or (str(JSC) if JSC.exists() else None)

# Faux minuteur, fausse horloge et faux serveur : chaque scénario pilote le chargeur et relève ce qu'il affiche.
OUTILS = r'''
const dire = typeof print === 'function' ? print : console.log;
const tour = async () => { for (let i = 0; i < 20; i++) await null; };
function banc(reponses, options = {}) {
  const b = { appels: 0, sondes: 0, etats: [], minuteries: [], t: 0, signalees: [], pret: false, affichees: [] };
  b.chargeur = creerChargeur({
    obtenir: () => { const r = reponses[Math.min(b.appels++, reponses.length - 1)]; return r instanceof Error ? Promise.reject(r) : Promise.resolve(r); },
    appliquer: options.appliquer || (d => b.affichees.push(d)),
    etat: (nom, d) => b.etats.push(d ? [nom, d.cas, d.texte] : [nom]),
    signaler: e => b.signalees.push(String(e.message)),
    sonder: () => { b.sondes++; return Promise.resolve({ ok: b.pret }); },
    attendre: (f, ms) => { b.minuteries.push([f, ms]); return b.minuteries.length; },
    annuler: () => { b.minuteries.length = 0; },
    maintenant: () => b.t
  });
  b.sonner = async () => { const m = b.minuteries.shift(); if (!m) return false; b.t += m[1]; m[0](); await tour(); return true; };
  b.dernier = () => b.etats[b.etats.length - 1];
  return b;
}
'''

SCENARIOS = r'''
(async () => {
  const R = {};
  const http = (s, a) => new ErreurHttp('data/mp.json', s, a);
  const situations = { preparation404: http(404), preparation503: http(503), limite: http(429, 42), serveur: http(500),
    refus: http(403), reseau: new TypeError('Failed to fetch'), illisible: new SyntaxError('JSON'), vide: new AucuneDonnee() };
  R.cas = {};
  for (const [nom, e] of Object.entries(situations)) { const d = diagnostiquer(e, false); R.cas[nom] = [d.cas, d.titre, d.essai, d.attente, d.texte]; }
  R.affichage = diagnostiquer(new TypeError('x'), true).cas;

  let b = banc([http(404), 'donnees']);
  b.chargeur.charger(); b.chargeur.charger(); for (let i = 0; i < 10; i++) b.chargeur.reessayer(); await tour();
  R.unSeulALaFois = b.appels;
  await b.sonner(); R.sansPret = [b.appels, b.sondes];
  b.pret = true; await b.sonner(); R.repriseAutomatique = [b.appels, b.sondes, b.affichees.length, b.dernier()[0], b.minuteries.length];

  b = banc([http(404)]);
  b.chargeur.charger(); await tour();
  let n = 0; while (await b.sonner()) n++;
  R.borne = [n, b.sondes, b.dernier()[2]];

  b = banc([http(429, 60), 'donnees']);
  b.chargeur.charger(); await tour();
  R.attente429 = b.minuteries[0][1];
  b.t = 30000; b.chargeur.reessayer(); await tour(); R.boutonPendantAttente = [b.appels, b.dernier()[2]];
  b.t = 61000; b.chargeur.reessayer(); await tour(); R.boutonApresAttente = [b.appels, b.affichees.length];

  b = banc(['donnees'], { appliquer: () => { throw new TypeError('dessin'); } });
  b.chargeur.charger(); await tour();
  R.defautDAffichage = [b.dernier()[1], b.minuteries.length, b.signalees];

  b = banc([http(403)]); b.chargeur.charger(); await tour(); R.refusSansEssai = b.minuteries.length;
  dire('RESULTAT ' + JSON.stringify(R));
})();
'''


# En intégration continue (variable CI), un moteur manquant est un ÉCHEC : ces tests ne doivent pas être ignorés sans le voir.
@unittest.skipIf(MOTEUR is None and not os.environ.get("CI"), "aucun moteur JavaScript (node ou jsc) : installez node")
class TestChargement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert MOTEUR, "aucun moteur JavaScript : ajouter node à l'intégration continue"
        code = OUTILS + (DOSSIER_MP / "chargement.js").read_text(encoding="utf-8") + SCENARIOS
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "essai.js"
            f.write_text(code, encoding="utf-8")
            r = subprocess.run([MOTEUR, str(f)], capture_output=True, text=True, timeout=60, encoding="utf-8")
        ligne = next((l for l in r.stdout.splitlines() if l.startswith("RESULTAT ")), None)
        assert ligne, r.stdout + r.stderr
        cls.r = json.loads(ligne[len("RESULTAT "):])

    def test_un_message_different_par_situation(self):
        cas = self.r["cas"]
        self.assertEqual({k: v[0] for k, v in cas.items()},
                         {"preparation404": "preparation", "preparation503": "preparation", "limite": "limite",
                          "serveur": "serveur", "refus": "refus", "reseau": "reseau", "illisible": "illisible", "vide": "vide"})
        self.assertEqual(self.r["affichage"], "affichage")
        titres = [v[1] for k, v in cas.items() if k != "preparation503"]
        self.assertEqual(len(titres), len(set(titres)))

    def test_une_erreur_n_est_jamais_dite_absence_de_donnees(self):
        for nom, (_, titre, _, _, texte) in self.r["cas"].items():
            if nom != "vide":
                self.assertNotRegex((titre + " " + texte).lower(), r"aucune donnée|absence de donnée", nom)
        self.assertIn("HTTP 500", self.r["cas"]["serveur"][4])
        self.assertIn("42 secondes", self.r["cas"]["limite"][4])

    def test_un_seul_chargement_puis_reprise_quand_pret(self):
        self.assertEqual(self.r["unSeulALaFois"], 1)
        self.assertEqual(self.r["sansPret"], [1, 1])                  # pas prêt : on sonde, on ne recharge pas
        self.assertEqual(self.r["repriseAutomatique"], [2, 2, 1, "pret", 0])

    def test_essais_bornes(self):
        n, sondes, texte = self.r["borne"]
        self.assertEqual((n, sondes), (30, 30))
        self.assertIn("arrêtés", texte)

    def test_le_bouton_respecte_l_attente_du_serveur(self):
        self.assertEqual(self.r["attente429"], 60000)
        appels, texte = self.r["boutonPendantAttente"]
        self.assertEqual(appels, 1)
        self.assertIn("Patientez encore 30 s", texte)
        self.assertEqual(self.r["boutonApresAttente"], [2, 1])

    def test_defaut_d_affichage_signale_sans_boucle(self):
        self.assertEqual(self.r["defautDAffichage"], ["affichage", 0, ["dessin"]])
        self.assertEqual(self.r["refusSansEssai"], 0)


if __name__ == "__main__":
    unittest.main()
