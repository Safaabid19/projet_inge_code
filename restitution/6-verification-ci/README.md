# 6. Vérification sur GitHub Actions (portabilité et robustesse)

[Restitution](../README.md) · [État des cases cochées](../avancement/README.md)

Section 6 de la consigne : ce que le workflow GitHub a vérifié sous Ubuntu, macOS et Windows. Travail du 11 novembre 2026, branche `romane-v2`. Les numéros de paragraphe (§) se suivent d'un dossier à l'autre.

## Résultat du workflow GitHub

### 34. Première exécution réussie
- Le workflow a été exécuté sur le commit `b0e0cf8` (exécution n°2) : **les cinq jobs sont verts**, durée totale 5 min 53 s : `tests` sous Ubuntu, macOS et Windows ; `docker (construction, lancement, durcissement)` en 36 s ; `docker (téléchargement réel et actualisation)` en 2 min.
- **La première exécution (n°1, commit `e6ae6e7`) avait un job rouge** : `test_syntaxe_bash` sur Windows. Cause : un test lançait `bash` par son nom ; sous Windows, ce nom désigne le `bash.exe` de WSL (dans `System32`), qui échoue sans distribution installée. Corrigé au commit `b0e0cf8` (chemin complet obtenu par `shutil.which`). Ce n'était pas un défaut du script d'entrée.
- Ce que cela vérifie, qui ne l'était pas : construction de l'image, lancement et état « healthy », utilisateur non root, système de fichiers en lecture seule avec volume et `/tmp` en écriture, capacités retirées, image sans `.env` ni autre projet, redémarrage, arrêt propre en moins de 10 s (code 0), `./deploy.sh --docker --smoke`, téléchargement réel depuis un conteneur, appel de l'API de change par le serveur, actualisation périodique (réglée à 90 s), données conservées après redémarrage.
- Ce qui reste hors de cette preuve : j'ai vu le résultat global et les noms des jobs, pas le détail de chaque étape ; l'étage de téléchargement ne bloque pas le reste par conception ; rien n'a été testé sous Docker en local ni sur macOS à la main ; les avertissements du workflow (Node.js 20 en fin de support pour `actions/checkout@v4` et `actions/setup-python@v5`) sont sans effet aujourd'hui mais demanderont une mise à jour des versions.

### 35. Le workflow contrôle maintenant le bit exécutable
- L'étage `tests` vérifie que `deploy.sh`, `outils.sh`, `docker/entrypoint.sh`, `matieres_premieres/lancer_mp.sh` et `matieres_premieres/telecharger.sh` sont en `100755` dans Git ; les `chmod +x` du workflow sont supprimés, donc `./deploy.sh` est lancé comme le ferait quelqu'un qui vient de cloner. Ce changement n'a pas encore tourné.
