#!/usr/bin/env bash
# Règles de pare-feu (ufw, Ubuntu/Debian) pour ouvrir la carte à UN réseau précis, et à lui seul.
#
#   ./pare_feu.sh --reseau 192.168.1.0/24                 AFFICHE les commandes sans rien changer (mode par défaut)
#   sudo ./pare_feu.sh --reseau 192.168.1.0/24 --appliquer   les applique
#   sudo ./pare_feu.sh --reseau 192.168.1.0/24 --retirer     retire la règle de la carte
#
# Options : --port 8001 (port de la carte)   --ssh-port 22 (port SSH à garder ouvert)   --aide
#
# Ce que fait --appliquer, dans cet ordre :
#   1. autorise SSH (sinon activer le pare-feu coupe l'accès à distance à la machine) ;
#   2. refuse par défaut tout ce qui entre, autorise tout ce qui sort ;
#   3. autorise le port de la carte, SEULEMENT depuis le réseau donné ;
#   4. active ufw.
# Limites : ne configure que le pare-feu de cette machine. Un pare-feu du fournisseur (groupe de sécurité du cloud) ou du
# routeur se règle ailleurs. Avec Docker, les ports publiés contournent ufw : voir restitution/5-reseau-permissions/guide-reseau.md.
# Codes de sortie : 0 succès · 1 ufw absent ou droits insuffisants · 2 mauvaise utilisation
set -euo pipefail

PORT=8001
SSH_PORT=22
RESEAU=""
APPLIQUER=0
RETIRER=0

echec() { local code=$1; shift; echo "[pare-feu] ERREUR : $*" >&2; exit "$code"; }
aide() { sed -n '2,/^set -euo/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'; }

while [ $# -gt 0 ]; do
  case "$1" in
    --reseau) [ $# -ge 2 ] || echec 2 "--reseau demande une valeur (ex. 192.168.1.0/24)"; RESEAU=$2; shift ;;
    --port) [ $# -ge 2 ] || echec 2 "--port demande une valeur"; PORT=$2; shift ;;
    --ssh-port) [ $# -ge 2 ] || echec 2 "--ssh-port demande une valeur"; SSH_PORT=$2; shift ;;
    --appliquer) APPLIQUER=1 ;;
    --retirer) RETIRER=1 ;;
    -h|--aide|--help) aide; exit 0 ;;
    *) echo "[pare-feu] option inconnue : $1" >&2; aide >&2; exit 2 ;;
  esac
  shift
done

# Validation stricte : ces valeurs finissent dans des commandes exécutées en administrateur.
[ -n "$RESEAU" ] || echec 2 "--reseau est obligatoire : indiquez le réseau autorisé, par exemple --reseau 192.168.1.0/24"
printf '%s' "$RESEAU" | grep -Eq '^([0-9]{1,3}\.){3}[0-9]{1,3}/([0-9]|[12][0-9]|3[0-2])$' \
  || echec 2 "réseau invalide : « $RESEAU » (attendu : adresse IPv4 et masque, ex. 192.168.1.0/24)"
for octet in $(printf '%s' "${RESEAU%/*}" | tr '.' ' '); do
  [ "$octet" -le 255 ] || echec 2 "réseau invalide : « $RESEAU » (un nombre dépasse 255)"
done
[ "$RESEAU" != "0.0.0.0/0" ] || echec 2 "0.0.0.0/0 ouvrirait la carte à tout Internet : indiquez un réseau précis"
# Un masque très court (10.0.0.0/0, 0.0.0.0/1) revient au même : on refuse tout masque inférieur à /8
[ "${RESEAU#*/}" -ge 8 ] || echec 2 "masque trop large : « $RESEAU » (au moins /8, par exemple 192.168.1.0/24)"
for valeur in "$PORT" "$SSH_PORT"; do
  case "$valeur" in ''|*[!0-9]*) echec 2 "port invalide : « $valeur »" ;; esac
  { [ "$valeur" -ge 1 ] && [ "$valeur" -le 65535 ]; } || echec 2 "port hors limites : $valeur"
done
[ "$APPLIQUER" = 1 ] && [ "$RETIRER" = 1 ] && echec 2 "--appliquer et --retirer s'excluent"

if [ "$RETIRER" = 1 ]; then
  COMMANDES=("ufw delete allow from $RESEAU to any port $PORT proto tcp")
else
  COMMANDES=(
    "ufw allow $SSH_PORT/tcp"
    "ufw default deny incoming"
    "ufw default allow outgoing"
    "ufw allow from $RESEAU to any port $PORT proto tcp"
    "ufw --force enable"
  )
fi

if [ "$APPLIQUER" = 0 ] && [ "$RETIRER" = 0 ]; then
  echo "[pare-feu] simulation : rien n'est modifié. Commandes qui seraient exécutées (ajoutez --appliquer pour les lancer) :"
  for c in "${COMMANDES[@]}"; do echo "  $c"; done
  exit 0
fi

command -v ufw >/dev/null 2>&1 || echec 1 "ufw n'est pas installé (sudo apt install ufw)"
[ "$(id -u)" = 0 ] || echec 1 "il faut les droits administrateur : relancez avec sudo"
for c in "${COMMANDES[@]}"; do
  echo "[pare-feu] $c"
  $c
done
echo "[pare-feu] terminé. Vérification : sudo ufw status verbose"
