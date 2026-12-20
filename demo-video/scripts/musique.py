"""Moteur de musique originale (NumPy/SciPy) : aucune ressource externe, donc aucune licence tierce.

Pour éviter la répétition, un morceau est construit en sections (intro, A, B, pause, C, outro) :
chaque section a sa propre suite d'accords, ses motifs de basse et d'arpège, une mélodie variée ;
un roulement de batterie clôt chaque groupe de 8 mesures ; une montée (souffle) et un impact marquent les
changements de section. Quatre styles sont définis dans STYLES.
"""
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

FE = 48_000

# accords en notes MIDI (fondamentale de basse, notes de l'accord)
def acc(racine, qualite="m"):
    tierce = 3 if qualite == "m" else 4
    return (racine - 12, [racine + 12, racine + 12 + tierce, racine + 19])

AM, DM, EM, FMAJ, CMAJ, GMAJ, BBMAJ = acc(45), acc(50), acc(52), acc(41, "M"), acc(48, "M"), acc(43, "M"), acc(46, "M")
SUITES = {
    "intro": [AM, FMAJ],
    "A": [AM, FMAJ, CMAJ, GMAJ],
    "B": [DM, BBMAJ, FMAJ, CMAJ],
    "pause": [FMAJ, GMAJ],
    "C": [FMAJ, GMAJ, AM, EM],
    "outro": [FMAJ, AM],
}
GAMME = [57, 59, 60, 62, 64, 65, 67, 69, 71, 72, 74, 76]          # la mineur naturelle, deux octaves

STYLES = {
    "A_tech_pulse": {
        "nom": "Tech corporate pulsé", "bpm": 118, "kick": "4", "clap": True, "hat": "8+16", "basse": "contretemps",
        "arpege": "16", "pompe": 0.55, "melodie": True, "nappe": 0.35, "brillance": 2400, "toms": False,
        "description": "grosse caisse sur chaque temps, basse sur les contretemps, arpège rapide, mélodie ; énergique et moderne"},
    "B_cinematique": {
        "nom": "Cinématique montant", "bpm": 100, "kick": "demi", "clap": False, "hat": "8", "basse": "longue",
        "arpege": "ostinato", "pompe": 0.0, "melodie": True, "nappe": 0.6, "brillance": 1800, "toms": True,
        "description": "rythme en demi-temps, toms, ostinato façon cordes, grandes nappes ; solennel, monte en puissance"},
    "C_data_minimal": {
        "nom": "Électro minimal « data »", "bpm": 122, "kick": "4", "clap": False, "hat": "16", "basse": "pulse",
        "arpege": "cloche", "pompe": 0.7, "melodie": False, "nappe": 0.3, "brillance": 3000, "toms": False,
        "description": "pulsation régulière, charleston rapide, sons de cloche, nappes qui « pompent » ; sobre et technologique"},
    "D_synthwave": {
        "nom": "Synthwave lumineuse", "bpm": 110, "kick": "4", "clap": True, "hat": "8", "basse": "octaves",
        "arpege": "8", "pompe": 0.35, "melodie": True, "nappe": 0.5, "brillance": 2000, "toms": False,
        "description": "basse en octaves, caisse claire ample, mélodie chantante ; chaleureux et dynamique"},
}


def _env(n, a, r):
    e = np.ones(n)
    a, r = min(n, int(a * FE)), min(n, int(r * FE))
    if a:
        e[:a] = np.linspace(0, 1, a)
    if r:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def _hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _scie(f, t, h=7):
    return sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, h + 1))


def _bp(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], "band", fs=FE, output="sos"), x)


def _pb(x, fc):
    return sosfilt(butter(2, fc, "low", fs=FE, output="sos"), x)


def _ph(x, fc):
    return sosfilt(butter(2, fc, "high", fs=FE, output="sos"), x)


def _ajoute(piste, debut, son):
    a = int(debut * FE)
    if a >= len(piste) or a + len(son) <= 0:
        return
    b = min(len(piste), a + len(son))
    piste[max(0, a):b] += son[max(0, -a):b - a]


def _reverb(x, duree=1.6, part=0.22, rng=None):
    rng = rng or np.random.default_rng(1)
    n = int(duree * FE)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / FE * 4.5)
    ir = _pb(ir, 5000)
    return x + part * fftconvolve(x, ir / np.sqrt(np.sum(ir ** 2)))[: len(x)] * 0.35


def plan_sections(duree, bpm, reperes=None):
    """Découpe la durée en sections (en mesures). reperes : instants (s) où l'on souhaite un changement de section."""
    mesure = 4 * 60 / bpm
    n = int(np.ceil(duree / mesure))
    if n <= 20:                                             # extrait court (propositions)
        gabarit = ["intro"] * 2 + ["A"] * 4 + ["B"] * 4 + ["pause"] * 2 + ["C"] * 4 + ["outro"] * 2
        return (gabarit * 3)[:n], mesure
    gabarit = []
    ordre = ["A", "B", "A", "C", "pause", "B", "C", "A", "C"]
    gabarit += ["intro"] * 4
    i = 0
    while len(gabarit) < n - 4:
        sec = ordre[i % len(ordre)]
        gabarit += [sec] * (4 if sec == "pause" else 8)
        i += 1
    gabarit = gabarit[: n - 4] + ["outro"] * 4
    return gabarit[:n], mesure


def composer(duree, style, graine=3):
    s = STYLES[style]
    rng = np.random.default_rng(graine)
    bpm = s["bpm"]
    temps = 60 / bpm
    sections, mesure = plan_sections(duree, bpm)
    n = int(np.ceil(duree * FE)) + FE
    t_all = np.arange(n) / FE
    P = {k: np.zeros(n) for k in ("kick", "clap", "hat", "basse", "nappe", "arp", "mel", "fx", "toms")}
    energie = {"intro": 0.35, "A": 0.75, "B": 0.85, "pause": 0.25, "C": 1.0, "outro": 0.4}

    def kick(d, g=1.0):
        m = int(0.32 * FE); tt = np.arange(m) / FE
        _ajoute(P["kick"], d, g * np.sin(2 * np.pi * np.cumsum(45 + 70 * np.exp(-tt * 35)) / FE) * np.exp(-tt * 11))

    def clap(d, g=1.0):
        m = int(0.25 * FE); tt = np.arange(m) / FE
        x = rng.standard_normal(m) * (np.exp(-tt * 20) + 0.6 * np.exp(-((tt - 0.012) % 0.011) * 400) * (tt < 0.035))
        _ajoute(P["clap"], d, g * _bp(x, 900, 6000))

    def hat(d, g=1.0, ouvert=False):
        m = int((0.18 if ouvert else 0.045) * FE); tt = np.arange(m) / FE
        _ajoute(P["hat"], d, g * _ph(rng.standard_normal(m), 7000) * np.exp(-tt * (14 if ouvert else 70)))

    def tom(d, f, g=1.0):
        m = int(0.4 * FE); tt = np.arange(m) / FE
        _ajoute(P["toms"], d, g * np.sin(2 * np.pi * np.cumsum(f * (1 + 0.6 * np.exp(-tt * 20))) / FE) * np.exp(-tt * 7))

    def pluck(piste, d, m, duree_n, g, timbre="pluck"):
        k = int(duree_n * FE); tt = np.arange(k) / FE; f = _hz(m)
        if timbre == "cloche":
            x = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 2.76 * tt) + 0.25 * np.sin(2 * np.pi * f * 5.4 * tt)) * np.exp(-tt * 6)
        elif timbre == "corde":
            x = _scie(f, tt, 6) * np.exp(-tt * 9) * _env(k, 0.008, 0.03)
        else:
            x = _scie(f, tt, 5) * np.exp(-tt * 16)
        _ajoute(piste, d, g * x)

    for idx, sec in enumerate(sections):
        d0 = idx * mesure
        e = energie[sec]
        suite = SUITES[sec]
        racine, notes = suite[(idx // 2) % len(suite)] if sec in ("A", "B", "C") else suite[idx % len(suite)]
        fin_groupe = (idx + 1 < len(sections) and sections[idx + 1] != sec) or (idx % 8 == 7)
        # nappe : un accord par mesure
        k = int(mesure * FE) + int(0.4 * FE); tt = np.arange(k) / FE
        nap = sum(_scie(_hz(m) * dt, tt, 6) for m in notes for dt in (0.996, 1.004)) / 6
        _ajoute(P["nappe"], d0, nap * _env(k, 0.25 if sec != "pause" else 0.9, 0.4) * (0.45 if sec == "pause" else 0.8))
        # batterie
        if sec not in ("pause", "intro") or (sec == "intro" and idx >= 2):
            for b in range(4):
                tb = d0 + b * temps
                if s["kick"] == "4" or (s["kick"] == "demi" and b in (0, 2)) or (sec == "intro"):
                    if not (sec == "intro" and b % 2):
                        kick(tb, 0.9 if sec != "intro" else 0.6)
                if s["clap"] and b in (1, 3) and sec != "intro":
                    clap(tb, 0.55)
                if s["kick"] == "demi" and b == 2 and sec != "intro":
                    clap(tb, 0.7)
                if sec != "intro":
                    if "16" in s["hat"] and sec in ("B", "C"):
                        for q in range(4):
                            hat(tb + q * temps / 4, 0.35 if q % 2 else 0.22)
                    else:
                        hat(tb + temps / 2, 0.4)
                        if s["hat"] == "8+16" and b == 3:
                            hat(tb + 3 * temps / 4, 0.25)
                    if sec == "C" and b == 3:
                        hat(tb + temps / 2, 0.3, ouvert=True)
            if fin_groupe and sec in ("A", "B", "C"):                      # roulement en fin de groupe
                for q in range(8):
                    if s["toms"]:
                        tom(d0 + 3 * temps + q * temps / 8, [180, 160, 140, 120][q // 2], 0.7)
                    else:
                        clap(d0 + 3 * temps + q * temps / 8, 0.25 + q * 0.06)
        # basse
        if sec not in ("intro",) or idx >= 2:
            fb = racine
            for q in range(8):
                tq = d0 + q * temps / 2
                if s["basse"] == "contretemps" and q % 2 == 0:
                    continue
                if s["basse"] == "longue" and q not in (0, 4):
                    continue
                if s["basse"] == "pulse" and q % 2 == 1 and sec == "pause":
                    continue
                mm = fb + (12 if s["basse"] == "octaves" and q % 2 else 0)
                k = int((temps * (1.9 if s["basse"] == "longue" else 0.45)) * FE); tt = np.arange(k) / FE
                _ajoute(P["basse"], tq, (np.sin(2 * np.pi * _hz(mm) * tt) + 0.35 * _scie(_hz(mm), tt, 4)) * _env(k, 0.005, 0.05) * (0.35 if sec == "pause" else 1))
        # arpège (motif différent selon la section)
        if sec in ("A", "B", "C", "outro"):
            motif = {"A": [0, 1, 2, 1], "B": [0, 2, 1, 2], "C": [2, 1, 0, 1], "outro": [0, 1, 2, 1]}[sec]
            pas = {"16": 4, "8": 2, "ostinato": 4, "cloche": 2}[s["arpege"]]
            timbre = {"16": "pluck", "8": "pluck", "ostinato": "corde", "cloche": "cloche"}[s["arpege"]]
            for q in range(4 * pas):
                m = notes[motif[q % 4]] + (12 if (sec == "C" and q % 8 >= 4) else 0)
                pluck(P["arp"], d0 + q * temps / pas, m, temps / pas * 1.6, 0.5, timbre)
        # mélodie : phrase de 4 notes par mesure, variée selon la section
        if s["melodie"] and sec in ("B", "C"):
            base = GAMME.index(min(GAMME, key=lambda g: abs(g - notes[0])))
            sauts = rng.choice([-2, -1, 1, 2, 3], size=4)
            pos = base
            for q, sau in enumerate(sauts):
                pos = int(np.clip(pos + sau, 0, len(GAMME) - 1))
                dur = temps * (1.5 if q == 3 else 1.0)
                k = int(dur * FE); tt = np.arange(k) / FE; f = _hz(GAMME[pos] + 12)
                vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * tt)
                x = (np.sin(2 * np.pi * f * vib * tt) + 0.25 * np.sin(4 * np.pi * f * tt)) * _env(k, 0.02, 0.12)
                _ajoute(P["mel"], d0 + q * temps, 0.55 * x)
        # montée + impact au changement de section
        if idx + 1 < len(sections) and sections[idx + 1] != sec:
            k = int(mesure * FE); tt = np.arange(k) / FE
            souffle = _bp(rng.standard_normal(k), 600, 6000) * (tt / mesure) ** 2
            _ajoute(P["fx"], d0, 0.35 * souffle)
            m2 = int(1.2 * FE); t2 = np.arange(m2) / FE
            _ajoute(P["fx"], d0 + mesure, 0.6 * np.sin(2 * np.pi * 50 * t2) * np.exp(-t2 * 4))

    # pompage (sidechain) des nappes et de la basse sur la grosse caisse
    pompe = np.ones(n)
    if s["pompe"]:
        for b in range(int(duree / temps) + 1):
            a = int(b * temps * FE); m = min(n - a, int(temps * FE))
            if m <= 0:
                break
            pompe[a:a + m] = 1 - s["pompe"] * np.exp(-np.arange(m) / FE * 9)
    # énergie par section : ouverture du filtre des nappes, volume des percussions
    e_t = np.interp(t_all, [i * mesure for i in range(len(sections))], [energie[x] for x in sections])
    nappe = np.zeros(n); bloc = FE // 4
    for a in range(0, n, bloc):
        fc = 600 + s["brillance"] * e_t[a]
        nappe[a:a + bloc] = _pb(P["nappe"][max(0, a - bloc):a + bloc], fc)[-len(P["nappe"][a:a + bloc]):]
    mix = (s["nappe"] * nappe * pompe
           + 0.42 * _pb(P["basse"], 500) * pompe
           + 0.55 * P["kick"] + 0.28 * P["clap"] + 0.10 * P["hat"] + 0.4 * P["toms"]
           + 0.13 * _pb(P["arp"], 4500) * (0.6 + 0.4 * e_t)
           + 0.16 * P["mel"] + 0.12 * P["fx"])
    mix = _reverb(mix, rng=rng)
    gauche = mix + 0.06 * np.roll(_pb(P["arp"], 4500), int(0.011 * FE))
    droite = mix + 0.06 * np.roll(P["mel"], int(0.017 * FE))
    st = np.stack([gauche, droite], axis=1)[: int(duree * FE)]
    st *= _env(len(st), 0.6, 2.2)[:, None]
    return st / np.max(np.abs(st)) * 0.89
