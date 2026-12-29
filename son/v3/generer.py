"""Musiques originales de la radio, par ACE-Step 1.5 (modèle libre, licence MIT, usage commercial permis). Usage : generer.py <style> <graine> <sortie>"""
import glob, json, os, shutil, subprocess, sys, time
sys.path.insert(0, '/tmp/ace'); os.chdir('/tmp/ace')
import torch; torch.set_num_threads(4)
S = {
 'info': (112, 'D minor', 'Prestigious modern business news broadcast opening theme, punchy orchestral hits, driving staccato strings, huge cinematic drums, bold brass melody, confident, powerful, polished professional studio production, instrumental'),
 'trailer': (100, 'C minor', 'Aggressive dark hybrid trailer music, massive percussion hits, gritty distorted bass, metallic impacts, tension risers, epic, hard-hitting, modern cinematic sound design, professional mix, instrumental'),
 'plateau': (112, 'Bb major', 'Late-night TV show house band, tight funk groove, big live horn section stabs, slap bass, crisp live drums, wah guitar, energetic, joyful, professional live recording, instrumental'),
 'rap': (88, 'G minor', 'Confident luxury hip-hop instrumental, hard-hitting drums, deep 808 bass, bold sampled brass stabs, dark piano, swagger, modern punchy production, instrumental'),
 'house': (122, 'F minor', 'Sleek elegant deep house, punchy kick, rolling bassline, sophisticated piano chords, stylish, premium fashion brand sound, crisp modern production, instrumental'),
 'sport': (126, 'E minor', 'Stadium sports broadcast anthem, powerful electric guitars, massive drums, synth brass, triumphant, adrenaline, championship opening theme, professional broadcast production, instrumental'),
 'soul': (96, 'F major', 'Warm morning radio groove, neo-soul, live drums with crisp snare, round electric bass, Rhodes piano, tasteful guitar licks, muted trumpet, feel-good, intimate, high-end studio recording, instrumental'),
 'zen-nuit': (68, 'D major', 'Calm deep ambient music for focus, warm slow evolving synth pads, soft felt piano notes, gentle sub bass, spacious reverb, no drums, elegant, peaceful, premium late night atmosphere, high-end studio production, instrumental'),
 'zen-lofi': (74, 'F major', 'Soft minimal lo-fi chillhop for concentration, mellow Rhodes piano, round quiet bass, very light brushed drums, warm vinyl texture, relaxed, discreet background music, polished studio mix, instrumental'),
 'zen-eau': (60, 'A major', 'Zen meditation ambient, slow kalimba and soft harp, airy flute far away, warm drone, delicate bells, natural and serene, very slow, spacious, no drums, clean high quality recording, instrumental'),
 'zen-pulse': (90, 'E minor', 'Minimal elegant downtempo electronic for deep work, soft muted pulse, warm analog synth arpeggio, subtle bass, smooth textures, hypnotic, calm and focused, sophisticated, clean modern production, instrumental'),
 'western': (104, 'A minor', 'Bold modern spaghetti western theme, twangy baritone guitar, whip cracks, thunderous toms, tubular bells, cinematic tension, catchy whistled melody, stylish and unique, professional mix, instrumental'),
}
st, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; os.makedirs(out, exist_ok=True); bpm, key, cap = S[st]; t0 = time.time()
from acestep.handler import AceStepHandler
from acestep.llm_inference import LLMHandler
from acestep.inference import GenerationParams, GenerationConfig, generate_music
h = AceStepHandler(); msg, ok = h.initialize_service(project_root='/tmp/ace', config_path='acestep-v15-turbo', device='cpu', offload_to_cpu=False); print(msg, ok, round(time.time() - t0), flush=True)
if not ok: raise SystemExit(msg)
for sd in range(seed, seed + int(os.environ.get('PRISES', '2'))):
    p = GenerationParams(task_type='text2music', thinking=False, caption=cap, lyrics='[Instrumental]', instrumental=True, bpm=bpm, keyscale=key, timesignature='4', duration=int(os.environ.get('DUREE', '30')), inference_steps=8, seed=sd)
    r = generate_music(h, LLMHandler(), p, GenerationConfig(batch_size=1, audio_format='wav', use_random_seed=False, seeds=[sd]), save_dir=f'/tmp/o{sd}'); print(r.success, r.error, round(time.time() - t0), flush=True)
    if not r.success: raise SystemExit(r.error)
    f = r.audios[0]['path']; subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f, '-b:a', '256k', f'{out}/{st}-{sd}.mp3'], check=True); print(f'::notice title={st}-{sd}::{time.time() - t0:.0f} s', flush=True)
