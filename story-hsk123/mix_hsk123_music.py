#!/usr/bin/env python3
"""Mix free background music into the HSK123 narration (Evan Zhao).

Music (all free, licences verified in the Chen Nan work):
- "Heartwarming" by Kevin MacLeod (incompetech.com, CC BY 4.0) — warm piano.
  Credit goes in a small line at the very bottom of the page, NOT in the
  story summary (Anh's rule).
- "Pop on a Sunny Morning Square" by Otomusu (free, commercial OK, edits OK,
  credit optional).
Segments follow the story themes (chapter starts from story-hsk123-subs.json):
  seg1 Quê nhà            0.00-112.30   Heartwarming, looped
  seg2 Trường học, bạn bè 112.30-299.52 Pop, looped
  seg3 Mùa đông, bị cảm   299.52-343.64 Heartwarming, trimmed
  seg4 Đá bóng/tiệc/mua sắm 343.64-510.96 Pop, trimmed
  seg5 Chủ nhật/David/thành phố/gọi về 510.96-702.87 (+12s tail) Heartwarming, looped
Music at volume 0.12, 1s fade in/out at segment boundaries, last segment
fades out over 8s. Narration-only backup is story-hsk123/narration.mp3.
Output overwrites HSK123-TongKet-Story__EvanZhao.mp3 (the page's mp3).
"""
import json, subprocess, sys
import numpy as np

BASE = '/home/hatch/workspace/hsk3-listening'
NARR = f'{BASE}/story-hsk123/narration.mp3'
OUT = f'{BASE}/HSK123-TongKet-Story__EvanZhao.mp3'
HEART = f'{BASE}/story-yu/music-seg2-free.mp3'   # Heartwarming, 72.02s
POP = f'{BASE}/story-yu/music-seg3-free.mp3'     # Pop on a Sunny Morning Square, 174.97s
SR = 44100
VOL = 0.12
TAIL = 12.0  # music tail after the narration ends


def fail(msg):
    print('FAIL:', msg, flush=True)
    sys.exit(1)


def load_pcm(path):
    p = subprocess.run(['/usr/bin/ffmpeg', '-nostdin', '-v', 'error', '-i', path,
                        '-vn', '-ac', '1', '-ar', str(SR), '-f', 's16le', 'pipe:1'],
                       check=True, stdout=subprocess.PIPE)
    return np.frombuffer(p.stdout, dtype='<i2').astype(np.float32) / 32768.0


def loop_to(track, seconds):
    """Repeat (and trim) a track to exactly `seconds`."""
    need = int(seconds * SR)
    if len(track) >= need:
        return track[:need]
    reps = (need + len(track) - 1) // len(track)
    return np.concatenate([track] * reps)[:need]


def fade(x, fade_in=1.0, fade_out=1.0):
    n = len(x)
    fi = int(fade_in * SR)
    fo = int(fade_out * SR)
    if fi > 0:
        x[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    if fo > 0:
        x[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    return x


subs = json.load(open(f'{BASE}/story-hsk123-subs.json', encoding='utf-8'))
total = subs['total']
print(f'narration total: {total}s', flush=True)

bounds = [0.0, 112.30, 299.52, 343.64, 510.96, total]
tracks = [HEART, POP, HEART, POP, HEART]
# seg durations (last segment extends TAIL beyond the narration)
seg_durs = []
for k in range(5):
    d = bounds[k + 1] - bounds[k]
    if k == 4:
        d += TAIL
    seg_durs.append(d)
print('segment durations:', [round(d, 1) for d in seg_durs], flush=True)

narr = load_pcm(NARR)
print(f'narration samples: {len(narr)} ({len(narr)/SR:.2f}s)', flush=True)
final_len = int((total + TAIL) * SR)
mix = np.zeros(final_len, dtype=np.float32)
mix[:len(narr)] += narr
for k in range(5):
    track = load_pcm(tracks[k])
    seg = loop_to(track, seg_durs[k])
    if k == 4:
        seg = fade(seg, fade_in=1.0, fade_out=8.0)
    else:
        seg = fade(seg, fade_in=1.0, fade_out=1.0)
    start = int(bounds[k] * SR)
    seg = seg * VOL
    mix[start:start + len(seg)] += seg
# normalise guard (narration dominates; music is quiet)
peak = np.max(np.abs(mix))
print(f'mix peak: {peak:.3f}', flush=True)
if peak > 0.99:
    mix = mix / peak * 0.99
    print('normalised to 0.99', flush=True)

p = subprocess.run(['/usr/bin/ffmpeg', '-y', '-nostdin', '-v', 'error', '-f', 'f32le',
                    '-ar', str(SR), '-ac', '1', '-i', 'pipe:0', '-c:a', 'libmp3lame',
                    '-b:a', '128k', OUT],
                   input=mix.astype(np.float32).tobytes(), stdout=subprocess.PIPE)
if p.returncode != 0:
    fail('ffmpeg mix failed: ' + p.stderr.decode()[:300])
import os
r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                    '-of', 'csv=p=0', OUT], capture_output=True, text=True)
print(f'final mp3: {OUT} ({os.path.getsize(OUT)} B, {r.stdout.strip()}s)', flush=True)
print('ALL DONE', flush=True)
