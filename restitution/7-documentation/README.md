# 7. Documentation

Section 7 de la consigne : un README qui permet de cloner, déployer, configurer et dépanner l'application.

Retour : [restitution](../README.md).

### 43. README à la racine réécrit
- **Fait** : [README.md](../../README.md), réécrit le 5 décembre 2026 (commit `684b002`) selon le plan d'une checklist (fusionnée depuis dans [avancement](../avancement/README.md)) : démarrage rapide en trois commandes, objectif et sources, architecture frontend / backend (schéma et comparaison des modes Docker et local), technologies, prérequis, clonage (dépôt privé, branche `romane-v2` tant qu'elle n'est pas fusionnée), procédure de déploiement, `deploy.sh` (commandes, options, codes de sortie), variables d'environnement, réseau et pare-feu, accès, arrêt et redémarrage, tableau des erreurs fréquentes, tests.
- **Pourquoi** : c'est le premier document que lira le professeur ; l'ancien renvoyait encore à `bash lancer_mp.sh`.
- **Vérifié** (5/12/2026) : les chiffres de l'objectif sur `data/mp.json` (75 matières, 66 avec un prix, dont 12 mensuels et 54 annuels) ; les variables du tableau dans `.env.example` ; les liens relatifs (contrôle du skill) ; le nombre de tests cité (104, mesuré ce jour). Ligne de l'erreur USGS corrigée le 5/12/2026 : le lien répond de nouveau.
- **Non vérifié** : les commandes n'ont pas été suivies par une personne extérieure ; le démarrage rapide (`git clone` sans `-b`) ne fonctionnera qu'après la fusion dans `main` . (Corrigé le 5 décembre 2026 : la réserve sur l'affichage de la carte après clonage est levée, le défaut du §41 étant corrigé, voir [§46](../6-verification-ci/README.md).)
