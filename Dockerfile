# Image de la carte des matières premières (page HTML + serveur Python restreint).
#   docker build -t carte-matieres-premieres .
#   docker run --init -p 127.0.0.1:8001:8001 carte-matieres-premieres
#   (ou : docker compose up --build -d)
# Image de base officielle, légère, multi-architecture (amd64 et arm64 : Linux, Intel Mac, Apple Silicon, Windows).
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT_MP=8001 \
    ADRESSE=0.0.0.0

# curl : utilisé par matieres_premieres/telecharger.sh pour télécharger les données (absent de l'image « slim »)
# upgrade : applique les correctifs de sécurité Debian parus depuis la publication de l'image de base (audit du 13/12/2026)
RUN apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Utilisateur sans privilèges : le conteneur ne tourne pas en root
RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin carte

WORKDIR /app

# 1. Dépendances d'abord : cette couche n'est reconstruite que si requirements.txt change.
#    Aujourd'hui il n'y a aucune bibliothèque externe : pip ne s'exécute que s'il y en a une.
COPY requirements.txt .
RUN if grep -qvE '^[[:space:]]*(#|$)' requirements.txt; then pip install --no-cache-dir -r requirements.txt; fi

# 2. Code (seulement ce qui sert à l'exécution, voir .dockerignore : ni données, ni tests, ni autre projet, ni .env)
COPY --chown=carte:carte matieres_premieres ./matieres_premieres
COPY --chown=carte:carte docker ./docker

# Fins de ligne Windows éventuelles (clone sous Windows sans .gitattributes) : sans effet si les fichiers sont déjà en LF.
# Le dossier de données est le seul endroit où l'application écrit ; il est monté en volume (voir compose.yaml).
RUN sed -i 's/\r$//' docker/entrypoint.sh matieres_premieres/*.sh \
    && mkdir -p /app/matieres_premieres/data \
    && chown -R carte:carte /app/matieres_premieres/data

USER carte
EXPOSE 8001

# Santé : le serveur répond sur /sante (python est déjà dans l'image, pas besoin de curl). PORT (hébergeur, ex. Render) passe
# avant PORT_MP ; l'image ne définit pas PORT : en local le conteneur reste sur 8001.
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import os,sys,urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:%s/sante' % (os.environ.get('PORT') or os.environ.get('PORT_MP','8001')), timeout=3).status == 200 else 1)"

ENTRYPOINT ["bash", "docker/entrypoint.sh"]
