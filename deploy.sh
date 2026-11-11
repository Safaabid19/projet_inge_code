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
#   --aide                       cette aide
#
# Réglages (fichier .env, voir .env.example, ou variables du terminal) :
#   PORT_MP (8001)   HOTE ou ADRESSE (127.0.0.1 : cet ordinateur seulement ; 0.0.0.0 : tout le réseau)   API_CHANGE (1)
#
# Codes de sortie : 0 succès · 1 prérequis manquant · 2 mauvaise utilisation · 3 port occupé · 4 échec du démarrage ou d'un contrôle
set -euo pipefail

RACINE="$(cd "$(dirname "$0")" && pwd)"
cd "$RACINE"
# shellcheck source=outils.sh
. ./outils.sh
charger_env "$RACINE"

COMMANDE=start
MODE=auto
SMOKE=0
SANS_DONNEES=${SANS_DONNEES:-0}
PORT=${PORT_MP:-8001}
ADRESSE_LOCALE=${ADRESSE:-${HOTE:-127.0.0.1}}
DOSSIER_RUN="${DEPLOY_RUN:-$RACINE/.run}"   # fichier du processus et journal du mode local (ignoré par git ; DEPLOY_RUN : pour les tests)
PID_FILE="$DOSSIER_RUN/serveur.pid"
LOG_FILE="$DOSSIER_RUN/serveur.log"
MP="$RACINE/matieres_premieres"

info()  { echo "[deploy] $*"; }
alerte() { echo "[deploy] attention : $*" >&2; }
echec() { local code=$1; shift; echo "[deploy] ERREUR : $*" >&2; exit "$code"; }

aide() { sed -n '2,/^set -euo/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'; }

# ---------------------------------------------------------------------------------------------- arguments
for arg in "$@"; do
  case "$arg" in
    start|stop|restart|status|logs) COMMANDE=$arg ;;
    --docker) MODE=docker ;;
    --local) MODE=local ;;
    --smoke) SMOKE=1 ;;
    --sans-donnees) SANS_DONNEES=1 ;;
    -h|--aide|--help) aide; exit 0 ;;
    *) echo "[deploy] option inconnue : $arg" >&2; aide >&2; exit 2 ;;
  esac
done
case "$PORT" in ''|*[!0-9]*) echec 2 "PORT_MP doit être un nombre (reçu : « $PORT »)" ;; esac
export SANS_DONNEES PORT_MP="$PORT" HOTE="${HOTE:-$ADRESSE_LOCALE}"

# ---------------------------------------------------------------------------------------------- outils
docker_disponible() {
  command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1 && docker compose version >/dev/null 2>&1
}

attendre_sante() {   # $1 = secondes maximum
  local i
  for ((i = 0; i < $1; i++)); do
    curl -fsS --max-time 3 "http://127.0.0.1:$PORT/sante" >/dev/null 2>&1 && return 0
    sleep 1
  done
  return 1
}

pid_local() { [ -f "$PID_FILE" ] && cat "$PID_FILE" 2>/dev/null || true; }
local_actif() { local p; p=$(pid_local); [ -n "$p" ] && kill -0 "$p" 2>/dev/null; }
docker_actif() { docker_disponible && [ -n "$(docker compose ps -q 2>/dev/null || true)" ]; }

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

local_demarrer() {
  verifier_prerequis curl
  PYTHON=$(trouver_python)
  if local_actif; then info "déjà démarrée (processus $(pid_local)) : http://localhost:$PORT/"; return 0; fi
  port_occupe "$PORT" && echec 3 "le port $PORT est déjà utilisé. Libérez-le ou choisissez-en un autre : PORT_MP=8011 ./deploy.sh"
  preparer_dependances
  preparer_donnees
  mkdir -p "$DOSSIER_RUN"
  info "démarrage du serveur sur ${ADRESSE_LOCALE}:$PORT"
  ADRESSE="$ADRESSE_LOCALE" PORT_MP="$PORT" nohup "$PYTHON" "$MP/python/serveur.py" > "$LOG_FILE" 2>&1 &
  echo $! > "$PID_FILE"
  if ! attendre_sante 20; then
    tail -n 15 "$LOG_FILE" >&2 || true
    local_arreter_silencieux
    echec 4 "le serveur ne répond pas (journal : $LOG_FILE)"
  fi
  info "carte démarrée : http://localhost:$PORT/   (arrêt : ./deploy.sh stop)"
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
    || { docker compose logs --no-color --tail 30 >&2 || true; echec 4 "le conteneur n'est pas devenu « healthy » (voir ci-dessus)"; }
  info "carte démarrée : http://localhost:$PORT/   (arrêt : ./deploy.sh stop)"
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
  case "$(mode_effectif)" in
    docker) docker_demarrer ;;
    *) [ "$MODE" = auto ] && alerte "Docker indisponible : démarrage en local"; local_demarrer ;;
  esac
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
      if local_actif; then
        info "local : en marche (processus $(pid_local))"
        curl -fsS --max-time 3 "http://127.0.0.1:$PORT/sante" && echo || alerte "le processus tourne mais ne répond pas sur le port $PORT"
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

code_http() { curl -s -o /dev/null -w "%{http_code}" --max-time 10 "http://127.0.0.1:$PORT$1" || true; }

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
  if controler; then info "test de déploiement : RÉUSSI"; SMOKE_FINI=1; arreter; trap - EXIT; return 0; fi
  SMOKE_FINI=1; arreter || true; trap - EXIT
  echec 4 "test de déploiement : ÉCHEC"
}

case "$COMMANDE" in
  start)   if [ "$SMOKE" = 1 ]; then smoke; else demarrer; fi ;;
  stop)    arreter ;;
  restart) arreter; demarrer ;;
  status)  etat ;;
  logs)    journal ;;
esac
