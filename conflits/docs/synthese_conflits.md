# Carte synthétique : regrouper et résumer les conflits

Objectif : au lieu d'un point par article (plusieurs milliers par jour), afficher **un repère par foyer de conflit**, avec un court résumé. Un sujet qui revient souvent est gardé comme conflit ; un article isolé reste un simple signal.

Code : [python/synthese.py](../python/synthese.py). Sortie : `data/synthese/foyers.csv` (non commitée, régénérable).

```bash
python3 python/synthese.py data/analyse/recent data/synthese/foyers.csv          # résumé = titres principaux
python3 python/synthese.py data/analyse/recent data/synthese/foyers.csv --llm    # résumé par un LLM local (Ollama)
```

## Fonctionnement

1. **Nettoyage et score** de chaque événement (`regles.nettoyer`, `regles.score`). Seuls ceux au-dessus du seuil d'affichage (50) sont gardés.
2. **Regroupement par région** (pays + `ADM1`) : un foyer correspond à une région.
3. **Classement du foyer** :
   - **conflit récurrent** : au moins 3 jours distincts, au moins 5 articles différents, et une zone active (combats nets au moins 30 % des jours) ;
   - **signal isolé** sinon.
4. **Résumé** :
   - avec `--llm`, les 15 titres les plus fréquents du foyer sont envoyés à un modèle installé sur l'ordinateur (Ollama), qui répond en une ou deux phrases ;
   - sans `--llm`, ou si Ollama ne répond pas, le résumé est la liste des 3 titres principaux.

Les titres sont tirés de **l'adresse des articles** (`.../ukrainian-nuclear-plant-worker-killed-in-drone-attack`), sans télécharger les pages.

### Colonnes de `foyers.csv`

| Colonne | Contenu |
|---|---|
| `zone`, `pays`, `lieu`, `lat`, `lon` | Région, code pays FIPS, nom et position du lieu le plus fréquent |
| `type` | `conflit_recurrent` ou `signal_isole` |
| `zone_active` | Part des jours avec des combats nets dans la région (0 à 1) |
| `evenements`, `articles`, `jours` | Nombre d'événements, d'articles distincts et de jours |
| `premier_jour`, `dernier_jour` | Période couverte |
| `score_moyen`, `codes` | Score moyen et codes CAMEO les plus fréquents |
| `relocalises` | Nombre d'événements déplacés depuis les États-Unis (voir [info_var.md](info_var.md)) |
| `resume` | Résumé du LLM, ou titres principaux |

## Résultat sur les 9 derniers jours (25/10 → 03/11/2026)

- 4 369 événements au-dessus du seuil, issus de 2 560 articles, regroupés en **558 foyers**.
- **37 conflits récurrents**, qui couvrent 902 articles (35 %). Les 521 autres foyers sont des signaux isolés.

Conflits récurrents (nombre d'articles) : Gaza (179), Téhéran (114), Moscou (81), Kiev (57), Riyad (48), Tel-Aviv (33), Sanaa (33), Pékin (25), Islamabad (25), Toronto (23), Karak en Jordanie (22), La Mecque (19), Damas (17), Lahj au Yémen (14), Naplouse (13), Tigré (12), État de Katsina au Nigeria (12), Peshawar (12), Dammam (12), Dnipro (12), Amman (11), Kaboul (10), Balouchistan (10), Amhara (9), Abuja (9), Somalie (Bay 9, Mogadiscio 8), Khartoum (8), Mokha (8), Nuseirat (7), Séoul (7), lac Tchad (7), Bagdad (6), Tchernihiv (6), Pyongyang (5)…

Les grands conflits du moment y sont : Israël–Gaza–Cisjordanie, Iran, Russie–Ukraine, Yémen et attaques houthies sur l'Arabie saoudite, Soudan, Éthiopie, Somalie, Nigeria, Pakistan, Afghanistan.

**Faux positifs restants** :
- **Toronto** : quelques faits locaux impliquant un acteur armé, comme une agression contre un militaire ou une alerte sur un campus.
- **Pékin, Séoul** : surtout de la diplomatie.

Deux corrections ont déjà été faites :
- **Exiger une zone active.** Avant, 127 foyers étaient « récurrents », dont Londres, Sydney, Delhi et la Californie, simplement très présents dans la presse.
- **Ne plus compter « deux pays + code 190 » comme un combat.** Le différend commercial entre le Canada et les États-Unis faisait de Toronto une zone active.

## Résumer avec un LLM gratuit

### Quoi envoyer au modèle

On envoie **les titres des articles** d'un foyer, pas les articles entiers.

| Envoyer | Avantages | Inconvénients |
|---|---|---|
| **Titres (tirés des adresses)** | Gratuit, rapide, aucun téléchargement de page, pas de problème de droits ni de mur payant | Certains sites n'ont pas de titre dans l'adresse (identifiant seul) |
| Texte complet des articles | Résumé plus riche | Il faut télécharger des milliers de pages ; murs payants ; règles des sites (`robots.txt`) et droits d'auteur ; beaucoup plus lent |

Une quinzaine de titres suffit pour résumer un foyer en une phrase. Pour les sites sans titre dans l'adresse, on pourra plus tard ne récupérer que la balise `<title>` de la page, en petit nombre et avec un cache.

### Options gratuites

| Option | Coût | Clé d'API | Données envoyées | Remarques |
|---|---|---|---|---|
| **Ollama** (recommandé) | Gratuit, illimité | Non | Rien ne sort de l'ordinateur | Modèle à télécharger une fois (2 à 5 Go). Fonctionne hors ligne. Plus lent qu'un service en ligne |
| API Google Gemini | Offre gratuite limitée | Oui | Chez Google | Quotas par minute et par jour |
| Groq | Offre gratuite limitée | Oui | Chez Groq | Très rapide, modèles Llama |
| Mistral (La Plateforme) | Offre d'essai gratuite | Oui | Chez Mistral | Bon en français |
| Hugging Face Inference | Crédits gratuits limités | Oui | Chez Hugging Face | Choix de modèles très large |

Les conditions des offres gratuites changent souvent : les vérifier avant de les utiliser.

**Pourquoi Ollama pour ce projet :**
- aucune clé à cacher dans le dépôt ;
- aucune limite de requêtes ;
- résultats reproductibles ;
- il s'installe et se lance depuis un script bash, ce qui correspond à la règle du cours.

### Installer Ollama (macOS)

```bash
brew install ollama          # ou l'installateur de https://ollama.com
ollama serve &               # démarre le service local (port 11434)
ollama pull llama3.2         # modèle léger (~2 Go) ; « mistral » ou « qwen2.5 » sont meilleurs en français
python3 python/synthese.py data/analyse/recent data/synthese/foyers.csv --llm
```

Pour changer de modèle : `OLLAMA_MODELE=mistral python3 python/synthese.py ... --llm`.

Ollama n'est pas encore installé sur cette machine : les résumés actuels sont donc les titres principaux.

## Limites

- **Un foyer correspond à une région, pas à un sujet.** Deux conflits qui touchent la même région, comme Téhéran pour la guerre Iran–Israël et pour les élections israéliennes, sont fusionnés. Le résumé du LLM aide à les distinguer.
- **Les foyers de niveau « pays »** (`IS`, `IR`, `RS`…) regroupent les événements localisés seulement au centre du pays, et s'ajoutent aux foyers régionaux.
- **Les titres tirés des adresses** sont parfois tronqués ou absents.
- **Le résumé d'un LLM peut se tromper.** Il faut l'afficher comme une aide, avec les liens vers les articles.

## Prochaines étapes

1. Installer Ollama et tester la qualité des résumés en français (llama3.2, mistral, qwen2.5).
2. Récupérer la balise `<title>` des articles dont l'adresse n'a pas de titre.
3. Afficher les foyers sur la carte : un repère par foyer, de taille proportionnelle au nombre d'articles, avec le résumé et les liens.
