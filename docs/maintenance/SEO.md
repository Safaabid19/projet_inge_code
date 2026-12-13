# Référencement, partage et comptage des pages (lot 7, 13 décembre 2026)

**Avoir ces fichiers ne veut pas dire être indexé.** Un plan du site aide à découvrir les pages sans garantir leur indexation ;
des données structurées ne garantissent aucun résultat enrichi.

## Ce qui est en place

- [`robots.txt`](../../matieres_premieres/robots.txt) et [`sitemap.xml`](../../matieres_premieres/sitemap.xml) : les trois pages
  publiques, à leur adresse de référence.
- Sur les pages : description, adresse de référence, balises Open Graph et `twitter:card` ; sur la carte, données `Dataset`.
- Image de partage [`og.png`](../../matieres_premieres/og.png) (1200 × 630, 46 214 octets), dessinée à partir des données par
  `python3 outils/creer_image_partage.py <mp.json>` : production de cuivre à la date du dessin, sans texte.

## Obstacle constaté : le service en veille

Observé le 13/12/2026 sur le site en ligne, en se présentant comme un robot, service endormi :

| Ordre | Demande | Réponse |
|---|---|---|
| 1 | `/robots.txt` | 200, réponse de Render : `User-agent: * / Disallow: /` (tout interdit), sans réveiller le service |
| 2 | `/sitemap.xml` | réveil (13 s), puis la réponse de l'application (404 : la version en ligne n'a pas encore ces fichiers) |
| 3 | `/` | 200 |

Un robot commence par `robots.txt` : **s'il passe pendant la veille, il est prié de ne rien explorer**, et peut garder cette
réponse un moment. Sans maintien en éveil (écarté, voir [MONITORING.md](MONITORING.md)), le référencement n'est pas fiable.

## Compter les chargements de pages

`[page-vue] <heure UTC> page=carte|tableau|confidentialite type=navigateur|robot|autre`, une ligne par **page** demandée
(jamais pour un style, un script ou une image), sans adresse ni identifiant ; l'en-tête `User-Agent` sert au classement et
n'est pas écrit.

- `navigateur` : **estimation** des pages ouvertes par des personnes.
- `robot` : robots, aperçus de messagerie et outils de mesure qui se déclarent (mots connus, ou forme « (compatible; X) »).
- `autre` : `curl`, scripts de contrôle, demandes sans `User-Agent`, et pages **préchargées** par le navigateur sans avoir été
  ouvertes (en-têtes `Sec-Purpose`, `Purpose`, `X-Purpose`, `X-Moz`).

**Le classement repose sur ce que le visiteur déclare** (`User-Agent` et ces en-têtes) ; rien n'est vérifié. Limites :

| Cas | Effet |
|---|---|
| robot qui imite un navigateur | compté `navigateur` |
| page préchargée puis réellement affichée sans nouvelle demande | non comptée comme ouverte |
| retour en arrière servi par le cache du navigateur | non compté |
| rechargement, vos propres essais | comptés à chaque fois |
| demande refusée par la limitation de débit | non comptée |

Ce n'est **ni un nombre de visiteurs, ni de visiteurs uniques** : sans identifiant, rien ne permet de dédoublonner.

### Relevé hebdomadaire (l'offre gratuite garde les journaux consultables 7 jours)

1. Render → service → *Logs*, chercher `page-vue`, afficher des **journées entières**, copier (Cmd + Maj + C : seules les
   lignes affichées sont copiées).
2. Dans le dossier du projet :

   ```bash
   pbpaste | python3 outils/statistiques.py --csv statistiques.csv
   ```

Le fichier `statistiques.csv` est écrit **sur votre ordinateur**, par cet outil, à partir des lignes copiées : ni le serveur
ni Render n'en produisent, et l'outil n'est pas dans l'image Docker. La mise en veille et les redéploiements ne l'effacent
donc pas. Il est ignoré par Git (sinon `deploy.sh --publier` refuserait de publier).

`statistiques.csv` (colonnes `jour,page,type,chargements`) garde les totaux après l'expiration des journaux. Pour chaque jour,
page et type, il retient le plus grand nombre relevé : recopier deux fois ne double rien, mais deux moitiés d'une journée
copiées séparément ne s'additionnent pas. Sauvegardez ce fichier avec vos documents ; un relevé oublié plus de 7 jours est perdu.

## Données traitées

| Par **l'application** (ce dépôt) | Détail |
|---|---|
| journal de requêtes | date, méthode, adresse demandée sans paramètres, code ; **pas** d'adresse IP, de `User-Agent`, de référent ni de cookie |
| compteur de pages | heure, page, type ; le `User-Agent` est lu puis non conservé |
| limitation de débit | adresse IP **en mémoire seulement**, oubliée après environ une minute sans requête, au passage d'une requête suivante, ou à l'arrêt |
| signalement d'erreurs | message (tronqué, adresses e-mail masquées), fichier, ligne, page sans paramètres ; un message peut contenir d'autres textes |
| taux de change | demandés par le serveur à Frankfurter ou à la BCE, sans donnée du visiteur |
| navigateur du visiteur | période choisie dans le stockage local ; aucun cookie |

| Par **Render** (et ses intermédiaires) | Ce qu'en dit la documentation |
|---|---|
| acheminement | reçoit l'adresse IP du visiteur |
| journaux de requêtes | requêtes HTTP journalisées avec l'adresse du demandeur ([documentation](https://render.com/docs/logging)) ; consultables à partir de l'offre Pro |
| journaux de l'application | consultables 7 jours en offre gratuite ; leur date d'effacement n'est pas précisée |
| rôle et durée | se présente comme sous-traitant des données des utilisateurs de ses clients ; aucune durée fixe ([politique](https://render.com/privacy)) |
| partage | sa politique mentionne un partage de données d'appareil et d'IP avec des partenaires publicitaires, sans préciser si cela concerne les visiteurs des sites hébergés |

Relevé le 13/12/2026 ; ni audit juridique, ni vérification chez l'hébergeur.

## Contact de la page de confidentialité : non renseigné (décision du 13/12/2026)

La page affiche « Contact : à ajouter plus tard ». L'utilisatrice ne veut pas que son adresse e-mail soit trouvable sur le
site : aucune n'y figure. **Limite à connaître** : tant qu'aucun contact n'existe, un visiteur ne peut pas écrire au
responsable du site pour exercer ses droits ; la page le dit et renvoie vers la CNIL. Une solution sans adresse personnelle
(adresse dédiée au projet, formulaire) reste à choisir. Aucun contrôle automatique ne bloque la publication.

## Suivi après publication

| Contrôle | Comment | Fait |
|---|---|---|
| codes 200 de `robots.txt`, `sitemap.xml`, `og.png` et des trois pages | `curl` sur l'adresse publique | fait le 13/12/2026 (`7a1bf86`) |
| réponse de Render à `/robots.txt` quand le service dort | après 15 minutes sans visite | déjà constatée : tout interdit |
| aperçu de l'image dans les messageries et réseaux sociaux | partager l'adresse, ou leurs outils de prévisualisation | |
| export réel des journaux et `statistiques.py` | *Logs* → chercher `page-vue` → copier | |
| `HEAD` et cache des nouveaux fichiers derrière le proxy | en-têtes `etag`, `cache-control` | fait le 13/12/2026 pour `robots.txt` et `og.png` (`GET` d'en-têtes) |
| contact de la page de confidentialité | à choisir sans adresse personnelle | |

## Validation

| Contrôle | État |
|---|---|
| codes 200 (`GET`, `HEAD`) des fichiers et des pages, plan bien formé, adresses publiques | fait en local et Docker |
| balises, dimensions et poids de l'image, couleurs comparées aux données, lisibilité à 360 px | fait |
| comptage : pas de ressource statique, robots classés, outil sur des journaux connus | fait (tests) |
| journaux : ni agent, ni référent, ni cookie, ni paramètre, ni adresse | fait dans Docker, avec des valeurs témoins |
| réponses au réveil du service | fait pour `robots.txt` sur le site actuel ; fichiers du lot non contrôlés au réveil |
| image et fichiers accessibles de l'extérieur en HTTPS | fait le 13/12/2026 |
| aperçus dans les messageries et réseaux sociaux, Search Console | **à faire par vous** |
| contact sur la page de confidentialité | **non renseigné**, à ajouter plus tard |
