"""Éléments graphiques et sous-titres, aux couleurs relevées dans le CSS de l'application (config/theme.json).

Sorties (build/) :
  fond_titre.png            vraie carte (capture de l'application) floutée et assombrie, fond des scènes de titre
  logo_titre.png            logo réel + nom de l'application
  motcle_<scene>_<n>.png    mots-clés des scènes de titre (cartouche ardoise, filet orange cuivré)
  bandeau_<scene>_<n>.png   bandeaux courts en haut de l'écran pendant les séquences interactives
  compteur_<scene>_<n>/     images d'un chiffre clé qui s'anime (0 → valeur), 30 i/s
  subtitles/demo.ass        légendes stylées (gravées dans la vidéo) ; subtitles/demo.srt reste le fichier livré
"""
import shutil
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from commun import CONSTRUCTION, RACINE, SOUS_TITRES, chronologie, instant, storyboard, theme, timings

T = theme()
C = T["couleurs"]
POLICES = T["typographie"]["fichiers"]
L, H = T["video"]["largeur"], T["video"]["hauteur"]


def rvb(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def police(style, taille):
    return ImageFont.truetype(POLICES[style], taille)


def fond_titre():
    fond = Image.open(CONSTRUCTION / "fond_carte.png").convert("RGB").resize((L, H))
    flou = fond.filter(ImageFilter.GaussianBlur(9))
    voile = Image.new("RGB", (L, H), rvb(C["fond"])[:3])
    img = Image.blend(flou, voile, 0.62)
    # vignette douce vers le bleu nuit
    masque = Image.new("L", (L, H), 0)
    d = ImageDraw.Draw(masque)
    for i in range(60):
        d.rectangle([i * 9, i * 5, L - i * 9, H - i * 5], fill=int(255 * (1 - i / 60) ** 2))
    img = Image.composite(voile, img, masque.filter(ImageFilter.GaussianBlur(40)))
    img.save(CONSTRUCTION / "fond_titre.png")


def logo_titre():
    logo = Image.open(RACINE / "assets/logo/logo.png").convert("RGBA").resize((150, 150), Image.LANCZOS)
    nom, sous = T["nom_application"], T["sous_titre_application"]
    f1, f2 = police("semi_gras", 58), police("normal", 30)
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l1, l2 = d0.textlength(nom, font=f1), d0.textlength(sous, font=f2)
    w, h = int(150 + 36 + max(l1, l2)) + 20, 170
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img.alpha_composite(logo, (0, 10))
    d = ImageDraw.Draw(img)
    d.text((186, 28), nom, font=f1, fill=rvb(C["texte"]))
    d.text((188, 106), sous, font=f2, fill=rvb(C["texte_secondaire"]))
    img.save(CONSTRUCTION / "logo_titre.png")


def cartouche(texte, taille=50, fichier=None, rang=None):
    """Cartouche ardoise (couleur des panneaux du site), filet orange cuivré à gauche, texte blanc."""
    f = police("semi_gras", taille)
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tw = d0.textlength(texte, font=f)
    pad_x, pad_y = int(taille * 0.7), int(taille * 0.42)
    numero = f"0{rang}" if rang else None
    fn = police("semi_gras", int(taille * 0.6))
    nw = d0.textlength(numero, font=fn) + taille * 0.55 if numero else 0
    w, h = int(tw + nw + 2 * pad_x + 10), int(taille * 1.25 + 2 * pad_y)
    img = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0))
    ombre = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ombre).rounded_rectangle([12, 16, w + 12, h + 16], 16, fill=(0, 0, 0, 120))
    img.alpha_composite(ombre.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([12, 12, w + 12, h + 12], 16, fill=rvb(C["panneau"], 242), outline=(255, 255, 255, 28), width=2)
    d.rounded_rectangle([12, 12, 12 + 9, h + 12], 4, fill=rvb(C["accent"]))
    x = 12 + pad_x + 6
    if numero:
        d.text((x, 12 + h / 2), numero, font=fn, fill=rvb(C["accent"]), anchor="lm")
        x += nw
    d.text((x, 12 + h / 2), texte, font=f, fill=rvb(C["texte"]), anchor="lm")
    img.save(fichier)


def compteur(dossier, valeur, decimales, suffixe, legende, duree_anim=1.3, ips=30):
    """Chiffre clé qui défile de 0 à sa valeur (images PNG, 30 i/s), dans un cartouche aux couleurs du site."""
    if dossier.exists():
        shutil.rmtree(dossier)
    dossier.mkdir(parents=True)
    fv, fl = police("gras", 96), police("normal", 26)
    lignes = legende.split("\n")
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    w = int(max(d0.textlength(f"{valeur:.{decimales}f}{suffixe}".replace(".", ","), font=fv),
                *(d0.textlength(x, font=fl) for x in lignes)) + 80)
    h = 150 + 36 * len(lignes)
    n = int(duree_anim * ips)
    for i in range(n + 1):
        u = i / n
        v = valeur * (1 - (1 - u) ** 3)               # freinage en fin de course
        img = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([12, 12, w + 12, h + 12], 18, fill=rvb(C["panneau"], 238), outline=rvb(C["accent"], 150), width=2)
        d.text((52, 30), f"{v:.{decimales}f}{suffixe}".replace(".", ","), font=fv, fill=rvb(C["accent"]))
        for k, ligne in enumerate(lignes):
            d.text((54, 150 + 36 * k), ligne, font=fl, fill=rvb(C["texte_secondaire"]))
        img.save(dossier / f"{i:03d}.png")


def couper(texte, max_car=58):
    """Découpe une phrase en sous-titres d'au plus deux lignes de max_car caractères."""
    mots, lignes, cour = texte.split(), [], ""
    for m in mots:
        if len(cour) + len(m) + 1 > max_car and cour:
            lignes.append(cour)
            cour = m
        else:
            cour = (cour + " " + m).strip()
    lignes.append(cour)
    return ["\\N".join(lignes[i:i + 2]) for i in range(0, len(lignes), 2)]


def ass_temps(s):
    cs = int(round(s * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def ass_couleur(h, alpha=0):
    r, g, b, _ = rvb(h)
    return f"&H{alpha:02X}{b:02X}{g:02X}{r:02X}"


def sous_titres():
    chrono, _ = chronologie()
    t = timings()["scenes"]
    entete = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {L}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sous,Segoe UI Semibold,48,{ass_couleur(C['texte'])},{ass_couleur(C['texte'])},{ass_couleur(C['panneau'], 0x18)},{ass_couleur(C['fond'], 0x60)},0,0,0,0,100,100,0,0,3,18,0,2,200,200,52,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    accent, blanc = ass_couleur(C['accent']), ass_couleur(C['texte'])
    for c in chrono:
        for ph in t[c["id"]]["phrases"]:
            a, b = c["debut"] + ph["debut"], c["debut"] + ph["fin"]
            morceaux = couper(ph["texte"])
            total = sum(len(m) for m in morceaux)
            x = a
            for m in morceaux:
                y = x + (b - a) * len(m) / total
                # filet orange cuivré devant la légende, comme les cartouches et les panneaux du site
                ev.append(f"Dialogue: 0,{ass_temps(x)},{ass_temps(y + 0.12)},Sous,,0,0,0,,"
                          f"{{\\fad(150,120)\\c{accent}&}}▌{{\\c{blanc}&}} {m}")
                x = y
    (SOUS_TITRES / "demo.ass").write_text(entete + "\n".join(ev) + "\n", encoding="utf-8")


def main():
    CONSTRUCTION.mkdir(exist_ok=True)
    fond_titre()
    logo_titre()
    sb, t = storyboard(), timings()["scenes"]
    for s in sb["scenes"]:
        st = t[s["id"]]
        for i, ti in enumerate(s.get("titres", []), 1):
            if s.get("type") == "titre":
                cartouche(ti["texte"], 54, CONSTRUCTION / f"motcle_{s['id']}_{i}.png", rang=ti.get("rang"))
            else:
                cartouche(ti["texte"], 34, CONSTRUCTION / f"bandeau_{s['id']}_{i}.png")
        for i, k in enumerate(s.get("compteurs", []), 1):
            compteur(CONSTRUCTION / f"compteur_{s['id']}_{i}", k["valeur"], k["decimales"], k["suffixe"], k["legende"])
    sous_titres()
    print("éléments graphiques et sous-titres générés dans build/ et subtitles/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
