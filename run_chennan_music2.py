#!/usr/bin/env python3
"""Rebuild the Chen Nan story audio with THEME music (5 segments) + a tail.

Replaces the single 361s music bed in HSK3-ChenNan-Story__Yu.mp3.
Narration (story-yu/narration.mp3, 360.88s, Yu voice) is unchanged.
Music: one flow, 5 music nodes (ElevenLabs Music v2.5, instrumental), each
starting at its theme's narration time:
  1. Quê nhà            ch 1      0.00-25.24    nostalgic acoustic guitar + flute
  2. Trường học, bạn bè ch 2-3    25.24-84.93   bright cheerful piano
  3. Cuộc sống thành phố ch 4-7   84.93-184.47  lively light city pop
  4. Mùa đông, ốm đau   ch 8-9    184.47-261.19 quiet gentle piano, a little melancholic
  5. Bóng đá, cuộc sống mới ch 10-13 261.19-360.88 exciting then hopeful
     + ~10s tail past the narration, fading out over the last 8s.
Mix: each segment at volume 0.12, 1s fade in/out at theme boundaries.
One run (one approval): generate all 5 -> download -> mix -> push -> live check.
Any failure stops with exit 1; nothing is pushed on failure.
"""
import json, math, os, subprocess, sys, time, urllib.request

BASE = '/home/hatch/workspace/hsk3-listening'
CLI = '/opt/hatch/bin/elevenlabs-connector-cli'
NARRATION_MP3 = f'{BASE}/story-yu/narration.mp3'
OUT_MP3 = f'{BASE}/HSK3-ChenNan-Story__Yu.mp3'

# theme segments: (label, first sentence idx, last sentence idx, prompt, extra tail s)
SEGMENTS = [
    ('Quê nhà', 0, 3,
     'Gentle nostalgic acoustic guitar and soft flute, warm and calm, slow tempo, '
     'peaceful rural hometown feeling, instrumental, no vocals, no drums', 0),
    ('Trường học, bạn bè', 4, 14,
     'Bright cheerful piano, youthful and hopeful, light and warm, university '
     'campus feeling, instrumental, no vocals, no drums', 0),
    ('Cuộc sống thành phố', 15, 36,
     'Lively light city pop, gentle upbeat rhythm, everyday city energy, warm and '
     'pleasant, instrumental, no vocals', 0),
    ('Mùa đông, ốm đau', 37, 52,
     'Quiet gentle piano, cold winter night, soft and a little melancholic, then '
     'warm and comforting, slow tempo, instrumental, no vocals', 0),
    ('Bóng đá, cuộc sống mới', 53, 72,
     'Energetic and uplifting, warm piano with soft strings, exciting then hopeful, '
     'a bright ending that fades gently, instrumental, no vocals, no drums', 11),
]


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


def poll_sessions(flow, sids, label, timeout=1500):
    deadline = time.time() + timeout
    gens = {}
    while True:
        done = True
        for start in range(0, len(sids), 20):
            batch = sids[start:start + 20]
            sc = cli('creative_get_flow_run_status',
                     {'context': label, 'flow_id': flow, 'session_ids': batch})
            if sc.get('has_failures'):
                fail(f'generation failures in {label} batch {start}: {sc}')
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


def ffprobe_dur(path):
    r = sh(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path])
    if r.returncode != 0:
        fail(f'ffprobe failed for {path}: {r.stderr[:200]}')
    return float(r.stdout.strip())


# ---- 0. segment times from the narration subs
d = json.load(open(f'{BASE}/story-yu-subs.json', encoding='utf-8'))
subs = d['subs']
total = d['total']
if not os.path.exists(NARRATION_MP3):
    fail('narration mp3 missing')
print('narration total:', total, flush=True)
segs = []
for label, first, last, prompt, tail in SEGMENTS:
    start = subs[first][0]
    end = subs[last][1] if last < 72 else total
    dur = end - start
    music_dur = min(600, int(math.ceil(dur)) + 1 + tail)
    segs.append({'label': label, 'start': start, 'end': end, 'dur': dur,
                 'music_dur': music_dur, 'prompt': prompt, 'tail': tail})
    print(f"seg '{label}': {start:.2f}-{end:.2f} ({dur:.1f}s) music {music_dur}s", flush=True)

# ---- 1. one flow, 5 music nodes
flow = cli('creative_create_flow', {'context': 'Theme music for HSK 3 Chen Nan story'})
music_flow = flow.get('flow_id')
if not music_flow:
    fail(f'create flow failed: {flow}')
node_ids = []
for i, sg in enumerate(segs):
    node = cli('creative_add_flow_node', {
        'context': f"Theme music {i+1}/5 for HSK 3 Chen Nan story: {sg['label']}",
        'flow_id': music_flow,
        'node_type': 'music',
        'model_id': 'eleven_music_v2_5',
        'prompt': sg['prompt'],
        'model_parameters': {'duration_seconds': float(sg['music_dur']),
                             'lyrics_type': 'instrumental',
                             'instrumental': True}})
    nid = (node.get('node_ids') or [node.get('node_id')])[0] if (node.get('node_ids') or node.get('node_id')) else None
    if not nid and node.get('created_nodes'):
        nid = node['created_nodes'][0].get('id')
    if not nid:
        fail(f"add music node {i+1} failed: {node}")
    node_ids.append(nid)
    print(f"node {i+1} '{sg['label']}': {nid}", flush=True)
json.dump({'flow_id': music_flow, 'node_ids': node_ids},
          open('/tmp/elevenlabs_chennan_music2.json', 'w'))

# ---- 2. price it, then run all 5 nodes
est = cli('creative_run_flow_nodes', {
    'context': 'Theme music for HSK 3 Chen Nan story',
    'flow_id': music_flow,
    'node_ids': node_ids,
    'generations_count': 1,
    'estimate_only': True})
print('music estimate (5 tracks):', json.dumps(est, ensure_ascii=False)[:500], flush=True)
run = cli('creative_run_flow_nodes', {
    'context': 'Theme music for HSK 3 Chen Nan story',
    'flow_id': music_flow,
    'node_ids': node_ids,
    'generations_count': 1})
sids = run.get('session_ids') or []
if len(sids) != 5:
    fail(f'run music nodes failed (want 5 sessions): {run}')
print('music sessions:', sids, flush=True)
gens = poll_sessions(music_flow, sids, 'Poll theme music')
for i, sg in enumerate(segs):
    g = gens.get(i)
    if not g or not g.get('content_url'):
        fail(f"music segment {i+1} '{sg['label']}' has no content_url: {g}")
    path = f'{BASE}/story-yu/music-seg{i+1}.mp3'
    req = urllib.request.Request(g['content_url'], headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=180) as resp, open(path, 'wb') as f:
        f.write(resp.read())
    sg['file'] = path
    sg['actual_dur'] = ffprobe_dur(path)
    print(f"seg {i+1} '{sg['label']}' downloaded {os.path.getsize(path)} B, duration {sg['actual_dur']:.2f}s", flush=True)

# ---- 3. mix: narration + 5 music segments (vol 0.12, 1s fades, last fades 8s)
inputs = ['-i', NARRATION_MP3] + [x for sg in segs for x in ('-i', sg['file'])]
fc_parts = ['[0:a]aresample=44100[n]']
for i, sg in enumerate(segs):
    idx = i + 1
    adur = sg['actual_dur']
    fade_out = 8.0 if i == len(segs) - 1 else 1.0
    fade_out_start = max(0.0, adur - fade_out)
    delay_ms = int(round(sg['start'] * 1000))
    fc_parts.append(
        f'[{idx}:a]aresample=44100,volume=0.12,afade=t=in:st=0:d=1,'
        f'afade=t=out:st={fade_out_start:.2f}:d={fade_out:.0f},'
        f'adelay={delay_ms}|{delay_ms}[m{idx}]')
mix_inputs = '[n]' + ''.join(f'[m{i+1}]' for i in range(len(segs)))
fc_parts.append(f'{mix_inputs}amix=inputs={len(segs)+1}:duration=longest:dropout_transition=0[a]')
fc = ';'.join(fc_parts)
p = subprocess.run(['/usr/bin/ffmpeg', '-y', '-nostdin', '-v', 'error'] + inputs +
                   ['-filter_complex', fc, '-map', '[a]', '-c:a', 'libmp3lame', '-b:a', '128k', OUT_MP3],
                   capture_output=True, text=True)
if p.returncode != 0:
    fail('ffmpeg mix failed: ' + p.stderr[-400:])
new_total = ffprobe_dur(OUT_MP3)
expected = segs[-1]['start'] + segs[-1]['actual_dur']
print(f'mixed total: {new_total:.2f}s (narration {total:.2f}s, expected ~{expected:.2f}s), mp3 bytes: {os.path.getsize(OUT_MP3)}', flush=True)
if new_total < total + 5:
    fail('mixed audio has no music tail (expected at least 5s past narration)')
if abs(new_total - expected) > 2.0:
    fail(f'mixed duration mismatch: {new_total:.2f} vs expected {expected:.2f}')

# ---- 4. commit + push (only the final mp3)
r = sh(['git', 'status', '--porcelain'], cwd=BASE)
modified = [l[3:] for l in r.stdout.splitlines() if l[:2] in (' M', 'M ', 'A ', 'AM')]
allowed = {'.gitignore', 'HSK3-ChenNan-Story__Yu.mp3'}
if not set(modified) <= allowed:
    fail(f'unexpected modified files: {modified}')
r = sh(['git', 'add', 'HSK3-ChenNan-Story__Yu.mp3'], cwd=BASE)
if r.returncode != 0:
    fail('git add failed: ' + r.stderr[-300:])
r = sh(['git', 'commit', '-q', '-m', 'Chen Nan story: theme music per story part + longer fading tail'], cwd=BASE)
if r.returncode != 0:
    fail('git commit failed: ' + r.stderr[-300:])
r = sh(['git', 'push', '-q'], cwd=BASE)
if r.returncode != 0:
    fail('git push failed: ' + r.stderr[-300:])
print('pushed:', sh(['git', 'log', '--oneline', '-1'], cwd=BASE).stdout.strip(), flush=True)

# ---- 5. verify live
def live_check():
    url = 'https://vinhhsk.io.vn/Listening/HSK3-ChenNan-Story__Yu.mp3'
    req = urllib.request.Request(url, method='HEAD')
    with urllib.request.urlopen(req, timeout=30) as resp:
        n = int(resp.headers.get('Content-Length', -1))
        st = resp.status
    want = os.path.getsize(OUT_MP3)
    print('mp3', st, n, 'local', want, flush=True)
    return st == 200 and n == want

time.sleep(60)
if not live_check():
    print('live not yet updated, waiting another 60s...', flush=True)
    time.sleep(60)
    if not live_check():
        fail('live site does not match local file after 2 min')
print('ALL DONE', flush=True)
