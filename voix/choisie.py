"""La voix C du 29/12/2026 (22 h 18, Kévin : « voix C, je la trouve bien ») : voix donnée CC0 (SSA150803), lue par VoxCPM2.
Une prise de chaque passage, transcrite aussitôt ; le montage garde la prise la plus juste. Usage : choisie.py <prise> <dons> <sortie>"""
import difflib, json, os, re, sys, unicodedata
import numpy as np, soundfile as sf, torch
from faster_whisper import WhisperModel
from voxcpm import VoxCPM
K, DONS, OUT = int(sys.argv[1]), sys.argv[2], sys.argv[3]; os.makedirs(OUT, exist_ok=True); torch.manual_seed(500 + K); np.random.seed(500 + K); torch.set_num_threads(4)
HERE = os.path.dirname(os.path.abspath(__file__)); RG = int(os.environ.get('DON', '0')); r = json.load(open(f'{DONS}/dons.json'))[RG]; print(r)
T = json.load(open(f'{HERE}/victor3-texte.json')); P = T[os.environ['TEXTE']] if os.environ.get('TEXTE') in T else T['fr'] + ["Macro Arsenal Radio. Bonjour la salle !"]
m = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False); sr = m.tts_model.sample_rate; ref = f'{DONS}/don-{RG:02d}.wav'; asr = WhisperModel('medium', device='cpu', compute_type='int8')
def norm(s): return re.sub(r'[^a-z0-9 ]+', ' ', ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c)).replace('trente et un', '31').replace("il y a", 'y a')).split()
STYLES = {'g': 'high-energy morning show radio host, loud and punchy, big smile, strong emphasis, crisp articulation', 'h': 'thrilled live commentator, powerful projected voice, very expressive, crisp articulation', 'i': 'energetic, enthusiastic, laughing smile, driving rhythm, clear diction', 'e': 'very dynamic morning radio host, punchy, smiling, energetic, expressive intonation', 'f': 'excited, fast, warm and playful, big smile, talking to a crowd', 'a': '', 'b': 'lively, warm, smiling, slightly faster', 'c': 'energetic morning radio host, natural and warm', 'd': 'enthusiastic but relaxed, talking to friends, brisk pace'}   # un tout petit peu plus dynamique (22 h 47)
ST = sys.argv[4] if len(sys.argv) > 4 else 'a'; HOW = STYLES[ST]
def say(t):
    if not HOW: return m.generate(text=t, prompt_wav_path=ref, prompt_text=r['texte'], reference_wav_path=ref, cfg_value=(1.8, 2.0, 2.2)[K % 3], inference_timesteps=14)
    return m.generate(text=f'({HOW}){t}', reference_wav_path=ref, cfg_value=(2.0, 2.3, 2.6)[K % 3], inference_timesteps=14)
res = []
for i, t in enumerate(P):
    w = np.asarray(say(t), dtype=np.float32).squeeze(); f = f'{OUT}/p{i}-{ST}{K}.wav'; sf.write(f, w, sr, subtype='PCM_16')
    h = ' '.join(s.text.strip() for s in asr.transcribe(f, language='fr', beam_size=5)[0]); res.append({'passage': i, 'prise': f'{ST}{K}', 'secondes': round(len(w) / sr, 2), 'justesse': round(difflib.SequenceMatcher(None, norm(t), norm(h)).ratio(), 3), 'entendu': h}); print(res[-1], flush=True); json.dump(res, open(f'{OUT}/res-{ST}{K}.json', 'w'), ensure_ascii=False, indent=1)
