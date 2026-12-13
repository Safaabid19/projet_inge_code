# Prix retrouvés

[Retour au sommaire](README.md)

> **Méthode en bref** : pour chaque matière sans prix, recherche dans le fichier USGS (`usgs_mcs2026.csv`) d'une ligne « Price » publiée sous un autre nom de matière ; ajout d'une table de correspondance dans `preparer.py` et de la conversion d'unité manquante ; contrôle des valeurs obtenues et des matières restant sans prix.

- **Fait** ([preparer.py](../../matieres_premieres/python/preparer.py), table `PRIX_AUTRE_NOM`, commit `127c117`) :

  | Matière | Prix publié sous | Dernier prix (2025) |
  |---|---|---|
  | Feldspath et syénite néphélinique | « Feldspar » (prix du feldspath seul) | 110 $/t |
  | Éponge de titane | « Titanium sponge metal » (casse différente) | 12 $/kg |
  | Diamant industriel | « Diamond (Bort, grit, and dust and powder…) » | 0,21 $/carat, converti à raison de 1 carat = 0,2 g |

- **Barytine, chrome, ciment** : avaient déjà un prix (signalés manquants dans la liste de tâches) ; vérifié dans `data/mp.json` (barytine : 210 $/t en 2025).
- **Toujours sans prix (6)** : hélium, wollastonite, composés de magnésium (aucune ligne de prix), vermiculite (« NA »), pierres précieuses (« variable »), zéolithes (fourchette 50–300 $/t, non chiffrable en un seul nombre).
- **Vérifié** (12/12/2026) : `preparer.py` écrit « 75 matières, dont 69 avec un prix » ; valeurs lues dans `mp.json` ; tests passés.
- **Non vérifié** : le diamant industriel converti en €/t donne environ 931 000 €/t (0,21 $/carat × 5 000 000 carats par tonne × taux moyen 2025), juste mais peu parlant (affichage par carat non fait) ; la fourchette des zéolithes n'est pas affichée.
