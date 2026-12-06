  

# Actions restantes — Décomposition en sous-actions

## 1. ✅ Tester le comportement lorsque Docker est indisponible

### Objectif

Vérifier que le script `deploy.sh` détecte l'absence de Docker et bascule vers le mode local sans crash.

### Sous-actions

- [X] **1.1** Arrêter Docker Desktop ✅

  - Docker indisponible sur cette machine (Homebrew)
- [X] **1.2** Exécuter `./deploy.sh --docker start` (forcer le mode Docker) ✅

  - Résultat : message d'erreur clair "Docker n'est pas disponible"
  - Copie complète enregistrée
- [X] **1.3** Exécuter `./deploy.sh start` (mode auto) ✅

  - Résultat : détecte l'absence de Docker et bascule en mode local
  - Serveur démarre en Python
  - Copie complète enregistrée
- [X] **1.4** Vérifier le fonctionnement du serveur local ✅

  - Carte s'affiche correctement
  - Prix en euros visibles
- [X] **1.5** Arrêt et redémarrage Docker (N/A - Docker non installé)

### Fichier de résultat

✅ [`restitution/test_docker_indisponible.md`](test_docker_indisponible.md)

---

## 2. ✅ Tester le comportement lorsqu'un port est déjà utilisé

### Objectif

Vérifier que le script détecte un port occupé et propose une solution claire.

### Sous-actions

- [X] **2.1** ✅ FAIT — Port occupé en mode local
- [X] **2.2** Tester en mode Docker

  - `./deploy.sh start` (mode Docker actif)
  - Lancer une deuxième fois : `./deploy.sh start`
  - Résultat attendu : message indiquant que le conteneur est déjà actif
- [X] **2.3** Tester sur un port alternatif ✅

  - `PORT_MP=8011 ./deploy.sh start`
  - Carte fonctionne sur `http://localhost:8011/`
  - Arrêt réussi

### Fichier de résultat

✅ [`restitution/test_port_occupe_local.md`](test_port_occupe_local.md)

---

## 3. ✅ Tester le comportement lorsqu'une API est indisponible

### Objectif

Vérifier que l'application gère correctement l'indisponibilité de l'API GDELT ou de l'API de change.

### Sous-actions

- [X] **3.1** Lancer le serveur en mode sans données ✅

  - `SANS_DONNEES=1 ./deploy.sh start`
  - Carte fonctionne en mode démo
  - Copie enregistrée
- [X] **3.2** Vérifier les logs pour les erreurs API ✅

  - `./deploy.sh logs` consulté
  - Pas d'erreur en mode normal (APIs disponibles)
- [X] **3.3** Tester l'API de change indisponible ✅

  - Simulé avec `CHANGE_API_URL="https://httpbin.org/status/500"`
  - Comportement de repli : prix en dollars seulement
  - Restauré et vérifié en euros
- [X] **3.4** Tester GDELT indisponible ✅

  - Données retéléchargées automatiquement
  - Serveur démarre sans erreur
  - Idempotence confirmée

### Fichier de résultat

✅ [`restitution/test_api_indisponible.md`](test_api_indisponible.md)

---

## 4. Vérifier la gestion des erreurs réseau

### Objectif

S'assurer que l'application tolère les pertes de connexion et les timeouts réseau.

### Sous-actions

- [X] **4.1** Vérifier les timeouts de connexion API ✅ (voir `mecanismes_repli_erreurs.md`, partie 2)

  - Consulter `matieres_premieres/python/api_change.py` et `telecharger.sh`
  - Vérifier la présence de timeouts (ex. 5-10 secondes)
  - Vérifier les mécanismes de repli en cas d'erreur
  - Documenter : timeouts trouvés ? replis configurés ?
- [X] **4.2** Tester un appel API lent ✅ (`/api/change` 2 ms, `mp.json` 12 ms)

  - Lancer le serveur en mode normal
  - Ouvrir les DevTools du navigateur (F12)
  - Aller à l'onglet Network
  - Observer les temps de réponse de `/api/change` et `/data/mp.json`
  - Résultat attendu : réponses < 5 secondes
  - Copier les temps observés
- [X] **4.3** Vérifier les messages d'erreur dans la console JavaScript ✅ (aucune erreur « Uncaught »)

  - Ouvrir DevTools (F12) → Console
  - Recharger la page
  - Noter toute erreur affichée (il ne doit pas y avoir d'erreur non gérée)
  - Copier la sortie console
- [X] **4.4** Tester la résilience : interrompre la connexion réseau ✅

  - Lancer le serveur : `./deploy.sh start`
  - Ouvrir la carte dans le navigateur
  - Désactiver temporairement le Wi-Fi (ou utiliser DevTools : mode offline)
  - Essayer de faire une action (déplacer la carte, cliquer sur un pays)
  - Résultat attendu : message utilisateur clair ou dégradation gracieuse
  - Rétablir la connexion

### Fichier de résultat

✅ [`restitution/test_erreurs_reseau.md`](test_erreurs_reseau.md) (4.1 à 4.4 faits)

---

## 5. Vérifier qu'aucune information sensible n'est exposée dans le frontend

### Objectif

S'assurer que les clés API, chemins secrets et données sensibles ne sont pas visibles au client.

### Sous-actions

- [X] **5.1** Inspecter les fichiers serveur ✅ (voir `test_securite_frontend.md`)

  - Vérifier que `matieres_premieres/python/serveur.py` ne divulgue pas les clés API
  - Vérifier que `.env` n'est pas servi publiquement
  - Tester : `curl http://localhost:8001/.env` → doit retourner 404
  - Copier la sortie
- [X] **5.2** Vérifier que les fichiers Python ne sont pas accessibles

  - Tester : `curl http://localhost:8001/python/api_change.py` → doit retourner 404
  - Tester : `curl http://localhost:8001/python/preparer.py` → doit retourner 404
  - Tester : `curl http://localhost:8001/python/serveur.py` → doit retourner 404
- [X] **5.3** Inspecter le code JavaScript du frontend

  - Ouvrir DevTools (F12) → Sources
  - Chercher des clés API, tokens, ou secrets dans les fichiers JavaScript
  - Résultat : aucune clé API ne doit être visible
  - Copier ce qu'on trouve (ou confirmer qu'il n'y a rien)
- [X] **5.4** Vérifier les en-têtes HTTP

  - Ouvrir DevTools → Network
  - Recharger la page
  - Cliquer sur une requête (ex. `mp.json`)
  - Vérifier les en-têtes de réponse
  - Résultat : pas de clés API, secrets ou chemins absolus exposés
  - Copier les en-têtes pertinents
- [X] **5.5** Vérifier que les données sensibles ne sont pas dans les logs Docker

  - `./deploy.sh logs | grep -i "api\|secret\|key\|password"`
  - Résultat : aucune ligne suspecte
  - Copier les lignes trouvées (s'il y en a)

### Fichier de résultat

Enregistrer dans : `restitution/test_securite_frontend.md`

---

## 6. Tester le redémarrage des conteneurs

### Objectif

Vérifier que les conteneurs Docker redémarrent correctement et que les données persistent.

### Sous-actions

- [X] **6.1** Arrêter et redémarrer le conteneur

  - `./deploy.sh stop`
  - `./deploy.sh start`
  - Ouvrir la carte dans le navigateur
  - Résultat : la carte fonctionne comme avant
  - Copier la sortie du terminal
- [X] **6.2** Redémarrer via `docker restart`

  - `docker restart carte-matieres-premieres`
  - Attendre 10 secondes
  - Ouvrir `http://localhost:8001/`
  - Résultat : la carte répond immédiatement
  - Vérifier que les données sont intactes (même nombre de pays, même prix)
- [X] **6.3** Vérifier la persistance des volumes Docker

  - `docker inspect carte-matieres-premieres | grep -i "mounts" -A 20`
  - Vérifier que le volume de données persiste
  - Supprimer le conteneur puis le relancer
  - `./deploy.sh stop && ./deploy.sh start`
  - Vérifier que les données sont toujours là
- [X] **6.4** Tester le redémarrage avec données modifiées

  - Lancer le serveur : `./deploy.sh start`
  - Ouvrir la carte et noter un prix
  - Arrêter : `./deploy.sh stop`
  - Lancer à nouveau : `./deploy.sh start`
  - Vérifier que le prix est identique (données persistantes)

### Fichier de résultat

Enregistrer dans : `restitution/test_redemarrage_conteneurs.md`

---

## 7. ✅ Vérifier la reproductibilité du déploiement

### Objectif

S'assurer qu'on peut déployer la carte de manière fiable, depuis zéro ou après redémarrage, sans erreurs.

### Sous-actions

- [X] **7.1** Déploiement from scratch ✅

  - Arrêt, suppression données, relance
  - Téléchargement complet réussi
  - Serveur démarre sans erreur
  - Carte accessible à `http://localhost:8001/`
- [X] **7.2** Vérifier la cohérence des données ⚠️

  - Incohérences observées : manque de prix, noms non traduits, réserves limitées
  - Causes : sources USGS/Banque mondiale (limitation connue)
  - Données globales stables
- [X] **7.3** Plusieurs redémarrages consécutifs ✅

  - 3 redémarrages exécutés : tous réussis
  - Données réutilisées (pas de re-téléchargement inutile)
  - Pas de corruption
- [X] **7.4** Idempotence du déploiement ✅

  - Relancer quand actif → "déjà démarrée (processus XXXXX)"
  - Pas d'erreur, pas de redémarrage inutile
  - Serveur reste stable (`./deploy.sh status` OK)
- [X] **7.5** Port différent ✅

  - Comportement correct : empêche 2 serveurs simultanés
  - Raison : protection contre la corruption de données
  - Non un bug, mais une sécurité

### Fichier de résultat

✅ [`restitution/test_reproductibilite.md`](test_reproductibilite.md)

---

## Priorité d'exécution recommandée

1. **CRITIQUE** (faire en premier)

   - 7. Reproductibilité du déploiement
   - 2. Port déjà utilisé (Docker)
   - 1. Docker indisponible
2. **IMPORTANT** (faire après)

   - 6. Redémarrage des conteneurs
   - 5. Sécurité du frontend
   - 4. Gestion des erreurs réseau
3. **BONUS** (si temps disponible)

   - 3. API indisponible

---

## Synthèse

| Action                               | Priorité   | État                                                                     | Sous-actions                     |
| ------------------------------------ | ----------- | ------------------------------------------------------------------------- | -------------------------------- |
| Docker indisponible                  | 1           | ✅ Fait                                                                   | 5/5                              |
| Port occupé                         | 1           | ⏳ Partiel                                                                | 1/3 (2.1, 2.3 ✅ / 2.2 À faire) |
| Reproductibilité                    | 1           | ✅ Fait                                                                   | 5/5                              |
| **Frontend errors (Repli #1)** | **1** | **✅ Fait**                                                         | **1/1**                    |
| API indisponible                     | 3           | ✅ Fait                                                                   | 4/4 (3.1, 3.3, 3.4 ✅)           |
| Redémarrage conteneurs              | 2           | ✅ Fait ([test_redemarrage_conteneurs.md](test_redemarrage_conteneurs.md)) | 4/4                              |
| Erreurs réseau                      | 2           | ✅ Fait ([test_erreurs_reseau.md](test_erreurs_reseau.md))                 | 4/4                              |
| Sécurité frontend                  | 2           | ✅ Fait ([test_securite_frontend.md](test_securite_frontend.md))           | 5/5                              |
| **TOTAL**                      | —          | **29/30 ✅** (reste 2.2, optionnel)                                 | **30 sous-actions**        |

---

## Prochaines actions (priorisées le 2026-11-18)

1. ✅ **4** Erreurs réseau : fait (test Wi-Fi coupé réussi).
2. ✅ **5** Sécurité frontend : fait (5.1 à 5.5).
3. ✅ **6** Redémarrage conteneurs : fait (6.1 à 6.4).
4. Puis sections 7 et 8 du projet : README final, test sur un environnement propre, démonstration.

**Petites actions optionnelles (moins de 15 min chacune)** :

- 2.2 Port occupé en mode Docker : `./deploy.sh --docker start` deux fois, puis `PORT_MP=8011 ./deploy.sh --docker start`.
- ✅ CI : `timeout-minutes: 15` ajouté aux jobs `tests` et `docker` (commit `8444a9f`, 2026-11-29 ; ces jobs sont verts).
- ✅ Téléchargements : délais ajoutés aux 2 appels curl de `telecharger.sh` (2026-11-29, non commité ; serveur muet : abandon en 48 s ; 100 tests OK, 1 ignoré).
- ✅ **Résolu (2026-11-29)** : copie de secours versionnée `matieres_premieres/secours/usgs_mcs2026.csv` (fichier du 18/11/2026), utilisée par `telecharger.sh` quand le téléchargement échoue et qu'aucun fichier n'est présent ; 9 tests dans `tests/test_telecharger.py`. Constat d'origine : le téléchargement USGS (`sciencebase.gov`) répond 403 (2026-11-29, avec et sans les nouvelles options) et a échoué dans le job CI « téléchargement réel » du commit `8444a9f`. Sans fichier déjà présent, un déploiement propre ne peut pas préparer les données.

**Optionnel, plus long, mis de côté** : replis 9 et 10 ; chien de garde Docker ; étape 2 des délais (API de change).

---

## Modifications de l'interface (2026-11-18)

- [X] Panneau des prix repliable : bouton « ▲ Replier / ▼ Déplier » en tête du panneau (`carte_mp.html`, `carte_mp.css`, `carte_mp.js`). Syntaxe JavaScript vérifiée, tests OK ; affichage dans le navigateur à vérifier.
- [X] Titre « Cartographie des ressources stratégiques : production » dans l'onglet et en tête du panneau.
- [ ] Traduction en français des termes anglais : démarche dans [demarche_lexique_francais_anglais.md](demarche_lexique_francais_anglais.md). Pays : référence déjà dans le projet (111 sur 112). Matières, unités, libellés : en attente d'une référence validée.

---

## ✅ Tests finaux consignés (démarche du 2026-11-18)

Faits : fonctionnalités F1 à F8 et journal Docker (76 lignes, 0 erreur, healthy), voir [test_fonctionnalites.md](test_fonctionnalites.md).

### Fonctionnalités principales (navigateur, `http://localhost:8001/`, Cmd+Shift+R)

| #  | Action                                                       | Résultat attendu                                                                       |
| -- | ------------------------------------------------------------ | --------------------------------------------------------------------------------------- |
| F1 | Ouvrir la page                                               | Carte colorée sur le cuivre, panneau avec titre, légende en bas à droite             |
| F2 | Choisir 3 matières dans la liste (ex. Lithium, Or, Ciment)  | Couleurs, fiche, tableau des producteurs et légende changent à chaque fois            |
| F3 | Basculer « Production 2025 » / « Réserves »             | Couleurs et tableau changent ; « Absence de données » si la matière n'a pas de réserves |
| F4 | Cliquer sur un pays producteur, puis un pays sans production | Fenêtre avec production, part mondiale, rang ; sinon « Pas de production connue »    |
| F5 | Survoler un pays                                             | Contour renforcé                                                                       |
| F6 | Lire la fiche d'une matière à prix mensuel                 | Prix en dollars, prix en euros, variation sur un an, petite courbe                      |
| F7 | « ▲ Replier » puis « ▼ Déplier »                      | Le panneau se réduit au titre, puis revient                                            |
| F8 | Onglet de la page                                            | Titre « Cartographie des ressources stratégiques : production » et icône du globe   |

Consigner chaque ligne (✅ / ❌ + capture si ❌) dans `test_fonctionnalites.md`.

### Journal Docker (absence d'erreur Python)

```bash
docker compose logs --no-color > /tmp/journal.txt
wc -l < /tmp/journal.txt                                               # nombre de lignes lues
grep -c -E "Traceback|Exception|Error|ERREUR" /tmp/journal.txt         # attendu : 0
grep -E "\[entrypoint\]|\[alerte\]" /tmp/journal.txt                   # messages du démarrage et alertes éventuelles
docker inspect --format '{{.State.Health.Status}}' carte-matieres-premieres   # attendu : healthy
```

Lignes normales : requêtes `GET ... 200` ou `304`. Un `404` sur un chemin non prévu (ex. `/favicon.ico`) n'est pas une erreur du serveur. Consigner les 4 résultats dans `test_fonctionnalites.md`.
