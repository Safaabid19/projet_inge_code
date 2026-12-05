# Test — Port déjà utilisé

**Système** : macOS 15.5

## Résultat

| Étape | Cmd | Sortie | Résultat |
|-------|-----|--------|---------|
| 1re tentative | `./deploy.sh --local start` | Serveur démarre (processus 19165) | ✅ |
| 2e tentative | `./deploy.sh --local start` | `[deploy] déjà démarrée (processus 19165) : http://localhost:8001/` | ✅ |

## Conclusion

Le script détecte correctement que le serveur local est déjà actif et :
- ✅ Affiche un message clair (processus ID visible)
- ✅ Ne relance pas de bout en bout
- ✅ N'affiche pas d'erreur, mais un statut informatif
