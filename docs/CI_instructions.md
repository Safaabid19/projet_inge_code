CI_instructions-md

Avant de commencer : il faut Git, et un terminal (sous Windows, Git Bash).

1. Sur GitHub, créer un dépôt privé et vide nommé carte-ci (sans README).

2. Récupérer le projet :

git clone https://github.com/romanecrmld/projet_ingenieurie_code.git carte-ci
cd carte-ci && git checkout ameliorations

3. Remplacer l'adresse du dépôt d'origine par celle de la copie, pour ne rien pouvoir y envoyer par erreur (remplacer PSEUDO) :

git remote set-url origin https://github.com/PSEUDO/carte-ci.git
git push -u origin ameliorations

4. Dans l'onglet Actions de carte-ci, attendre la fin. Résultat attendu :

tests et docker réussis ;
publier sur Render affiche « pas de hook : publication non tentée » ;
le job de téléchargement peut échouer si un site de données ne répond pas.

5. Vérifier qu'un test cassé bloque la suite :

printf 'import unittest\n\nclass Casse(unittest.TestCase):\n    def test_casse(self):\n        self.fail("essai volontaire")\n' > matieres_premieres/tests/test_zz_casse.py
git add matieres_premieres/tests/test_zz_casse.py && git commit -m "Essai : test casse" && git push

Attendu : tests échoue, docker et publier sont ignorés.

6. Annuler l'essai :

git revert --no-edit HEAD && git push

7. Facultatif : Actions → carte-matieres-premieres → Run workflow, branche ameliorations. Cela teste Linux, macOS, Windows et le cas sans Python, mais consomme nettement plus de minutes.

À renvoyer : le lien ou une capture de chaque exécution. N'ajouter aucun secret dans ce dépôt.

Cet essai vérifie les tests et le blocage, pas une vraie publication. Le quota gratuit de Safaa doit aussi être disponible (je ne peux pas le vérifier).