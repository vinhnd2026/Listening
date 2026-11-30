#!/usr/bin/env python3
"""Finish the Chen Nan theme music with FREE tracks for the 2 missing segments.

Segments 1, 4, 5 are already saved from ElevenLabs (music-seg1/4/5.mp3).
Segments 2 and 3 use free music (no ElevenLabs credits):
  seg 2 "Trường học, bạn bè" (61s): "Heartwarming" — Kevin MacLeod,
        incompetech.com, CC BY 4.0 (attribution credited on the page),
        piano warm and bright, 72s -> trimmed to 61s.
  seg 3 "Cuộc sống thành phố" (101s): "Pop on a Sunny Morning Square" —
        Otomusu, free / commercial use OK / edits OK / credit optional,
        bright light-footed pop, 175s -> trimmed to 101s.
Mix: narration (360.88s) + 5 segments at volume 0.12, 1s fade in/out at theme
boundaries, last segment fades out over 8s with a ~10s tail past the narration.
Outputs HSK3-ChenNan-Story__Yu.mp3 (does NOT push; the page rebuild pushes).
"""
import json, math, os, subprocess, sys

BASE = '/home/hatch/workspace/hsk3-listening'
NARRATION_MP3 = f'{BASE}/story-yu/narration.mp3'
OUT_MP3 = f'{BASE}/HSK3-ChenNan-Story__Yu.mp3'
FREE = {
    2: ('https://incompetech.com/music/royalty-free/mp3-royaltyfree/Heartwarming.mp3',
        'music-seg2-free.mp3'),
    3: ('https://otomusu.com/audio/%E6%99%B4%E3%82%8C%E3%81%9F%E6%9C%9D%E3%81%AE%E3%83%9D%E3%83%83%E3%83%97%E3%83%BB%E3%82%B9%E3%82%AF%E3%82%A8%E3%82%A2.mp3',
        'music-seg3-free.mp3'),
}


def fail(msg):
    print('FAIL:', msg, flush=True)
    sys.exit(1)


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def ffprobe_dur(path):
    r = sh(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path])
    if r.returncode != 0:
        fail(f'ffprobe failed for {path}: {r.stderr[:200]}')
    return float(r.stdout.strip())


d = json.load(open(f'{BASE}/story-yu-subs.json', encoding='utf-8'))
subs, total = d['subs'], d['total']
segs = [
    {'label': 'Quê nhà', 'start': subs[0][0], 'end': subs[3][1],
     'file': f'{BASE}/story-yu/music-seg1.mp3', 'tail': 0},
    {'label': 'Trường học, bạn bè', 'start': subs[4][0], 'end': subs[14][1],
     'file': f'{BASE}/story-yu/music-seg2.mp3', 'tail': 0, 'free': 2},
    {'label': 'Cuộc sống thành phố', 'start': subs[15][0], 'end': subs[36][1],
     'file': f'{BASE}/story-yu/music-seg3.mp3', 'tail': 0, 'free': 3},
    {'label': 'Mùa đông, ốm đau', 'start': subs[37][0], 'end': subs[52][1],
     'file': f'{BASE}/story-yu/music-seg4.mp3', 'tail': 0},
    {'label': 'Bóng đá, cuộc sống mới', 'start': subs[53][0], 'end': total,
     'file': f'{BASE}/story-yu/music-seg5.mp3', 'tail': 11},
]
for sg in segs:
    sg['dur'] = sg['end'] - sg['start']
    sg['music_dur'] = min(600, int(math.ceil(sg['dur'])) + 1 + sg['tail'])
    print(f"seg '{sg['label']}': {sg['start']:.2f}-{sg['end']:.2f} ({sg['dur']:.1f}s) music {sg['music_dur']}s", flush=True)

# 1. download + trim the free tracks
for sg in segs:
    if 'free' not in sg:
        if not os.path.exists(sg['file']):
            fail(f"missing ElevenLabs segment: {sg['file']}")
        sg['actual_dur'] = ffprobe_dur(sg['file'])
        print(f"seg '{sg['label']}' (ElevenLabs) {sg['actual_dur']:.2f}s", flush=True)
        continue
    url, raw = FREE[sg['free']]
    raw_path = f"{BASE}/story-yu/{raw}"
    r = sh(['curl', '-sL', '-o', raw_path, url])
    if r.returncode != 0 or not os.path.exists(raw_path):
        fail(f"download failed for seg '{sg['label']}': {r.stderr[:200]}")
    raw_dur = ffprobe_dur(raw_path)
    print(f"seg '{sg['label']}' free track downloaded {os.path.getsize(raw_path)} B, {raw_dur:.2f}s", flush=True)
    if raw_dur < sg['music_dur']:
        fail(f"free track too short for seg '{sg['label']}': {raw_dur:.2f}s < {sg['music_dur']}s")
    r = sh(['/usr/bin/ffmpeg', '-y', '-nostdin', '-v', 'error', '-i', raw_path,
            '-t', str(sg['music_dur']), '-c:a', 'libmp3lame', '-b:a', '128k', sg['file']])
    if r.returncode != 0:
        fail(f"trim failed for seg '{sg['label']}': {r.stderr[-300:]}")
    sg['actual_dur'] = ffprobe_dur(sg['file'])
    print(f"seg '{sg['label']}' trimmed to {sg['actual_dur']:.2f}s", flush=True)

# 2. mix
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
print('MIX DONE', flush=True)
