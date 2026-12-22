"""Contrôle qualité de output/demo.mp4 avec FFprobe et FFmpeg.

Vérifie : résolution 1920 × 1080, 30 i/s, H.264 + AAC, durée proche de la durée visée (storyboard), absence d'écrans noirs,
volume intégré proche de -16 LUFS sans écrêtage, présence des sous-titres SRT. Produit aussi des planches d'images
(build/controle_*.png) pour le contrôle visuel séquence par séquence. Code de sortie 1 si un contrôle échoue.
"""
import json
import re
import subprocess
import sys

from commun import CONSTRUCTION, RACINE, SORTIE, SOUS_TITRES, chronologie, ffmpeg, storyboard, vitesse



def main():
    CIBLE_DUREE = float(storyboard()["parametres"]["duree_visee"])
    TOLERANCE = max(10.0, 0.2 * CIBLE_DUREE)
    ff, fp = ffmpeg(), ffmpeg("ffprobe")
    f = SORTIE / "demo.mp4"
    info = json.loads(subprocess.run([fp, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(f)],
                                     capture_output=True, text=True).stdout)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next(s for s in info["streams"] if s["codec_type"] == "audio")
    duree = float(info["format"]["duration"])
    ips = eval(v["r_frame_rate"])
    controles = [
        ("résolution 1920 × 1080", v["width"] == 1920 and v["height"] == 1080, f"{v['width']} × {v['height']}"),
        ("30 images par seconde", abs(ips - 30) < 0.01, f"{ips:.2f} i/s"),
        ("vidéo H.264", v["codec_name"] == "h264", v["codec_name"]),
        ("audio AAC", a["codec_name"] == "aac", f"{a['codec_name']} {a.get('sample_rate')} Hz {a.get('channels')} canaux"),
        ("format 16:9", abs(v["width"] / v["height"] - 16 / 9) < 0.01, v.get("display_aspect_ratio", "")),
        (f"durée {CIBLE_DUREE:.0f} s ± {TOLERANCE:.0f}", abs(duree - CIBLE_DUREE) <= TOLERANCE, f"{duree:.2f} s"),
    ]
    # écrans noirs (au moins 0,3 s sous 10 % de luminance)
    r = subprocess.run([ff, "-v", "info", "-i", str(f), "-vf", "blackdetect=d=0.3:pix_th=0.10", "-an", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    noirs = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)
    controles.append(("aucun écran noir", not noirs, ", ".join(f"{x}–{y} s" for x, y in noirs) or "aucun"))
    # volume
    r = subprocess.run([ff, "-v", "info", "-i", str(f), "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    i_lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])
    crete = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)[-1])
    controles.append(("volume intégré -16 LUFS ± 1,5", abs(i_lufs + 16) <= 1.5, f"{i_lufs:.1f} LUFS"))
    controles.append(("crête vraie ≤ -1 dBFS", crete <= -1.0, f"{crete:.1f} dBFS"))
    srt = SOUS_TITRES / "demo.srt"
    nb = srt.read_text(encoding="utf-8").count(" --> ") if srt.exists() else 0
    controles.append(("légendes SRT", nb > 0, f"{nb} légendes"))
    echec = False
    for nom, ok, detail in controles:
        echec |= not ok
        print(f"[{'OK' if ok else 'ÉCHEC'}] {nom} : {detail}")
    # planches de contrôle : une image par seconde et demie, par séquence
    chrono, _ = chronologie()
    v = vitesse()                                    # séquences repérées sur la vidéo accélérée
    chrono = [dict(c, debut=c["debut"] / v, duree=c["duree"] / v) for c in chrono]
    titres = {s["id"]: s["titre"] for s in storyboard()["scenes"]}
    for c in chrono:
        subprocess.run([ff, "-v", "error", "-y", "-ss", f"{c['debut']:.2f}", "-t", f"{c['duree']:.2f}", "-i", str(f),
                        "-vf", "fps=2/3,scale=640:-1,tile=4x4:padding=6:color=0x0d1422", "-frames:v", "1",
                        str(CONSTRUCTION / f"controle_{c['id']}.png")])
    print("planches de contrôle :", ", ".join(f"build/controle_{c['id']}.png" for c in chrono))
    return 1 if echec else 0


if __name__ == "__main__":
    sys.exit(main())
