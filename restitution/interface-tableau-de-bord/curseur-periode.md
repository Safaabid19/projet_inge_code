# Curseur de période

[Retour au sommaire](README.md)

> **Méthode en bref** : deux curseurs HTML superposés (début, fin) sur une même piste ; la période filtre les séries de prix ; l'année de production est déduite de la fin de période (2025, ou 2024 si la période s'arrête avant) ; période partagée par l'adresse (`?debut=&fin=`) et le stockage local du navigateur ; message propre à chaque matière quand la période inclut 2026.

- **Fait** ([carte_mp.js](../../matieres_premieres/carte_mp.js), [dashboard_mp.js](../../matieres_premieres/dashboard_mp.js), commits `71e8bb5` et `55445ff`) :
  - bornes : 2021 à la dernière année de prix connue (2026) ;
  - carte : prix, courbe et encart limités à la période ; couleurs et légende sur 2024 ou 2025 ;
  - tableau de bord : mêmes règles, et la période choisie revient sur la carte (et inversement) ;
  - si la période va jusqu'en 2026 : « pas de production 2026 publiée » ; pour le prix, « mensuels jusqu'en nov. 2026 » (12 matières) ou « pas de données 2026 non plus, dernier prix publié en 2025 » (les autres).
- **Vérifié** (12/12/2026) : captures du tableau de bord sur 2021–2026 pour la perlite et le cuivre (les deux messages) et de la carte sur 2022–2024 (bascule sur 2024).
- **Non vérifié** : déplacement des poignées à la souris ou au doigt (seul l'affichage a été regardé) ; aspect des poignées sous Firefox.
