"""Montage final avec FFmpeg, et commande unique de production.

  python scripts/render.py          montage seul (narration, captures, graphiques et son déjà produits)
  python scripts/render.py --tout   chaîne complète : minutage des légendes → captures Playwright → graphiques → musique → montage → contrôle

Étapes du montage :
  1. repère de synchronisation (carré magenta) retrouvé dans chaque enregistrement Playwright ;
     (vidéo sans voix : chaque geste suit la légende affichée qui l'annonce)
  2. une vidéo par scène (30 i/s) : découpe, zooms progressifs, bandeaux, compteur, ou scène de titre composée ;
  3. enchaînement des scènes par fondus, sous-titres gravés, bande son normalisée (-16 LUFS, deux passes) ;
  4. export MP4 H.264 + AAC dans output/demo.mp4.
"""
import json
import os
import re
import subprocess
import sys

from commun import (CONSTRUCTION, ENREGISTREMENTS, RACINE, SORTIE, chronologie, ffmpeg, instant, storyboard,
                    theme, timings, vitesse)

T = theme()
L, H, IPS = T["video"]["largeur"], T["video"]["hauteur"], T["video"]["ips"]
FF = None


def lancer(args, **kw):
    r = subprocess.run(args, cwd=RACINE, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode:
        print(r.stderr[-3000:])
        raise SystemExit(f"échec : {' '.join(map(str, args[:6]))} …")
    return r


# ------------------------------------------------------------------ 1. synchronisation
def decalage_scene(fichier):
    """Instant (s) où le carré magenta disparaît dans la vidéo : c'est le début de la scène."""
    r = subprocess.run([FF, "-v", "info", "-t", "8", "-i", str(fichier), "-vf",
                        "crop=16:16:2:2,scale=1:1,format=rgb24,showinfo", "-f", "rawvideo", "-"],
                       cwd=RACINE, capture_output=True)
    pts = [float(x) for x in re.findall(rb"pts_time:([\d.]+)", r.stderr)]
    pix = r.stdout
    magenta = [pix[3 * i] > 180 and pix[3 * i + 1] < 90 and pix[3 * i + 2] > 180 for i in range(min(len(pts), len(pix) // 3))]
    if not any(magenta):
        raise SystemExit(f"repère de synchronisation introuvable dans {fichier.name}")
    dernier = max(i for i, m in enumerate(magenta) if m)
    return pts[dernier + 1] if dernier + 1 < len(pts) else pts[dernier]


# ------------------------------------------------------------------ 2. scènes
def lisse(var, a, b, rampe):
    """Expression FFmpeg : 0 hors de [a, b], montée et descente en « smoothstep » de durée rampe (en unités de var)."""
    e1 = f"clip(({var}-{a})/{rampe},0,1)"
    e2 = f"clip(({b}-{var})/{rampe},0,1)"
    return f"(({e1})*({e1})*(3-2*({e1}))*({e2})*({e2})*(3-2*({e2})))"


def filtre_zooms(zooms, st):
    """zoompan (après passage en 2×) : zoom progressif vers chaque zone, puis retour à la vue entière."""
    if not zooms:
        return ""
    z_parts, cx_parts, cy_parts = [], [], []
    for z in zooms:
        a, b = instant(z["debut"], st) * IPS, instant(z["fin"], st) * IPS
        Z = min(L / z["l"], H / z["h"], 1.8)
        f = lisse("in", a, b, 0.9 * IPS)
        z_parts.append(f"{Z - 1:.4f}*{f}")
        cx, cy = 2 * (z["x"] + z["l"] / 2), 2 * (z["y"] + z["h"] / 2)
        cx_parts.append(f"({cx - L:.1f})*{f}")
        cy_parts.append(f"({cy - H:.1f})*{f}")
    zexp = "1+" + "+".join(z_parts)
    cx = f"({L}+" + "+".join(cx_parts) + ")"
    cy = f"({H}+" + "+".join(cy_parts) + ")"
    return (f",scale={2 * L}:{2 * H}:flags=lanczos,zoompan=z='{zexp}':x='clip({cx}-iw/zoom/2,0,iw-iw/zoom)'"
            f":y='clip({cy}-ih/zoom/2,0,ih-ih/zoom)':d=1:s={L}x{H}:fps={IPS}")


def apparition(a, b, x_fin, y_fin, glisse=40, sens="x"):
    """Positions x, y d'un calque qui glisse de « glisse » pixels en 0,45 s à son apparition
    (sens « x » : depuis la gauche ; « y » : depuis le bas ; « -y » : depuis le haut)."""
    e = f"clip((t-{a})/0.45,0,1)"
    dec = f"{glisse}*(1-{e})*(1-{e})"
    if sens == "x":
        return f"{x_fin}-{dec}", str(y_fin)
    return str(x_fin), (f"{y_fin}-{dec}" if sens == "-y" else f"{y_fin}+{dec}")


def scene_interactive(s, st, decal):
    entree = ["-i", str(ENREGISTREMENTS / f"{s['id']}.webm")]
    d = st["duree"]
    chaine = [f"[0:v]trim=start={decal:.3f}:duration={d:.3f},setpts=PTS-STARTPTS,fps={IPS}"
              f"{filtre_zooms(s.get('zooms', []), st)},format=yuv420p[v0]"]
    n, cour = 1, "v0"
    for i, ti in enumerate(s.get("titres", []), 1):
        a, b = instant(ti["debut"], st), min(d, instant(ti["fin"], st))
        entree += ["-loop", "1", "-t", f"{d:.3f}", "-i", str(CONSTRUCTION / f"bandeau_{s['id']}_{i}.png")]
        x, y = apparition(a, b, "(W-w)/2", 22, glisse=18, sens="-y")
        chaine.append(f"[{n}:v]format=rgba,fade=t=in:st={a:.2f}:d=0.35:alpha=1,fade=t=out:st={b - 0.35:.2f}:d=0.35:alpha=1[b{n}]")
        chaine.append(f"[{cour}][b{n}]overlay=x='{x}':y='{y}':enable='between(t,{a:.2f},{b:.2f})'[v{n}]")
        cour, n = f"v{n}", n + 1
    for i, k in enumerate(s.get("compteurs", []), 1):
        a = instant(k["debut"], st)
        b = min(d, a + k.get("duree", 5.5))
        entree += ["-framerate", str(IPS), "-i", str(CONSTRUCTION / f"compteur_{s['id']}_{i}" / "%03d.png")]
        chaine.append(f"[{n}:v]format=rgba,tpad=stop_mode=clone:stop_duration=10,setpts=PTS+{a:.3f}/TB,"
                      f"fade=t=in:st={a:.2f}:d=0.3:alpha=1,fade=t=out:st={b - 0.4:.2f}:d=0.4:alpha=1[c{n}]")
        x_fin = "W-w-70" if k["x"] == "droite" else k["x"]
        x, y = apparition(a, b, x_fin, k["y"])
        chaine.append(f"[{cour}][c{n}]overlay=x='{x}':y='{y}':enable='between(t,{a:.2f},{b:.2f})':eof_action=pass[v{n}]")
        cour, n = f"v{n}", n + 1
    return entree, chaine, cour


def png_largeur(f):
    import struct
    with open(f, "rb") as h:
        return struct.unpack(">I", h.read(24)[16:20])[0]


def scene_titre(s, st):
    d = st["duree"]
    entree = ["-loop", "1", "-t", f"{d:.3f}", "-i", str(CONSTRUCTION / "fond_titre.png")]
    # fond : zoom très lent (1 → 1,05) sur la vraie carte floutée
    chaine = [f"[0:v]scale={2 * L}:{2 * H},zoompan=z='1+0.05*on/{int(d * IPS)}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2'"
              f":d=1:s={L}x{H}:fps={IPS},format=yuv420p[v0]"]
    n, cour = 1, "v0"
    logo_t = instant(s["logo"]["debut"], st) if s.get("logo") else d
    titres = s.get("titres", [])
    largeurs = [png_largeur(CONSTRUCTION / f"motcle_{s['id']}_{i}.png") for i in range(1, len(titres) + 1)]
    colonne = (L - max(largeurs)) // 2 if largeurs else 0
    for i, ti in enumerate(titres, 1):
        a = instant(ti["debut"], st)
        b = min(logo_t - 0.1, instant(ti["fin"], st), d)
        y = 330 + (i - 1) * 140 - (len(titres) - 3) * 70
        entree += ["-loop", "1", "-t", f"{d:.3f}", "-i", str(CONSTRUCTION / f"motcle_{s['id']}_{i}.png")]
        chaine.append(f"[{n}:v]format=rgba,fade=t=in:st={a:.2f}:d=0.4:alpha=1,fade=t=out:st={b - 0.45:.2f}:d=0.45:alpha=1[m{n}]")
        x, yy = apparition(a, b, colonne, y)
        chaine.append(f"[{cour}][m{n}]overlay=x='{x}':y='{yy}':enable='between(t,{a:.2f},{b:.2f})'[v{n}]")
        cour, n = f"v{n}", n + 1
    if s.get("logo"):
        entree += ["-loop", "1", "-t", f"{d:.3f}", "-i", str(CONSTRUCTION / "logo_titre.png")]
        chaine.append(f"[{n}:v]format=rgba,fade=t=in:st={logo_t:.2f}:d=0.6:alpha=1[l{n}]")
        x, y = apparition(logo_t, d, "(W-w)/2", "(H-h)/2", glisse=24, sens="y")
        chaine.append(f"[{cour}][l{n}]overlay=x='{x}':y='{y}':enable='gte(t,{logo_t:.2f})'[v{n}]")
        cour, n = f"v{n}", n + 1
    return entree, chaine, cour


def rendre_scene(s, st, decal):
    entree, chaine, cour = scene_titre(s, st) if s.get("type") == "titre" else scene_interactive(s, st, decal)
    sortie = CONSTRUCTION / f"scene_{s['id']}.mp4"
    lancer([FF, "-y", "-v", "error", *entree, "-filter_complex", ";".join(chaine), "-map", f"[{cour}]",
            "-t", f"{st['duree']:.3f}", "-r", str(IPS), "-c:v", "libx264", "-preset", "medium", "-crf", "14",
            "-pix_fmt", "yuv420p", str(sortie)])
    return sortie


# ------------------------------------------------------------------ 3. assemblage
def mesurer_volume(fichier):
    r = lancer([FF, "-hide_banner", "-i", str(fichier), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
                "-f", "null", "-"])
    return json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])


def assembler(scenes_mp4, chrono, total, tr):
    entree, chaine = [], []
    for f in scenes_mp4:
        entree += ["-i", str(f)]
    cour = "0:v"
    for i in range(1, len(scenes_mp4)):
        sortie = f"x{i}"
        chaine.append(f"[{cour}][{i}:v]xfade=transition=fade:duration={tr}:offset={chrono[i]['debut']:.3f}[{sortie}]")
        cour = sortie
    v = vitesse()        # légendes gravées à la vitesse de capture, puis l'ensemble est accéléré
    chaine.append(f"[{cour}]subtitles=subtitles/demo.ass,setpts=PTS/{v},fps={IPS},format=yuv420p[v]")
    m = mesurer_volume(CONSTRUCTION / "audio_mix.wav")
    na = len(scenes_mp4)
    entree += ["-i", str(CONSTRUCTION / "audio_mix.wav")]
    chaine.append(f"[{na}:a]loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
                  f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
                  f":linear=true,aresample=48000[a]")
    SORTIE.mkdir(exist_ok=True)
    lancer([FF, "-y", "-v", "error", *entree, "-filter_complex", ";".join(chaine), "-map", "[v]", "-map", "[a]",
            "-t", f"{total / v:.3f}", "-r", str(IPS), "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
            str(SORTIE / "demo.mp4")])


def tout():
    py = sys.executable
    noeud = RACINE / ".outils" / "node" / "node.exe"
    etapes = [[py, "scripts/generate_timings.py"],
              [str(noeud) if noeud.exists() else "node", "scripts/capture.mjs"],
              [py, "scripts/generate_graphics.py"],
              [py, "scripts/prepare_audio.py"]]
    for e in etapes:
        print("→", " ".join(e[1:]))
        r = subprocess.run(e, cwd=RACINE, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        if r.returncode:
            raise SystemExit(f"échec de l'étape {e[1]}")


def main():
    global FF
    FF = ffmpeg()
    if "--tout" in sys.argv:
        tout()
    sb, t = storyboard(), timings()["scenes"]
    chrono, total = chronologie()
    tr = float(sb["parametres"]["transition"])
    fichiers = []
    decal = {}
    for s in sb["scenes"]:
        if s.get("type") != "titre":
            decal[s["id"]] = decalage_scene(ENREGISTREMENTS / f"{s['id']}.webm")
        print(f"scène {s['id']:16} {t[s['id']]['duree']:5.1f} s" + (f"  (début de la scène à {decal[s['id']]:.2f} s de l'enregistrement)" if s['id'] in decal else ""))
        fichiers.append(rendre_scene(s, t[s["id"]], decal.get(s["id"], 0)))
    (CONSTRUCTION / "decalages_detectes.json").write_text(json.dumps(decal, indent=1), encoding="utf-8")
    print("assemblage, sous-titres et son…")
    assembler(fichiers, chrono, total, tr)
    print(f"vidéo : {SORTIE / 'demo.mp4'} ({total / vitesse():.1f} s)")
    if "--tout" in sys.argv:
        subprocess.run([sys.executable, "scripts/validate.py"], cwd=RACINE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
