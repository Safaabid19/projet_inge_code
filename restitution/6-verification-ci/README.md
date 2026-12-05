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

### 41. Exécution du 5 décembre 2026 : échec des tests sur les trois systèmes (*corrigé le 5 décembre 2026, voir §46*)
- **Fait** : le commit `684b002` (« changements », poussé le 5/12/2026) a déclenché l'exécution `47533490869` du workflow. Les trois jobs `tests` (Ubuntu, macOS, Windows) échouent sur un seul test, `test_leaflet_local_avec_empreinte_exacte` : l'empreinte calculée sur `vendor/leaflet/leaflet.css` (`M3v8…`) ne correspond pas à celle inscrite dans `carte_mp.html` (`p4Nx…`). Les jobs Docker, qui dépendent des tests, n'ont pas tourné.
- **Cause** : le fichier `leaflet.css` publié par Leaflet a des fins de ligne Windows (661 lignes en CRLF). La règle `*.css text eol=lf` de [.gitattributes](../../.gitattributes) les a converties en LF dans le dépôt ; la copie de travail du Mac garde le fichier d'origine, d'où des tests verts en local. `leaflet.js` n'est pas touché (empreinte identique dans le dépôt et en local).
- **Conséquence** : sur **tout clonage du dépôt**, le navigateur refusera `leaflet.css` (empreinte d'intégrité différente) et la carte s'affichera sans la mise en forme de Leaflet. Le problème vient d'apparaître avec ce commit ; le test l'a détecté, ce qui était son but.
- **Vérifié** (5/12/2026) : `gh run view 47533490869 --log-failed` (même erreur sur les trois systèmes) ; empreintes SHA-256 du fichier local et de sa version dans `HEAD` ; `git check-attr` (`text: set`, `eol: lf`).
- **Correction proposée, faite depuis (§46)** : ajouter `matieres_premieres/vendor/** -text` à `.gitattributes`, réenregistrer le fichier d'origine (`git add --renormalize`), puis vérifier l'empreinte du fichier extrait d'un clone et relancer le workflow.
- **Non vérifié** : jobs Docker et téléchargement réel sur ce commit (non exécutés).

### 42. Robustesse : replis et tests de panne (commités le 5 décembre 2026)
- **Fait** (commit `684b002`) : affichage d'une erreur avec bouton « Réessayer », `/sante` détaillé, secours de l'API de change par la BCE, carte utilisable sans Internet (Leaflet servi par la carte), versions gardées des fichiers téléchargés et `--restaurer`, copie de secours du fichier USGS (`matieres_premieres/secours/`), alertes de panne (`ALERTE_URL`), délais sur les téléchargements, fermeture des connexions muettes (60 s). Détail et preuves : [replis réalisés](../amelioration_actions_repli.md), [mécanismes et délais](../mecanismes_repli_erreurs.md).
- **Tests de panne rejoués sur un Mac (macOS 15.5)**, du 14 au 29 novembre 2026 : [Docker indisponible](../test_docker_indisponible.md), [port occupé](../test_port_occupe_local.md), [API indisponible](../test_api_indisponible.md), [erreurs réseau](../test_erreurs_reseau.md), [sécurité du frontend](../test_securite_frontend.md), [redémarrage des conteneurs](../test_redemarrage_conteneurs.md), [reproductibilité](../test_reproductibilite.md), [pare-feu ufw réel dans des conteneurs](../test_pare_feu.md).
- **Vérifié** : 104 tests en local le 5/12/2026 (1 ignoré : Docker présent) ; le lien de téléchargement USGS répond de nouveau le 5/12/2026 (fichier identique à la copie de secours).
- **Non vérifié** : la CI de ce commit a échoué (§41) ; envoi réel d'une alerte vers ntfy ; test 2.2 (port occupé en mode Docker).

### 46. Correction vérifiée : CI verte le 5 décembre 2026
- **Fait** : règle `matieres_premieres/vendor/** -text` ajoutée à la fin de [.gitattributes](../../.gitattributes), pour que Git garde les fichiers de Leaflet octet pour octet ; `leaflet.css` réenregistré avec ses fins de ligne d'origine (`git add --renormalize`). Commit `6c1749c`, poussé le 5/12/2026 avec `f9ceb60` (interface), `f62278d` (lexique des pays) et `368971c` (restitution).
- **Pourquoi** : corriger l'échec du §41 ; sans cela, la carte s'affichait sans la mise en forme de Leaflet après un clonage.
- **Vérifié** (5/12/2026) :
  - avant le commit, empreinte SHA-256 de `leaflet.css` dans l'index (`git show :matieres_premieres/vendor/leaflet/leaflet.css | openssl dgst -sha256 -binary | base64`) identique à celle de `carte_mp.html` : `p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=` ; `leaflet.js` inchangé ;
  - 109 tests en local (1 ignoré : Docker présent) ;
  - exécution `47536588602` du workflow (commit `368971c`), **5 jobs verts** : tests Ubuntu (23 s), macOS (7 min 57 s), Windows (1 min 7 s) ; Docker construction, lancement et durcissement (54 s) ; Docker téléchargement réel et actualisation (1 min 57 s). Vu avec `gh run watch` et `gh run view`.
- **Non vérifié** : l'affichage de la carte dans un navigateur à partir d'un vrai clone (le test automatique compare l'empreinte du fichier extrait par la CI, ce qui couvre ce cas sans l'observer à l'écran).
