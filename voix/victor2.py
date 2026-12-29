"""Nouvelle voix de Victor Castel : casting sur un texte parlé (Kévin, 29/12/2026, 19 h 25).
Usage : python voix/victor2.py <moteur> <voix> <prise> <dossier>. Moteurs libres, usage commercial permis :
qwen (Qwen3-TTS, Apache-2.0), voxcpm (VoxCPM2, Apache-2.0), ming (Ming-3.0-tts, MIT), actuel (la voix en place, clonée).
Voix originales, décrites par un texte : aucune personne réelle n'est imitée. Prises brutes, sans étirement ni effet."""
import json, os, random, subprocess, sys, time
import numpy as np, soundfile as sf, torch

ENGINE, VOICE, TAKE, OUT = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(OUT, exist_ok=True)
T = json.load(open(os.path.join(HERE, 'victor2-texte.json'), encoding='utf-8'))
TEXT = T['fr']; DESIGN = T['voix'].get(VOICE, {}).get('en', '')
torch.set_num_threads(os.cpu_count() or 4)
seed = 4000 + TAKE * 31; torch.manual_seed(seed); random.seed(seed); np.random.seed(seed)
t0 = time.time()
if ENGINE == 'qwen':
    from qwen_tts import Qwen3TTSModel
    m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map='cpu', dtype=torch.float32, attn_implementation='sdpa')
    w, sr = m.generate_voice_design(text=TEXT, language='French', instruct=DESIGN); wav = w[0]
elif ENGINE == 'actuel':
    from qwen_tts import Qwen3TTSModel
    m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.float32, attn_implementation='sdpa')
    d = os.path.join(HERE, '..', 'radio', 'voix', 'victor-fr'); r = json.load(open(os.path.join(d, 'profil.json'), encoding='utf-8'))['refs'][VOICE]
    p = m.create_voice_clone_prompt(ref_audio=os.path.join(d, r['wav']), ref_text=r['texte'])
    w, sr = m.generate_voice_clone(text=TEXT, language='French', voice_clone_prompt=p); wav = w[0]
elif ENGINE == 'voxcpm':
    from voxcpm import VoxCPM
    m = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False)
    wav = m.generate(text=f'({DESIGN}){TEXT}', cfg_value=2.0, inference_timesteps=10); sr = m.tts_model.sample_rate
elif ENGINE == 'ming':
    sys.path.insert(0, '/tmp/ming'); os.chdir('/tmp/ming')
    from ming_tts import MingTTS
    m = MingTTS('inclusionAI/Ming-3.0-tts-0.5b', device='cpu', text_normalization=False)
    wav = m.synthesize(task='FREEFORM', text=TEXT, instruction=DESIGN, use_zero_spk_emb=True, max_length=160); sr = m.sample_rate
wav = np.asarray(wav.detach().float().cpu() if torch.is_tensor(wav) else wav, dtype=np.float32).squeeze()
stem = os.path.join(OUT, f'{ENGINE}-{VOICE}-{TAKE}'); dur = len(wav) / sr
sf.write(stem + '.wav', wav / max(1.0, float(np.abs(wav).max()) / .97), sr, subtype='PCM_16')
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', stem + '.wav', '-af', 'loudnorm=I=-18:TP=-1.5:LRA=11', '-ar', '44100', '-b:a', '160k', stem + '.mp3'], check=True)
json.dump({'moteur': ENGINE, 'voix': VOICE, 'prise': TAKE, 'sr': sr, 'secondes': round(dur, 1), 'calcul': round(time.time() - t0)}, open(stem + '.json', 'w'))
print(f'::notice title={ENGINE}-{VOICE}-{TAKE}::{dur:.1f} s, calcul {time.time() - t0:.0f} s', flush=True)
