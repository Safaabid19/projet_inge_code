#!/usr/bin/env bash
# Déploie la carte des matières premières en une commande :   ./deploy.sh
#
#   ./deploy.sh                  démarre la carte (Docker s'il est disponible, sinon en local) puis affiche l'adresse
#   ./deploy.sh stop             l'arrête
#   ./deploy.sh restart          l'arrête puis la redémarre (les données sont retéléchargées si les fichiers manquent)
#   ./deploy.sh status           dit si elle tourne et si elle répond
#   ./deploy.sh logs             suit le journal (Ctrl+C pour quitter)
#
# Options :
#   --docker | --local           forcer le mode (par défaut : Docker si installé ET démarré, sinon local)
#   --smoke                      test de déploiement : démarre, vérifie les réponses (code de sortie 0 si tout va bien), arrête
#   --sans-donnees               ne rien télécharger (démonstration hors ligne, tests)
#   --installer-python           sans Python ni Docker : installer Python portable sans poser la question (scripts, CI)
#   --smoke --url URL            contrôle une carte déjà hébergée (ex. https://<nom>.onrender.com) sans rien démarrer ni
#                                arrêter : attend que /pret réponde 200 (ATTENTE_PRET secondes, 180 par défaut), puis
#                                fait les mêmes contrôles. URL en https:// (http:// seulement pour localhost, 127.0.0.1)
#   --preprod                    préproduction locale : l'image du Dockerfile, lancée comme sur Render (PORT=10000 et les
#                                variables de render.yaml), contrôlée puis supprimée. Demande Docker.
#   --publier                    publie sur Render : branche main propre et envoyée, tests, préproduction, puis
#                                seulement le « deploy hook » ; réussite quand /sante montre le commit demandé.
#                                Demande RENDER_DEPLOY_HOOK dans .env (secret, jamais affiché).
#   --aide                       cette aide
#
# Sans Python ni Docker : en mode local, le script propose (question « oui/non ») de télécharger un Python portable vérifié
# dans .python/ (rien n'est installé ailleurs ; pour l'enlever, supprimer ce dossier).
#
# Réglages (fichier .env, voir .env.example, ou variables du terminal) :
#   PORT_MP (8001)   HOTE ou ADRESSE (127.0.0.1 : cet ordinateur seulement ; 0.0.0.0 : tout le réseau)   API_CHANGE (1)
#
# Codes de sortie : 0 succès · 1 prérequis manquant (dont Python refusé) · 2 mauvaise utilisation · 3 port occupé
#                  · 4 échec du démarrage, d'un contrôle, d'une publication ou de l'installation de Python portable
set -euo pipefail

RACINE="$(cd "$(dirname "$0")" && pwd)"
cd "$RACINE"
# shellcheck source=outils/outils.sh
. ./outils/outils.sh
charger_env "$RACINE"
# Le « deploy hook » est un secret : gardé dans une variable NON exportée, pour qu'aucun programme lancé ensuite (tests,
# Docker, serveur) ne le reçoive.
HOOK_RENDER=${RENDER_DEPLOY_HOOK:-}
unset RENDER_DEPLOY_HOOK

COMMANDE=start
MODE=auto
SMOKE=0
INSTALLER_PYTHON=0
URL_DISTANTE=""
URL_DONNEE=0
SANS_DONNEES_DEMANDE=0      # --sans-donnees sur la ligne de commande (un SANS_DONNEES du .env ne vaut pas pour une carte distante)
SANS_DONNEES=${SANS_DONNEES:-0}
NB_ARGUMENTS=$#
BRANCHE_PUBLIEE=main              # la branche de render.yaml
RENDER_URL=${RENDER_URL:-https://carte-matieres-premieres.onrender.com}
ATTENTE_PUBLICATION=${ATTENTE_PUBLICATION:-900}
PREPROD_PORT=${PREPROD_PORT:-10000}        # le port de Render ; modifiable pour les tests
PREPROD_NOM=carte-matieres-premieres-preprod
PREPROD_IMAGE=carte-matieres-premieres:preprod
PREPROD_LANCE=0
TESTS_OK=0                                 # mis à 1 seulement après les tests ET la préproduction : sans lui, pas de hook
HOOK_APPELE=0
PUBLICATION_CONFIRMEE=0
PORT=${PORT_MP:-8001}
ADRESSE_LOCALE=${ADRESSE:-${HOTE:-127.0.0.1}}
DOSSIER_RUN="${DEPLOY_RUN:-$RACINE/.run}"   # fichier du processus et journal du mode local (ignoré par git ; DEPLOY_RUN : pour les tests)
PID_FILE="$DOSSIER_RUN/serveur.pid"
LOG_FILE="$DOSSIER_RUN/serveur.log"
MP="$RACINE/matieres_premieres"
FICHIER_ENV="${DEPLOY_ENV:-$RACINE/.env}"   # DEPLOY_ENV : pour les tests des droits du fichier

info()  { echo "[deploy] $*"; }
alerte() { echo "[deploy] attention : $*" >&2; }
echec() { local code=$1; shift; echo "[deploy] ERREUR : $*" >&2; exit "$code"; }

aide() { sed -n '2,/^set -euo/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'; }

# ---------------------------------------------------------------------------------------------- arguments
while [ $# -gt 0 ]; do
  arg=$1
  shift
  case "$arg" in
    start|stop|restart|status|logs) COMMANDE=$arg ;;
    --docker) MODE=docker ;;
    --local) MODE=local ;;
    --smoke) SMOKE=1 ;;
    --sans-donnees) SANS_DONNEES=1; SANS_DONNEES_DEMANDE=1 ;;
    --url) [ $# -ge 1 ] || { echo "[deploy] --url demande une adresse" >&2; exit 2; }; URL_DISTANTE=$1; URL_DONNEE=1; shift ;;
    --url=*) URL_DISTANTE=${arg#--url=}; URL_DONNEE=1 ;;
    --installer-python) INSTALLER_PYTHON=1 ;;
    --preprod|--publier)
      [ "$NB_ARGUMENTS" = 1 ] || { echo "[deploy] $arg s'utilise seul, sans autre option" >&2; exit 2; }
      COMMANDE=${arg#--} ;;
    -h|--aide|--help) aide; exit 0 ;;
    *) echo "[deploy] option inconnue : $arg" >&2; aide >&2; exit 2 ;;
  esac
done
case "$PORT" in ''|*[!0-9]*) echec 2 "PORT_MP doit être un nombre (reçu : « $PORT »)" ;; esac
export SANS_DONNEES PORT_MP="$PORT" HOTE="${HOTE:-$ADRESSE_LOCALE}"

# https pour tout hôte ; http seulement pour cette machine (essais). Rien d'autre : ni chemin, ni identifiants dans l'adresse.
url_acceptable() {
  local https='^https://[A-Za-z0-9.-]+(:[0-9]+)?$' locale='^http://(localhost|127\.0\.0\.1)(:[0-9]+)?$'
  [[ "$1" =~ $https || "$1" =~ $locale ]]
}

BASE_URL="http://127.0.0.1:$PORT"       # adresse contrôlée par --smoke ; remplacée par --url, ou par viser() selon l'écoute
ATTENTE_PRET=${ATTENTE_PRET:-180}
if [ "$URL_DONNEE" = 1 ]; then
  [ "$SMOKE" = 1 ] && [ "$COMMANDE" = start ] || echec 2 "--url ne s'utilise qu'avec --smoke (contrôle d'une carte déjà hébergée)"
  URL_DISTANTE=${URL_DISTANTE%/}
  url_acceptable "$URL_DISTANTE" \
    || echec 2 "adresse refusée : « $URL_DISTANTE » (attendu : https://hôte, ou http://localhost ou http://127.0.0.1 pour un essai)"
  case "$ATTENTE_PRET" in ''|*[!0-9]*) echec 2 "ATTENTE_PRET doit être un nombre de secondes (reçu : « $ATTENTE_PRET »)" ;; esac
  BASE_URL=$URL_DISTANTE
  SANS_DONNEES=$SANS_DONNEES_DEMANDE
fi

# ---------------------------------------------------------------------------------------------- outils
docker_disponible() {
  command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1 && docker compose version >/dev/null 2>&1
}

viser() { BASE_URL="http://$(adresse_joignable "$1"):$PORT"; }      # $1 = adresse d'écoute réelle de la carte
adresse_affichee() { case "$BASE_URL" in "http://127.0.0.1:"*) echo "http://localhost:$PORT/" ;; *) echo "$BASE_URL/" ;; esac; }

attendre_sante() {   # $1 = secondes maximum
  local i
  for ((i = 0; i < $1; i++)); do
    curl -fsS --max-time 3 "$BASE_URL/sante" >/dev/null 2>&1 && return 0
    sleep 1
  done
  return 1
}

pid_local() { [ -f "$PID_FILE" ] && cat "$PID_FILE" 2>/dev/null || true; }
local_actif() {   # le numéro noté doit être encore celui de notre serveur (après un redémarrage, il peut avoir été réattribué)
  local p commande
  p=$(pid_local)
  [ -n "$p" ] && kill -0 "$p" 2>/dev/null || return 1
  commande=$(ps -ww -p "$p" -o args= 2>/dev/null || true)      # vide si « ps » ne sait pas le dire (Git Bash) : on s'en tient au numéro
  case "$commande" in ''|*serveur.py*) return 0 ;; *) return 1 ;; esac
}
docker_actif() { docker_disponible && [ -n "$(docker compose ps -q 2>/dev/null || true)" ]; }

# .env peut contenir des clés : il ne doit pas être lisible par les autres utilisateurs de la machine (Linux, macOS).
verifier_permissions() {
  case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) return 0 ;; esac      # pas de droits Unix sous Windows
  [ -f "$FICHIER_ENV" ] || return 0
  local mode
  mode=$(stat -c '%a' "$FICHIER_ENV" 2>/dev/null || stat -f '%Lp' "$FICHIER_ENV" 2>/dev/null || true)
  if [ -n "$mode" ] && [ "${mode: -1}" != 0 ]; then
    alerte "$FICHIER_ENV est lisible par tous les utilisateurs (droits $mode) : chmod 600 $FICHIER_ENV"
  fi
  return 0
}

adresses_reseau() {   # adresses IPv4 de cette machine (hors boucle locale), si le système sait les donner
  { hostname -I 2>/dev/null || true; } | tr ' ' '\n' | grep -E '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$' | grep -v '^127\.' || true
}

annoncer_reseau() {   # dit clairement qui peut atteindre la carte
  local adresse=$1
  case "$adresse" in
    127.*|localhost) info "accessible depuis cet ordinateur seulement (adresse d'écoute $adresse) ; pour l'ouvrir au réseau : HOTE=0.0.0.0 ./deploy.sh restart (si ADRESSE est définie, la changer aussi)" ;;
    *)
      alerte "la carte est visible depuis le réseau (adresse d'écoute $adresse) : n'ouvrez le port $PORT qu'aux postes autorisés (voir matieres_premieres/pare_feu.sh)"
      local ip
      for ip in $(adresses_reseau); do info "depuis un autre poste du réseau : http://$ip:$PORT/"; done ;;
  esac
}

mode_effectif() {   # le mode demandé, ou à défaut celui qui tourne, ou à défaut Docker s'il est disponible
  if [ "$MODE" != auto ]; then echo "$MODE"; return; fi
  if local_actif; then echo local; return; fi
  if docker_actif; then echo docker; return; fi
  if docker_disponible; then echo docker; else echo local; fi
}

# ---------------------------------------------------------------------------------------------- mode local
preparer_dependances() {
  # Aucune bibliothèque externe aujourd'hui : l'environnement virtuel n'est créé que si requirements.txt en liste une.
  if grep -qvE '^[[:space:]]*(#|$)' requirements.txt 2>/dev/null; then
    info "installation des dépendances Python dans .venv"
    [ -d .venv ] || "$PYTHON" -m venv .venv || echec 1 "impossible de créer .venv (paquet python3-venv manquant ?)"
    local pip=.venv/bin/pip; [ -x "$pip" ] || pip=.venv/Scripts/pip
    "$pip" install --quiet -r requirements.txt || echec 4 "échec de l'installation des dépendances"
    PYTHON=$(cd .venv && pwd)/bin/python; [ -x "$PYTHON" ] || PYTHON=$(cd .venv && pwd)/Scripts/python
  fi
}

preparer_donnees() {
  [ "$SANS_DONNEES" = 1 ] && { info "SANS_DONNEES=1 : aucun téléchargement"; return 0; }
  info "téléchargement des données (les fichiers déjà présents sont conservés)"
  bash "$MP/telecharger.sh" || alerte "téléchargement incomplet : on utilise les fichiers déjà présents"
  if [ -s "$MP/data/brut/usgs_mcs2026.csv" ] && [ -s "$MP/data/brut/pays.geojson" ]; then
    "$PYTHON" "$MP/python/preparer.py" "$MP/data/brut" "$MP/data/mp.json" || echec 4 "la préparation des données a échoué"
  else
    echec 4 "données de base absentes : vérifiez la connexion internet, puis relancez ./deploy.sh"
  fi
  "$PYTHON" "$MP/python/api_change.py" "$MP/data/change.json" \
    || alerte "API de change indisponible : la carte affichera les prix en dollars seulement"
}

# Python à utiliser (variable PYTHON). S'il n'y en a aucun, propose le Python portable : question « oui/non » dans un terminal,
# ou --installer-python. Sans terminal et sans l'option, rien n'est téléchargé. DEPLOY_REPONSE (oui/non) : pour les tests.
CONSEIL_PYTHON="pour installer Python vous-même : macOS : brew install python3, ou https://www.python.org/downloads/ ; Debian/Ubuntu : sudo apt install python3 ; Windows : https://www.python.org/downloads/"
assurer_python() {
  local ligne version taille reponse docker=""
  if PYTHON=$(trouver_python 2>/dev/null); then return 0; fi
  if command -v docker >/dev/null 2>&1 && ! docker_disponible; then
    docker=" Docker est installé mais pas démarré : vous pouvez aussi le démarrer, puis relancer ./deploy.sh."
  fi
  ligne=$(ligne_python_portable) \
    || echec 1 "Python 3.8 ou plus récent est introuvable, et aucun Python portable n'est prévu pour ce système ($(uname -s) $(uname -m)) : $CONSEIL_PYTHON"
  IFS=, read -r _ _ version taille _ _ <<< "$ligne"
  if [ "$INSTALLER_PYTHON" != 1 ]; then
    reponse=${DEPLOY_REPONSE:-}
    if [ -z "$reponse" ]; then
      [ -t 0 ] || echec 1 "Python 3.8 ou plus récent est introuvable.$docker Relancez dans un terminal pour répondre à la question, ou ajoutez --installer-python ; $CONSEIL_PYTHON"
      {
        echo "[deploy] Python 3.8 ou plus récent est introuvable sur cette machine.$docker"
        echo "[deploy] Téléchargement prévu : Python ${version%%+*} portable (environ $((taille / 1000000)) Mo, source officielle python-build-standalone, empreinte vérifiée), dans $PYTHON_PORTABLE_DIR."
        echo "[deploy] Rien n'est installé ailleurs ; pour l'enlever, supprimez ce dossier."
        printf '%s' "[deploy] Python nécessaire au lancement de l'application, autorisez-vous le téléchargement de Python ? (oui/non) "
      } >&2
      read -r reponse || reponse=""
    fi
    reponse=$(printf '%s' "$reponse" | tr '[:upper:]' '[:lower:]' | tr -d '[:space:].')     # « Oui », « oui » ou « oui. » : même réponse
    case "$reponse" in
      o|oui) ;;
      n|non) echec 1 "Python n'est pas installé ; $CONSEIL_PYTHON" ;;
      *) echec 1 "réponse non comprise (attendu : oui ou non), Python n'est pas installé ; $CONSEIL_PYTHON" ;;
    esac
  fi
  installer_python_portable || echec $? "installation de Python portable impossible (voir ci-dessus)"
  PYTHON=$(trouver_python) || echec 4 "Python portable installé mais introuvable"
  info "Python portable utilisé : $PYTHON"
}

local_demarrer() {
  verifier_prerequis curl
  assurer_python
  if local_actif; then info "déjà démarrée (processus $(pid_local)) : $(adresse_affichee)"; return 0; fi
  port_occupe "$PORT" "$ADRESSE_LOCALE" && echec 3 "le port $PORT est déjà utilisé. Libérez-le ou choisissez-en un autre : PORT_MP=8011 ./deploy.sh"
  preparer_dependances
  preparer_donnees
  mkdir -p "$DOSSIER_RUN"; chmod 700 "$DOSSIER_RUN" 2>/dev/null || true     # le journal reste privé
  info "démarrage du serveur sur ${ADRESSE_LOCALE}:$PORT"
  # --port explicite : une variable PORT du terminal ne doit pas changer le port local (serveur.py la lit pour les hébergeurs)
  ADRESSE="$ADRESSE_LOCALE" PORT_MP="$PORT" nohup "$PYTHON" "$MP/python/serveur.py" --port "$PORT" > "$LOG_FILE" 2>&1 &
  echo $! > "$PID_FILE"
  if ! attendre_sante 20; then
    tail -n 15 "$LOG_FILE" >&2 || true
    local_arreter_silencieux
    echec 4 "le serveur ne répond pas (journal : $LOG_FILE)"
  fi
  info "carte démarrée : $(adresse_affichee)   (arrêt : ./deploy.sh stop)"
}

arreter_pid() {   # arrête un processus et ses fils ; sous Windows (Git Bash), le processus Python natif a un autre numéro
  local p=$1 w=""
  [ -r "/proc/$p/winpid" ] && w=$(cat "/proc/$p/winpid" 2>/dev/null || true)
  kill "$p" 2>/dev/null || true
  [ -n "$w" ] && command -v taskkill >/dev/null 2>&1 && taskkill //F //T //PID "$w" >/dev/null 2>&1 || true
  local i
  for i in 1 2 3 4 5 6 7 8 9 10; do kill -0 "$p" 2>/dev/null || return 0; sleep 0.5; done
  kill -9 "$p" 2>/dev/null || true
}

local_arreter_silencieux() { local p; p=$(pid_local); [ -n "$p" ] && arreter_pid "$p"; rm -f "$PID_FILE"; }

local_arreter() {
  if local_actif; then
    info "arrêt du serveur local (processus $(pid_local))"
    local_arreter_silencieux
    info "arrêté"
  else
    rm -f "$PID_FILE"
    info "aucun serveur local en cours"
  fi
}

# ---------------------------------------------------------------------------------------------- mode docker
docker_demarrer() {
  docker_disponible || echec 1 "Docker n'est pas disponible (installé et démarré ?). Utilisez --local ou installez Docker."
  info "construction de l'image et démarrage du conteneur"
  docker compose up -d --build --wait --wait-timeout 180 \
    || {
      docker compose logs --no-color --tail 30 >&2 || true
      # conteneur créé mais jamais démarré (port occupé, par exemple) : on le retire ; un conteneur démarré est gardé
      [ -z "$(docker compose ps -a -q --status created 2>/dev/null || true)" ] || docker compose rm -f >&2 || true
      echec 4 "le conteneur n'est pas devenu « healthy » (voir ci-dessus)"
    }
  info "carte démarrée : $(adresse_affichee)   (arrêt : ./deploy.sh stop)"
}

docker_arreter() {
  if docker_disponible; then
    info "arrêt du conteneur (les données restent dans le volume Docker)"
    docker compose down
  else
    info "Docker indisponible : rien à arrêter de ce côté"
  fi
}

# ---------------------------------------------------------------------------------------------- commandes
demarrer() {
  verifier_permissions
  local ecoute=$HOTE
  case "$(mode_effectif)" in
    docker) viser "$ecoute"; docker_demarrer ;;
    *) [ "$MODE" = auto ] && alerte "Docker indisponible : démarrage en local"; ecoute=$ADRESSE_LOCALE; viser "$ecoute"; local_demarrer ;;
  esac
  annoncer_reseau "$ecoute"       # en local, l'adresse réellement écoutée peut venir de ADRESSE et non de HOTE
}

arreter() {
  case "$(mode_effectif)" in
    docker) docker_arreter ;;
    *) local_arreter ;;
  esac
}

etat() {
  case "$(mode_effectif)" in
    docker) docker compose ps ;;
    *)
      viser "$ADRESSE_LOCALE"
      if local_actif; then
        info "local : en marche (processus $(pid_local))"
        curl -fsS --max-time 3 "$BASE_URL/sante" && echo || alerte "le processus tourne mais ne répond pas sur le port $PORT"
      else
        info "local : arrêté"
      fi ;;
  esac
}

journal() {
  case "$(mode_effectif)" in
    docker) docker compose logs -f ;;
    *) [ -f "$LOG_FILE" ] || echec 2 "pas de journal : le serveur local n'a pas été démarré"; tail -f "$LOG_FILE" ;;
  esac
}

code_http() { curl -s -o /dev/null -w "%{http_code}" --max-time 10 "$BASE_URL$1" || true; }

controler() {   # test de déploiement : chaque ligne doit répondre comme prévu
  local mauvais=0 chemin attendu reel
  while read -r chemin attendu; do
    reel=$(code_http "$chemin")
    if [ "$reel" = "$attendu" ]; then info "contrôle $chemin -> $reel"; else alerte "contrôle $chemin : attendu $attendu, reçu $reel"; mauvais=1; fi
  done <<LISTE
/sante 200
/ 200
/carte_mp.css 200
/carte_mp.js 200
/dashboard_mp.html 200
/dashboard_mp.js 200
/vendor/leaflet/leaflet.js 200
/favicon.svg 200
/.env 404
/python/preparer.py 404
/telecharger.sh 404
/data/ 404
LISTE
  if [ "$SANS_DONNEES" != 1 ]; then
    for chemin in /data/mp.json /api/change; do
      reel=$(code_http "$chemin")
      if [ "$reel" = 200 ]; then info "contrôle $chemin -> 200"; else alerte "contrôle $chemin : attendu 200, reçu $reel"; mauvais=1; fi
    done
  fi
  return $mauvais
}

SMOKE_FINI=0
smoke() {
  trap '[ "$SMOKE_FINI" = 1 ] || { alerte "test interrompu, arrêt"; arreter || true; }' EXIT
  demarrer
  attendre_pret                   # premier lancement Docker : le conteneur est « healthy » avant la fin des téléchargements
  if controler; then info "test de déploiement : RÉUSSI"; SMOKE_FINI=1; arreter; trap - EXIT; return 0; fi
  SMOKE_FINI=1; arreter || true; trap - EXIT
  echec 4 "test de déploiement : ÉCHEC"
}

# Carte hébergée : le premier appel peut réveiller le service (environ 1 min), puis les données sont préparées. On attend
# /pret (données prêtes) et non /sante (serveur en marche), et le message final dit lequel des deux a manqué.
attendre_pret() {
  local limite=$((SECONDS + ATTENTE_PRET)) joignable=0 statut=000 raison="" reponse
  info "attente de $BASE_URL (au plus $ATTENTE_PRET s)"
  while :; do
    if [ "$joignable" = 0 ] && [ "$(code_http /sante)" = 200 ]; then joignable=1; info "serveur joignable (/sante 200)"; fi
    if [ "$joignable" = 1 ]; then
      if [ "$SANS_DONNEES" = 1 ]; then return 0; fi
      reponse=$(curl -s --max-time 10 -w '\n%{http_code}' "$BASE_URL/pret" || true)
      statut=${reponse##*$'\n'}
      if [ "$statut" = 200 ]; then info "application prête (/pret 200)"; return 0; fi
      raison=$(printf '%s' "$reponse" | sed -n 's/.*"raison": *"\([^"]*\)".*/\1/p')
    fi
    [ "$SECONDS" -lt "$limite" ] || break
    sleep 2
  done
  [ "$joignable" = 1 ] || echec 4 "serveur injoignable après $ATTENTE_PRET s : $BASE_URL/sante ne répond pas 200"
  echec 4 "serveur joignable mais données non prêtes après $ATTENTE_PRET s : /pret -> $statut ${raison:-(pas de raison donnée)}"
}

smoke_distant() {   # ne démarre et n'arrête rien
  verifier_prerequis curl
  attendre_pret
  if controler; then info "test de déploiement : RÉUSSI ($BASE_URL)"; return 0; fi
  echec 4 "test de déploiement : ÉCHEC ($BASE_URL)"
}

# ---------------------------------------------------------------------------------------------- préproduction et publication
verifier_nombre() { case "$2" in ''|*[!0-9]*) echec 2 "$1 doit être un nombre de secondes (reçu : « $2 »)" ;; esac; }

# Variables données à Render (render.yaml), une par ligne « NOM=valeur » : la préproduction reçoit exactement les mêmes.
variables_render() {
  tr -d '\r' < render.yaml | awk '
    /^[[:space:]]*- key:/ { cle = $3; next }
    cle != "" && /^[[:space:]]*value:/ {
      v = $0; sub(/^[[:space:]]*value:[[:space:]]*/, "", v); sub(/[[:space:]]+#.*$/, "", v); gsub(/^"|"[[:space:]]*$/, "", v)
      print cle "=" v; cle = "" }'
}

version_distante() {   # « version » annoncée par /sante, vide si le serveur ne répond pas ou ne la donne pas
  { curl -s --max-time 10 "$BASE_URL/sante" || true; } | sed -n 's/.*"version": *"\([^"]*\)".*/\1/p'
}

retirer_preprod() {
  [ "$PREPROD_LANCE" = 1 ] || return 0
  docker rm -f "$PREPROD_NOM" >/dev/null 2>&1 || alerte "conteneur de préproduction à retirer à la main : docker rm -f $PREPROD_NOM"
  PREPROD_LANCE=0
}

fin_publication() {   # toujours exécutée en sortie : retire la préproduction et dit la vérité sur une publication en cours
  local code=$?
  trap - EXIT
  if [ "$PREPROD_LANCE" = 1 ]; then
    [ "$code" = 0 ] || docker logs --tail 20 "$PREPROD_NOM" >&2 || true
    retirer_preprod
  fi
  if [ "$HOOK_APPELE" = 1 ] && [ "$PUBLICATION_CONFIRMEE" != 1 ]; then
    alerte "publication demandée, version non confirmée : vérifiez Render avant de réessayer"
    [ "$code" != 0 ] || code=4
  fi
  exit "$code"
}

interrompre() {
  if [ "$HOOK_APPELE" = 1 ]; then alerte "interrompu après la demande de publication"; else alerte "interrompu : aucune publication demandée"; fi
  exit 4
}

surveiller_la_fin() { trap fin_publication EXIT; trap interrompre INT TERM HUP; }

# Chaque étape est vérifiée explicitement (« || echec ») : rien ne repose sur le seul « set -e ».
preprod() {
  verifier_prerequis curl
  docker_disponible || echec 1 "Docker n'est pas disponible : la préproduction a besoin de Docker (installé et démarré)"
  verifier_nombre ATTENTE_PRET "$ATTENTE_PRET"
  port_occupe "$PREPROD_PORT" && echec 3 "le port $PREPROD_PORT (préproduction) est déjà utilisé : libérez-le"
  local sha ligne
  sha=$(git rev-parse HEAD 2>/dev/null) || sha=preprod
  local options=(-e "PORT=$PREPROD_PORT" -e "RENDER_GIT_COMMIT=$sha")
  while IFS= read -r ligne; do options+=(-e "$ligne"); done < <(variables_render)

  info "préproduction : construction de l'image"
  docker build -q -t "$PREPROD_IMAGE" . >/dev/null || echec 4 "préproduction : la construction de l'image a échoué"
  docker rm -f "$PREPROD_NOM" >/dev/null 2>&1 || true      # reste d'un essai tué sans avoir pu nettoyer
  PREPROD_LANCE=1
  docker run -d --name "$PREPROD_NOM" -p "127.0.0.1:$PREPROD_PORT:$PREPROD_PORT" "${options[@]}" "$PREPROD_IMAGE" >/dev/null \
    || echec 4 "préproduction : le conteneur ne démarre pas"

  BASE_URL="http://127.0.0.1:$PREPROD_PORT"
  SANS_DONNEES=0                                           # un SANS_DONNEES du .env ne doit pas alléger les contrôles
  attendre_pret
  controler || echec 4 "préproduction : un contrôle a échoué"
  [ "$(version_distante)" = "$sha" ] || echec 4 "préproduction : /sante n'annonce pas la version $sha"
  retirer_preprod
  info "préproduction : RÉUSSIE"
}

hook_valide() {
  local https='^https://[^[:space:]"\\]+$' locale='^http://(localhost|127\.0\.0\.1)(:[0-9]+)?/[^[:space:]"\\]*$'
  [[ "$HOOK_RENDER" =~ $https || "$HOOK_RENDER" =~ $locale ]]
}

verifier_depot() {   # $1 = commit que doit désigner la branche distante
  [ -z "$(git status --porcelain)" ] || echec 1 "publication refusée : changements non commités (git status)"
  [ "$(git rev-parse HEAD)" = "$1" ] || echec 1 "publication refusée : HEAD n'est pas origin/$BRANCHE_PUBLIEE (poussez ou tirez d'abord)"
}

# SEUL endroit qui appelle le hook. L'adresse passe par l'entrée de curl (-K -) : ni affichée, ni visible dans « ps ».
appeler_hook() {   # $1 = commit à publier
  [ "$TESTS_OK" = 1 ] || echec 4 "hook refusé : les tests et la préproduction n'ont pas réussi"
  local separateur='?' code
  case "$HOOK_RENDER" in *\?*) separateur='&' ;; esac      # Render met déjà « ?key=... » : on ajoute, on ne remplace pas
  info "demande de publication à Render pour $1"
  HOOK_APPELE=1
  code=$(printf 'url = "%s"\n' "$HOOK_RENDER${separateur}ref=$1" \
         | curl -s -o /dev/null -w '%{http_code}' --max-time 30 -X POST -K - || true)
  case "$code" in
    2??) info "Render a accepté la demande (HTTP $code)" ;;
    *) echec 4 "Render n'a pas accepté la demande (HTTP ${code:-000})" ;;
  esac
}

attendre_version() {   # $1 = commit attendu. /pret seul ne suffit pas : l'ancienne version répond pendant la construction
  local limite=$((SECONDS + ATTENTE_PUBLICATION)) vue=""
  info "attente de la version $1 sur $BASE_URL (au plus $ATTENTE_PUBLICATION s)"
  while :; do
    vue=$(version_distante)
    if [ "$vue" = "$1" ]; then info "version en ligne : $1"; return 0; fi
    [ "$SECONDS" -lt "$limite" ] || break
    sleep 2
  done
  echec 4 "version $1 pas en ligne après $ATTENTE_PUBLICATION s (dernière version vue : ${vue:-aucune})"
}

publier() {
  verifier_prerequis git curl
  verifier_permissions
  local branche sha
  branche=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || echec 1 "publication refusée : pas un dépôt Git"
  [ "$branche" = "$BRANCHE_PUBLIEE" ] || echec 1 "publication refusée : branche courante « $branche », attendue « $BRANCHE_PUBLIEE »"
  hook_valide || echec 1 "RENDER_DEPLOY_HOOK absent ou invalide : à mettre dans .env (voir .env.example) ; sa valeur n'est jamais affichée"
  RENDER_URL=${RENDER_URL%/}
  url_acceptable "$RENDER_URL" || echec 2 "RENDER_URL refusée : « $RENDER_URL » (attendu : https://hôte)"
  verifier_nombre ATTENTE_PUBLICATION "$ATTENTE_PUBLICATION"
  verifier_nombre ATTENTE_PRET "$ATTENTE_PRET"
  git fetch --quiet origin "$BRANCHE_PUBLIEE" || echec 4 "git fetch impossible : publication annulée"
  sha=$(git rev-parse FETCH_HEAD)
  verifier_depot "$sha"
  assurer_python

  info "tests (suite complète)"
  ( unset PORT_MP HOTE ADRESSE SANS_DONNEES API_CHANGE ATTENTE_PRET ATTENTE_PUBLICATION RENDER_URL PREPROD_PORT
    cd "$MP" && "$PYTHON" -m unittest discover -s tests ) || echec 4 "tests en échec : aucune publication demandée"
  preprod
  verifier_depot "$sha"                                    # rien n'a changé pendant les tests
  TESTS_OK=1

  appeler_hook "$sha"
  BASE_URL=$RENDER_URL
  attendre_version "$sha"
  attendre_pret
  controler || echec 4 "version $sha en ligne mais un contrôle échoue"
  PUBLICATION_CONFIRMEE=1
  info "publication RÉUSSIE : $sha sur $BASE_URL"
}

case "$COMMANDE" in
  preprod) surveiller_la_fin; preprod ;;
  publier) surveiller_la_fin; publier ;;
  start)   if [ "$URL_DONNEE" = 1 ]; then smoke_distant; elif [ "$SMOKE" = 1 ]; then smoke; else demarrer; fi ;;
  stop)    arreter ;;
  restart) arreter; demarrer ;;
  status)  etat ;;
  logs)    journal ;;
esac
