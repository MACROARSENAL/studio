"""Identité sonore n° 3 de MACROARSENAL Radio (Kévin, 29/12/2026, 20 h 34 à 20 h 43 : « changer tout le sonore intégralement », « quelque
chose de particulier à nous », « des sons percutants »).

La signature dessine le logo : TROIS notes qui montent (les trois barres), une lame qu'on tire, puis le BOUCLIER qui résonne.
« tac, tac, tac… BOUM ». Trois notes par quintes (ré, la, mi), comme « Je vois · Je comprends · Je décide ».
Tout le reste en découle : le thème répète ces trois notes sur chaque accord, l'alerte des nouvelles en est la version rapide,
la virgule la version courte. Le bouclier est un son à nous : une plaque d'or de synthèse (modes accordés sur ré), jamais enregistrée ailleurs.

Trois univers, même partition : acier (cinéma), salle (électro de salle des marchés), nuit (contrebasse, balais, piano électrique).
Instruments : VSCO 2 CE, Karoryfer Meatbass et Swirly Drums (CC0), jRhodes3d (musique libre CC0). Composition originale.
Usage : VSCO=… python identite.py <acier|salle|nuit> <voix.wav> <sortie>"""
import sys, os, glob, re, functools, json, subprocess
import numpy as np
from boite import *
from lib import load, trim_silence, deess
W, VOIX, OUTD = sys.argv[1:4]; os.makedirs(OUTD, exist_ok=True)
BPM = {'acier': 108, 'salle': 124, 'nuit': 100}[W]; BEAT = 60 / BPM; S = BEAT / 4; BAR = 4 * BEAT
I = '/tmp/inst/'; rng = np.random.default_rng(5)
CHORDS = [(38, 45, 52, 57, 62), (36, 43, 50, 55, 60), (34, 41, 48, 53, 58), (33, 40, 47, 50, 57)]   # ré, do, si bémol, la suspendu
TRI = [(62, 69, 76), (60, 67, 74), (58, 65, 72), (57, 64, 74)]                                     # les trois notes sur chaque accord

@functools.lru_cache(None)
def ext(path):
    x = load(path); m = np.abs(x).max(1); i = int(np.argmax(m > m.max() * .02)); x = x[max(0, i - 96):]
    return x * (.5 / max(1e-6, np.abs(x).max()))
def vs(rel): return sample('VSCO 1 Percussion/' + rel)
RH = {int(re.search(r'A_(\d+)', f).group(1)): f for f in glob.glob(I + 'jlearman.jRhodes3d/jRhodes3d-st/*_4-ST.flac')}
def rhodes(m, vel=.6, dur=1.2, rel=.3):
    k = min(RH, key=lambda q: abs(q - m)); x = pitch(ext(RH[k]), m - k); n = int((dur + rel) * SR); return fade(pad_to(x, n)[:n].copy(), 0, rel) * vel
NN = {'a': 9, 'c': 0, 'eb': 3, 'gb': 6}
MB = {}
for f in glob.glob(I + 'karoryfer.meatbass/Samples/pizz/*_vl3_rr*.wav'):
    g = re.match(r'([a-g]b?)(\d)_', os.path.basename(f))
    if g: MB.setdefault(12 * (int(g.group(2)) + 1) + NN[g.group(1)], []).append(f)
def bass(m, vel=.8, dur=.5, k=0):
    q = min(MB, key=lambda z: abs(z - m)); fs = sorted(MB[q]); x = pitch(ext(fs[k % len(fs)]), m - q); n = int((dur + .08) * SR); return fade(pad_to(x, n)[:n].copy(), 0, .08) * vel
def sw(kind, vl, k=0):
    fs = sorted(glob.glob(I + f'karoryfer.swirly-drums/Samples/{kind}/*vl{vl}_rr*')) ; fs = [f for f in fs if 'btm' not in f and 'rear' not in f]; return ext(fs[k % len(fs)])

def shield(vel=1.0, base=73.42, dur=4.0, bright=1.0):
    """Le bouclier d'or : une plaque frappée, modes accordés sur ré (justes) et modes de métal (inharmoniques), chacun dédoublé."""
    t = tl(dur); out = np.zeros((len(t), 2)); r = np.random.default_rng(11)
    modes = [(1, .9, 1.5), (2, 1.0, 2.6), (3, .55, 2.3), (4, .8, 2.2), (4.5, .22, 1.6), (6, .5, 1.7), (8, .5, 1.5), (9.02, .3, 1.2), (11.04, .34, .55), (12, .3, .9), (16, .22, .7), (17.7, .24, .32), (22.3, .22, .24), (27.1, .16, .16), (35.7, .13, .1)]
    for k, a, d in modes:
        for c in (0, 1):
            f = base * k * (1 + r.uniform(-.0012, .0012)); s = np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * np.exp(-t / d) * a * (bright if k > 8 else 1)
            p = r.uniform(.25, .75); out[:, 0] += s * np.cos(p * np.pi / 2); out[:, 1] += s * np.sin(p * np.pi / 2)
    out *= np.minimum(1, t / .0012)[:, None]; n = int(.02 * SR); out[:n] += eq((r.standard_normal((n, 2)) * np.exp(-np.arange(n) / 160)[:, None]).astype(np.float32), ('hp', 900)) * 2.2
    return fade((out / np.abs(out).max() * .8 * vel).astype(np.float32), 0, .6)
def blade(vel=.5, d=.34):
    """La lame qu'on tire : un souffle de métal qui monte vers l'impact."""
    n = int(d * SR); t = np.arange(n) / SR; x = np.zeros((n, 2)); r = np.random.default_rng(3)
    for f0 in (2350, 3180, 4270, 5630, 7010): 
        f = f0 * (1 + .22 * (t / d) ** 2); s = np.sin(2 * np.pi * np.cumsum(f) / SR + r.uniform(0, 6)) * (.6 + .4 * np.sin(2 * np.pi * r.uniform(38, 66) * t)); x[:, 0] += s * r.uniform(.4, 1); x[:, 1] += s * r.uniform(.4, 1)
    x += eq(r.standard_normal((n, 2)).astype(np.float32), ('hp', 4200)) * 1.6
    x *= ((t / d) ** 2.4)[:, None]; return fade((x / np.abs(x).max() * vel).astype(np.float32), 0, .012)

TAC = .165
def three(b, t, tri, vel=1.0, gap=TAC, w=None):
    w = w or W
    for i, m in enumerate(tri):
        v = vel * (.8 + .12 * i); p = (-.3, 0, .3)[i]
        if w == 'acier':
            put(b, note('marimba', m, .9), t + i * gap, .75 * v, p); put(b, note('cello-spic', m - 12, .9), t + i * gap, .8 * v, -p); put(b, note('violin-spic', m, .9), t + i * gap, .7 * v, p)
            put(b, vs('varMetal/various/brake_mf_1.wav'), t + i * gap, .16 * v, p); put(b, perc(TENOR, .5 * v, i * 2), t + i * gap)
        elif w == 'salle':
            put(b, stab([m, m + 12], .1, .55 * v, dk=2.2, decay=.22, rel=.16, seed=i), t + i * gap); put(b, bell(hz(m + 12), .6, .22 * v, ratio=2.0, index=1.4, decay=.2), t + i * gap); put(b, ticker(.35 * v, i), t + i * gap)
        else:
            put(b, rhodes(m, .85 * v, .5), t + i * gap); put(b, rhodes(m + 12, .4 * v, .4), t + i * gap); put(b, bass(m - 24, .55 * v, .14, i), t + i * gap)
def impact(b, t, vel=1.0, big=True, chord=CHORDS[0], w=None):
    w = w or W
    put(b, shield((.62 if w != 'nuit' else .36) * vel, dur=4.0 if big else 1.6, bright=1.0 if w != 'nuit' else .45), t); put(b, kick(.95 * vel, seed=2, f_lo=42), t); put(b, sine(26, 1.0 if big else .35, .5 * vel, rel=.4, decay=.8), t)
    if w == 'acier':
        put(b, perc(GIANT, 1.0 * vel), t); put(b, perc(BDRUM, .5 * vel), t); put(b, anvil(.5 * vel), t, 1, .1); put(b, timp(38, .7 * vel), t)
        for m, k, p in ((38, 'tuba-stac', 0), (50, 'tbn-stac', -.25), (57, 'tbn-stac', .25), (62, 'horn-stac', 0)): put(b, note(k, m, .85 * vel), t, 1, p)
        if big:
            put(b, perc(CRASH, .3 * vel), t); put(b, boom(.6 * vel), t)
            for m, k, p in ((38, 'cello', -.3), (50, 'cello', -.1), (57, 'viola', .1), (64, 'violin', .25), (69, 'violin', .35)): put(b, note(k, m, .6 * vel, 2.2, 1.2), t + .01, 1, p)
    elif w == 'salle':
        put(b, clap(.55 * vel, 6, .2), t); put(b, perc(GIANT, .5 * vel), t); put(b, stab(list(chord) + [64], 1.8 if big else .3, .55 * vel, dk=.7, decay=1.1 if big else .3, rel=.6, voices=4, detune=14), t)
        if big: put(b, boom(.5 * vel), t); put(b, perc(CRASH, .2 * vel), t)
    else:
        put(b, bass(38, 1.0 * vel, 1.4), t); put(b, sw('cajon_kick', 9), t, .8 * vel); put(b, sw('ride', 8), t, .45 * vel, .3)
        for m in (50, 57, 64, 69, 73 if False else 74): put(b, rhodes(m, .42 * vel, 2.0 if big else .6, .8), t + rng.uniform(0, .012))
def signature(b, t, vel=1.0, big=True):
    """tac, tac, tac… BOUM. Renvoie l'instant de l'impact."""
    three(b, t, TRI[0], vel); hit = t + 3 * TAC + .30; put(b, blade(.34 * vel if W != 'nuit' else .13), hit - .34); impact(b, hit, vel, big); return hit
def flash(b, t, vel=.8):
    """L'alerte des nouvelles : les trois notes en rafale, un éclat de bouclier."""
    three(b, t, TRI[0], vel * .9, .085); put(b, shield(.26 * vel, 146.83, 1.4), t + .3); put(b, kick(.5 * vel, seed=4), t + .3)
def virgule(b, t, vel=.85): signature(b, t, vel, False)

def bar(b, t, i, full=1.0):
    """Une mesure du thème. full : 1 générique, 0 fond sous la voix."""
    c, tr = CHORDS[i % 4], TRI[i % 4]; F = full
    if W == 'acier':
        pat = [0, 0, 12, 0, 0, 7, 0, 12, 0, 0, 12, 0, 7, 0, 12, 7]
        for s, d in enumerate(pat):
            a = 1.0 if s % 4 == 0 else .6; put(b, note('cello-spic', c[0] + 12 + d, .55 + .3 * F), t + s * S, (.5 + .25 * F) * a, -.25)
            if F > .5: put(b, note('violin-spic', c[0] + 24 + d, .7), t + s * S, .32 * a, .3)
        for s, v in ((0, 1), (6, .55), (8, .7), (11, .5), (14, .75)): put(b, perc(GIANT if s in (0, 8) else GIANT_SOFT, (.25 + .7 * F) * v), t + s * S)
        put(b, sine(c[0], BAR * .9, .16 + .12 * F, .1), t)
        for m, k, p in ((c[0], 'cello', -.3), (c[1], 'cello', .1), (c[3], 'viola', .2)): put(b, note(k, m + (12 if k == 'viola' else 0), .5, BAR * .95, .35), t, .22 + .2 * F, p)
        if F > .5:
            put(b, vs('varMetal/various/brake_fff.wav'), t + 4 * S, .28, .2); put(b, vs('varMetal/various/brake_fff.wav'), t + 12 * S, .32, -.2); put(b, anvil(.32), t + 12 * S)
            for k, (m, s) in enumerate(zip(tr, (0, 3, 6))): put(b, note('horn', m, .75, (3, 3, 9)[k] * S, .2), t + s * S, .62, -.1); put(b, note('tbn-stac', m - 12, .8), t + s * S, .5, .15); put(b, note('marimba', m, .9), t + s * S, .4, .3)
        else:
            for m, s in zip(tr, (0, 3, 6)): put(b, note('marimba', m, .5), t + s * S, .16, .35)
    elif W == 'salle':
        for q in range(4): put(b, kick((.35 + .55 * F), seed=q), t + q * BEAT)
        for s in range(16):
            if s % 4: put(b, saw(c[0] - (0 if c[0] > 35 else 0), S * .75, (.32 + .2 * F) * (1 if s % 4 == 2 else .7), .03, 2, 7, 14, dk=5, decay=.18, seed=s), t + s * S)
            if s % 2 or F > .5: put(b, hat((.07 + .09 * F) * (1 if s % 4 == 2 else .55), .05 if s % 4 == 2 else .022, seed=s), t + s * S)
        for s in (1, 2, 5, 9, 10, 11, 14): put(b, ticker(.10 + .06 * F, s + i), t + s * S + .01)
        seq = [tr[0], tr[1], tr[2], tr[1]] * 4
        for s, m in enumerate(seq):
            if s % 16 in (0, 1, 2, 3, 6, 7, 8, 9, 10, 11, 14, 15): put(b, stab([m], S * .6, (.13 + .16 * F) * (1 if s % 4 == 2 else .75), dk=4, decay=.14, rel=.1, voices=2, seed=s), t + s * S)
        put(b, stab([m + 12 for m in c[:4]], BAR * .95, .10 + .07 * F, dk=.15, decay=6, rel=.3, voices=4, detune=16, kmax=10, seed=2), t)
        if F > .5:
            for q in (1, 3): put(b, clap(.5, q), t + q * BEAT)
            for k, (m, s) in enumerate(zip(tr, (0, 3, 6))): put(b, stab([m, m + 12], (3, 3, 7)[k] * S, .42, dk=1.0, decay=.7, rel=.2, voices=4, seed=k), t + s * S)
    else:
        sw8 = BEAT * .62; walk = [(c[0], 0), (c[1], 1), (c[0] + 12, 2), (c[1] + (2 if i % 2 else -2), 3)]
        for m, q in walk: put(b, bass(m, .62 + .25 * F, BEAT * .85, q + i), t + q * BEAT)
        put(b, bass(c[0] + 12, .35, .1, 2), t + 1 * BEAT + sw8)
        for q in range(4):
            put(b, sw('ride', 5 if q % 2 else 4, q + i), t + q * BEAT, .22 + .14 * F, .35)
            if q % 2: put(b, sw('ride', 3, q), t + q * BEAT + sw8, .14 + .1 * F, .35); put(b, sw('hat_foot', 6, q), t + q * BEAT, .22 + .1 * F, -.3); put(b, sw('snare_main', 5 if F > .5 else 2, q + i), t + q * BEAT, .24 + .4 * F, -.05)
        put(b, sw('cajon_kick', 7, i), t, .45 + .35 * F); put(b, sw('cajon_kick', 4, i), t + 2 * BEAT + sw8, .3 + .3 * F)
        for m in (c[1] + 12, c[2] + 12, c[3] + 7): put(b, rhodes(m, .26 + .1 * F, BEAT * 1.3, .3), t + BEAT * .5 * (i % 2) + rng.uniform(0, .01))
        for k, (m, s) in enumerate(zip(tr, (0, sw8, BEAT))): put(b, rhodes(m, .20 + .42 * F, (.3, .3, 1.6)[k], .4), t + 2 * BEAT * (0 if F > .5 else 1) + s)
def voix_radio(x):
    x = eq(x, ('hp', 75), ('peak', 240, -1.5, 1.0), ('peak', 3200, 2.0, .9), ('highshelf', 9000, 2.0)); x = deess(x); x, _ = compress(x, -22, 2.6, .008, .12); return x
def master(x, lufs=-16.0, path=None):
    x, _ = compress(x, -14, 2.0, .015, .15); x = limiter(x * db(lufs - loudness(x)[0]), -1.0); save(path + '.wav', x); subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', path + '.wav', '-b:a', '192k', path + '.mp3'], check=True); print(W, os.path.basename(path), round(len(x) / SR, 1), 's', [round(v, 1) for v in loudness(x)], flush=True)
TONE = {'acier': (('lowshelf', 95, -10), ('peak', 320, -2, .8), ('peak', 2400, 5, .6), ('highshelf', 5500, 7)), 'salle': (('lowshelf', 90, -10.5), ('peak', 1100, 3, .6), ('peak', 3000, 5, .6), ('highshelf', 6500, 5)), 'nuit': (('lowshelf', 75, -5), ('peak', 330, -3, .8), ('peak', 2600, 6, .6), ('highshelf', 6000, 7))}
def space(b):
    """Équilibre (sur un téléphone, l'extrême grave ne s'entend pas : la force doit être dans le médium) puis salle."""
    b = eq(b, ('hp', 30), *TONE[W]); return reverb(b, HALL if W != 'salle' else PLATE, wet_db={'acier': -12, 'salle': -15, 'nuit': -17}[W])

# --- La signature seule, l'alerte, la virgule
for name, fn, d in (('signature', signature, 4.6), ('alerte', flash, 2.0), ('virgule', virgule, 2.6)):
    b = bus_of(d); fn(b, .05); master(fade(space(b)[:int((d + .8) * SR)], 0, .8), -15, f'{OUTD}/{W}-{name}')

# --- La démonstration : générique, voix, alertes, virgules, final
v = load(VOIX, mono=True); z = np.abs(v) < 1e-4; parts = []; i0 = 0; run = 0
for i in range(0, len(v), 480):
    if z[i:i + 480].all(): run += 1
    else:
        if run >= 48: parts.append(v[i0:i - run * 480]); i0 = i
        run = 0
parts.append(v[i0:]); print('paragraphes', [round(len(p) / SR, 1) for p in parts])
parts = [voix_radio(stereo(p)) for p in parts]
fx = bus_of(110); mus = bus_of(110); vo = bus_of(110)
hit = signature(fx, .05); T0 = hit + (BAR if W != 'nuit' else BAR / 2); grid = lambda t: T0 + np.ceil((t - T0) / BEAT) * BEAT
n_open = 4
for i in range(n_open): bar(mus, T0 + i * BAR, i, 1.0)
if W != 'nuit': put(fx, riser(BAR, vel=.16), T0 - BAR)
t = T0 + n_open * BAR; impact(fx, t, .75, False); t_voice = t + .55; starts = []
cur = t_voice
for k, p in enumerate(parts):
    starts.append((cur, cur + len(p) / SR)); place(vo, p, cur); end = cur + len(p) / SR
    if k == len(parts) - 1: break
    g = grid(end + .12)
    if k in (0, 2): flash(fx, g, .62); cur = g + .85
    else: virgule(fx, g, .62); cur = g + 1.25
end = starts[-1][1]; nb = int(np.ceil((end + .1 - t) / BAR)); 
for i in range(nb): bar(mus, t + i * BAR, i, 0.0)
tf = t + nb * BAR
for i in range(2): bar(mus, tf + i * BAR, 2 + i, 1.0)
fin = signature(fx, tf + 2 * BAR - (3 * TAC + .30) , 1.0); total = fin + 4.4
mus = space(mus); fx = space(fx); n = int(total * SR); mus, fx, vo = pad_to(mus, n), pad_to(fx, n), pad_to(vo, n)
ml = loudness(mus[int(T0 * SR):int(t * SR)])[0]; mus *= db(-17 - ml); fx *= db(-13.5 - loudness(fx[:int(3 * SR)])[0]); vl = loudness(vo[int(t_voice * SR):int(end * SR)])[0]; vo *= db(-15.5 - vl)
bed = mus.copy(); bl = loudness(mus[int(t * SR):int(end * SR)])[0]
under = eq(mus, ('peak', 1600, -5, .6), ('peak', 500, -2.5, .9)) * db(-31.5 - bl)
env = np.zeros(n); a = int((t + .02) * SR); z2 = int((end + .15) * SR); env[a:z2] = 1; k = int(.18 * SR); env = np.convolve(env, np.hanning(k) / np.hanning(k).sum(), 'same')
x = mus * (1 - env)[:, None] + under * env[:, None] + fx + reverb(vo, PLATE, wet_db=-27)[:n]
x = fade(x.astype(np.float32), 0, 1.6); master(x, -16, f'{OUTD}/{W}-demo'); json.dump({'voix': starts, 'fond': [t, end], 'final': fin}, open(f'{OUTD}/{W}.json', 'w'))
