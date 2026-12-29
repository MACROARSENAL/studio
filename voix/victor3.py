"""Victor Castel, suite du casting (Kévin, 29/12/2026, 20 h 33 : la voix C, « de toutes, je préfère la C »).
Usage : python voix/victor3.py <mode> <cle> <prise> <dossier>.
suite  : la voix C lit un autre texte (Qwen3-TTS, référence recit ou lecon), paragraphe par paragraphe.
fin    : la même voix, son en 48 kHz (VoxCPM2).
native : une voix anglaise ou espagnole d'origine, décrite, jamais copiée du français."""
import json, os, random, subprocess, sys, time
import numpy as np, soundfile as sf, torch
MODE, KEY, TAKE, OUT = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(OUT, exist_ok=True)
T = json.load(open(os.path.join(HERE, 'victor3-texte.json'), encoding='utf-8')); REF = os.path.join(HERE, 'victor3-refs')
torch.set_num_threads(os.cpu_count() or 4); seed = 7000 + TAKE * 37; torch.manual_seed(seed); random.seed(seed); np.random.seed(seed); t0 = time.time()
def join(parts, sr, pause=.62):
    out = []
    for w in parts:
        w = np.asarray(w.detach().float().cpu() if torch.is_tensor(w) else w, dtype=np.float32).squeeze()
        loud = np.where(np.abs(w) > .012 * max(1e-6, float(np.abs(w).max())))[0]; w = w[max(0, loud[0] - int(.06 * sr)):loud[-1] + int(.16 * sr)].copy()
        f = int(.03 * sr); w[:f] *= np.linspace(0, 1, f); w[-f:] *= np.linspace(1, 0, f); out += [w, np.zeros(int(pause * sr), np.float32)]
    return np.concatenate(out[:-1])
lang = 'fr' if MODE != 'native' else KEY; paras = T['tag' if MODE == 'annonce' else lang]
if MODE == 'suite':
    from qwen_tts import Qwen3TTSModel
    m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.float32, attn_implementation='sdpa')
    p = m.create_voice_clone_prompt(ref_audio=os.path.join(REF, KEY + '.wav'), ref_text=T['refs'][KEY]); parts = []
    for t in paras: w, sr = m.generate_voice_clone(text=t, language='French', voice_clone_prompt=p); parts.append(w[0])
    wav = join(parts, sr)
elif MODE in ('fin', 'annonce'):
    from voxcpm import VoxCPM
    m = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False); sr = m.tts_model.sample_rate
    wav = join([m.generate(text=t, prompt_wav_path=os.path.join(REF, KEY + '.wav'), prompt_text=T['refs'][KEY], reference_wav_path=os.path.join(REF, KEY + '.wav'), cfg_value=2.0, inference_timesteps=16) for t in paras], sr, 1.0 if MODE == 'annonce' else .62)
else:
    from qwen_tts import Qwen3TTSModel
    m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map='cpu', dtype=torch.float32, attn_implementation='sdpa')
    w, sr = m.generate_voice_design(text=' '.join(paras), language={'en': 'English', 'es': 'Spanish'}[lang], instruct=T['design'][lang]); wav = np.asarray(w[0], dtype=np.float32).squeeze()
stem = os.path.join(OUT, f'{MODE}-{KEY}-{TAKE}'); dur = len(wav) / sr
sf.write(stem + '.wav', wav / max(1.0, float(np.abs(wav).max()) / .97), sr, subtype='PCM_16')
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', stem + '.wav', '-af', 'loudnorm=I=-18:TP=-1.5:LRA=11', '-ar', '44100', '-b:a', '160k', stem + '.mp3'], check=True)
json.dump({'mode': MODE, 'cle': KEY, 'prise': TAKE, 'langue': lang, 'texte': ' '.join(paras), 'sr': sr, 'secondes': round(dur, 1), 'calcul': round(time.time() - t0)}, open(stem + '.json', 'w'), ensure_ascii=False)
