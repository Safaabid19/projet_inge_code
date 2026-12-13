# Cache et compression (lot 5, 13 décembre 2026)

## Règles appliquées par [`serveur.py`](../../matieres_premieres/python/serveur.py)

| Réponse | `Cache-Control` | Validation |
|---|---|---|
| pages, scripts, styles, `mp.json`, `pays.geojson` | `no-cache` : gardé, mais revérifié à chaque fois | empreinte du contenu (`ETag`) : 304 si rien n'a changé |
| `vendor/…?v=<empreinte exacte>` | `public, max-age=604800` (une semaine) | l'adresse change quand le fichier change |
| `vendor/…` sans empreinte ou avec une autre | `no-cache` | `ETag` |
| `/sante`, `/pret`, `/api/change` | `no-store` | — |

- La **date** des fichiers n'est plus utilisée : après un retour à une version plus ancienne, les fichiers sont bien renvoyés.
- Mettre à jour Leaflet impose de changer `?v=` dans `carte_mp.html` : un test échoue sinon.
- Le serveur répond en **HTTP/1.1** (une requête par connexion). Chromium n'accepte un `ETag` comme validateur qu'à partir
  de HTTP/1.1 (`HttpUtil::HasValidators`, `net/http/http_util.cc`) ; `Last-Modified` suffit dès HTTP/1.0. Essai du 13/12/2026
  avec la même ressource : HTTP/1.0 + `ETag` : aucun `If-None-Match` envoyé, 200 à chaque fois ; HTTP/1.0 + `Last-Modified` :
  304 ; HTTP/1.1 + `ETag` : 304. L'ancien serveur (HTTP/1.0 avec `Last-Modified`) revalidait donc correctement ses pages et
  scripts : c'est la première version du lot 5, qui remplaçait la date par l'empreinte, qui aurait tout fait retélécharger.
- Seul `pays.geojson` est compressé par le serveur (gzip, sans dépendance). Son type est `application/geo+json`.

## Mesures

Même machine, mêmes données, même navigateur (Chromium 156 du volet intégré), serveur Python local sans proxy ; « avant » =
commit `0e69b73`, « après » = lot 5. Chaque version sur un port neuf (cache vide), deux chargements de `carte_mp.html`.
Somme du `transferSize` des **11 mêmes éléments** (page, 9 fichiers et données, `/api/change`) :

| Visite | Avant | Après |
|---|---|---|
| 1re (cache vide) | 1 309 325 | 681 188 |
| 2e | 1 074 085 | 4 491 |

- `transferSize` = octets reçus par le réseau pour le corps (compressé) plus un forfait de 300 pour les en-têtes : ce n'est
  pas une mesure exacte des en-têtes.
- **0** = pris dans le cache sans aucune requête (les deux fichiers Leaflet, gardés une semaine).
- **300** = requête envoyée, réponse 304 : le corps vient du cache (vérifié dans le journal du serveur).
- 2e visite après : 2 091 octets pour `/api/change` (jamais gardé), 8 réponses 304 à 300, 2 fichiers sans requête.
- Avant, `mp.json` (230 268) et le fond de carte (838 726) étaient retéléchargés à chaque visite (`no-store`).

### Détail par élément (octets)

| Élément | Avant, 1re | Avant, 2e | Après, 1re | Après, 2e |
|---|---|---|---|---|
| `carte_mp.html` (page) | 4 742 | 300 | 4 780 | 300 |
| `erreurs.js` | 1 871 | 300 | 1 871 | 300 |
| `vendor/leaflet/leaflet.css` | 15 106 | 300 | 15 106 | 0 |
| `vendor/leaflet/leaflet.js` | 147 852 | 300 | 147 852 | 0 |
| `carte_mp.css` | 16 784 | 300 | 16 784 | 300 |
| `favicon.svg` | 690 | 300 | 690 | 300 |
| `chargement.js` | 5 127 | 300 | 5 127 | 300 |
| `carte_mp.js` | 45 468 | 300 | 45 468 | 300 |
| `data/mp.json` | 230 568 | 230 568 | 230 568 | 300 |
| `data/brut/pays.geojson` | 839 026 | 839 026 | 210 851 | 300 |
| `/api/change` | 2 091 | 2 091 | 2 091 | 2 091 |
| **Total (11)** | **1 309 325** | **1 074 085** | **681 188** | **4 491** |

### Reproduire la mesure

1. Servir chaque version avec `python3 python/serveur.py --port <port neuf>` depuis son dossier `matieres_premieres/`, avec le
   même dossier `data/` (la version « avant » s'extrait par `git archive 0e69b73 matieres_premieres`).
2. Ouvrir `carte_mp.html`, attendre la fin du chargement, puis lire dans la console :
   `[...performance.getEntriesByType('navigation'), ...performance.getEntriesByType('resource')].map(e => [e.name, e.transferSize])`.
3. Recharger la même adresse et relire : c'est la 2e visite.

**Portée** : un seul passage par version, sur un seul navigateur ; ce sont des octets, pas des temps d'affichage. La demande
`favicon.ico` (404), absente de la liste du navigateur, n'est pas comptée.

Le fond de carte seul passe de 838 726 à 210 551 octets en gzip (environ 75 % de moins). En ligne avant le lot 5 : données
retéléchargées à chaque visite, 874 056 octets (`mp.json` compressé par le proxy, fond de carte non compressé, envoyé en
`application/octet-stream`). Brotli donnerait 127 597 octets (niveau 11, mesuré sur le Mac) mais demande une dépendance.

## Vérifié en ligne après publication (`a3535ac`, 13/12/2026)

| Point | Constat (`curl` en HTTP/2, puis le même navigateur) |
|---|---|
| `ETag` | conservé tel quel par le proxy (ni `W/` ni suppression) sur les 5 adresses essayées |
| 304 | pour ces 5 adresses, revalidation en 304 avec 0 octet de corps |
| compression | pages, scripts et `mp.json` en `br` par le proxy ; fond de carte en `gzip` par le serveur : 210 551 octets, une seule décompression donne les 838 726 octets |
| cache du proxy | `cf-cache-status: DYNAMIC`, y compris pour Leaflet avec `public, max-age=604800` |
| 2e visite de la carte | 3 325 octets (`transferSize`, mêmes 11 éléments) : 2 fichiers sans requête, 8 réponses 304, 925 pour `/api/change` |

**Non vérifié** : Safari ; les temps d'affichage (seuls des octets ont été mesurés).

## Hors du périmètre validé : `nginx.conf`

[`nginx.conf`](../../matieres_premieres/nginx.conf) est une alternative **jamais testée** (nginx n'a été lancé à aucun moment) et
**ne fait pas partie de ce qui est validé ni publié**. Elle n'applique pas les règles ci-dessus (données en `no-store`, pas
d'empreinte ni de compression du fond de carte), ne relaie pas `/api/erreur` et n'a pas la limitation de débit.
