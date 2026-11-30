#!/usr/bin/env python3
"""Generate the HSK 1-2-3 summary story audio with Yu voice (narration only).

Story: 178 sentences, 3493 chars, protagonist Lam Tieu Mai (Lin Xiaomei).
One run (one approval): generate all 179 sentences with ElevenLabs voice Yu
(fQj4gJSexpu8RDE2Ii5m, Taiwan Mandarin) -> poll -> download -> Whisper-verify
each sentence (0 mismatches) -> stitch with 0.35s gaps -> narration mp3 +
subs json. No background music (not requested for this story).
Saves: story-hsk123/NNN.mp3 (per sentence), story-hsk123/narration.mp3,
story-hsk123-subs.json (sentences, subs, total, durs).
Resumes: already-downloaded sentence mp3s are reused, not regenerated.
Any failure stops with exit 1; nothing is pushed (push happens in the page
build step, not here).
"""
import json, os, re, subprocess, sys, time, urllib.request
import numpy as np

BASE = '/home/hatch/workspace/hsk3-listening'
CLI = '/opt/hatch/bin/elevenlabs-connector-cli'
SENTS_JSON = f'{BASE}/story-hsk123/story-hsk123-sents.json'
TURNS_DIR = f'{BASE}/story-hsk123'
NARRATION_MP3 = f'{TURNS_DIR}/narration.mp3'
SUBS_JSON = f'{BASE}/story-hsk123-subs.json'
VOICE_ID = 'fQj4gJSexpu8RDE2Ii5m'  # Yu
MODEL_ID = 'eleven_v4'
GAP = 0.35
SR = 44100
FLOW_CONTEXT = 'HSK 1-2-3 summary story narration (Yu)'


def fail(msg):
    print('FAIL:', msg, flush=True)
    sys.exit(1)


def cli(tool, args):
    r = subprocess.run([CLI, tool, '--arguments-json', json.dumps(args, ensure_ascii=False)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        fail(f'{tool} CLI exit {r.returncode}: {r.stderr[:400]}')
    d = json.loads(r.stdout)
    if d.get('isError'):
        fail(f'{tool} error: {str(d)[:400]}')
    return d.get('structuredContent', {})


def sh(cmd, cwd=None):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)


def poll_sessions(flow, sids, label, timeout=1800):
    deadline = time.time() + timeout
    gens = {}
    while True:
        done = True
        for start in range(0, len(sids), 20):
            batch = sids[start:start + 20]
            sc = cli('creative_get_flow_run_status',
                     {'context': label, 'flow_id': flow, 'session_ids': batch})
            if sc.get('has_failures'):
                fail(f'generation failures in {label} batch {start}: {str(sc)[:500]}')
            if not sc.get('all_completed'):
                done = False
            for j, g in enumerate(sc.get('generations') or []):
                gens[start + j] = g
        if done:
            break
        if time.time() > deadline:
            fail(f'poll timed out for {label}')
        print(f'waiting ({label})...', flush=True)
        time.sleep(20)
    return gens


# ---- 0. sentences
d = json.load(open(SENTS_JSON, encoding='utf-8'))
sentences = d['sentences']
N = len(sentences)
print(f'{N} sentences', flush=True)
if N != 178:
    fail(f'expected 178 sentences, got {N}')

# ---- 1. generate missing sentences (one flow, sequential calls, reuse saved)
flow = cli('creative_create_flow', {'context': FLOW_CONTEXT})
flow_id = flow.get('flow_id')
if not flow_id:
    fail(f'create flow failed: {flow}')
print('flow:', flow_id, flush=True)
missing = [i for i in range(N) if not os.path.exists(f'{TURNS_DIR}/{i:03d}.mp3')]
print(f'{N - len(missing)} already downloaded, {len(missing)} to generate', flush=True)
for i in missing:
    gen = cli('creative_generate_speech', {
        'context': FLOW_CONTEXT,
        'flow_id': flow_id,
        'prompt': sentences[i],
        'model_id': MODEL_ID,
        'voice_id': VOICE_ID,
        'generations_count': 1})
    sids = gen.get('session_ids') or []
    if len(sids) != 1:
        fail(f'generate sentence {i} failed: {gen}')
    gens = poll_sessions(flow_id, sids, f'Poll sentence {i}')
    g = gens.get(0)
    if not g or not g.get('content_url'):
        fail(f'sentence {i} has no content_url: {g}')
    req = urllib.request.Request(g['content_url'], headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=180) as resp, open(f'{TURNS_DIR}/{i:03d}.mp3', 'wb') as f:
        f.write(resp.read())
    print(f'sent {i:03d} done ({os.path.getsize(f"{TURNS_DIR}/{i:03d}.mp3")} B)', flush=True)

# ---- 2. durations (0.5-15s sanity)
durs = []
for i in range(N):
    r = sh(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
            f'{TURNS_DIR}/{i:03d}.mp3'])
    if r.returncode != 0:
        fail(f'ffprobe failed for sentence {i}: {r.stderr[:200]}')
    dd = float(r.stdout.strip())
    if not (0.5 <= dd <= 15.0):
        fail(f'sentence {i} duration out of range: {dd}')
    durs.append(dd)
print('durations sum:', round(sum(durs), 2), flush=True)

# ---- 3. Whisper-verify all sentences
VERIFY_PY = '''
import json, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
d = json.load(open('/tmp/verify_hsk123.json', encoding='utf-8'))
sentences = d['sentences']
model = WhisperModel('/home/hatch/workspace/models/whisper-base', device='cpu',
                     compute_type='int8', cpu_threads=2, num_workers=1, local_files_only=True)
PUNCT = set('，。？！；：、,.?!;:·…—-– ')
def norm(s):
    for arabic, cn in [('160', '一百六十'), ('100', '一百'), ('60', '六十'),
                       ('50', '五十'), ('35', '三十五'), ('39', '三十九'),
                       ('30', '三十'), ('20', '二十'), ('18', '十八'),
                       ('10', '十'), ('8', '八'), ('7', '七'), ('6', '六'),
                       ('5', '五'), ('3', '三'), ('2', '二'), ('1', '一')]:
        s = s.replace(arabic, cn)
    return ''.join(c for c in s if c not in PUNCT)
bad = 0
for i, text in enumerate(sentences):
    src = f"/home/hatch/workspace/hsk3-listening/story-hsk123/{i:03d}.mp3"
    pcm = subprocess.run(['/usr/bin/ffmpeg', '-nostdin', '-v', 'error', '-i', src,
                          '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', 'pipe:1'],
                         check=True, stdout=subprocess.PIPE).stdout
    audio = np.frombuffer(pcm, dtype='<i2').astype(np.float32) * (1.0 / 32768.0)
    segs, _ = model.transcribe(audio, language='zh', beam_size=5)
    heard = ''.join(s.text for s in segs)
    exp, got = norm(text), norm(heard)
    common = sum(1 for c in exp if c in got)
    ok = common / max(len(exp), 1) >= 0.5
    if not ok:
        bad += 1
    print(f"sent {i:03d}: {common}/{len(exp)} {'OK' if ok else 'MISMATCH'} | {heard.strip()[:36]}", flush=True)
print('mismatches:', bad)
sys.exit(1 if bad else 0)
'''
json.dump({'sentences': sentences}, open('/tmp/verify_hsk123.json', 'w'), ensure_ascii=False)
open('/tmp/verify_hsk123.py', 'w').write(VERIFY_PY)
r = sh(['/home/hatch/workspace/whisper-venv/bin/python', '/tmp/verify_hsk123.py'])
print(r.stdout, flush=True)
if r.returncode != 0:
    fail('Whisper verification failed:\n' + r.stderr[-500:])

# ---- 4. stitch narration (0.35s gaps)
parts = []
for i in range(N):
    pcm = subprocess.run(['/usr/bin/ffmpeg', '-nostdin', '-v', 'error', '-i',
                          f'{TURNS_DIR}/{i:03d}.mp3',
                          '-vn', '-ac', '1', '-ar', str(SR), '-f', 's16le', 'pipe:1'],
                         check=True, stdout=subprocess.PIPE).stdout
    parts.append(np.frombuffer(pcm, dtype='<i2').astype(np.float32) / 32768.0)
    if i < N - 1:
        parts.append(np.zeros(int(SR * GAP), dtype=np.float32))
full = np.concatenate(parts)
subs = []
t = 0.0
for i, dd in enumerate(durs):
    subs.append([round(t, 2), round(t + dd, 2)])
    t += dd + GAP
total = t - GAP
p = subprocess.run(['/usr/bin/ffmpeg', '-y', '-nostdin', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1',
                    '-i', 'pipe:0', '-c:a', 'libmp3lame', '-b:a', '128k', NARRATION_MP3],
                   input=full.astype(np.float32).tobytes(), stdout=subprocess.PIPE)
if p.returncode != 0:
    fail('ffmpeg stitch failed: ' + p.stderr.decode()[:300])
r = sh(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', NARRATION_MP3])
if abs(float(r.stdout.strip()) - total) > 1.0:
    fail(f"narration duration mismatch: ffprobe {r.stdout.strip()} vs computed {total}")
json.dump({'sentences': sentences, 'subs': subs, 'total': round(total, 2), 'durs': durs},
          open(SUBS_JSON, 'w'), ensure_ascii=False)
print('narration total:', round(total, 2), 'mp3 bytes:', os.path.getsize(NARRATION_MP3), flush=True)
print('ALL DONE', flush=True)
