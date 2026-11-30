#!/usr/bin/env python3
"""Align the Evan Zhao narration (one continuous mp3) to the 178 sentences.

Whisper mis-hears homophones (林->凌, 她->他, 队->对, 想->响), so exact
character matching fails. Instead match on TONELESS pinyin: homophones share
the same toneless pinyin, so they align. Method: transcribe with
faster-whisper (word timestamps), expand words to per-character times, map
each character to its toneless pinyin (pypinyin), then greedily match each
sentence's pinyin sequence in order. A sentence's [start, end] = first
matched char start, last matched char end. Any sentence that cannot be
matched stops the run with exit 1.
Saves: story-hsk123-subs.json {sentences, subs, total, durs}.
Reuses /tmp/hsk123_words.json if present (transcription is slow).
"""
import json, re, subprocess, sys
import numpy as np

BASE = '/home/hatch/workspace/hsk3-listening'
MP3 = f'{BASE}/HSK123-TongKet-Story__EvanZhao.mp3'
SENTS_JSON = f'{BASE}/story-hsk123/story-hsk123-sents.json'
SUBS_JSON = f'{BASE}/story-hsk123-subs.json'
WORDS_JSON = '/tmp/hsk123_words.json'
PUNCT = set('，。？！；：、,.?!;:·…—-– ”“')


def norm(s):
    for arabic, cn in [('160', '一百六十'), ('100', '一百'), ('60', '六十'),
                       ('50', '五十'), ('35', '三十五'), ('39', '三十九'),
                       ('30', '三十'), ('20', '二十'), ('18', '十八'),
                       ('10', '十'), ('8', '八'), ('7', '七'), ('6', '六'),
                       ('5', '五'), ('3', '三'), ('2', '二'), ('1', '一')]:
        s = s.replace(arabic, cn)
    return ''.join(c for c in s if c not in PUNCT)


def fail(msg):
    print('FAIL:', msg, flush=True)
    sys.exit(1)


import os
if not os.path.exists(WORDS_JSON):
    TRANSCRIBE_PY = '''
import json, subprocess
import numpy as np
from faster_whisper import WhisperModel
model = WhisperModel('/home/hatch/workspace/models/whisper-base', device='cpu',
                     compute_type='int8', cpu_threads=2, num_workers=1, local_files_only=True)
src = '/home/hatch/workspace/hsk3-listening/HSK123-TongKet-Story__EvanZhao.mp3'
pcm = subprocess.run(['/usr/bin/ffmpeg', '-nostdin', '-v', 'error', '-i', src,
                      '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', 'pipe:1'],
                     check=True, stdout=subprocess.PIPE).stdout
audio = np.frombuffer(pcm, dtype='<i2').astype(np.float32) * (1.0 / 32768.0)
segs, _ = model.transcribe(audio, language='zh', beam_size=5, word_timestamps=True)
words = []
for seg in segs:
    for w in (seg.words or []):
        words.append({'w': w.word, 's': round(w.start, 2), 'e': round(w.end, 2)})
json.dump(words, open('/tmp/hsk123_words.json', 'w'), ensure_ascii=False)
print('words:', len(words))
'''
    open('/tmp/hsk123_transcribe.py', 'w').write(TRANSCRIBE_PY)
    r = subprocess.run(['/home/hatch/workspace/whisper-venv/bin/python', '/tmp/hsk123_transcribe.py'],
                       capture_output=True, text=True)
    print(r.stdout, flush=True)
    if r.returncode != 0:
        fail('transcribe failed:\n' + r.stderr[-800:])

from pypinyin import lazy_pinyin, Style

words = json.load(open(WORDS_JSON, encoding='utf-8'))
# Per-character timing + toneless pinyin. A word's time is split evenly
# across its characters; each char contributes one pinyin syllable.
units = []  # (pinyin, start, end)
for w in words:
    text = ''.join(c for c in w['w'] if c not in PUNCT)
    if not text:
        continue
    pys = lazy_pinyin(text, style=Style.NORMAL)
    if len(pys) != len(text):
        # pypinyin tokenised a digit/Latin run; skip this word's pinyin
        continue
    n = len(text)
    dur = (w['e'] - w['s']) / n
    for k, py in enumerate(pys):
        units.append((py, round(w['s'] + k * dur, 2), round(w['s'] + (k + 1) * dur, 2)))
print('pinyin units:', len(units), flush=True)

sentences = json.load(open(SENTS_JSON, encoding='utf-8'))['sentences']
N = len(sentences)
assert N == 178, N
norm_sents = [norm(s.lstrip('”')) for s in sentences]
sent_pys = []
for ns in norm_sents:
    pys = lazy_pinyin(ns, style=Style.NORMAL)
    # drop non-CJK (digits were normalised to Chinese numerals, so all CJK)
    pys = [p for p in pys if re.search(r'[a-z]', p)]
    sent_pys.append(pys)
print('expected pinyin units:', sum(len(p) for p in sent_pys), flush=True)

subs = []
ptr = 0
for i, pys in enumerate(sent_pys):
    if not pys:
        fail(f'sentence {i} empty after normalisation')
    # find first syllable at/after ptr (allow up to 40 units of drift)
    start = None
    for j in range(ptr, min(ptr + 40, len(units))):
        if units[j][0] == pys[0]:
            start = j
            break
    if start is None:
        fail(f'sentence {i} ({norm_sents[i][:20]}): first pinyin {pys[0]!r} not found near ptr {ptr}')
    pos = start
    misses = 0
    last = start
    for py in pys:
        found = False
        for k in range(pos, min(pos + 8, len(units))):
            if units[k][0] == py:
                pos = k + 1
                last = k
                found = True
                break
        if not found:
            misses += 1
            if misses > 3:
                fail(f'sentence {i} ({norm_sents[i][:20]}): too many misses at pinyin {py!r}')
    subs.append([units[start][1], units[last][2]])
    ptr = last + 1

print('matched all', N, 'sentences', flush=True)
print('first sub:', subs[0], 'last sub:', subs[-1], flush=True)
r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                    '-of', 'csv=p=0', MP3], capture_output=True, text=True)
total = float(r.stdout.strip())
durs = [round(e - s, 2) for s, e in subs]
json.dump({'sentences': sentences, 'subs': subs, 'total': round(total, 2), 'durs': durs},
          open(SUBS_JSON, 'w'), ensure_ascii=False)
print('subs saved, audio total:', round(total, 2), 'last end:', subs[-1][1], flush=True)
print('ALL DONE', flush=True)
