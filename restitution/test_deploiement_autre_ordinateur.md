# Test Déploiement — Accès depuis un autre ordinateur

**Système testé** : macOS 15.5

| Étape | Sous-étape | Résultat | Date exécution | Cmd terminal | Sortie cmd terminal |
|-------|-----------|---------|-----------------|----------------|-------------------|
| Test déploiement autre ordinateur | Vérifier version macOS | ✅ | 2026-11-14 | `sw_vers` | ProductVersion: 15.5, BuildVersion: 24F74 |
| Test déploiement autre ordinateur | Vérifier adresse IP | ✅ | 2026-11-14 | `ipconfig getifaddr en0` | (adresse confidentielle) |
| Test déploiement autre ordinateur | Démarrer serveur (0.0.0.0) | ✅ | 2026-11-14 | `HOTE=0.0.0.0 ./deploy.sh restart` | [deploy] carte démarrée : http://localhost:8001/ ; [deploy] attention : la carte est visible depuis le réseau (adresse d'écoute 0.0.0.0) |
| Test déploiement autre ordinateur | Tester accès depuis téléphone | ✅ | 2026-11-14 | (navigateur téléphone : http://\<IP\>:8001/) | Serveur répond correctement |
| Test déploiement autre ordinateur | Affichage carte et prix | ✅ | 2026-11-14 | — | Carte chargée, prix affichés en euros |

Procédure suivie : [test-autre-ordinateur](test-autre-ordinateur/README.md). Ce compte rendu reste la **seule trace** du test depuis un téléphone (14/11/2026) ; un second ordinateur n'a pas encore été essayé.
