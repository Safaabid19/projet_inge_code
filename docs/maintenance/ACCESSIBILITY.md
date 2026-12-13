# Accessibilité, appareils et réseaux lents (lot 6, 13 décembre 2026)

Ce document sépare : les **corrections réalisées**, ce qui **n'a pas été testé**, les **limites à améliorer plus tard** et les
**anomalies ouvertes**. Contrôles faits en local (préproduction Docker, navigateur Chromium du volet intégré). **Aucun lecteur d'écran, ni Lighthouse,
ni Safari n'ont été utilisés** : ce document ne vaut pas audit de conformité.

## Corrections réalisées (vérifiées dans le navigateur intégré)

| Défaut constaté | Correction |
|---|---|
| au clavier, chaque pays prenait le focus **avant** le panneau : après 60 appuis sur Tab, le panneau n'était pas atteint | la carte vient après le panneau et le lien « Tableau de bord » dans la page ; les pays **restent** accessibles |
| les pays n'avaient pas de nom pour un lecteur d'écran | chaque forme est un bouton nommé (pays, valeur) |
| Échap ne fermait pas la fenêtre ouverte au clavier sur un pays | Échap la ferme |
| après Entrée sur un pays d'un classement, le focus était perdu | le focus reste sur le même bouton, qui annonce son état (`aria-pressed`) |
| textes gris à un contraste d'environ 4,1 (recommandé : 4,5) | couleur `--texte-3` éclaircie |
| boutons de zoom en anglais, carte et panneau sans nom, focus peu visible | « Zoomer », « Dézoomer », repères nommés, contour de focus |

Une première version du lot retirait les pays de l'ordre de tabulation : elle supprimait la fenêtre qu'Entrée ouvrait sur un
pays (part, rang, **réserves**, prix), que ni le classement ni le tableau de bord ne donnent ensemble. Abandonnée.

Parcours vérifié : panneau (matière, mesure, période, noms, liens, classement), tableau de bord, puis carte, zoom et pays.

## Limites à améliorer dans un lot ultérieur

D'après l'analyse du code ; **non essayé avec VoiceOver**.

- **La fenêtre d'un pays n'est pas annoncée** comme une boîte de dialogue, le focus n'y est pas déplacé, et son lien n'est
  atteint au clavier qu'après les pays suivants (déjà le cas avant ce lot).
- **La mise à jour de la fiche** après un changement de matière n'est pas lue.
- 177 boutons-pays à parcourir après le panneau ; les noms écrits sur la carte sont lus en plus comme du texte.
- Le tableau de bord ne donne pas les réserves pays par pays.
- Un clic sur « ⌂ » pendant une animation de zoom peut être ignoré (déjà le cas avant ce lot).

## Réseau lent

Proxy local : 50 000 octets par seconde partagés et 200 ms avant chaque réponse. **Mêmes conditions** pour les deux versions :
serveur Python local, mêmes données, API de change désactivée, navigateur Chromium, cache vide (un port neuf par passage),
trois passages alternés. « Avant » = commit `4a51cd2`. Médianes, en millisecondes :

| Repère | Sens | Avant | Après |
|---|---|---|---|
| `domInteractive` | page HTML analysée, sans attendre les scripts `defer` | 4 327 | 861 |
| feuille `carte_mp.css` reçue | condition du premier affichage mis en forme | 5 344 | 2 251 |
| `pays.geojson` reçu | les pays peuvent être dessinés | 14 645 | 14 327 |
| dernière ressource reçue | chargement complet | 15 337 | 15 014 |
| octets reçus | | 681 190 | 682 859 |

**Portée** : trois passages par version ne permettent pas de conclure à une amélioration statistiquement robuste. On retient
l'**absence de régression significative observée** ; 75 matières chargées dans les deux cas. Le premier affichage lui-même
(`first-contentful-paint`) n'a pas été mesuré de façon fiable dans ce navigateur.

**Coupure réseau** : une page déjà chargée affiche « Connexion impossible » si un chargement échoue ; pas de mode hors ligne.

## Anomalie ouverte (non résolue), distincte de ce lot : pays non dessinés

Le 13/12/2026, sur le site **publié** (sans ce lot), une capture montre les noms des pays mais aucune forme, ni fond de terre ;
un rechargement a rétabli l'affichage. **Non reproduit** : en zoomant, déplaçant, recentrant et redimensionnant, les formes
restent à leur place (écart maximal d'environ 2 pixels après animation, version publiée et locale, sans erreur JavaScript).

Les noms et les formes sont dessinés séparément (noms : éléments HTML repositionnés un à un ; formes et fond : dessins SVG
redessinés à la fin d'un mouvement). Que tous les dessins SVG manquent à la fois pointe vers un défaut de rendu plutôt que
de données, **sans preuve**. Cause non identifiée ; navigateur non confirmé. Si cela revient : cliquer **+** puis **−** avant
de recharger, et noter le navigateur et le dernier geste.

## Non testé : à vérifier à la main

| Essai | Comment | Fait |
|---|---|---|
| Lighthouse (accessibilité) | Chrome → outils de développement → *Lighthouse* | |
| VoiceOver | Mac : Cmd + F5, parcourir le panneau et le tableau de bord | |
| iPhone, Safari | carte, matière, période, tableau de bord, en 4G | |
| Android, Chrome | idem | |
| Mac, Safari | idem, et Tab (activer « Appuyer sur la touche Tab » dans les réglages avancés) | |
| Windows, Chrome | idem | |
