"""Bande son de la vidéo sans voix : fichier audio (parametres.musique_fichier) ou, à défaut, musique composée par
scripts/musique.py.

Un fichier est coupé (ou bouclé) à la durée de la vidéo finale, normalisé (-16 LUFS, crête limitée) avec un fondu de sortie.

Sans fichier, le style se choisit dans config/storyboard.yaml (parametres.musique_style ; extraits d'écoute :
assets/music/propositions/, produits par scripts/propositions_musique.py). La musique est composée à la durée de la
vidéo finale, c'est-à-dire après l'accélération (parametres.vitesse).

Sorties : build/audio_mix.wav (et assets/music/musique_originale.wav pour la musique composée) (48 kHz, stéréo).
"""
import subprocess
import sys
import wave

import numpy as np

from commun import CONSTRUCTION, RACINE, chronologie, ffmpeg, storyboard, vitesse
from musique import FE, STYLES, composer


def ecrire_wav(f, x):
    with wave.open(str(f), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(FE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


FONDU_SORTIE = 3.0       # secondes


def depuis_fichier(fichier, duree):
    if not fichier.is_file():
        raise SystemExit(f"musique introuvable : {fichier}")
    CONSTRUCTION.mkdir(exist_ok=True)
    subprocess.run([ffmpeg(), "-y", "-v", "error", "-stream_loop", "-1", "-i", str(fichier), "-vn",
                    "-af", f"loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=out:st={duree - FONDU_SORTIE:.3f}:d={FONDU_SORTIE}", "-t", f"{duree:.3f}",
                    "-ar", str(FE), "-ac", "2", "-c:a", "pcm_s16le", str(CONSTRUCTION / "audio_mix.wav")], check=True)


def main():
    _, total = chronologie()
    duree = total / vitesse()
    fichier = storyboard()["parametres"].get("musique_fichier")
    if fichier:
        depuis_fichier(RACINE / fichier, duree)
        print(f"bande son : {duree:.1f} s, fichier {fichier}, sans voix")
        return 0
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
