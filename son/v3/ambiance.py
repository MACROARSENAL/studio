"""Ambiance de concentration pour le terminal (Kévin, 29/12/2026, 22 h 34 : « une ambiance détendue de travail, qui passe inaperçue mais qui
relaxe réellement », « addictif aussi », « qualité professionnelle, le bon tempo, le bon volume »).
ACE-Step 1.5 avec son modèle de composition (celui qui écrit la structure avant le son). Usage : ambiance.py <style> <graine> <sortie>"""
import os, subprocess, sys, time
sys.path.insert(0, '/tmp/ace'); os.chdir('/tmp/ace')
import torch; torch.set_num_threads(4)
C = {
 'boucle': (72, 'D minor', 'Deep focus downtempo instrumental. Warm analog synth pads, mellow electric piano repeating a hypnotic four-chord loop, soft round sub bass, very soft kick and brushed shaker sitting low in the mix. Smooth, steady, understated, no lead melody, no drops, no surprises. Relaxed yet quietly addictive head-nodding groove. Silky polished high-end studio mix, wide stereo, gentle highs'),
 'organique': (76, 'G major', 'Organic downtempo for calm concentration. Muted nylon guitar pattern, soft marimba pulse, warm upright bass, light hand percussion, airy pads, subtle tape warmth. Steady hypnotic groove, discreet background music, no lead melody, no build-ups. Relaxing, warm, sophisticated, professional studio production'),
 'piano': (66, 'F major', 'Intimate felt piano ambient for deep work. Slow repeating soft piano motif, warm string pad, tape delay, faint room tone, gentle sub bass. Minimal, soothing, constant and weightless, no drums, no climax. Modern classical, beautiful natural recording, warm and clear high-end production'),
 'nocturne': (80, 'A minor', 'Late night lounge electronica for focused work. Silky deep chords, soft muted plucks, rolling warm bass, tight quiet drums with soft rimshot, smooth textures. Hypnotic steady loop, elegant, relaxed, subtle and addictive, no vocals, no lead, no drops. Premium modern production, balanced and smooth'),
}
st, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; os.makedirs(out, exist_ok=True); bpm, key, cap = C[st]; t0 = time.time()
from acestep.handler import AceStepHandler
from acestep.llm_inference import LLMHandler
from acestep.inference import GenerationParams, GenerationConfig, generate_music
h = AceStepHandler(); msg, ok = h.initialize_service(project_root='/tmp/ace', config_path='acestep-v15-turbo', device='cpu', offload_to_cpu=False); print(msg, ok, flush=True)
if not ok: raise SystemExit(msg)
l = LLMHandler(); msg, ok = l.initialize(checkpoint_dir='/tmp/ace/checkpoints', lm_model_path='acestep-5Hz-lm-1.7B', backend='pt', device='cpu', dtype=torch.bfloat16); print(msg, ok, round(time.time() - t0), flush=True)
if not ok: raise SystemExit(msg)
p = GenerationParams(task_type='text2music', thinking=True, use_cot_caption=False, use_cot_language=False, use_cot_metas=False, caption=cap, lyrics='[Instrumental]', instrumental=True, bpm=bpm, keyscale=key, timesignature='4', duration=int(os.environ.get('DUREE', '80')), inference_steps=8, shift=3.0, seed=seed)
r = generate_music(h, l, p, GenerationConfig(batch_size=1, audio_format='wav', use_random_seed=False, seeds=[seed]), save_dir='/tmp/o'); print(r.success, r.error, round(time.time() - t0), flush=True)
if not r.success: raise SystemExit(r.error)
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', r.audios[0]['path'], '-b:a', '320k', f'{out}/{st}-{seed}.mp3'], check=True); print(f'::notice title={st}-{seed}::{time.time() - t0:.0f} s')
