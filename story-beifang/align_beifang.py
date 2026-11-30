#!/usr/bin/env python3
"""Align the 5 Beifang chapter mp3s to their sentences and stitch into one
audio file.

Assumes file N.mp3 = chapter N (validated by the alignment itself: if the
mapping were wrong, the chapter's sentences would not be found in order).
Each mp3 is transcribed with Whisper (faster-whisper base, word timestamps);
sentences are matched sequentially on toneless pinyin (-ng->-n, drop 儿),
which tolerates Whisper homophone errors. Stitch: chapters joined with
0.35s gaps. Output: Beifang-TuQuy__<voice>.mp3 (narration only, no music
yet) + story-beifang-subs.json {sentences, subs, total, durs}.
"""
import json, re, subprocess, sys
import numpy as np

BASE = '/home/hatch/workspace/hsk3-listening'
DIR = f'{BASE}/story-beifang'
SENTS_JSON = f'{DIR}/story-beifang-sents.json'
SUBS_JSON = f'{DIR}/story-beifang-subs.json'
OUT = f'{BASE}/Beifang-TuQuy-Nghe.mp3'
GAP = 0.35
SR = 44100
PUNCT = set('，。？！；：、,.?!;:·…—-– ”“')


def norm_py(py):
    return py[:-1] if py.endswith('ng') else py


def norm(s):
    s = to_cn(s)
    s = ''.join(c for c in s if c not in PUNCT)
    return s.replace('儿', '')


def fail(msg):
    print('FAIL:', msg, flush=True)
    sys.exit(1)


DIGITS = [('160', '一百六十'), ('100', '一百'), ('60', '六十'),
          ('50', '五十'), ('35', '三十五'), ('39', '三十九'),
          ('30', '三十'), ('28', '二十八'), ('20', '二十'),
          ('18', '十八'), ('12', '十二'), ('10', '十'),
          ('8', '八'), ('7', '七'), ('6', '六'), ('5', '五'),
          ('3', '三'), ('2', '二'), ('1', '一')]


def to_cn(s):
    for arabic, cn in DIGITS:
        s = s.replace(arabic, cn)
    return s


def build_units(words):
    from pypinyin import lazy_pinyin, Style
    units = []
    for w in words:
        # Whisper writes dates/numbers as Arabic digits ("10月12号");
        # turn them into Chinese numerals first so lazy_pinyin yields
        # the right pinyin units (shi, yue, shi, er, hao, ...) instead
        # of skipping the word.
        text = to_cn(''.join(c for c in w['w'] if c not in PUNCT))
        if not text:
            continue
        pys = lazy_pinyin(text, style=Style.NORMAL)
        if len(pys) != len(text):
            continue
        n = len(text)
        dur = (w['e'] - w['s']) / n
        for k, py in enumerate(pys):
            units.append((norm_py(py), round(w['s'] + k * dur, 2), round(w['s'] + (k + 1) * dur, 2)))
    out = []
    for idx, (py, s, e) in enumerate(units):
        if py == 'she' and idx > 0 and units[idx - 1][0] == 'ti':
            py = 'xu'
        out.append((py, s, e))
    return out


INITIALS = ('zh', 'ch', 'sh', 'b', 'p', 'm', 'f', 'd', 't', 'n', 'l',
            'g', 'k', 'h', 'j', 'q', 'x', 'r', 'z', 'c', 's', 'y', 'w')

# finals grouped by their main vowel (nucleus) — Whisper often swaps
# finals that share a nucleus (大 dà heard as 戴 dài, 半 bàn as 但 dàn).
NUCLEUS = {}
for _grp in (('a', 'ai', 'ao', 'an', 'ang', 'ia', 'iao', 'ian', 'iang',
              'ua', 'uai', 'uan', 'uang'),
             ('o', 'ou', 'ong', 'uo', 'io'),
             ('e', 'ei', 'en', 'eng', 'er', 'ie', 'ue', 've'),
             ('i', 'in', 'ing'),
             ('u', 'ui', 'un', 'ueng', 'iu'),
             ('v', 'vn')):
    for _f in _grp:
        NUCLEUS[_f] = _grp[0]


def final_of(py):
    for ini in INITIALS:
        if py.startswith(ini):
            return py[len(ini):]
    return py


def close_py(a, b):
    # same main vowel (nucleus), different initial and/or final shape —
    # the classic Whisper confusion (大 dà heard as 戴 dài, 半 bàn as
    # 但 dàn, 洗 xǐ as 是 shì). Only used to find a sentence's anchor;
    # the rest of the match still has to line up.
    if a == b:
        return False
    fa, fb = final_of(a), final_of(b)
    return (fa in NUCLEUS and fb in NUCLEUS
            and NUCLEUS[fa] == NUCLEUS[fb])


def try_match(units, pys, start):
    """Match pys in order from units[start:]; returns (misses, last_idx)."""
    pos = start
    misses = 0
    last = start
    for py in pys:
        found = False
        for k in range(pos, min(pos + 3, len(units))):
            if units[k][0] == py:
                pos = k + 1
                last = k
                found = True
                break
        if not found:
            misses += 1
            if misses > 5:
                return misses, last
    return misses, last


def match_sentences(units, sentences, idxs, start_ptr=0):
    from pypinyin import lazy_pinyin, Style
    sent_pys = {}
    for i in idxs:
        ns = norm(sentences[i].lstrip('”').lstrip('“'))
        sent_pys[i] = [norm_py(p) for p in lazy_pinyin(ns, style=Style.NORMAL)
                       if re.search(r'[a-z]', p)]
    subs = {}
    ptr = start_ptr
    for i in idxs:
        pys = sent_pys[i]
        if not pys:
            fail(f'sentence {i} empty')
        first = pys[0]
        # candidate anchors: exact matches first, then same-final (fuzzy)
        exact = [j for j in range(ptr, min(ptr + 60, len(units)))
                 if units[j][0] == first]
        fuzzy = [j for j in range(ptr, min(ptr + 60, len(units)))
                 if close_py(units[j][0], first)]
        best = None
        for cand in exact + fuzzy:
            misses, last = try_match(units, pys, cand)
            if best is None or misses < best[0]:
                best = (misses, last, cand)
            if misses == 0:
                break
        if best is None or best[0] > 5:
            fail(f'sentence {i} ({sentences[i][:30]}): no anchor with <=5 misses '
                 f'(best {best[0] if best else None})')
        misses, last, start = best
        subs[i] = [units[start][1], units[last][2]]
        ptr = last + 1
    return subs


def transcribe(mp3, out_json):
    code = f'''
import json, subprocess
import numpy as np
from faster_whisper import WhisperModel
model = WhisperModel('/home/hatch/workspace/models/whisper-base', device='cpu',
                     compute_type='int8', cpu_threads=2, num_workers=1, local_files_only=True)
pcm = subprocess.run(['/usr/bin/ffmpeg', '-nostdin', '-v', 'error', '-i', '{mp3}',
                      '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', 'pipe:1'],
                     check=True, stdout=subprocess.PIPE).stdout
audio = np.frombuffer(pcm, dtype='<i2').astype(np.float32) * (1.0 / 32768.0)
segs, _ = model.transcribe(audio, language='zh', beam_size=5, word_timestamps=True)
words = []
for seg in segs:
    for w in (seg.words or []):
        words.append({{'w': w.word, 's': round(w.start, 2), 'e': round(w.end, 2)}})
json.dump(words, open('{out_json}', 'w'), ensure_ascii=False)
print('words:', len(words))
'''
    open('/tmp/beifang_transcribe.py', 'w').write(code)
    r = subprocess.run(['/home/hatch/workspace/whisper-venv/bin/python', '/tmp/beifang_transcribe.py'],
                       capture_output=True, text=True)
    print(r.stdout, flush=True)
    if r.returncode != 0:
        fail('transcribe failed:\n' + r.stderr[-800:])


def ffprobe_dur(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', path], capture_output=True, text=True)
    return float(r.stdout.strip())


def decode_pcm(path):
    p = subprocess.run(['/usr/bin/ffmpeg', '-nostdin', '-v', 'error', '-i', path,
                        '-vn', '-ac', '1', '-ar', str(SR), '-f', 's16le', 'pipe:1'],
                       check=True, stdout=subprocess.PIPE)
    return np.frombuffer(p.stdout, dtype='<i2').astype(np.float32) / 32768.0


d = json.load(open(SENTS_JSON, encoding='utf-8'))
sentences = d['sentences']
chapter_first = d['chapter_first']
assert len(sentences) == 120, len(sentences)

all_subs = {}
parts = []
offset = 0.0
for ch in range(5):
    mp3 = f'{DIR}/{ch + 1}.mp3'
    dur = ffprobe_dur(mp3)
    print(f'--- Ch{ch + 1}: {mp3} ({dur:.2f}s) ---', flush=True)
    words_path = f'/tmp/beifang_ch{ch + 1}_words.json'
    import os
    if os.path.exists(words_path):
        print(f'  reusing {words_path}', flush=True)
    else:
        transcribe(mp3, words_path)
    words = json.load(open(words_path, encoding='utf-8'))
    units = build_units(words)
    print(f'  units: {len(units)}', flush=True)
    start_i = chapter_first[ch]
    end_i = chapter_first[ch + 1] if ch < 4 else 120
    subs = match_sentences(units, sentences, list(range(start_i, end_i)))
    print(f'  matched sentences {start_i}-{end_i - 1} ({len(subs)})', flush=True)
    for i, (s, e) in subs.items():
        all_subs[i] = [round(s + offset, 2), round(e + offset, 2)]
    parts.append(decode_pcm(mp3))
    offset += dur + GAP

# stitch with 0.35s gaps between chapters
gap = np.zeros(int(SR * GAP), dtype=np.float32)
full = parts[0]
for part in parts[1:]:
    full = np.concatenate([full, gap, part])
tmp_mp3 = f'{DIR}/final-stitched.mp3'
p = subprocess.run(['/usr/bin/ffmpeg', '-y', '-nostdin', '-v', 'error', '-f', 'f32le',
                    '-ar', str(SR), '-ac', '1', '-i', 'pipe:0', '-c:a', 'libmp3lame',
                    '-b:a', '128k', tmp_mp3],
                   input=full.astype(np.float32).tobytes(), stdout=subprocess.PIPE)
if p.returncode != 0:
    fail('ffmpeg stitch failed: ' + p.stderr.decode()[:300])
final_dur = ffprobe_dur(tmp_mp3)
subs = [all_subs[i] for i in range(120)]
durs = [round(e - s, 2) for s, e in subs]
for i in range(120):
    s, e = subs[i]
    assert 0 <= s < e <= final_dur + 0.5, (i, s, e, final_dur)
    if i > 0:
        assert s >= subs[i - 1][0], (i, s, subs[i - 1])
print(f'first sub: {subs[0]}, last sub: {subs[-1]}', flush=True)
print(f'min dur: {min(durs)}s, max dur: {max(durs)}s', flush=True)
import os
os.replace(tmp_mp3, OUT)
json.dump({'sentences': sentences, 'subs': subs, 'total': round(final_dur, 2),
           'durs': durs, 'chapters': d['chapters'], 'chapter_first': chapter_first},
          open(SUBS_JSON, 'w'), ensure_ascii=False)
print(f'final mp3: {OUT} ({os.path.getsize(OUT)} B, {round(final_dur, 2)}s)', flush=True)
print('ALL DONE', flush=True)
