"""Contrôle d'une prise : mots entendus et silences, dans sa langue. Usage : victor3_qa.py <dossier>"""
import difflib, glob, json, re, sys, unicodedata
from faster_whisper import WhisperModel
def norm(s): return re.sub(r'[^a-z0-9 ]+', ' ', ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c))).split()
asr = WhisperModel('medium', device='cpu', compute_type='int8')
for w in glob.glob(sys.argv[1] + '/*.wav'):
    j = json.load(open(w[:-4] + '.json')); segs, _ = asr.transcribe(w, language=j['langue'], word_timestamps=True, beam_size=5)
    words = [x for s in segs for x in s.words]; heard = ''.join(x.word for x in words).strip()
    j.update(entendu=heard, justesse=round(difflib.SequenceMatcher(None, norm(j['texte']), norm(heard)).ratio(), 3), silences=[round(b.start - a.end, 2) for a, b in zip(words, words[1:]) if b.start - a.end > .25])
    json.dump(j, open(w[:-4] + '.json', 'w'), ensure_ascii=False, indent=1)
