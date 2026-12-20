"""Bande son de la vidéo sans voix : musique originale composée par scripts/musique.py (aucune ressource externe).

Le style se choisit dans config/storyboard.yaml (parametres.musique_style ; extraits d'écoute :
assets/music/propositions/, produits par scripts/propositions_musique.py). La musique est composée à la durée de la
vidéo finale, c'est-à-dire après l'accélération (parametres.vitesse).

Sorties : assets/music/musique_originale.wav, build/audio_mix.wav (48 kHz, stéréo).
"""
import sys
import wave

import numpy as np

from commun import CONSTRUCTION, RACINE, chronologie, storyboard, vitesse
from musique import FE, STYLES, composer


def ecrire_wav(f, x):
    with wave.open(str(f), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(FE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def main():
    _, total = chronologie()
    duree = total / vitesse()
    style = storyboard()["parametres"].get("musique_style", "A_tech_pulse")
    if style not in STYLES:
        raise SystemExit(f"style de musique inconnu : {style} (choix : {', '.join(STYLES)})")
    m = composer(duree, style)
    n = int(np.ceil(duree * FE))
    m = np.pad(m, ((0, max(0, n - len(m))), (0, 0)))[:n]
    (RACINE / "assets/music").mkdir(parents=True, exist_ok=True)
    ecrire_wav(RACINE / "assets/music/musique_originale.wav", m)
    CONSTRUCTION.mkdir(exist_ok=True)
    ecrire_wav(CONSTRUCTION / "audio_mix.wav", m)
    print(f"bande son : {duree:.1f} s, style « {STYLES[style]['nom']} » ({STYLES[style]['bpm']} BPM), sans voix")
    return 0


if __name__ == "__main__":
    sys.exit(main())
