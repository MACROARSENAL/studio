"""Contrôle d'une prise : mots entendus, silences. Usage : victor2_qa.py <dossier>"""
import difflib, glob, json, os, re, sys, unicodedata
from faster_whisper import WhisperModel
HERE = os.path.dirname(os.path.abspath(__file__)); TEXT = json.load(open(os.path.join(HERE, 'victor2-texte.json'), encoding='utf-8'))['fr']
def norm(s):
    s = ''.join(c for c in unicodedata.normalize('NFKD', s.lower().replace('’', "'")) if not unicodedata.combining(c))
    for a, b in (('2015', 'deux mille quinze'), ('15', 'quinze'), ('30%', 'trente pour cent'), ('30 %', 'trente pour cent'), ('30', 'trente'), ('il y avait', 'y avait'), ("n'avait", 'avait')): s = s.replace(a, b)
    return re.sub(r"[^a-z' ]+", ' ', s).replace("'", ' ').split()
asr = WhisperModel('medium', device='cpu', compute_type='int8')
for w in glob.glob(sys.argv[1] + '/*.wav'):
    segs, _ = asr.transcribe(w, language='fr', word_timestamps=True, beam_size=5)
    words = [x for s in segs for x in s.words]; heard = ''.join(x.word for x in words).strip()
    gaps = [round(b.start - a.end, 2) for a, b in zip(words, words[1:]) if b.start - a.end > .25]
    j = json.load(open(w[:-4] + '.json')); j.update(entendu=heard, justesse=round(difflib.SequenceMatcher(None, norm(TEXT), norm(heard)).ratio(), 3), silences=gaps)
    json.dump(j, open(w[:-4] + '.json', 'w'), ensure_ascii=False, indent=1); print(f"::notice title=QA {os.path.basename(w)}::justesse {j['justesse']}", flush=True)
