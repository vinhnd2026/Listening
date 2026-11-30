#!/usr/bin/env python3
"""Re-mix the HSK123 story audio (HSK123-TongKet-Story__EvanZhao.mp3) per Anh's
feedback 2026-11-29 22:46: the background music is a bit too loud, like the
Chen Nan story. Same fix as the Chen Nan re-mix:
- Narration gain 1.3x (peak-normalised to 0.99).
- Music reduced 0.12 -> 0.06 in ALL 5 theme segments.
Narration-only backup is story-hsk123/narration.mp3 (702.87s). Output
overwrites HSK123-TongKet-Story__EvanZhao.mp3 (the page's mp3). Subtitle
timings are unchanged (same narration timing, only levels change).
"""
import subprocess, sys
import numpy as np

BASE = '/home/hatch/workspace/hsk3-listening'
NARR = f'{BASE}/story-hsk123/narration.mp3'
OUT = f'{BASE}/HSK123-TongKet-Story__EvanZhao.mp3'
HEART = f'{BASE}/story-yu/music-seg2-free.mp3'   # Heartwarming, 72.02s
POP = f'{BASE}/story-yu/music-seg3-free.mp3'     # Pop on a Sunny Morning Square, 174.97s
SR = 44100
NARR_GAIN = 1.3
VOL = 0.06
TAIL = 12.0


def fail(msg):
    print('FAIL:', msg, flush=True)
    sys.exit(1)


def load_pcm(path):
    p = subprocess.run(['/usr/bin/ffmpeg', '-nostdin', '-v', 'error', '-i', path,
                        '-vn', '-ac', '1', '-ar', str(SR), '-f', 's16le', 'pipe:1'],
                       check=True, stdout=subprocess.PIPE)
    return np.frombuffer(p.stdout, dtype='<i2').astype(np.float32) / 32768.0


def loop_to(track, seconds):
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


narr = load_pcm(NARR)
print(f'narration: {len(narr)/SR:.2f}s, peak {np.max(np.abs(narr)):.3f}', flush=True)
narr = narr * NARR_GAIN
print(f'narration after gain {NARR_GAIN}x: peak {np.max(np.abs(narr)):.3f}', flush=True)
total = 702.87
final_len = int((total + TAIL) * SR)
mix = np.zeros(final_len, dtype=np.float32)
mix[:len(narr)] += narr
bounds = [0.0, 112.30, 299.52, 343.64, 510.96, total]
tracks = [HEART, POP, HEART, POP, HEART]
for k in range(5):
    track = load_pcm(tracks[k])
    d = bounds[k + 1] - bounds[k]
    if k == 4:
        d += TAIL
    seg = loop_to(track, d)
    if k == 4:
        seg = fade(seg, fade_in=1.0, fade_out=8.0)
    else:
        seg = fade(seg, fade_in=1.0, fade_out=1.0)
    start = int(bounds[k] * SR)
    mix[start:start + len(seg)] += seg * VOL
    print(f'  music {bounds[k]:.2f}-{bounds[k+1]:.2f} vol {VOL} (track {tracks[k].split("/")[-1]})', flush=True)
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
