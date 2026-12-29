"""Huit signatures pour MACROARSENAL Radio (Kévin, 29/12/2026, 21 h 09 : « l'idée du logo avec le son, super ; les sons, je n'aime pas,
je veux un truc totalement différent » ; 21 h 10 : « trop long le démarrage »).
Même idée partout : trois sons qui montent (deux barres, la lame d'or), puis le bouclier. La voix entre au bout de 3 à 4 secondes.
Instruments réels du domaine public (CC0) : VCSL, VSCO 2 CE, Virtuosity Drums, guitares et basses Karoryfer. Composition originale.
Usage : VSCO=… python palette.py <style> <voix.wav> <sortie>"""
import sys, os, glob, re, functools, subprocess, json
import numpy as np, parselmouth
from boite import *
from lib import load, deess
ST, VOIX, OUTD, ANN = sys.argv[1:5]; os.makedirs(OUTD, exist_ok=True); I = '/tmp/inst/'; R = np.random.default_rng(8)
VC = I + 'VCSL/'; SI = VC + 'Idiophones/Struck Idiophones/'; MM = VC + 'Membranophones/Struck Membranophones/'
PC = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}

@functools.lru_cache(None)
def ext(path, peak=.5):
    x = load(path); m = np.abs(x).max(1); i = int(np.argmax(m > m.max() * .03)); return x[max(0, i - 72):] * (peak / max(1e-6, m.max()))
def one(pat, k=0): fs = sorted(glob.glob(pat)); assert fs, pat; return ext(fs[k % len(fs)])
def f0hz(x):
    p = parselmouth.Sound(x[int(.03 * SR):int(.9 * SR)].mean(1).astype(float), SR).to_pitch(None, 30, 1800).selected_array['frequency']; p = p[p > 0]; return np.median(p) if len(p) else 0
@functools.lru_cache(None)
def bk(pat):
    """Banque d'un instrument : {note : fichiers}, octave corrigée par la mesure."""
    d = {}
    for f in sorted(glob.glob(pat)):
        g = re.search(r'(?:^|_)([A-Ga-g])(#|b)?(\d)(?=_|\.)', os.path.basename(f))
        if g: d.setdefault(12 * (int(g.group(3)) + 1) + PC[g.group(1).lower()] + (1 if g.group(2) == '#' else -1 if g.group(2) == 'b' else 0), []).append(f)
    assert d, pat
    ks = sorted(d); off = []
    for k in ks[len(ks) // 4::max(1, len(ks) // 6)]:
        q = f0hz(ext(d[k][0]))
        if q: off.append(69 + 12 * np.log2(q / 440) - k)
    o = int(round(float(np.median(off)) / 12)) * 12 if off else 0; print('  banque', os.path.basename(pat), len(ks), 'notes, écart mesuré', [round(float(v), 1) for v in off], '->', o, flush=True)
    return {k + o: v for k, v in d.items()}
def nt(pat, m, vel=.8, dur=None, rel=.12, k=0):
    b = bk(pat); q = min(b, key=lambda z: abs(z - m)); x = pitch(ext(b[q][k % len(b[q])]), m - q)
    if dur: n = int((dur + rel) * SR); x = fade(pad_to(x, n)[:n].copy(), 0, rel)
    return x * vel
STEIN = VC + 'Chordophones/Zithers/Grand Piano, Steinway B/Sus/*vl2_rr1.wav'; STEINF = VC + 'Chordophones/Zithers/Grand Piano, Steinway B/Sus/*vl3_rr1.wav'
if not glob.glob(STEINF): STEINF = STEIN
VIB = SI + 'Vibraphone/Hard Mallets/*_v3_rr1_Main.wav'; KAL = SI + 'Tubular Glockenspiel/*_loud*.wav' if len(sys.argv) and sys.argv[1] == 'cristal' else os.path.join(V, 'Percussion/Marimba/Marimba_hit_Outrigger_*_loud_01.wav'); HARP = VC + 'Chordophones/Composite Chordophones/Concert Harp/*_f1.wav'
GLASS = VC + 'Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow/*_1_Main.wav'; SAX = VC + 'Aerophones/Reed Aerophones/Tenor Saxophone/Staccato/*_vl2_rr*.wav'; TGL = SI + 'Tubular Glockenspiel/*.wav'
TPT = os.path.join(V, 'Brass/Trumpet/stac/*_v3_rr*.wav'); TBN = os.path.join(V, 'Brass/Tenor Trombone/stac/*_v3_*.wav'); TUB = os.path.join(V, 'Brass/Tuba/stac/*.wav')
GTS = I + 'karoryfer.black-and-green-guitars/Samples/green/stac/*.wav'; GTO = I + 'karoryfer.black-and-green-guitars/Samples/green/ord/*_f_rr*.wav'
GBS = I + 'karoryfer.growlybass/staccato/*.wav'; GBL = I + 'karoryfer.growlybass/sustain/*_f_rr*.wav'
@functools.lru_cache(None)
def kit(piece, art, vl, rr=1):
    out = None
    for mic, g in (('oh', .8), ('kickmic', {'kick': 1.3, 'ltom': .4}.get(piece, .12)), ('snaremic', {'snare': 1.0, 'htom': .4}.get(piece, .0))):
        fs = sorted(glob.glob(I + f'virtuosity_drums/Samples/{mic}/{piece}/{mic}_{piece}_{art}_vl{vl}*'))
        if fs and g: x = load(fs[(rr - 1) % len(fs)]) * g; out = x if out is None else pad_to(out, max(len(out), len(x))) + pad_to(x, max(len(out), len(x)))
    assert out is not None, (piece, art, vl); m = np.abs(out).max(1); i = int(np.argmax(m > m.max() * .04)); return out[max(0, i - 72):] * (.6 / m.max())
KICK = lambda v=1., r=1: kit('kick', 'snon', 4, r) * v
SNARE = lambda v=1., r=1: kit('snare', 'center', 34 if v > .6 else 14 if v > .25 else 5, r) * v
HH = lambda v=1., r=1, a='closed': kit('hh', a, 4 if v > .5 else 3, r) * v
CLAP = lambda v=1., r=0: one(SI + 'Claps/Clap_rr*.wav', r) * v
def crash(v=1.): return kit('crash', 'crash', 3, 1) * v
def sub(m, d, v=.6, glide=0, drive=1.6):
    t = tl(d + .1); f = hz(m) * (1 + glide * np.exp(-t / .035)); x = np.sin(2 * np.pi * np.cumsum(f) / SR); x = np.tanh(drive * x * np.exp(-t / (d * .9))) / np.tanh(drive); return stereo(fade((x * v).astype(np.float32), .002, .1))
def amp(x, g=14):
    """Ampli de guitare : saturation puis haut-parleur."""
    x = eq(stereo(x), ('hp', 110), ('peak', 750, 4, .8)); y = np.tanh(x * g) * .5; y = np.tanh(eq(y, ('hp', 80)) * 2.2) * .5; return eq(y, ('hp', 85), ('peak', 420, -3, 1), ('peak', 2300, 4, .9), ('lp', 4800), ('lp', 6200))
def chain(b, f): return f(b)

BPM = {'coffre': 96, 'piano': 88, 'guitare': 116, 'rue': 90, 'disco': 118, 'mains': 108, 'cristal': 84, 'cuivres': 110}[ST]; BEAT = 60 / BPM; S = BEAT / 4; BAR = 4 * BEAT
GAP = {'coffre': .24, 'piano': .19, 'cristal': .2, 'rue': S, 'guitare': S, 'disco': S, 'mains': S, 'cuivres': S}[ST]; HOLD = {'coffre': .42, 'piano': .30, 'cristal': .3}.get(ST, 2 * S)   # silence avant le bouclier

def tri(b, t, v=1.):
    for i in range(3):
        x = t + i * GAP; p = (-.35, 0, .35)[i]; u = v * (.8 + .1 * i)
        if ST == 'coffre':
            put(b, pitch(one(SI + 'Woodblock/*'), (-9, -5, 0)[i]), x, .55 * u, p); put(b, pitch(one(SI + 'Ratchet/Ratchet1_Crank_rr1*')[:int(.05 * SR)], (-7, -3, 1)[i]), x, .9 * u, p); put(b, pitch(one(SI + 'Anvil/*'), (-19, -16, -12)[i])[:int(.5 * SR)] , x, .16 * u, -p); put(b, pitch(one(SI + 'Cajon/Cajon_hit1_f_rr1*'), (2, 4, 7)[i]), x, .5 * u)
        elif ST == 'piano':
            m = (64, 67, 71)[i]; put(b, nt(STEINF, m, .95 * u, .9, .5), x); put(b, nt(STEINF, m - 12, .6 * u, .9, .5), x)
        elif ST == 'guitare':
            m = (52, 55, 57)[i]
            for q, pp in ((0, -.8), (1, .8)): put(b, amp(nt(GTS, m, 1, .16, .03, q) + 0) * 1.0, x, .8 * u, pp); put(b, amp(nt(GTS, m + 7, 1, .16, .03, q)), x, .5 * u, pp)
            put(b, SNARE(.85, i + 1), x, .8 * u); put(b, kit('ltom', 'center', 14), x, .5 * u)
        elif ST == 'rue':
            m = (67, 70, 71)[i]; y = eq(nt(STEINF, m, 1, .2, .05) + pad_to(nt(STEINF, m + 12, .5, .2, .05), int(.25 * SR)), ('hp', 180), ('lp', 5200)); put(b, np.tanh(y * 2.2) * .5, x, 1.1 * u); put(b, SNARE(.5, i + 1), x, .45 * u, p)
        elif ST == 'disco':
            m = (73, 76, 78)[i]; put(b, nt(VIB, m, .8 * u, .25, .15), x, 1, p); put(b, nt(GBS, m - 36, .8 * u, .12, .04, i), x); put(b, nt(GTS, m - 12, .7 * u, .12, .04, i), x, 1, -p); put(b, CLAP(.5 * u, i), x)
        elif ST == 'mains':
            fs = ('Tumba_HitN_v4', 'Conga_HitN_v3', 'Quinto_HitN_v3'); put(b, one(MM + f'Conga/{fs[i]}_rr1*'), x, 1.5 * u, p); put(b, one(MM + f'Conga/{fs[i]}_rr2*'), x + .004, .8 * u, -p); put(b, pitch(CLAP(.6 * u, i), i * 1.5), x); put(b, pitch(one(SI + 'Cajon/Cajon_hit1_fff_rr1*'), i * 2), x, .7 * u)
        elif ST == 'cristal':
            m = (69, 74, 76)[i]; put(b, nt(KAL, m, .9 * u, 1.2, .4), x, 1, p); put(b, nt(HARP, m, .8 * u, 1.4, .5), x, 1, -p); put(b, nt(VIB, m, .5 * u, 1.4, .5), x)
        else:
            for m, pat, g, pp in (((65, 68, 70)[i], TPT, 1.0, .3), ((65, 68, 70)[i] - 12, SAX, .9, -.3), ((65, 68, 70)[i] - 12, TBN, .8, 0)): put(b, nt(pat, m, g * u, .14, .05, i), x, 1, pp)
            put(b, SNARE(.8, i + 1), x, .7 * u); put(b, KICK(.6, i + 1), x, u)

def shield(b, t, v=1., big=True):
    if ST == 'coffre':      # la porte du coffre se ferme : masse, verrou, puis l'or qui sonne
        put(b, one(MM + 'Bass Drum 2/bassdrum_hit_ff.wav'), t, 1.6 * v); put(b, pitch(one(SI + 'Cajon/Cajon_hit1_fff_rr2*'), -9), t, 1.2 * v); put(b, pitch(one(SI + 'Anvil/*'), -24), t, .8 * v, .1); put(b, kick(.8 * v, f_lo=44), t); put(b, pitch(one(SI + 'Ratchet/Ratchet1_Crank_rr1*')[:int(.09 * SR)], -12), t + .13, 1.1 * v, .2); put(b, pitch(one(SI + 'Woodblock/*'), -14), t + .22, .7 * v, -.2)
        if big: put(b, nt(STEINF, 25, .9 * v, 2.6, 1), t); put(b, nt(STEINF, 37, .8 * v, 2.6, 1), t); put(b, nt(SI + 'Hand Chimes/*.wav', 73, .30 * v, 2.6, 1), t + .3, 1, .3)
    elif ST == 'piano':
        for m, g in ((29, 1.1), (41, 1.0), (53, .5), (60, .6), (64, .7), (69, .75), (72, .9)) if big else ((41, .9), (60, .5), (69, .6), (72, .7)): put(b, nt(STEINF, m, g * v, 3.2 if big else 1.2, 1), t + R.uniform(0, .008))
        put(b, one(MM + 'Bass Drum 2/bassdrum_hit_mf1.wav'), t, 1.1 * v)
    elif ST == 'guitare':
        d = 2.2 if big else .5
        for q, pp in ((0, -.85), (1, .85)): put(b, amp(nt(GTO, 40, 1, d, .4, q) + nt(GTO, 47, .9, d, .4, q) + nt(GTO, 52, .8, d, .4, q), 9), t + .006 * q, 1.5 * v, pp)
        put(b, nt(GBL, 28, 1.1 * v, d, .3), t); put(b, KICK(1.2, 2), t, v); put(b, SNARE(.9, 3), t, .7 * v); put(b, crash(.9), t, (1. if big else .5) * v)
    elif ST == 'rue':
        put(b, sub(24, 1.7 if big else .7, .5 * v, 1.6, 3.2), t); put(b, KICK(1.1, 1), t, v); put(b, SNARE(1, 2), t, 1.5 * v); put(b, CLAP(1.3, 1), t, v); put(b, one(SI + 'Slapstick/slapstick_rr1.wav'), t, .5 * v)
        for m in (60, 63, 67, 70, 74): put(b, np.tanh(eq(nt(STEINF, m, .8, 1.6 if big else .4, .4), ('hp', 160), ('lp', 9000)) * 2.4) * .6, t, v)
    elif ST == 'disco':
        for m in (57, 61, 64, 68, 71): put(b, nt(VIB, m + 12, .38 * v, 1.8 if big else .3, .5), t); put(b, stab([m], 1.4 if big else .25, .17 * v, dk=1.4, decay=.7, rel=.3, voices=3), t)
        put(b, nt(GBL, 33, 1.1 * v, 1.2 if big else .3, .2), t); put(b, KICK(1.2, 1), t, v); put(b, CLAP(.9, 2), t, v); put(b, crash(.7), t, (1 if big else .4) * v)
    elif ST == 'mains':
        put(b, one(MM + 'Bass Drum 2/bassdrum_hit_ff.wav'), t, 1.7 * v); put(b, one(SI + 'Cajon/Cajon_hit1_fff_rr1*'), t, 1.2 * v); put(b, one(MM + 'Conga/Tumba_HitN_v4_rr2*'), t, 1.2 * v)
        for k in range(6): put(b, CLAP(1.3, k), t + R.uniform(0, .018), v, R.uniform(-.8, .8))
    elif ST == 'cristal':
        for m, g in ((38, .9), (50, .8), (57, .6), (62, .6), (67, .5), (81, .8)): put(b, nt(HARP, m, g * v, 3 if big else 1, .9), t + R.uniform(0, .02))
        put(b, nt(KAL, 81, .8 * v, 2, .6), t); put(b, nt(VIB, 69, .5 * v, 2.6, .9), t); put(b, nt(VIB, 78, .4 * v, 2.6, .9), t); put(b, sub(38 - 12, 1.2, .5 * v), t); put(b, one(MM + 'Bass Drum 2/bassdrum_hit_mp1.wav'), t, .8 * v)
        if big: put(b, nt(GLASS, 74, .22 * v, 2.8, .8), t, 1, -.4); put(b, nt(GLASS, 81, .16 * v, 2.8, .8), t, 1, .4)
    else:
        for m, pat, g, pp in ((74, TPT, 1.1, .35), (70, TPT, 1.0, .15), (67, TPT, .8, .5), (56, SAX, 1.0, -.35), (62, SAX, .9, -.5), (53, TBN, 1.0, -.1), (46, TBN, 1.0, .1), (34, TUB, .8, 0)): put(b, nt(pat, m, g * v, .6 if big else .25, .2), t, 1, pp)
        put(b, nt(GBL, 34, 1.1 * v, .9 if big else .25, .2), t); put(b, KICK(1.2, 2), t, v); put(b, SNARE(1, 4), t, .9 * v); put(b, crash(.8), t, (1 if big else .4) * v)

def sign(b, t, v=1., big=True): tri(b, t, v); h = t + 2 * GAP + HOLD + (GAP if ST in ('guitare', 'rue', 'disco', 'mains', 'cuivres') else 0) * 0; shield(b, h, v, big); return h

def groove(b, t, i, F):
    """Une mesure du fond ; F = 1 à découvert, 0 sous la voix."""
    L = lambda a, z: a + (z - a) * F
    if ST == 'coffre':
        for s in range(0, 16, 2): put(b, pitch(one(SI + 'Woodblock/*'), -9 if s % 4 else -5), t + s * S, L(.16, .3) * (1 if s % 4 == 0 else .55), .3 if s % 4 else -.3)
        for s in (3, 7, 11, 14): put(b, pitch(one(SI + 'Ratchet/Ratchet1_Crank_rr3*')[:int(.03 * SR)], 2), t + s * S, L(.2, .4), .5)
        put(b, one(MM + 'Bass Drum 2/bassdrum_hit_mf1.wav'), t, L(.6, 1.)); put(b, one(MM + 'Bass Drum 2/bassdrum_hit_mp1.wav'), t + 10 * S, L(.5, .9)); put(b, pitch(one(SI + 'Cajon/Cajon_hit1_f_rr1*'), -4), t + 8 * S, L(.35, .8))
        r = (25, 25, 21, 23)[i % 4]; [put(b, nt(STEIN, r + o, L(.4, .7), .32, .1), t + s * S) for o in (0, 12) for s in (0, 6, 12)]; put(b, nt(STEIN, r + 24 + (3, 7, 10, 7)[i % 4], .3, 1.2, .4), t + 14 * S)
    elif ST == 'piano':
        ch = ((45, 57, 64, 67, 71), (41, 57, 60, 64, 69), (36, 55, 60, 64, 67), (43, 55, 59, 62, 67))[i % 4]; put(b, nt(STEIN, ch[0], L(.6, 1), BAR, .3), t); put(b, nt(STEIN, ch[0] - 12, L(.4, .8), BAR, .3), t)
        for s in range(16):
            m = ch[1 + (0, 2, 3, 1, 2, 3, 1, 2, 3, 2, 1, 2, 3, 1, 2, 3)[s]]; put(b, nt(STEIN, m + (12 if s in (6, 14) else 0), L(.26, .55) * (1.25 if s in (0, 3, 6, 10, 12) else .8), .35, .15), t + s * S, 1, -.2)
        put(b, KICK(L(.35, .8), i + 1), t); put(b, KICK(L(.25, .6), i), t + 10 * S); put(b, kit('snare', 'crossstick', 12, 1), t + 8 * S, L(.18, .5))
        for s in range(2, 16, 4): put(b, HH(.4, s), t + s * S, L(.1, .3))
    elif ST == 'guitare':
        rf = ((0, 40), (2, 40), (3, 43), (5, 40), (6, 45), (8, 40), (10, 40), (11, 46 if i % 2 else 43), (13, 45), (14, 43))
        for s, m in rf:
            for q, pp in ((0, -.8), (1, .8)): put(b, amp(nt(GTS, m, 1, S * 1.2, .03, q) + nt(GTS, m + 7, .8, S * 1.2, .03, q), 14 if F > .5 else 7), t + s * S, L(.4, 1.), pp)
            put(b, nt(GBS, m - 12, L(.55, .9), S * 1.2, .03, s), t + s * S)
        for s in (0, 6, 8, 11): put(b, KICK(L(.6, 1.05), s), t + s * S)
        for s in (4, 12): put(b, SNARE(.95, s), t + s * S, L(.4, .95))
        for s in range(0, 16, 2): put(b, HH(.7, s, '34' if F > .5 else 'closed'), t + s * S, L(.16, .4), .3)
    elif ST == 'rue':
        sw = S * .16; ch = ((60, 63, 67, 70), (56, 60, 63, 67), (53, 56, 60, 63), (55, 59, 62, 65))[i % 4]; r = (24, 32, 29, 31)[i % 4]
        for s, g in ((0, 1), (7, .5), (10, .8)): put(b, sub(r, .5 if s else .8, L(.36, .6) * g, 1.2, 2.2), t + s * S); put(b, KICK(L(.5, 1) * g, s), t + s * S)
        for s in (4, 12): put(b, SNARE(1, s), t + s * S, L(.35, .85)); put(b, CLAP(.6, s), t + s * S, L(.3, .8))
        for s in range(16): put(b, HH(.45, s), t + s * S + (sw if s % 2 else 0), L(.12, .3) * (1 if s % 4 == 2 else .6), .3)
        for q in range(3): put(b, HH(.4, q), t + 15 * S + q * S / 3, L(.1, .28), .3)
        for s, d in ((0, 5), (6, 2), (9, 4)):
            for m in ch: put(b, np.tanh(eq(nt(STEIN, m, .6, d * S, .08), ('hp', 170), ('lp', 3800)) * 2) * .36, t + s * S, L(.35, .8))
        put(b, crackle(BAR, 14, .05, i), t)
    elif ST == 'disco':
        ch = ((57, 61, 64, 68), (54, 57, 61, 64), (59, 62, 66, 69), (52, 56, 59, 62))[i % 4]; r = (33, 30, 35, 28)[i % 4]
        for q in range(4): put(b, KICK(L(.6, 1.05), q), t + q * BEAT); put(b, HH(.6, q, 'half'), t + q * BEAT + 2 * S, L(.16, .42), .3)
        for q in (1, 3): put(b, CLAP(.9, q), t + q * BEAT, L(.3, .75)); put(b, SNARE(.6, q), t + q * BEAT, L(.2, .55))
        for s, o in ((0, 0), (2, 12), (3, 0), (6, 12), (7, 10), (8, 0), (10, 12), (11, 7), (14, 12), (15, 10)): put(b, nt(GBS, r + o, L(.6, .95) * (1 if o == 0 else .8), S * .9, .03, s), t + s * S)
        for s in (2, 3, 6, 7, 10, 11, 13, 14): put(b, eq(nt(GTS, ch[1 + s % 3] + 12, .5, S * .5, .03, s) + nt(GTS, ch[2] + 12, .4, S * .5, .03, s + 1), ('hp', 420), ('peak', 1900, 6, 1.2)), t + s * S, L(.25, .55), -.5)
        for s in (0, 6): [put(b, nt(VIB, m + 12, L(.12, .28), 3 * S, .2), t + s * S, 1, .3) for m in ch]
    elif ST == 'mains':
        for s, g in ((0, 1), (3, .6), (6, .8), (10, .9)): put(b, one(MM + 'Bass Drum 2/bassdrum_hit_f.wav'), t + s * S, L(.55, 1.1) * g); put(b, one(SI + 'Cajon/Cajon_hit1_f_rr1*'), t + s * S, L(.3, .7) * g)
        for s in (4, 12): [put(b, CLAP(.8, k + s), t + s * S + R.uniform(0, .016), L(.2, .5), R.uniform(-.8, .8)) for k in range(4)]
        for s, f, g in ((0, 'Tumba_HitN_v3', .8), (2, 'Conga_HitFM_v2', .4), (3, 'Conga_HitN_v3', .8), (6, 'Quinto_HitN_v3', .9), (7, 'Quinto_HitN_v1', .5), (8, 'Conga_HitFM_v2', .5), (10, 'Tumba_HitN_v3', .8), (11, 'Tumba_HitN_v3', .7), (13, 'Quinto_HitN_v3', .7), (14, 'Conga_HitN_v3', .8), (15, 'Conga_HitN_v2', .5)): put(b, one(MM + f'Conga/{f}_rr{1 + (s + i) % 2}*'), t + s * S, L(.45, 1.) * g, {'T': -.4, 'C': 0, 'Q': .4}[f[0]])
        for s in range(16): put(b, one(SI + f"Shaker, Small/Mid_ShakerHighFaster_{'Down' if s % 2 == 0 else 'Up'}_rr1*"), t + s * S, L(.12, .3) * (1 if s % 4 == 0 else .6), .55)
        r = (38, 38, 41, 43)[i % 4]; [put(b, nt(GBS, r + o, L(.55, .85), S * 1.4, .05, s), t + s * S) for s, o in ((0, 0), (6, 0), (10, 7), (12, 10))]
        for s, m in ((0, 62), (3, 65), (6, 67), (10, 65), (14, 60)): put(b, nt(KAL, m + 12, L(.18, .45), .5, .2), t + s * S, 1, -.3)
    elif ST == 'cristal':
        ch = ((38, 62, 66, 69, 73), (35, 62, 66, 69, 71), (43, 62, 67, 71, 74), (33, 61, 64, 69, 74))[i % 4]; put(b, nt(HARP, ch[0], L(.6, 1), BAR, .4), t); put(b, sub(ch[0] if ch[0] < 40 else ch[0] - 12, 1.4, L(.2, .4)), t)
        for s, q in enumerate((1, 2, 3, 4, 3, 2, 3, 4)): put(b, nt(KAL, ch[q] + (12 if s in (3, 7) else 0), L(.24, .55) * (1.2 if s in (0, 3, 6) else .85), .8, .3), t + 2 * s * S, 1, (-.4, .4)[s % 2])
        put(b, nt(GLASS, ch[3] + 12, L(.07, .13), BAR * .9, .5), t, 1, .4); put(b, nt(GLASS, ch[2] + 12, L(.07, .13), BAR * .9, .5), t, 1, -.4)
        put(b, one(MM + 'Bass Drum 2/bassdrum_hit_mp1.wav'), t, L(.4, .8)); put(b, one(MM + 'Bass Drum 2/bassdrum_hit_pp1.wav'), t + 3 * S, L(.2, .4)); put(b, one(SI + 'Claps/SoloClap_vl2.wav'), t + 8 * S, L(.08, .25))
    else:
        for s, g in ((0, 1), (3, .6), (7, .7), (10, 1)): put(b, KICK(L(.55, 1.) * g, s), t + s * S)
        for s, g in ((4, 1), (12, 1), (7, .2), (9, .25), (15, .22)): put(b, SNARE(g, s + i), t + s * S, L(.4, .9))
        for s in range(16): put(b, HH(.6, s, 'half' if s == 14 else 'closed'), t + s * S, L(.14, .32) * (1 if s % 4 == 0 else .55), .3)
        for s, m in ((0, 34), (3, 34), (4, 46), (6, 41), (7, 44), (10, 34), (12, 39), (13, 40), (14, 41)): put(b, nt(GBS, m, L(.6, 1.), S * 1.1, .03, s), t + s * S)
        for s in (2, 5, 6, 10, 13, 14): [put(b, eq(nt(GTS, m, .45, S * .5, .03, s), ('hp', 420), ('peak', 1800, 6, 1.2)), t + s * S, L(.3, .6), -.55) for m in (68, 74)]
        hits = ((10, (62, 68, 72), 1), (13, (62, 68, 72), 1)) if i % 2 == 0 else ((2, (65, 70, 74), 1), (3, (65, 70, 74), 1), (6, (63, 68, 72), 2))
        for s, ms, d in hits:
            for m, pat, pp in zip(ms, (SAX, TPT, TPT), (-.3, .1, .35)): put(b, nt(pat, m, L(.22, .8), d * S, .06, s), t + s * S, 1, pp)
            put(b, nt(TBN, ms[0] - 12, L(.22, .8), d * S, .06, s), t + s * S)

TARGET = {25: -8.5, 80: -5.5, 200: -7, 500: -5.5, 2000: -12.5, 6000: -18}
def balance(x, ref, cap=10 if ST in ('rue', 'mains') else 7):
    """Équilibre général ramené vers celui d'un mixage de radio, bande par bande, en douceur (± cap dB)."""
    f, p = signal.welch(ref.mean(1), SR, nperseg=8192); ed = [25, 80, 200, 500, 2000, 6000, 16000]; tot = p[(f > 25) & (f < 16000)].sum(); g = [float(np.clip(TARGET[a] - 10 * np.log10(p[(f >= a) & (f < z)].sum() / tot + 1e-12), -cap - 5, cap)) for a, z in zip(ed, ed[1:])]
    print('  correction', [round(v, 1) for v in g]); cen = [np.sqrt(a * z) for a, z in zip(ed, ed[1:])]; n = 4096; fr = np.fft.rfftfreq(n, 1 / SR); mag = 10 ** (np.interp(np.log2(np.maximum(fr, 10)), np.log2(cen), g) / 20)
    ir = np.roll(np.fft.irfft(mag), n // 2) * np.hanning(n); return np.stack([signal.oaconvolve(x[:, c], ir)[n // 2:n // 2 + len(x)] for c in (0, 1)], 1).astype(np.float32)
WET = {'coffre': -11, 'piano': -13, 'guitare': -18, 'rue': -19, 'disco': -18, 'mains': -14, 'cristal': -9, 'cuivres': -15}[ST]; ROOM = impulse(rt60={'coffre': 2.2, 'piano': 1.9, 'cristal': 2.6}.get(ST, 1.0), pre=.012, bright=8000, damp=3600, seed=9)
def out(x, name, lufs):
    x, _ = compress(x, -14, 2.2, .012, .13); x = limiter(x * db(lufs - loudness(x)[0]), -1.0); x = limiter(x * db(lufs - loudness(x)[0]), -1.0); p = f'{OUTD}/{ST}{name}'; save(p + '.wav', x); subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', p + '.wav', '-b:a', '192k', p + '.mp3'], check=True); print(ST + name, round(len(x) / SR, 1), 's', [round(v, 1) for v in loudness(x)], flush=True)
def voix_radio(x): x = eq(x, ('hp', 75), ('peak', 240, -1.5, 1.0), ('peak', 3200, 2.0, .9), ('highshelf', 9000, 1.5)); x = deess(x); return compress(x, -22, 2.6, .008, .12)[0]

if __name__ == '__main__':
    v = load(VOIX, mono=True); z = np.where(np.abs(v[:int(16 * SR)]) < 1e-4)[0]; q = np.split(z, np.where(np.diff(z) > 1)[0] + 1); cut = next((a[0] for a in q if len(a) > .4 * SR and a[0] > 5 * SR), int(11 * SR)); v = voix_radio(stereo(v[:cut])); dv = len(v) / SR
    N = 40; fx = bus_of(N); mu = bus_of(N); hit = sign(fx, .04); long = ST in ('coffre', 'piano', 'cristal'); T0 = hit + (BEAT * 2 if long else BEAT)
    an = voix_radio(stereo(load(ANN, mono=True))); ta = hit + .55; tv = ta + len(an) / SR + .75; nb = int(np.ceil((tv + dv + .05 - T0) / BAR)); te = T0 + nb * BAR
    if te - (tv + dv) > 1.6: pass
    for i in range(nb + 1): groove(mu, T0 + i * BAR, i, 1.0 if T0 + i * BAR < tv - .5 * BAR or i == nb else 0.0)
    fin = sign(fx, te + BAR - (hit - .04) if not long else te + BAR); cutm = int((te + BAR - .02) * SR); mu[cutm:] = 0; tot = fin + (3.4 if long else 2.8); n = int(tot * SR)
    mix = [pad_to(reverb(b, ROOM, wet_db=WET), n) for b in (mu, fx)]; ref = mix[0] + mix[1]; mix = [balance(m, ref) for m in mix]; mu, fx = mix
    fx *= db(-13 - loudness(fx[:int(3 * SR)])[0]); a, zf = int(T0 * SR), int(tv * SR); full = mu[int(te * SR):cutm]; mu *= db(-15 - loudness(full)[0]); bed = mu[int((tv + .3) * SR):int((tv + dv) * SR)]; und = eq(mu, ('peak', 1600, -4, .6), ('peak', 500, -2, .9)) * db(-30.5 - loudness(bed)[0])
    e = np.zeros(n); e[int((tv - .05) * SR):int((tv + dv + .1) * SR)] = 1; k = int(.16 * SR); e = np.convolve(e, np.hanning(k) / np.hanning(k).sum(), 'same'); vo = bus_of(tot); vo = pad_to(vo, n); place(vo, v * db(-15 - loudness(v)[0]), tv); place(vo, an * db(-14 - loudness(pad_to(an, 3 * SR))[0]), ta); e2 = np.zeros(n); e2[int((ta - .1) * SR):int((tv - .5) * SR)] = 1; e2 = np.convolve(e2, np.hanning(k) / np.hanning(k).sum(), 'same'); mu = mu * (1 - .62 * e2)[:, None]; fx = fx * (1 - .45 * e2)[:, None]
    x = mu * (1 - e)[:, None] + und * e[:, None] + fx * (1 - .5 * e)[:, None] + reverb(vo, PLATE, wet_db=-28)[:n]; print('  voix à', round(tv, 1), 's'); out(fade(x.astype(np.float32), 0, 1.2), '', -15.5)
    s = fx[:int((hit + (3.0 if long else 2.2)) * SR)]; out(fade(s.copy(), 0, .9), '-signature', -14.5)
