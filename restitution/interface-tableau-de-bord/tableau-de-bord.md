# Tableau de bord

[Retour au sommaire](README.md)

> **Méthode en bref** : nouvelle page statique, sans bibliothèque, qui lit les mêmes données que la carte (`data/mp.json`, `/api/change`) ; filtres sur une rangée qui règlent tout le reste ; graphiques SVG dessinés en JavaScript avec valeur au survol et tableau des données ; même politique de sécurité que la carte ; état gardé dans l'adresse pour que les liens de la carte ouvrent la bonne vue.

- **Fait** ([dashboard_mp.html](../../matieres_premieres/dashboard_mp.html), [dashboard_mp.js](../../matieres_premieres/dashboard_mp.js), [dashboard_mp.css](../../matieres_premieres/dashboard_mp.css), commit `71e8bb5`) :
  - filtres : matière, pays, période ;
  - chiffres clés : dernier prix, prix moyen et évolution sur la période, plus bas et plus haut, production mondiale (et 2024 → 2025), pays choisi ou concentration des 3 premiers ;
  - courbe des prix en €/t (réticule et bulle au survol, tableau dépliable des valeurs d'origine) ;
  - 10 premiers producteurs en barres cliquables (le pays choisi reste visible et mis en évidence) ;
  - « Sources et méthode » : libellé d'origine du prix et sa traduction, calcul de conversion, liens vers l'USGS, la Banque mondiale, Frankfurter, la BCE, Natural Earth, limites des données.
- **Serveur** : les trois fichiers ajoutés à la liste fermée de [serveur.py](../../matieres_premieres/python/serveur.py) et à [nginx.conf](../../matieres_premieres/nginx.conf) ; `deploy.sh --smoke` les contrôle (commit `6773d56`).
- **Vérifié** (12/12/2026) : captures (perlite avec la Turquie ; cuivre, 71 mois) ; 5 tests ajoutés (`TestTableauDeBord` : pas de script en ligne, même CSP, ressources servies par Python et nginx, aucun secret, liens entre les pages, tableau de données).
- **Non vérifié** : affichage sur téléphone (règles prévues sous 900 px, non regardées) ; navigateurs autres que Chrome ; `nginx.conf` jamais exécuté.
