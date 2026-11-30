#!/usr/bin/env python3
"""Mix free background music into the Beifang narration — QUIETLY.

Anh: "Nhạc nền không để to" (background music must not be loud).
So music is mixed at 0.05 (quieter than the 0.06 used on the Chen Nan /
HSK123 re-mixes), narration boosted 1.3x and peak-normalised to 0.99.

Music (free, already downloaded — same tracks as Chen Nan / HSK123):
- Heartwarming by Kevin MacLeod (CC BY 4.0) — gentle, warm
- Pop on a Sunny Morning Square by Otomusu (free, commercial OK) — upbeat
Segments (one per chapter, by dominant theme):
  Ch1 (0.00-143.03) arrival + Teacher Lin .......... Heartwarming
  Ch2 (143.03-292.70) dorm life, friends ........... Pop
  Ch3 (292.70-427.89) birthday, shopping, library .. Pop
  Ch4 (427.89-596.05) cycling, home dinner, erhu .. Heartwarming
  Ch5 (596.05-708.33 + 12s tail) seasons, World Cup, erhu finale .. Heartwarming
"""
import json, subprocess, sys
import numpy as np

BASE = '/home/hatch/workspace/hsk3-listening'
DIR = f'{BASE}/story-beifang'
SR = 44100
MUSIC_VOL = 0.05
NARR_GAIN = 1.3
TAIL = 12.0


def ffprobe_dur(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', path], capture_output=True, text=True)
    return float(r.stdout.strip())


def decode(path, sr=SR):
    p = subprocess.run(['/usr/bin/ffmpeg', '-nostdin', '-v', 'error', '-i', path,
                        '-vn', '-ac', '1', '-ar', str(sr), '-f', 's16le', 'pipe:1'],
                       check=True, stdout=subprocess.PIPE)
    return np.frombuffer(p.stdout, dtype='<i2').astype(np.float32) / 32768.0


def write_mp3(pcm, out):
    p = subprocess.run(['/usr/bin/ffmpeg', '-y', '-nostdin', '-v', 'error',
                        '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', 'pipe:0',
                        '-c:a', 'libmp3lame', '-b:a', '128k', out],
                       input=pcm.astype(np.float32).tobytes())
    if p.returncode != 0:
        print('FAIL: ffmpeg write', p.stderr.decode()[:300], flush=True)
        sys.exit(1)


d = json.load(open(f'{DIR}/story-beifang-subs.json', encoding='utf-8'))
subs = d['subs']
cf = d['chapter_first']
starts = [subs[fi][0] for fi in cf] + [d['total']]
print('chapter starts:', [round(x, 2) for x in starts], flush=True)

narr = decode(f'{BASE}/Beifang-TuQuy-Nghe.mp3')
total = len(narr) / SR
print(f'narration: {round(total, 2)}s', flush=True)
heart = decode(f'{BASE}/story-yu/music-seg2-free.mp3')   # Heartwarming 72.02s
pop = decode(f'{BASE}/story-yu/music-seg3-free.mp3')     # Pop 174.97s
print(f'heart: {len(heart)/SR:.2f}s, pop: {len(pop)/SR:.2f}s', flush=True)


def loop(track, n):
    reps = int(np.ceil(n / len(track)))
    return np.concatenate([track] * reps)[:n]


# build the music bed per chapter segment
out_len = int((total + TAIL) * SR)
music = np.zeros(out_len, dtype=np.float32)
seg_tracks = [heart, pop, pop, heart, heart]
for ci in range(5):
    s = int(starts[ci] * SR)
    e = int(starts[ci + 1] * SR) if ci < 4 else int((total + TAIL) * SR)
    seg = loop(seg_tracks[ci], e - s)
    music[s:e] = seg

# narration: gain 1.3x, peak-normalise to 0.99
n = narr * NARR_GAIN
peak = np.max(np.abs(n))
n = n * (0.99 / peak)
print(f'narration peak after gain: {peak:.3f} -> normalised x{0.99/peak:.3f}', flush=True)
full_narr = np.zeros(out_len, dtype=np.float32)
full_narr[:len(n)] = n

mixed = full_narr + music * MUSIC_VOL
# fade the music out over the last 8s of the tail
fade_start = int((total + TAIL - 8) * SR)
fade = np.linspace(1.0, 0.0, out_len - fade_start, dtype=np.float32)
mixed[fade_start:] = (full_narr[fade_start:] +
                      music[fade_start:] * MUSIC_VOL * fade)
# final safety: normalise only if clipping
pk = np.max(np.abs(mixed))
if pk > 0.99:
    mixed *= 0.99 / pk
    print(f'mixed peak {pk:.3f} -> normalised', flush=True)
else:
    print(f'mixed peak {pk:.3f} (no clipping)', flush=True)

out = f'{BASE}/Beifang-TuQuy-Nghe.mp3'
write_mp3(mixed, out)
print(f'final: {out} ({round(ffprobe_dur(out), 2)}s)', flush=True)
print('MIX DONE', flush=True)
