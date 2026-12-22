"""Extraits d'écoute des styles de musique proposés (environ 40 s chacun, MP3) : assets/music/propositions/.

Usage : python scripts/propositions_musique.py
Le style retenu se règle ensuite dans config/storyboard.yaml (parametres.musique_style).
"""
import subprocess
import sys
import wave

import numpy as np

from commun import RACINE, ffmpeg
from musique import FE, STYLES, composer


def main():
    dossier = RACINE / "assets" / "music" / "propositions"
    dossier.mkdir(parents=True, exist_ok=True)
    ff = ffmpeg()
    for cle, s in STYLES.items():
        mesure = 4 * 60 / s["bpm"]
        x = composer(18 * mesure, cle)                      # intro, A, B, pause, C, outro
        wav = dossier / f"{cle}.wav"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(FE)
            w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
        mp3 = dossier / f"{cle}.mp3"
        subprocess.run([ff, "-v", "error", "-y", "-i", str(wav), "-af", "loudnorm=I=-16:TP=-1.5", "-c:a", "libmp3lame",
                        "-b:a", "192k", str(mp3)], check=True)
        wav.unlink()
        print(f"{cle:16} {s['nom']:28} {s['bpm']} BPM  {18 * mesure:4.1f} s  → {mp3.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
