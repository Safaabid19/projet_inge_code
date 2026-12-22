# Vidéo de démonstration — Cartographie des ressources stratégiques

Vidéo de valorisation de l'application (2 min 08 s, 1920 × 1080, 30 i/s, MP4 H.264 + AAC), **sans voix**, construite
autour d'un **cas d'usage** suivi de bout en bout : l'analyste risques d'un fabricant de batteries prépare les achats de
lithium et de cobalt. Chaque étape montre une fonctionnalité au moment où elle répond à sa question. Des légendes
courtes annoncent chaque étape et **chaque geste du curseur suit le texte affiché**. Musique : [Technology Presentation
(AlexGrohl, Pixabay)](https://pixabay.com/music/corporate-technology-presentation-491834/) ; images produites par des scripts à partir de l'application réelle. La capture
est accélérée de 12 % au montage (`vitesse: 1.12`).

**Livrables**

| Fichier | Contenu |
|---|---|
| [output/demo.mp4](output/demo.mp4) | vidéo finale |
| [config/storyboard.yaml](config/storyboard.yaml) | storyboard : scènes, légendes, actions, titres, zooms, compteur |
| [narration/script.md](narration/script.md) | textes affichés à l'écran, avec leur minutage |
| [subtitles/demo.srt](subtitles/demo.srt) | légendes au format SRT, calées sur la vidéo finale |
| [config/theme.json](config/theme.json) | identité graphique relevée dans le CSS de l'application |
| [scripts/](scripts/) | scripts de régénération (détail ci-dessous) |

## Déroulé (cas d'usage)

Temps de capture ; dans la vidéo finale accélérée, diviser par 1,12 (minutage exact : `narration/script.md`).

| Séquence | Temps | Fonctionnalités montrées |
|---|---|---|
| 1. Le problème | 0 – 9 s | concentration géographique, volatilité des prix, risques d'approvisionnement ; logo |
| 2. Le cas d'usage | 9 – 19 s | un fabricant de batteries prépare ses achats de lithium et de cobalt : où est l'offre, quelles réserves, quels prix ? |
| 3. Étape 1 : la carte | 19 – 37 s | choix d'une matière, légende des couleurs, survol des pays (infobulle), concentration des 3 premiers : 72,4 % pour le lithium |
| 4. Étapes 2 et 3 : réserves, fiche pays | 37 – 56 s | onglet Réserves (Chili : près d'un quart des réserves), clic sur un pays et sa fiche (production, part, rang, réserves, prix) |
| 5. Étape 4 : le cobalt | 56 – 70 s | changement de matière : la RD Congo assure 73,1 % de la production |
| 6. Étape 5 : les prix | 69 – 93 s | lien de la fiche pays vers le tableau de bord, indicateurs, changement de matière, plus bas et plus haut, courbe (lithium : 60,63 k€/t en 2022, 7,98 k€/t en 2025) |
| 7. Étapes 6 et 7 : période, pays, sources | 93 – 123 s | curseur de période, recalcul des indicateurs, clic sur l'Australie dans le classement (92 000 t, 31,7 %, +11,2 %), tableau des données, sources |
| 8. Ce que l'analyste retient | 122 – 134 s | les trois constats chiffrés ; pistes : diversifier les origines, surveiller les prix |
| 9. Conclusion | 133 – 143 s | centraliser les données, identifier les dépendances, éclairer l'analyse des risques ; logo |

## Régénérer la vidéo

Prérequis : Windows, l'application lancée en local (`./deploy.sh` à la racine du dépôt, adresse
`http://127.0.0.1:8001` ; une autre adresse se donne avec la variable `DEMO_URL`).

Installation (une fois), depuis `demo-video/` :

```bash
# Node.js : n'importe quelle version récente dans le PATH, ou une version portable dans .outils/node/
npm install                               # Playwright
npx playwright install chromium
winget install --id Gyan.FFmpeg           # FFmpeg et FFprobe
uv venv .venv --python 3.11               # ou : python -m venv .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
```

Commande unique (environ 15 minutes) :

```bash
.venv/Scripts/python.exe scripts/render.py --tout
```

Elle enchaîne : minutage des légendes → captures Playwright → éléments graphiques → musique → montage → contrôle.

## Scripts

| Script | Rôle |
|---|---|
| `generate_timings.py` | durée de chaque légende (temps de lecture), `timings.json`, textes affichés, SRT, plan de capture |
| `capture.mjs` | Playwright : Chromium 1920 × 1080, enregistrement vidéo des scènes, gestes placés après leur légende ; capture du fond de carte et du logo |
| `generate_graphics.py` | Pillow : fond des scènes de titre, mots-clés, bandeaux, compteur animé ; légendes stylées (ASS) |
| `musique.py` | moteur de musique originale : sections (intro, A, B, pause, C, outro) aux accords et motifs différents, mélodie, roulements, montées ; 4 styles |
| `propositions_musique.py` | extraits d'écoute de chaque style (`assets/music/propositions/`) |
| `prepare_audio.py` | musique (`musique_fichier`, sinon style composé `musique_style`), à la durée de la vidéo accélérée |
| `render.py` | FFmpeg : synchronisation, zooms, superpositions, fondus enchaînés, légendes, volume (-16 LUFS), export |
| `validate.py` | FFprobe/FFmpeg : résolution, cadence, codecs, durée, écrans noirs, volume, planches de contrôle (`build/`) |

## Modifier la vidéo

- **Légendes** : liste `legendes` d'une scène dans `storyboard.yaml`. Une légende reste affichée le temps de la lire
  (réglages `lecture`), ou `duree` secondes si l'action qu'elle annonce prend plus de temps.
- **Gestes** : liste `actions` ; `a: "p2+0.6"` = 0,6 s après l'apparition de la légende 2. Pour que le geste suive le
  texte, garder au moins 0,5 s après la légende (le déplacement du curseur dure 0,5 s environ). Types disponibles :
  `survol`, `choisir`, `cliquer`, `cliquer_pays`, `survol_pays`, `anneaux_pays`, `encadre`, `survol_courbe`,
  `curseur_periode`, `defiler`.
- **Titres, zooms, compteur** : listes `titres`, `zooms` (zone en pixels 1920 × 1080), `compteurs` d'une scène.
- **Rythme** : `vitesse` (accélération globale au montage), `duree_cible` (durée minimale de chaque scène),
  `transition`, vitesse de lecture des légendes.
- **Musique** : `musique_fichier` (fichier audio, coupé ou bouclé à la durée de la vidéo, fondu de sortie de 3 s).
  Sans ce paramètre, `musique_style` choisit une musique composée par `scripts/musique.py` (A_tech_pulse, B_cinematique,
  C_data_minimal, D_synthwave ; extraits : `python scripts/propositions_musique.py`).
- **Couleurs** : `theme.json` (reprendre les valeurs du CSS si l'identité du site change).
- **Données à jour** : les chiffres affichés viennent de l'application au moment de la capture. Après une mise à jour
  des données, vérifier les chiffres des légendes et du bilan (lithium : 72,4 % pour Australie, Chine, Chili, Chili
  premier en réserves avec près d'un quart, Australie 92 000 t, 31,7 %, +11,2 % ; cobalt : RD Congo 73,1 % ; prix du
  lithium 60,63 k€/t en 2022 et 7,98 k€/t en 2025) dans `matieres_premieres/data/mp.json`, puis régénérer.

## Choix techniques

- **Application non modifiée** : Playwright ajoute seulement une couche transparente (curseur, halo orange des clics,
  encadrés, anneaux) au-dessus de la page. Le menu déroulant natif n'étant pas filmé par Chromium sans fenêtre, le
  choix d'une matière est montré par le halo puis le changement de la carte.
- **Synchronisation** : un carré magenta s'affiche dans un coin juste avant chaque scène ; `render.py` le retrouve dans
  l'enregistrement et coupe tout ce qui précède (chargements compris).
- **Node.js** : installé en version portable dans `.outils/node/` (somme SHA-256 vérifiée), sans modifier le système.

## Licences et sources

- Musique : « Technology Presentation » d'AlexGrohl, [Pixabay](https://pixabay.com/music/corporate-technology-presentation-491834/), sous licence de contenu Pixabay ; à ne pas
  redistribuer seule, hors de la vidéo (vérifier les conditions avant de rendre le dépôt public).
- Police : Segoe UI, police système de Windows, non redistribuée (voir `assets/fonts/LISEZMOI.md`).
- Images : captures de l'application ; données USGS (domaine public), Banque mondiale (CC BY 4.0), BCE, Natural Earth.

## Limites connues

- Le cas d'usage est une illustration construite sur les données réelles de l'application ; il ne décrit pas un client.
- Le rendu a été vérifié par des contrôles automatiques et des planches d'images ; une relecture humaine (rythme,
  musique) reste à faire.
