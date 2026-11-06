# Carte des matières premières (version v0)

Mini-projet : une carte du monde qui montre, pour chaque matière première, **la production et les réserves de chaque pays**, avec **son prix** et l'évolution de ce prix. Il reprend la méthode de la carte des conflits : un script bash télécharge, un script Python prépare, une page Leaflet affiche, le tout servi en local.

## Lancer

```bash
cd matieres_premieres
bash lancer_mp.sh
```

La carte s'ouvre sur <http://localhost:8001/carte_mp.html>. `Ctrl+C` l'arrête.

## Ce que montre la carte

- **Choix de la matière** : 75 minerais et métaux (cuivre, cobalt, lithium, terres rares, or, minerai de fer…). ★ = minerai critique selon l'USGS.
- **Choix de la mesure** : production 2025 ou réserves.
- **Couleur des pays** selon le volume, en échelle logarithmique, pour que les petits producteurs restent visibles à côté des géants. En gris : pas de donnée.
- **Clic sur un pays** : production, unité, part mondiale, rang, réserves.
- **Fiche de la matière** : total mondial, premiers producteurs, prix actuel, variation sur un an et courbe du prix.

## Données

| Donnée | Source | Licence | Couverture |
|---|---|---|---|
| Production et réserves par pays | [USGS Mineral Commodity Summaries 2026](https://www.usgs.gov/data/mineral-commodity-summaries-2026-data-release) | Domaine public (CC0) | 85 matières minérales, estimations 2025 |
| Prix mensuels mondiaux | [Banque mondiale, Pink Sheet](https://www.worldbank.org/en/research/commodity-markets) | CC BY 4.0 | 12 matières de la carte : aluminium, minerai de fer, cuivre, plomb, étain, nickel, zinc, or, platine, argent, phosphate, potasse. Jusqu'en octobre 2026 |
| Prix annuels | USGS (même fichier) | Domaine public | Les 54 autres matières : prix américain, 2021-2025 |
| Frontières | [Natural Earth](https://www.naturalearthdata.com/) 1:110m | Domaine public | 177 pays |

**Source proposée au départ** : [CommoPrices](https://www.data.gouv.fr/reuses/commoprices-le-portail-des-cours-de-matieres-premieres) est un portail commercial. Sa seule source publique déclarée est le jeu de données « Statistiques nationales du commerce extérieur » des douanes françaises, qui ne couvre que les échanges de la France. Pour une carte mondiale, on lui a préféré l'USGS et la Banque mondiale.

## Fichiers

| Fichier | Rôle |
|---|---|
| `lancer_mp.sh` | Point d'entrée : téléchargement, préparation, serveur local, ouverture de la carte |
| `telecharger.sh` | Télécharge les trois sources dans `data/brut/` (`--force` pour tout retélécharger) |
| `python/preparer.py` | Lit l'USGS et la Banque mondiale, choisit la bonne ligne de production, relie les noms de pays, calcule parts et rangs, puis écrit `data/mp.json` |
| `python/lire_xlsx.py` | Lit un fichier Excel sans dépendance (bibliothèque standard) |
| `carte_mp.html` | La carte Leaflet |
| `data/` | Données téléchargées et préparées (ignorées par git) |

## Limites de la v0

- **Pas de produits agricoles ni d'énergie par pays** : l'USGS ne couvre que les minerais. Les prix du pétrole, du gaz, du blé ou du café existent dans la Pink Sheet, mais il faudrait ajouter la FAO (agriculture) et l'Energy Institute (énergie) pour les volumes par pays.
- **Le prix est mondial, pas par pays.** Un prix par pays d'origine se calculerait à partir des statistiques du commerce extérieur (valeur ÷ quantité), comme le fait CommoPrices avec les douanes françaises, ou avec UN Comtrade.
- **Les prix annuels USGS** sont des prix du marché américain et leurs unités varient (dollars par tonne, par kilogramme, par livre…).
- **Données confidentielles** : l'USGS masque certains pays (« W ») ; ils apparaissent en gris.
- **Bahreïn** est trop petit pour figurer sur un fond de carte à cette échelle.
