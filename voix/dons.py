"""Victor : une base vraiment humaine (Kévin, 29/12/2026, 21 h 38 : « ça fait IA dans son intonation, je veux du réalisme plus poussé »).
Voix données librement au projet « Unmute Voice Donation » de Kyutai (licence CC0 : domaine public, volontaires anonymes).
Usage : python voix/dons.py trier <sortie>   : écoute les dons, garde les hommes qui parlent français, classe les plus nets."""
import json, os, subprocess, sys
import numpy as np, parselmouth
from huggingface_hub import list_repo_files, hf_hub_download
from faster_whisper import WhisperModel
OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
files = [f for f in list_repo_files('kyutai/tts-voices') if 'donation' in f.lower() and f.lower().endswith(('.wav', '.mp3', '.flac', '.ogg'))]
print(f'::notice title=Dons::{len(files)} fichiers, ex. {files[:3]}', flush=True)
enh = {f for f in files if 'enhanced' in f}; files = sorted(enh or files); asr = WhisperModel('small', device='cpu', compute_type='int8'); rows = []
for f in files:
    p = hf_hub_download('kyutai/tts-voices', f); w = os.path.join(OUT, 'x.wav'); subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', p, '-ac', '1', '-ar', '24000', w], check=True)
    s = parselmouth.Sound(w); x = s.values[0]; pt = s.to_pitch(None, 60, 400).selected_array['frequency']; v = pt[pt > 0]
    if len(v) < 60: continue
    med = float(np.median(v))
    if med > 155: continue
    segs, info = asr.transcribe(w, beam_size=3); 
    if info.language != 'fr' or info.language_probability < .8: continue
    t = ' '.join(q.text.strip() for q in segs); n = 480; e = np.array([np.sqrt((x[i:i + n] ** 2).mean()) for i in range(0, len(x) - n, n)]) + 1e-7
    snr = 20 * np.log10(np.percentile(e, 90) / np.percentile(e, 8)); st = 12 * np.log2(v / med)
    rows.append({'fichier': f, 'hauteur': round(med), 'etendue': round(float(np.percentile(st, 95) - np.percentile(st, 5)), 1), 'nettete': round(float(snr), 1), 'secondes': round(s.duration, 1), 'texte': t})
rows.sort(key=lambda r: -(min(r['nettete'], 45) + 2.0 * min(r['etendue'], 14) - abs(r['hauteur'] - 112) * .35))
for i, r in enumerate(rows[:14]):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', hf_hub_download('kyutai/tts-voices', r['fichier']), '-ac', '1', '-ar', '24000', f'{OUT}/don-{i:02d}.wav'], check=True)
if os.path.exists(f'{OUT}/x.wav'): os.remove(f'{OUT}/x.wav')
json.dump(rows, open(f'{OUT}/dons.json', 'w'), ensure_ascii=False, indent=1); print(f'::notice title=Hommes français::{len(rows)} ; ' + ' | '.join(f"{r['hauteur']} Hz {r['etendue']} dt {r['nettete']} dB" for r in rows[:14]), flush=True)
