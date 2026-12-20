"""Minutage des légendes (vidéo sans voix) : chaque légende reste affichée le temps de la lire, ou plus longtemps
si l'action qu'elle annonce le demande (champ « duree » du storyboard). Les gestes sont placés par rapport à ces
légendes : le texte apparaît, puis le curseur exécute l'action annoncée.

Sorties :
  narration/timings.json     début et fin de chaque légende dans sa scène, durée de chaque scène
  narration/script.md        textes affichés, avec leur minutage dans la vidéo finale
  subtitles/demo.srt         légendes au format SRT, sur la chronologie finale (fondus compris)
  build/plan_capture.json    plan lu par capture.mjs (instants des gestes déjà résolus)
"""
import json
import sys

from commun import CONSTRUCTION, NARRATION, SOUS_TITRES, chronologie, instant, storyboard, vitesse

DEBUT_LEGENDE = 0.3      # première légende d'une scène : juste après le fondu d'entrée


def duree_lecture(texte, p):
    lec = p["lecture"]
    return max(lec["minimum"], lec["base"] + len(texte) / lec["caracteres_par_seconde"])


def horodatage(s):
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    sec, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"


def ecrire_plan_capture(sb, res):
    CONSTRUCTION.mkdir(exist_ok=True)
    plan = {"url": sb["parametres"]["url"], "scenes": []}
    for s in sb["scenes"]:
        if s.get("type") == "titre":
            continue
        st = res["scenes"][s["id"]]
        actions = [dict(a, a=round(instant(a["a"], st), 3)) for a in s.get("actions", [])]
        plan["scenes"].append({"id": s["id"], "page": s["page"], "duree": st["duree"],
                               "actions": sorted(actions, key=lambda a: a["a"])})
    (CONSTRUCTION / "plan_capture.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    sb = storyboard()
    p = sb["parametres"]
    NARRATION.mkdir(exist_ok=True)
    res = {"voix": None, "scenes": {}}
    for s in sb["scenes"]:
        t, legendes = DEBUT_LEGENDE, []
        for lg in s.get("legendes", []):
            d = max(float(lg.get("duree", 0)), duree_lecture(lg["texte"], p))
            legendes.append({"debut": round(t, 3), "fin": round(t + d, 3), "texte": lg["texte"]})
            t += d + p["pause_entre_legendes"]
        fin = legendes[-1]["fin"] if legendes else 0
        duree = max(float(s["duree_cible"]), fin + p["marge_fin_scene"])
        res["scenes"][s["id"]] = {"duree": round(duree, 3), "phrases": legendes}
        print(f"{s['id']:16} légendes {fin:5.1f} s  scène {duree:5.1f} s  (minimum {s['duree_cible']} s)")
    (NARRATION / "timings.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

    chrono, total = chronologie()
    v = vitesse()                               # temps de la vidéo finale = temps de capture / v
    chrono = [dict(c, debut=c["debut"] / v, duree=c["duree"] / v) for c in chrono]
    total /= v
    print(f"durée totale : {total:.1f} s (accélération × {v:g})")
    lignes = ["# Textes affichés à l'écran", "", f"Vidéo sans voix. Durée totale : {total:.1f} s. Chaque geste du curseur "
              "suit la légende qui l'annonce.", ""]
    srt, n = [], 0
    titres = {s["id"]: s["titre"] for s in sb["scenes"]}
    for c in chrono:
        lignes += [f"## {titres[c['id']]} ({c['debut']:.1f} s → {c['debut'] + c['duree']:.1f} s)", ""]
        for lg in res["scenes"][c["id"]]["phrases"]:
            a, b = c["debut"] + lg["debut"] / v, c["debut"] + lg["fin"] / v
            lignes.append(f"- [{a:5.1f} s] {lg['texte']}")
            n += 1
            srt += [str(n), f"{horodatage(a)} --> {horodatage(b)}", lg["texte"], ""]
        lignes.append("")
    (NARRATION / "script.md").write_text("\n".join(lignes), encoding="utf-8")
    SOUS_TITRES.mkdir(exist_ok=True)
    (SOUS_TITRES / "demo.srt").write_text("\n".join(srt), encoding="utf-8")
    ecrire_plan_capture(sb, res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
