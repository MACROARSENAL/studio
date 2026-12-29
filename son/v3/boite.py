"""Identité sonore n° 2 de MACROARSENAL Radio (18/10/2026). Kévin voulait « un truc plus percutant, atypique, vraiment à nous ».

La signature : « MA » en morse (— — · —). Le morse est le langage du télégraphe, l'ancêtre des téléscripteurs de la Bourse.
Posé sur une mesure de seize doubles croches, le code tombe pile : longue sur le 1, longue sur le 2, brève sur le « et » du 3,
longue sur le 4 (« DOUM, DOUM, ta-DOUM »). Toute l'identité en découle :
  - l'indicatif : les bips du télégraphe (direction « télégraphe »), puis toute la batterie frappe le même code ;
  - le carillon des nouvelles : la lettre A (· —) ;
  - la virgule entre deux rubriques : le code en accéléré ;
  - le souvenir de salle : le code au loin, sur une vieille radio ;
  - l'indicatif de fin ;
  - les fonds, dont la pulsation reprend le code à chaque mesure.
L'enclume frappe toujours la brève : c'est la forge de l'arsenal, où l'on prépare ses outils (son plan, son stop).

Harmonie : ré « ouvert » (quinte et neuvième, ni majeur ni mineur), préparé par do (le septième degré, couleur mixolydienne) ;
si bémol en chemin dans les fonds. Tempo 120 : une mesure = 2 secondes.

Deux directions, même partition :
  telegraphe : électro et percussions hybrides (sub, claps, charleston de téléscripteur, nappes et accords de synthé),
               avec une vraie grosse caisse géante et une vraie enclume pour le poids ;
  forge      : cinéma (grosse caisse géante, timbales, toms, enclume, gong, cuivres graves, cordes en spiccato).
Tout est composé ici : synthèse numpy (additive, sans repliement) et vrais instruments enregistrés (VSCO 2 Community
Edition, domaine public CC0). Rien n'est imité : composition originale.

Usage : VSCO=~/vsco python son/habillage.py <telegraphe|forge> <sortie>
Sorties : intro, carillon, virgule, souvenir, fin, fond, fond-ecrans, fond-souvenir (.wav 48 kHz stéréo + .mp3)
          et reperes.json (instants où la voix entre, tempo : lus par radio/mixage.py).
"""
import functools, glob, json, os, re, subprocess, sys

import numpy as np
from scipy import signal

from lib import SR, compress, db, eq, fade, impulse, limiter, loudness, pad_to, pan, pitch, place, reverb, save, stereo
from sfx import V, midi_of, sample

STYLE = 'telegraphe'
OUT = '/tmp/son/out'
assert STYLE in ('telegraphe', 'forge'), STYLE
TEL = STYLE == 'telegraphe'
os.makedirs(OUT, exist_ok=True)

BPM = 120
BEAT = 60 / BPM
S16 = BEAT / 4
BAR = 16 * S16
CODE = ((0, 3, 'M'), (4, 3, 'M'), (10, 1, 'dit'), (12, 3, 'A'))   # « MA » : (début, longueur) en doubles croches
MORSE = {'M': '--', 'A': '.-'}
# Accords « ouverts » : fondamentale, quinte, neuvième, quinte, octave (MIDI)
CH = {'D': [38, 45, 52, 57, 62], 'C': [36, 43, 50, 55, 60], 'Bb': [34, 41, 48, 53, 58]}
PROG = ['D', 'D', 'C', 'C', 'Bb', 'Bb', 'C', 'C']                    # les 8 mesures du fond


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tl(dur):
    return np.arange(int(round(dur * SR))) / SR


def bus_of(dur):
    return np.zeros((int(round(dur * SR)), 2), np.float32)


def put(bus, x, t, gain=1.0, p=None):
    place(bus, pan(x, p) if p is not None else x, t, gain)


# --- Vrais instruments (VSCO 2 CE) ------------------------------------------------------------------------------------
BANKS = {
    'cello': 'Strings/Cello Section/susvib/*.wav', 'viola': 'Strings/Viola Section/susvib/*.wav',
    'violin': 'Strings/Violin Section/susVib/*.wav', 'cello-spic': 'Strings/Cello Section/spic/*.wav',
    'cb-spic': 'Strings/Solo Contrabass/Spic/*.wav', 'violin-spic': 'Strings/Violin Section/Spic/*.wav',
    'cello-trem': 'Strings/Cello Section/trem/*.wav',
    'horn': 'Brass/F Horn/sus/*.wav', 'horn-stac': 'Brass/F Horn/stac/*.wav', 'tbn-stac': 'Brass/Tenor Trombone/stac/*.wav',
    'tuba-stac': 'Brass/Tuba/stac/*.wav', 'harp': 'Strings/Harp/KSHarp_*_mf.wav', 'glock': 'Percussion/Glock/glock_medium_*.wav',
    'marimba': 'Percussion/Marimba/Marimba_hit_Outrigger_*_loud_01.wav',
}


@functools.lru_cache(None)
def bank(kind, vel=2):
    """{note MIDI : fichier} ; pour chaque note, la couche de vélocité la plus proche de vel, première alternance."""
    if kind == 'piano':
        out = {}
        for p in sorted(glob.glob(os.path.join(V, 'Keys/Upright Piano/Player_dyn2_rr1_*.wav'))):
            k = int(re.search(r'_(\d{3})\.wav$', p).group(1))
            out[21 + 2 * k] = os.path.relpath(p, V)
        return out
    shift = 0 if kind == 'harp' else 12   # mesuré : ces échantillons sonnent une octave au-dessus de leur nom (sauf la harpe)
    best = {}
    for p in sorted(glob.glob(os.path.join(V, BANKS[kind]))):
        b = os.path.basename(p)
        try:
            m = midi_of(b) + shift
        except AttributeError:
            continue
        v = re.search(r'_v(\d)', b)
        rr = 0 if re.search(r'(rr|RR)1|_1\.wav$', b) else 1
        key = (abs((int(v.group(1)) if v else vel) - vel), rr, b)
        if m not in best or key < best[m][0]:
            best[m] = (key, os.path.relpath(p, V))
    assert best, kind
    return {m: f for m, (_, f) in best.items()}


LAYER = {'tbn-stac': 3, 'horn-stac': 3, 'cello': 3, 'tuba-stac': 2}


def note(kind, midi, vel=0.8, dur=None, rel=0.25, layer=None):
    b = bank(kind, layer or LAYER.get(kind, 2))
    src = min(b, key=lambda k: abs(k - midi))
    x = pitch(sample(b[src]), midi - src) * (0.25 + 0.75 * vel)
    if vel < 0.95:
        x = eq(x, ('lp', 2200 + 10000 * vel))
    if dur is not None:
        n = int((dur + rel) * SR)
        x = fade(pad_to(x, n)[:n].copy(), 0.0, rel)
    return x


def perc(rel, vel=1.0, semis=0.0):
    x = sample(rel)
    return (pitch(x, semis) if semis else x) * vel


ANVIL = 'Percussion/Anvil_Hit1_v2_Sum.wav'          # ≈ 2 030 Hz : accordée sur la (quinte de ré) avec −2,5 demi-tons
GIANT = 'VSCO 1 Percussion/drums/other/ethnic/giant/mallet/EthnicLargeMallet_hit_ff_1.wav'
GIANT_SOFT = 'VSCO 1 Percussion/drums/other/ethnic/giant/hand/EthnicLargeHand_hit_mp_1.wav'
BDRUM = 'Percussion/BDrumNewhit_v7_rr1_Sum.wav'
TIMP = 'Percussion/Timpani/Timpani3_Hit_v3_rr1_Sum.wav'   # ≈ 71 Hz : +0,6 demi-ton = ré grave
TIMP_ROLL = 'Percussion/Timpani/Rolls/Timpani3_Roll_v5_rr1_Sum.wav'
TENOR = 'VSCO 1 Percussion/drums/tenor/tenor_lower/tenor_fff_1.wav'
CRASH = 'Percussion/cymbal-crash1_mf_rr1.wav'
SWELL = 'Percussion/susCymb1-cresc-Short_v1.wav'
GONG = 'Percussion/gongHit_f.wav'


def anvil(vel=0.8):
    return perc(ANVIL, vel, -2.5)


def timp(midi=38, vel=0.7):
    return perc(TIMP, vel, midi - 37.4)


# --- Synthèse ----------------------------------------------------------------------------------------------------------
def saw(midi, dur, vel=0.8, rel=0.2, voices=3, detune=10.0, kmax=40, dk=0.0, decay=None, attack=0.003, width=0.6, seed=0):
    """Dent de scie additive, sans repliement. dk : les harmoniques aiguës s'éteignent plus vite (un filtre qui se referme).
    decay : décroissance du volume (s). voices : voix légèrement désaccordées (largeur stéréo)."""
    n = int(round((dur + rel) * SR)); t = np.arange(n) / SR
    f0 = hz(midi); r = np.random.default_rng(seed * 131 + int(midi * 7))
    out = np.zeros((n, 2))
    for v in range(voices):
        c = 0.0 if voices == 1 else (v / (voices - 1) - 0.5) * 2 * detune
        f = f0 * 2 ** (c / 1200)
        K = max(1, int(min(kmax, 0.45 * SR / f)))
        w = 2 * np.pi * f * t + r.uniform(0, 2 * np.pi)
        s = np.zeros(n)
        for k in range(1, K + 1):
            s += (np.exp(-t * dk * (k - 1)) if dk else 1.0) / k * np.sin(k * w)
        a = ((0.0 if voices == 1 else (v / (voices - 1) - 0.5) * 2 * width) + 1) * np.pi / 4
        out[:, 0] += s * np.cos(a); out[:, 1] += s * np.sin(a)
    env = np.ones(n)
    na = max(1, int(attack * SR)); env[:na] = np.linspace(0, 1, na) ** 1.5
    if decay:
        env *= np.exp(-t / decay)
    nr = int(rel * SR)
    if nr:
        env[n - nr:] *= np.cos(np.linspace(0, np.pi / 2, nr)) ** 2
    return (out * env[:, None] * (vel / voices)).astype(np.float32)


def stab(chord, dur, vel=0.6, dk=1.4, decay=0.6, rel=0.25, voices=3, detune=12, kmax=36, seed=0):
    x = None
    for i, m in enumerate(chord):
        y = saw(m, dur, vel * (1.0 if i else 1.15), rel, voices, detune, kmax, dk, decay, seed=seed + i)
        x = y if x is None else pad_to(x, max(len(x), len(y))) + pad_to(y, max(len(x), len(y)))
    return x


def sine(midi, dur, vel=0.8, rel=0.15, attack=0.004, decay=None):
    t = tl(dur + rel); x = np.sin(2 * np.pi * hz(midi) * t)
    env = np.minimum(1, t / attack)
    if decay:
        env = env * np.exp(-t / decay)
    nr = int(rel * SR)
    env[len(t) - nr:] *= np.cos(np.linspace(0, np.pi / 2, nr)) ** 2
    return stereo((x * env * vel).astype(np.float32))


def kick(vel=1.0, f_hi=150.0, f_lo=45.0, tau=0.035, decay=0.32, dur=0.7, click=0.3, drive=1.8, seed=0):
    """Grosse caisse de synthèse : sinus dont la hauteur tombe vite (l'impact), un clic court, une saturation douce."""
    t = tl(dur)
    f = f_lo + (f_hi - f_lo) * np.exp(-t / tau)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / decay)
    x = np.tanh(drive * x) / np.tanh(drive)
    nc = int(0.008 * SR)
    c = np.random.default_rng(seed).standard_normal(nc) * np.exp(-np.arange(nc) / (0.0015 * SR))
    c = eq(c.astype(np.float32), ('hp', 1200), ('lp', 9000))
    x[:nc] += click * c / (np.abs(c).max() + 1e-9)
    return stereo(fade(x.astype(np.float32) * vel, 0.0005, 0.08))


def boom(vel=1.0, f_hi=72.0, f_lo=31.0, tau=0.4, decay=1.0, dur=2.8):
    """Le grondement des bandes-annonces : une onde très grave qui descend et s'éteint lentement."""
    t = tl(dur)
    f = f_lo + (f_hi - f_lo) * np.exp(-t / tau)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / decay)
    x = np.tanh(1.3 * x) / np.tanh(1.3)
    return stereo(fade(eq(x.astype(np.float32), ('lp', 180)) * vel, 0.002, 0.6))


def _noise(n, seed, corr=0.7):
    r = np.random.default_rng(seed)
    a, b = r.standard_normal(n), r.standard_normal(n)
    return np.stack([a, corr * a + (1 - corr) * b], 1)


def clap(vel=0.8, seed=0, tail=0.14):
    n = int(0.4 * SR); x = np.zeros((n, 2))
    nz = _noise(n, seed, 0.6)
    for k, d in enumerate((0.0, 0.010, 0.021, 0.033)):
        i = int(d * SR); m = n - i
        x[i:] += nz[:m] * np.exp(-np.arange(m) / ((0.0035 if k < 3 else tail) * SR))[:, None] * (0.75 if k < 3 else 1.0)
    x = eq(x.astype(np.float32), ('hp', 650), ('peak', 1350, 6, 0.9), ('peak', 4200, 2, 1.0), ('lp', 8500))
    return (x / np.abs(x).max() * vel).astype(np.float32)


HAT_F = (205.3, 304.4, 369.6, 522.7, 540.0, 800.0)


def hat(vel=0.4, decay=0.028, dur=0.14, seed=0, bright=1.0):
    """Charleston métallique : six ondes carrées inharmoniques et un peu de souffle, filtrés très haut."""
    t = tl(dur); r = np.random.default_rng(seed)
    x = sum(signal.square(2 * np.pi * f * 1.62 * t + r.uniform(0, 6.28)) for f in HAT_F) / 6
    x = np.stack([x, x], 1) * 0.7 + _noise(len(t), seed, 0.5) * 0.35
    x = eq(x.astype(np.float32), ('hp', 6800), ('hp', 6800), ('peak', 10500, 3 * bright, 1.2), ('lp', 15500))
    x = x * np.exp(-t / decay)[:, None]
    return (x / (np.abs(x).max() + 1e-9) * vel).astype(np.float32)


def ticker(vel=0.3, seed=0):
    """Le cliquetis d'un téléscripteur : un déclic sec et boisé, très court."""
    n = int(0.03 * SR)
    x = _noise(n, seed, 0.8) * np.exp(-np.arange(n) / (0.0018 * SR))[:, None]
    x = eq(x.astype(np.float32), ('hp', 1800), ('peak', 3600, 7, 2.5), ('lp', 7000))
    return (x / (np.abs(x).max() + 1e-9) * vel).astype(np.float32)


def beep(dur, f=880.0, vel=0.5, edge=0.005):
    """Un bip de télégraphe (onde entretenue), bords adoucis pour ne pas claquer."""
    t = tl(dur)
    x = np.sin(2 * np.pi * f * t) + 0.05 * np.sin(4 * np.pi * f * t) + 0.02 * np.sin(6 * np.pi * f * t)
    e = np.ones(len(t)); a = int(edge * SR)
    e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; e[-a:] = e[:a][::-1]
    return stereo((x * e * vel).astype(np.float32))


def morse(word, unit=0.06, f=880.0, vel=0.5):
    """Bips du mot en morse ; renvoie le son et les éléments (début, durée, point ou trait)."""
    seq, t = [], 0.0
    for letter in word:
        for s in MORSE[letter]:
            d = unit * (3 if s == '-' else 1)
            seq.append((t, d, s)); t += d + unit
        t += 2 * unit
    b = bus_of(seq[-1][0] + seq[-1][1] + 0.05)
    for a, d, _ in seq:
        place(b, beep(d, f, vel), a)
    return b, seq


def bell(f=1760.0, dur=1.0, vel=0.5, ratio=3.5, index=2.2, decay=0.35):
    """Cloche FM (fréquence porteuse modulée) : un « ting » clair et métallique."""
    t = tl(dur)
    mod = index * np.exp(-t / (decay * 0.4)) * np.sin(2 * np.pi * f * ratio * t)
    x = np.sin(2 * np.pi * f * t + mod) * np.exp(-t / decay) * np.minimum(1, t / 0.001)
    return stereo((x * vel).astype(np.float32))


def riser(dur, f0=250.0, f1=8000.0, bw=0.5, vel=0.4, seed=0, curve=2.2):
    """Montée de souffle : bande de bruit qui monte (filtrage dans le domaine fréquentiel), en crescendo."""
    n = int(dur * SR); out = np.zeros((n, 2))
    w = _noise(n, seed, 0.3)
    for c in range(2):
        f, tt, Z = signal.stft(w[:, c], SR, nperseg=2048, noverlap=1536)
        fc = f0 * (f1 / f0) ** (np.clip(tt / dur, 0, 1) ** 1.3)
        mask = np.exp(-0.5 * ((np.log2(f[:, None] + 1.0) - np.log2(fc[None, :])) / bw) ** 2)
        _, y = signal.istft(Z * mask, SR, nperseg=2048, noverlap=1536)
        out[:, c] = pad_to(y, n)[:n]
    out *= (np.linspace(0, 1, n) ** curve)[:, None]
    return (out / (np.abs(out).max() + 1e-9) * vel).astype(np.float32)


def echo(x, d, fb=0.4, n=5, lp=3200, pingpong=True, dry=1.0):
    x = stereo(x)
    out = pad_to(x * dry, len(x) + int(d * SR * (n + 1)))
    y = x
    for k in range(1, n + 1):
        y = eq(y, ('lp', lp), ('hp', 250)) * fb
        place(out, y[:, ::-1] if (pingpong and k % 2) else y, k * d)
    return out


def wow(x, depth_ms=3.0, rate=0.55, seed=0):
    """Pleurage de bande magnétique : la hauteur ondule à peine, comme un vieux magnétophone."""
    x = stereo(x); n = len(x); i = np.arange(n, dtype=np.float64)
    ph = np.random.default_rng(seed).uniform(0, 6.28)
    d = depth_ms / 1000 * SR * (0.5 + 0.5 * np.sin(2 * np.pi * rate * i / SR + ph))
    src = np.clip(i - d, 0, n - 1)
    return np.stack([np.interp(src, i, x[:, c]) for c in range(2)], 1).astype(np.float32)


def vieille_radio(x, drive=1.7):
    y = eq(stereo(x), ('hp', 380), ('hp', 380), ('lp', 3300), ('lp', 3300), ('peak', 1600, 5, 1.0))
    return (np.tanh(y * drive) / np.tanh(drive)).astype(np.float32)


def crackle(dur, density=16, vel=0.05, seed=0):
    n = int(dur * SR); r = np.random.default_rng(seed)
    x = eq((r.standard_normal(n) * 0.03).astype(np.float32), ('hp', 2500), ('lp', 9000))
    for i in r.integers(0, n - 64, r.poisson(density * dur)):
        x[i:i + 48] += r.uniform(-1, 1) * np.exp(-np.arange(48) / 5.0)
    return stereo(eq(x, ('hp', 700)) * vel)


# --- Espace et finition -----------------------------------------------------------------------------------------------
HALL = impulse(rt60=1.9 if not TEL else 1.4, pre=0.02, bright=7000, damp=3000, width=1.0, seed=31)
PLATE = impulse(rt60=0.9, pre=0.006, bright=9000, damp=5000, width=1.0, seed=32)


def finish(bus, name, lufs=-16.0, wet=-14.0, fout=0.6, loop=None, glue=True, mids=0.0):
    """Réverbération, égalisation, compression de « colle » (attaque lente : les impacts passent), volume, limiteur."""
    x = reverb(bus, PLATE if TEL else HALL, wet_db=wet)
    if TEL:  # plaque courte pour l'impact, un peu de grande salle derrière pour la profondeur
        h = reverb(bus, HALL, wet_db=wet - 6, dry=0.0)
        n = max(len(x), len(h)); x = pad_to(x, n) + pad_to(h, n)
    if loop:
        n = int(loop * SR)
        x[: len(x) - n] += x[n:]
        x = x[:n]
    x = eq(x, ('hp', 28), ('peak', 300, -1.5, 0.9), ('highshelf', 9500, 1.0))
    if mids:  # fonds : on creuse la zone de la voix pour qu'elle reste parfaitement intelligible
        x = eq(x, ('peak', 1500, mids, 0.6), ('peak', 550, mids / 2, 0.9))
    if glue:
        x, _ = compress(x, threshold_db=-18, ratio=2.5, attack=0.012, release=0.14, makeup_db=0)
    x = fade(x, 0.0, fout) if not loop else x
    x = limiter(x * db(lufs - loudness(x)[0]), ceiling_db=-1.0)
    if not loop:
        m = np.abs(x).max(1)
        last = np.nonzero(m > db(-60))[0]
        x = fade(x[: (last[-1] if len(last) else len(x)) + int(0.05 * SR)], 0.0, 0.2)
        x = limiter(x * db(lufs - loudness(x)[0]), ceiling_db=-1.0)   # la queue coupée change le volume mesuré : on recale
    path = os.path.join(OUT, name + '.wav')
    save(path, x)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', path, '-b:a', '192k', os.path.join(OUT, name + '.mp3')], check=True)
    i, tp, _ = loudness(x)
    print(f'{STYLE} {name} : {len(x) / SR:.2f} s, {i:.1f} LUFS, crête {tp:.1f} dBTP', flush=True)
    return x


