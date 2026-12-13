# Sécurité : état au 13 décembre 2026

## Limitation de débit ([`limiteur.py`](../../matieres_premieres/python/limiteur.py))

| Limite | Valeur | Protège contre |
|---|---|---|
| globale | 600 requêtes / 10 s | un pic de trafic |
| route `/api/change` (tous visiteurs) | 120 / min | l'abus d'une route sensible |
| route `/api/erreur` (tous visiteurs) | 60 / min | l'inondation des journaux |
| par adresse | 300 / min, dont 30 / min sur `/api/change` et 10 / min sur `/api/erreur` | l'abus d'un seul visiteur |

Au-delà : réponse 429 avec `Retry-After`. `/sante` et `/pret` ne sont jamais limités. Les compteurs sont en mémoire : ils valent
pour **une seule instance** et sont oubliés au redémarrage. **Ce n'est pas une protection contre un DDoS.**

**Limite par adresse sur Render : lue dans `CF-Connecting-IP`** (`ADRESSE_CLIENT: "cf-connecting-ip"` dans
[`render.yaml`](../../render.yaml)). Diagnostic du 13/12/2026 sur le site en ligne, avec une route temporaire (retirée ensuite)
qui ne renvoyait aucune adresse :

| Envoi | Constat |
|---|---|
| sans en-tête | `X-Forwarded-For` : 3 valeurs (la première publique égale à `CF-Connecting-IP`, puis une publique, puis une privée) |
| `X-Forwarded-For` forgé | la valeur forgée reste en tête ; `CF-Connecting-IP` désigne toujours la suivante, pas la forgée |
| `CF-Connecting-IP` forgé | refusé par Cloudflare (403, « error code: 1000 ») |

La dernière valeur de `X-Forwarded-For` est privée (interne) : elle aurait réuni tous les visiteurs. Ce réglage suppose que
tout le trafic passe par Cloudflare, ce qui n'est vrai que sur Render.

Second relevé le 13/12/2026 (même route, depuis un seul réseau) : `CF-Connecting-IP` forgé refusé (403) ; `X-Forwarded-For`
forgé ajouté en tête sans changer `CF-Connecting-IP` ; `True-Client-IP` forgé sans effet (le serveur ne le lit pas).

En IPv6, la limite porte sur le bloc `/64` (un visiteur peut changer d'adresse dans son bloc). Une valeur qui n'est pas une
adresse est ignorée. `/sante` indique le réglage actif (`adresse_client`) : après publication, il doit valoir
`cf-connecting-ip`.

## Journaux

Le serveur écrit la date, la requête sans paramètres et le code, **sans adresse IP**. Les journaux de l'hébergeur ne sont pas
maîtrisés. Page publique : [`confidentialite.html`](../../matieres_premieres/confidentialite.html) (contact **à compléter** ;
aucune vérification juridique).

## Ce qui protège le signalement des envois abusifs

| Protection | Effet |
|---|---|
| 10 / min par adresse, **60 / min pour tous** sur `/api/erreur`, 600 / 10 s au global | borne le volume écrit dans les journaux |
| 2 Ko au plus, lus seulement après contrôle de la taille annoncée | pas de gros envois |
| champs connus et typés (`message`, `fichier`, `ligne`, `page`), sinon 400 | pas de contenu arbitraire |
| `Content-Type: application/json` exigé | une page d'un autre site ne peut pas l'envoyer depuis le navigateur d'un visiteur |

**Exiger du JSON n'authentifie pas l'émetteur** : n'importe quel programme peut envoyer un faux signalement. Pas de CAPTCHA
ni de service externe : l'enjeu (des lignes de journal) ne le justifie pas. La limite globale sur la route existe déjà ; en
saturant, un abus ferait ignorer de vrais signalements pendant la minute.

## Erreurs JavaScript des visiteurs

[`erreurs.js`](../../matieres_premieres/erreurs.js) envoie à `POST /api/erreur` le message, le fichier, la ligne et le nom de la
page (au plus 5 envois par page). `erreurs.js` est le premier script de chaque page : un fichier qui ne se charge pas
(Leaflet refusé, par exemple) est signalé aussi. Le serveur n'accepte que du JSON (`Content-Type: application/json`, sinon 415 : une page
d'un autre site ne peut pas l'envoyer), refuse au-delà de 2 Ko, retire les paramètres d'adresse et ce qui ressemble à un
e-mail, et écrit une ligne dans ses journaux.

- **Consulter** : Render → service → *Logs*, chercher `[erreur-js]`.
- **Conservation** : celle des journaux de Render, **non vérifiée**. Personne n'est prévenu : il faut aller regarder.
- **Limite** : n'importe qui peut envoyer un faux signalement. Avec l'alternative `nginx.conf`, la route n'est pas relayée.

## Pages d'erreur

404 et 500 en français, sans détail technique ; la trace reste dans les journaux du serveur.

## Chargement des données dans les pages ([`chargement.js`](../../matieres_premieres/chargement.js))

| Situation | Message | Essai automatique |
|---|---|---|
| en cours | Chargement des données… | — |
| 404 ou 503 | Données en préparation | quand `/pret` répond |
| fichier sans matière | Aucune donnée | oui |
| réseau | Connexion impossible | oui |
| 429 | Trop de demandes | après le `Retry-After` ; le bouton attend aussi |
| autre 5xx, réponse illisible | Erreur du serveur, Réponse illisible | oui |
| autre 4xx | Demande refusée | non |
| données reçues mais page en échec | Erreur d'affichage (signalée au serveur) | non |

Au plus 30 essais automatiques (10 secondes d'écart, ou le délai demandé), un seul chargement à la fois.

## Audit des dépendances

| Élément | Contrôle du 13/12/2026 | Résultat |
|---|---|---|
| Python | `requirements.txt` vide (bibliothèque standard) | rien à auditer avec `pip-audit` |
| Leaflet 1.9.4 (copié dans `vendor/`) | avis de sécurité GitHub (`gh api "advisories?ecosystem=npm&affects=leaflet"`) ; dernière version publiée | aucun avis ; 1.9.4 est la dernière version stable |
| Image `python:3.11-slim` (Python 3.11.18, Debian 13) | `apt-get -s upgrade` dans l'image | 15 paquets à mettre à jour, surtout des correctifs de sécurité (OpenSSL, glibc, Kerberos…) |
| Image après correction (`apt-get upgrade` dans le `Dockerfile`) | même commande | 0 mise à jour en attente (OpenSSL 3.5.10) |

**Non fait** : analyse des vulnérabilités connues sans correctif (`docker scout` demande un compte Docker connecté ; Trivy n'a
pas été téléchargé). L'image de base n'est pas figée par empreinte.

**À refaire** avant chaque publication importante. L'image n'est reconstruite avec les nouveaux correctifs que si le cache de
construction est invalidé ; chez Render, *Manual Deploy → Clear build cache & deploy* (libellé non vérifié).

## Secrets

- Aucun secret dans Git ; `.env` est ignoré par Git et exclu de l'image.
- *Deploy hook* : dans le Trousseau de macOS ([DEPLOYMENT.md](DEPLOYMENT.md)). En cas de fuite : *Regenerate hook* dans Render,
  puis réenregistrer la nouvelle adresse.
