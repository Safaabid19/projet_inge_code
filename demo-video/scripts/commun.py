"""Fonctions partagées par les scripts de production : chemins, storyboard, thème et chronologie.

La chronologie part des durées réelles de la narration (narration/timings.json, écrit par generate_voice.py) :
chaque scène dure au moins sa durée cible, et au moins le temps de sa dernière phrase plus une marge.
Deux scènes voisines se chevauchent de la durée du fondu enchaîné.
"""
import json
import re
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parent.parent          # demo-video/
DEPOT = RACINE.parent                                    # racine du dépôt
CONFIG = RACINE / "config"
NARRATION = RACINE / "narration"
ENREGISTREMENTS = RACINE / "recordings"
SOUS_TITRES = RACINE / "subtitles"
SORTIE = RACINE / "output"
CONSTRUCTION = RACINE / "build"                          # fichiers intermédiaires (non versionnés)
FFMPEG_DOSSIER_ENV = "FFMPEG_DIR"


def storyboard():
    return yaml.safe_load((CONFIG / "storyboard.yaml").read_text(encoding="utf-8"))


def theme():
    return json.loads((CONFIG / "theme.json").read_text(encoding="utf-8"))


def timings():
    return json.loads((NARRATION / "timings.json").read_text(encoding="utf-8"))


def instant(expr, scene_t):
    """Convertit « 3.2 », « p2+0.5 » ou « fin-1.5 » en secondes depuis le début de la scène."""
    if isinstance(expr, (int, float)):
        return float(expr)
    e = str(expr).replace(" ", "")
    m = re.fullmatch(r"p(\d+)([+-][\d.]+)?", e)
    if m:
        return scene_t["phrases"][int(m.group(1)) - 1]["debut"] + float(m.group(2) or 0)
    m = re.fullmatch(r"fin([+-][\d.]+)?", e)
    if m:
        return scene_t["duree"] + float(m.group(1) or 0)
    return float(e)


def vitesse():
    """Facteur d'accélération appliqué au montage final (1 = vitesse réelle de la capture)."""
    return float(storyboard()["parametres"].get("vitesse", 1.0))


def chronologie():
    """Début absolu de chaque scène dans la vidéo finale, et durée totale."""
    sb, t = storyboard(), timings()
    tr = float(sb["parametres"]["transition"])
    debut, out = 0.0, []
    for s in sb["scenes"]:
        st = t["scenes"][s["id"]]
        out.append({"id": s["id"], "debut": debut, "duree": st["duree"]})
        debut += st["duree"] - tr
    total = debut + tr
    return out, total


def ffmpeg(nom="ffmpeg"):
    """Chemin de ffmpeg / ffprobe : variable FFMPEG_DIR, sinon installation winget (Gyan.FFmpeg), sinon PATH."""
    import os
    import shutil
    d = os.environ.get(FFMPEG_DOSSIER_ENV)
    if d and (Path(d) / f"{nom}.exe").exists():
        return str(Path(d) / f"{nom}.exe")
    base = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Packages"
    for p in sorted(base.glob("Gyan.FFmpeg*/ffmpeg-*/bin")):
        if (p / f"{nom}.exe").exists():
            return str(p / f"{nom}.exe")
    trouve = shutil.which(nom)
    if not trouve:
        raise SystemExit(f"{nom} introuvable : installez-le (winget install --id Gyan.FFmpeg) ou définissez FFMPEG_DIR")
    return trouve
