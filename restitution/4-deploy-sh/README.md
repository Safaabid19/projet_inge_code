# 4. Le script `deploy.sh`

[Restitution](../README.md) · [État des cases cochées](../avancement/README.md)

Section 4 de la consigne : démarrer, arrêter, redémarrer, tester le déploiement. Travail du 11 novembre 2026, branche `romane-v2`. Les numéros de paragraphe (§) se suivent d'un dossier à l'autre.

## Étape 4 : `deploy.sh` (section 4 de la consigne)

### 29. Le script
[deploy.sh](../../deploy.sh) à la racine : `./deploy.sh` démarre la carte ; `stop`, `restart`, `status`, `logs` ; options `--docker`, `--local`, `--smoke`, `--sans-donnees`, `--aide`.
- **Choix du mode** : Docker si installé **et** démarré (`docker info`, `docker compose version`), sinon repli en local avec un avertissement. Pour `stop`, `status` et `logs`, le script retrouve le mode qui tourne.
- **Mode local** : vérifie `curl` et Python ≥ 3.8 ; refuse si le port est pris (code 3) ; crée `.venv` seulement si `requirements.txt` liste une dépendance ; télécharge, prépare les données, appelle l'API de change (erreurs non fatales signalées) ; lance `python/serveur.py` en arrière-plan, enregistre le processus dans `.run/` ; attend jusqu'à 20 s que `/sante` réponde, sinon affiche la fin du journal, nettoie et sort en erreur (code 4). L'arrêt tue le processus et ses fils (sous Windows : `taskkill` sur le vrai numéro de processus), sans laisser le port occupé.
- **Mode Docker** : `docker compose up -d --build --wait` (attend l'état « healthy »), `docker compose down` pour l'arrêt ; si le conteneur ne devient pas sain, affiche le journal et sort en erreur.
- **`--smoke`** : démarre, vérifie 12 réponses, 10 sans données (`/sante`, `/`, CSS, JS, Leaflet, icône en 200 ; `/.env`, `/python/preparer.py`, `/telecharger.sh`, `/data/` en 404 ; avec données, `/data/mp.json` et `/api/change` en 200 ; corrigé le 29 novembre 2026, Leaflet et l'icône ayant été ajoutés), arrête, et sort en 0 seulement si tout est bon. Un arrêt est garanti même si le test est interrompu (`trap`).
- **Erreurs** : `set -euo pipefail`, quatre codes de sortie distincts, option inconnue ou port invalide refusés avec l'aide.

### 30. Corrections trouvées en testant
- `outils.sh` contenait un vrai caractère retour chariot dans un `$'\r'` ; remplacé par `$(printf '\r')`, plus sûr. Détecté par le nouveau test sur les fins de ligne.
- `outils.sh` n'avait pas de ligne `#!` ; ajoutée (le fichier reste fait pour être chargé avec `. ./outils.sh`).
- `telecharger.sh` (de la branche de Romane) était en fins de ligne Windows sur le disque à cause de la configuration `core.autocrlf` de cette machine, alors que Git le stocke en Unix. Je l'ai ré-extrait pour qu'il suive `.gitattributes` (fichier non modifié, rien de perdu). Une personne qui clone sous Windows avec le `.gitattributes` ajouté obtient des scripts en fins de ligne Unix.

### 31. Tests réalisés (tous réels, en mode local sous Windows)
- Smoke sans données et avec données (10 contrôles, code 0) ; le port est libéré ensuite.
- Démarrage, redémarrage et arrêt ; second démarrage refusé proprement (« déjà démarrée ») ; `status` ; arrêt sans rien en cours (code 0).
- Port occupé par un autre programme : code 3 et message. Port invalide : code 2. `--docker` sans Docker : code 1 et message ; mode automatique sans Docker : repli en local avec avertissement.
- [tests/test_deploy.py](../../matieres_premieres/tests/test_deploy.py) : 12 tests qui lancent le vrai script (13 au 5/12/2026, avec le contrôle de `.env.example`) (port libre et dossier d'exécution temporaires pour ne pas toucher à un déploiement de l'utilisateur) ; contrôles de shebang, de fins de ligne Unix, de syntaxe `bash -n`, de gestion d'erreurs, d'absence de chemin de machine. **70 tests au total, tous passent** (environ 27 s : les lancements réels de serveur coûtent ; les anciens tests tournent en 1 s). Corrigé le 29 novembre 2026 : jusque-là, le nettoyage de ces tests (et de ceux de `test_reseau.py`) arrêtait aussi un déploiement Docker en cours ; il se limite désormais au mode local (`stop --local`).

### 32. Workflow GitHub
- Les trois systèmes (Ubuntu, macOS, Windows) exécutent maintenant `./deploy.sh --local --smoke --sans-donnees` ; l'étage Docker exécute aussi `./deploy.sh --docker --smoke --sans-donnees`. Rien de cela n'a encore tourné.

### 33. Ce qui n'est pas vérifié
- **Le mode Docker de `deploy.sh`** : jamais exécuté (pas de Docker).
- **Linux et macOS** : le script évite les commandes propres à un système, mais seul Windows (Git Bash) a servi ; le workflow le vérifiera.
- **Le bit exécutable** dans Git (voir le [document d'avancement](../avancement/README.md)) : à enregistrer au commit.
- **La branche `.venv`** (dépendance externe) : écrite, jamais exercée.
- L'actualisation périodique des données en mode local : absente (le mode Docker l'a, toutes les 24 h).
