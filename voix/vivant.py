"""Lit le texte de la matinale avec une voix donnée (réelle, CC0). Usage : python voix/vivant.py <kyutai|voxcpm> <rang> <prise> <dons> <sortie>"""
import json, os, subprocess, sys, time
import numpy as np, soundfile as sf, torch
ENG, RANK, TAKE, DONS, OUT = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]; os.makedirs(OUT, exist_ok=True); torch.manual_seed(100 + TAKE); np.random.seed(100 + TAKE)
HERE = os.path.dirname(os.path.abspath(__file__)); rows = json.load(open(f'{DONS}/dons.json')); r = rows[RANK]; T = json.load(open(f'{HERE}/victor3-texte.json'))['fr']; t0 = time.time(); torch.set_num_threads(4)
T = [t.replace('trente et un décembre', '31 décembre') if ENG == 'x' else t for t in T]
if ENG == 'kyutai':
    from moshi.models.loaders import CheckpointInfo
    from moshi.models.tts import DEFAULT_DSM_TTS_REPO, TTSModel
    m = TTSModel.from_checkpoint_info(CheckpointInfo.from_hf_repo(DEFAULT_DSM_TTS_REPO), n_q=32, temp=0.6 if TAKE == 1 else 0.75, device='cpu')
    ent = m.prepare_script([' '.join(T)], padding_between=1); att = m.make_condition_attributes([m.get_voice_path(r['fichier'])], cfg_coef=2.0); res = m.generate([ent], [att]); pcm = []
    with m.mimi.streaming(1), torch.no_grad():
        for f in res.frames[m.delay_steps:]: pcm.append(np.clip(m.mimi.decode(f[:, 1:, :]).cpu().numpy()[0, 0], -1, 1))
    wav = np.concatenate(pcm); sr = m.mimi.sample_rate
    if res.end_steps and res.end_steps[0]: wav = wav[:int((res.end_steps[0] - m.delay_steps + 4) / 12.5 * sr)] if res.end_steps[0] > 100 else wav
else:
    from voxcpm import VoxCPM
    m = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False, optimize=False); sr = m.tts_model.sample_rate; ref = f'{DONS}/don-{RANK:02d}.wav'; parts = []
    for t in T:
        w = np.asarray(m.generate(text=t, prompt_wav_path=ref, prompt_text=r['texte'], reference_wav_path=ref, cfg_value=1.8, inference_timesteps=12), dtype=np.float32).squeeze(); parts += [w, np.zeros(int(.45 * sr), np.float32)]
    wav = np.concatenate(parts[:-1])
stem = f'{OUT}/{ENG}-{RANK:02d}-{TAKE}'; sf.write(stem + '.wav', wav, sr, subtype='PCM_16'); subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', stem + '.wav', '-af', 'loudnorm=I=-18:TP=-1.5:LRA=11', '-ar', '44100', '-b:a', '160k', stem + '.mp3'], check=True)
json.dump({'moteur': ENG, 'rang': RANK, 'don': r, 'langue': 'fr', 'texte': ' '.join(T), 'secondes': round(len(wav) / sr, 1), 'calcul': round(time.time() - t0)}, open(stem + '.json', 'w'), ensure_ascii=False); print(f'::notice title={stem}::{len(wav)/sr:.1f} s, calcul {time.time()-t0:.0f} s')
