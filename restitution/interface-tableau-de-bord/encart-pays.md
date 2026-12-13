# Encart d'un pays

[Retour au sommaire](README.md)

> **Méthode en bref** : la fenêtre qui s'ouvre au clic sur un pays est construite à l'ouverture par une fonction (`encartPays`), à partir de la matière, de l'année de production retenue et de la période du curseur ; le prix est présenté comme une référence de marché, la même pour tous les pays, avec sa source et un lien vers le tableau de bord.

- **Fait** ([carte_mp.js](../../matieres_premieres/carte_mp.js), commit `71e8bb5`) :
  - chiffres du pays : production de l'année, part mondiale, rang, réserves ;
  - prix sur la période : dernier prix, moyenne, évolution en %, petite courbe ;
  - source en clair (« USGS, prix annuel » ou « Banque mondiale, prix mensuel », suivie de la description traduite) et conversion en euros ;
  - bouton « Sources, chiffres et évolution détaillée → » vers `dashboard_mp.html?matiere=…&pays=…&debut=…&fin=…`.
- **Vérifié** (12/12/2026) : capture de l'encart Turquie, perlite, période 2022–2024 (production 2024 : 1 360 kt, 30 %, rang 2 ; prix 69,31 €/t ; +5,5 %) ; test statique `test_periode_partagee_et_liens_entre_les_pages`.
- **Non vérifié** : l'encart a été ouvert par un script temporaire (retiré ensuite), pas par un vrai clic ; aucun test automatique ne contrôle les calculs JavaScript.
