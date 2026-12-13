# Thème sombre de la carte

[Retour au sommaire](README.md)

> **Méthode en bref** : maquette fournie par l'utilisatrice comme cible ; couleurs regroupées en variables CSS ; rampe de couleurs de la carte contrôlée par calcul (clarté OKLab décroissante, écart avec le gris « absence de données ») ; rendu vérifié par captures d'écran de Chrome sans fenêtre.

- **Fait** ([carte_mp.css](../../matieres_premieres/carte_mp.css), [carte_mp.js](../../matieres_premieres/carte_mp.js), [carte_mp.html](../../matieres_premieres/carte_mp.html), commit `71e8bb5`) :
  - mer bleu nuit, pays sans données en ardoise, panneaux arrondis translucides, boutons de zoom, infobulles et légende au même thème ;
  - rampe beige → bordeaux (6 teintes) ; noms des pays en sombre sur les deux teintes claires, en blanc sur les autres ;
  - nouvelle icône ([favicon.svg](../../matieres_premieres/favicon.svg)), affichée aussi dans l'en-tête ;
  - choix « Production / Réserves » en bouton à deux positions ;
  - mention « Leaflet » retirée de la carte (`setPrefix(false)` ; la licence BSD-2 reste dans `vendor/leaflet/LICENSE`) ; seule « Frontières et mers : Natural Earth » reste.
- **Vérifié** (12/12/2026) : clarté OKLab de 0,92 à 0,44, décroissante ; écart de couleur avec le gris d'au moins 18 ; captures de la carte (perlite, cuivre) ; tests statiques de la page passés.
- **Non vérifié** : la teinte la plus foncée a un contraste faible avec le gris (1,5:1, distinguée par la teinte, pas par la clarté) ; le validateur de palette du skill dataviz n'a pas pu tourner (Node.js absent) ; rendu non regardé sous Firefox, Safari ni sur téléphone.
