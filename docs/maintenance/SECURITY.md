# Sécurité : état au 13 décembre 2026

## Limitation de débit ([`limiteur.py`](../../matieres_premieres/python/limiteur.py))

| Limite | Valeur | Protège contre |
|---|---|---|
| globale | 600 requêtes / 10 s | un pic de trafic |
| route `/api/change` (tous visiteurs) | 120 / min | l'abus d'une route sensible |
| par adresse | 300 / min, dont 30 / min sur `/api/change` | l'abus d'un seul visiteur |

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

## Journaux

Le serveur écrit la date, la requête sans paramètres et le code, **sans adresse IP**. Les journaux de l'hébergeur ne sont pas
maîtrisés. Page publique : [`confidentialite.html`](../../matieres_premieres/confidentialite.html) (contact **à compléter** ;
aucune vérification juridique).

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
