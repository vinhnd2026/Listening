#!/usr/bin/env python3
"""Stitch the missing 17-sentence clip into the main Evan Zhao narration and
align all 178 sentences.

Main audio (618.45s) covers sentences 0-109 then jumps to 127-177 (it is
missing 110-126). The clip (83.72s) covers sentences 110-126. Steps:
1. Align main audio (reuse /tmp/hsk123_words.json) for sentences 0-109 and
   127-177 -> T109_end (end of sent 109), T127_start (start of sent 127).
2. Transcribe the clip, align sentences 110-126 -> clip subs.
3. Stitch: main[0..T109_end] + clip + main[T127_start..end] -> final mp3
   (0.35s gap inserted at each join for a natural pause).
4. Merge subs with offsets and save story-hsk123-subs.json.
Pinyin matching (toneless, -ng->-n, drop 儿) tolerates Whisper homophone
errors; lookahead 3, max 5 misses per sentence.
"""
import json, re, subprocess, sys
import numpy as np

BASE = '/home/hatch/workspace/hsk3-listening'
MAIN = f'{BASE}/HSK123-TongKet-Story__EvanZhao.mp3'
CLIP = f'{BASE}/story-hsk123/missing-clip.mp3'
FINAL = f'{BASE}/HSK123-TongKet-Story__EvanZhao.mp3'
SENTS_JSON = f'{BASE}/story-hsk123/story-hsk123-sents.json'
SUBS_JSON = f'{BASE}/story-hsk123-subs.json'
GAP = 0.35
SR = 44100
PUNCT = set('，。？！；：、,.?!;:·…—-– ”“')


def norm_py(py):
    return py[:-1] if py.endswith('ng') else py


def norm(s):
    for arabic, cn in [('160', '一百六十'), ('100', '一百'), ('60', '六十'),
                       ('50', '五十'), ('35', '三十五'), ('39', '三十九'),
                       ('30', '三十'), ('20', '二十'), ('18', '十八'),
                       ('10', '十'), ('8', '八'), ('7', '七'), ('6', '六'),
                       ('5', '五'), ('3', '三'), ('2', '二'), ('1', '一')]:
        s = s.replace(arabic, cn)
    s = ''.join(c for c in s if c not in PUNCT)
    return s.replace('儿', '')


def fail(msg):
    print('FAIL:', msg, flush=True)
    sys.exit(1)


def build_units(words):
    from pypinyin import lazy_pinyin, Style
    units = []
    for w in words:
        text = ''.join(c for c in w['w'] if c not in PUNCT)
        if not text:
            continue
        pys = lazy_pinyin(text, style=Style.NORMAL)
        if len(pys) != len(text):
            continue
        n = len(text)
        dur = (w['e'] - w['s']) / n
        for k, py in enumerate(pys):
            units.append((norm_py(py), round(w['s'] + k * dur, 2), round(w['s'] + (k + 1) * dur, 2)))
    # T恤 (ti xu) heard as 踢舍 (ti she)
    out = []
    for idx, (py, s, e) in enumerate(units):
        if py == 'she' and idx > 0 and units[idx - 1][0] == 'ti':
            py = 'xu'
        out.append((py, s, e))
    return out


def match_sentences(units, sentences, idxs, start_ptr=0):
    """Greedy sequential pinyin match. idxs = sentence indices to match (in order).
    Returns (subs dict idx->[start,end], end_ptr)."""
    from pypinyin import lazy_pinyin, Style
    sent_pys = {}
    for i in idxs:
        ns = norm(sentences[i].lstrip('”'))
        sent_pys[i] = [norm_py(p) for p in lazy_pinyin(ns, style=Style.NORMAL)
                       if re.search(r'[a-z]', p)]
    subs = {}
    ptr = start_ptr
    for i in idxs:
        pys = sent_pys[i]
        if not pys:
            fail(f'sentence {i} empty')
        start = None
        for j in range(ptr, min(ptr + 60, len(units))):
            if units[j][0] == pys[0]:
                start = j
                break
        if start is None:
            fail(f'sentence {i} ({sentences[i][:30]}): first py {pys[0]!r} not found near {ptr}')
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
                    fail(f'sentence {i} ({sentences[i][:30]}): too many misses at {py!r}')
        subs[i] = [units[start][1], units[last][2]]
        ptr = last + 1
    return subs, ptr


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
    open('/tmp/stitch_transcribe.py', 'w').write(code)
    r = subprocess.run(['/home/hatch/workspace/whisper-venv/bin/python', '/tmp/stitch_transcribe.py'],
                       capture_output=True, text=True)
    print(r.stdout, flush=True)
    if r.returncode != 0:
        fail('transcribe failed:\n' + r.stderr[-800:])


def ffprobe_dur(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', path], capture_output=True, text=True)
    return float(r.stdout.strip())


def decode_pcm(path, start=None, end=None):
    cmd = ['/usr/bin/ffmpeg', '-nostdin', '-v', 'error']
    if start is not None:
        cmd += ['-ss', str(start)]
    cmd += ['-i', path]
    if end is not None:
        cmd += ['-t', str(end - (start or 0))]
    cmd += ['-vn', '-ac', '1', '-ar', str(SR), '-f', 's16le', 'pipe:1']
    p = subprocess.run(cmd, check=True, stdout=subprocess.PIPE)
    return np.frombuffer(p.stdout, dtype='<i2').astype(np.float32) / 32768.0


sentences = json.load(open(SENTS_JSON, encoding='utf-8'))['sentences']
assert len(sentences) == 178, len(sentences)

# 1. main audio units (reuse existing transcription)
main_words = json.load(open('/tmp/hsk123_words.json', encoding='utf-8'))
main_units = build_units(main_words)
print('main units:', len(main_units), flush=True)

# 2. match 0-109, then 127-177 in main audio
subs_0_109, ptr = match_sentences(main_units, sentences, list(range(0, 110)))
print('matched main 0-109', flush=True)
T109_end = subs_0_109[109][1]
subs_127_177, _ = match_sentences(main_units, sentences, list(range(127, 178)), start_ptr=ptr)
print('matched main 127-177', flush=True)
T127_start = subs_127_177[127][0]
print(f'T109_end={T109_end} T127_start={T127_start} gap_in_main={round(T127_start - T109_end, 2)}', flush=True)

# 3. transcribe clip, match 110-126
transcribe(CLIP, '/tmp/hsk123_clip_words.json')
clip_words = json.load(open('/tmp/hsk123_clip_words.json', encoding='utf-8'))
clip_units = build_units(clip_words)
print('clip units:', len(clip_units), flush=True)
subs_clip, _ = match_sentences(clip_units, sentences, list(range(110, 127)))
print('matched clip 110-126', flush=True)
clip_dur = ffprobe_dur(CLIP)
print(f'clip duration: {clip_dur}', flush=True)

# 4. stitch audio
main_dur = ffprobe_dur(MAIN)
part_a = decode_pcm(MAIN, 0, T109_end)
part_b = decode_pcm(CLIP)
part_c = decode_pcm(MAIN, T127_start, main_dur)
gap = np.zeros(int(SR * GAP), dtype=np.float32)
full = np.concatenate([part_a, gap, part_b, gap, part_c])
# save to a temp file first, then replace MAIN (the final file keeps the same name)
tmp_mp3 = f'{BASE}/story-hsk123/final-stitched.mp3'
p = subprocess.run(['/usr/bin/ffmpeg', '-y', '-nostdin', '-v', 'error', '-f', 'f32le',
                    '-ar', str(SR), '-ac', '1', '-i', 'pipe:0', '-c:a', 'libmp3lame',
                    '-b:a', '128k', tmp_mp3],
                   input=full.astype(np.float32).tobytes(), stdout=subprocess.PIPE)
if p.returncode != 0:
    fail('ffmpeg stitch failed: ' + p.stderr.decode()[:300])
final_dur = ffprobe_dur(tmp_mp3)
print(f'stitched duration: {final_dur}', flush=True)

# 5. merge subs with offsets
# part A length = T109_end ; clip starts at T109_end + GAP ; part C starts at T109_end + GAP + clip_dur + GAP
off_clip = T109_end + GAP
off_c = T109_end + GAP + clip_dur + GAP - T127_start
subs = []
for i in range(178):
    if i < 110:
        subs.append([round(subs_0_109[i][0], 2), round(subs_0_109[i][1], 2)])
    elif i < 127:
        subs.append([round(subs_clip[i][0] + off_clip, 2), round(subs_clip[i][1] + off_clip, 2)])
    else:
        subs.append([round(subs_127_177[i][0] + off_c, 2), round(subs_127_177[i][1] + off_c, 2)])
# sanity: subs must be increasing and within the final duration
for i in range(178):
    s, e = subs[i]
    assert 0 <= s < e <= final_dur + 0.5, (i, s, e, final_dur)
    if i > 0:
        assert s >= subs[i - 1][0], (i, s, subs[i - 1])
durs = [round(e - s, 2) for s, e in subs]
print('first sub:', subs[0], 'sent 109:', subs[109], 'sent 110:', subs[110],
      'sent 126:', subs[126], 'sent 127:', subs[127], 'last sub:', subs[-1], flush=True)
print('min dur:', min(durs), 'max dur:', max(durs), flush=True)
import os
os.replace(tmp_mp3, FINAL)
json.dump({'sentences': sentences, 'subs': subs, 'total': round(final_dur, 2), 'durs': durs},
          open(SUBS_JSON, 'w'), ensure_ascii=False)
print(f'final mp3: {FINAL} ({os.path.getsize(FINAL)} B, {round(final_dur, 2)}s)', flush=True)
print('ALL DONE', flush=True)
