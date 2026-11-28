"""Build all 7 dialogue listening pages from the story-page template.
Run after transcribing each wav to /tmp/<slug>-words.json (faster-whisper).
Aligns Whisper word timestamps to the canonical turns (DP on characters),
generates ruby HTML from the pinyin field, and writes NN-slug.html + index.
"""
import json, re, pathlib, html as htmlmod, shutil, subprocess

BASE = pathlib.Path('/home/hatch/workspace/hsk3-listening')
SLUGS = ['01-mua-sam', '02-ga-tau', '03-nha-hang', '04-san-bay',
         '05-benh-vien', '06-hoi-duong', '07-khach-san']
PUNCT = set('，。？！；：、,.?!;:·…—-– \u00a0')

def fmt_dur(sec):
    m, s = divmod(int(round(sec)), 60)
    return f'{m}:{s:02d}'

def fmt_mb(n):
    return f'{n / 1048576:.1f}'.replace('.', ',')

def align(slug, turns, duration):
    words = json.load(open(f'/tmp/{slug}-words.json', encoding='utf-8'))['words']
    wchars, wtimes = [], []
    for w in words:
        for c in [c for c in w['w'] if c not in PUNCT]:
            wchars.append(c); wtimes.append((w['start'], w['end']))
    cchars, cturn = [], []
    for i, t in enumerate(turns):
        for c in [c for c in t['zh'] if c not in PUNCT]:
            cchars.append(c); cturn.append(i)
    n, m = len(wchars), len(cchars)
    score = [[0] * (m + 1) for _ in range(n + 1)]
    for j in range(1, m + 1): score[0][j] = -j
    for i in range(1, n + 1): score[i][0] = -i
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = 1 if wchars[i - 1] == cchars[j - 1] else -1
            score[i][j] = max(score[i - 1][j - 1] + s, score[i - 1][j] - 1, score[i][j - 1] - 1)
    c2w, i, j = {}, n, m
    while i > 0 and j > 0:
        s = 1 if wchars[i - 1] == cchars[j - 1] else -1
        if score[i][j] == score[i - 1][j - 1] + s:
            c2w[j - 1] = i - 1; i -= 1; j -= 1
        elif score[i][j] == score[i - 1][j] - 1:
            i -= 1
        else:
            j -= 1
    print(f'{slug}: matched {len(c2w)}/{m} chars')
    subs = []
    for ti in range(len(turns)):
        idxs = [ci for ci in range(m) if cturn[ci] == ti and ci in c2w]
        assert idxs, f'{slug} turn {ti} has no aligned chars'
        ws = [c2w[ci] for ci in idxs]
        subs.append([max(0.0, round(wtimes[min(ws)][0] - 0.05, 2)),
                     round(wtimes[max(ws)][1] + 0.15, 2)])
    for k in range(1, len(subs)):
        if subs[k][0] < subs[k - 1][1]:
            subs[k][0] = subs[k - 1][1]
    subs[-1][1] = min(subs[-1][1], duration)
    for k, (a, b) in enumerate(subs):
        nc = len([c for c in turns[k]['zh'] if c not in PUNCT])
        rate = nc / (b - a)
        if rate < 2 or rate > 6:
            print(f'  WARN {slug} turn {k}: {rate:.2f} ch/s ({a}-{b})')
    if slug == '06-hoi-duong':
        # Turns 2-5 sit under loud looping background music: Whisper base,
        # small AND medium all hallucinate the same repeated phrase there, so
        # no word timestamps are trustworthy. Split the anchored gap
        # proportionally to character counts. Anchors are read off the medium
        # transcript directly: turn 1's last word "校。" ends 8.7s, and turn 6
        # starts with "好。" just before "可是" at 49.98s (the DP had matched
        # turn 6's "好" to a hallucinated "好" at ~45s, which was wrong).
        a, b = 8.85, 49.4
        subs[1][1] = a
        subs[6][0] = b
        chars = [len([c for c in turns[k]['zh'] if c not in PUNCT]) for k in range(2, 6)]
        total = sum(chars)
        t = a
        for j, k in enumerate(range(2, 6)):
            nxt = b if j == 3 else a + (b - a) * sum(chars[:j + 1]) / total
            subs[k] = [round(t, 2), round(nxt, 2)]
            t = nxt
        print(f'  {slug}: turns 2-5 split proportionally across {a}-{b}')
    return subs

def ruby_html(zh, py):
    raw = [t for t in py.split() if re.search(r'[A-Za-z]', t)]
    syls = []
    for t in raw:
        if re.fullmatch(r'[A-Z]{2,}', t):  # e.g. "AA" -> "A", "A" (one per Latin char)
            syls.extend(list(t))
        else:
            syls.append(t)
    word_chars = [c for c in zh if re.match(r'[\u4e00-\u9fffA-Za-z0-9]', c)]
    if len(syls) != len(word_chars):
        return htmlmod.escape(zh)
    it = iter(syls)
    out = []
    for c in zh:
        if re.match(r'[\u4e00-\u9fffA-Za-z0-9]', c):
            out.append(f'<ruby>{c}<rt>{next(it)}</rt></ruby>')
        else:
            out.append(c)
    return ''.join(out)

def main():
    story = (BASE / 'Bai-Hoc-Tong-Ket-HSK3-Nghe.html').read_text(encoding='utf-8')
    d = json.load(open(BASE / 'dialogues/scripts.json', encoding='utf-8'))
    speakers = d['speakers']
    index_rows = []
    for num, dlg in enumerate(d['dialogues'], 1):
        slug = dlg['slug']
        turns = dlg['turns']
        wav = BASE / 'dialogues' / f'{slug}.wav'
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
            'format=duration', '-of', 'csv=p=0', str(wav)],
            check=True, capture_output=True, text=True).stdout.strip())
        size = wav.stat().st_size
        subs = align(slug, turns, dur)
        subtext, bad = [], []
        for i, t in enumerate(turns):
            zh = ruby_html(t['zh'], t['py'])
            if '<ruby>' not in zh: bad.append(i)
            subtext.append({'zh': zh, 'vi': t['vi']})
        if bad: print(f'  {slug}: turns without ruby: {bad}')
        chapters = []
        for i, t in enumerate(turns):
            plain = re.sub(r'[，。？！；：、,.?!;:]', '', t['zh'])
            chapters.append({'t': subs[i][0], 'title': f"{speakers[t['s']]['vi']}: {plain[:16]}"})
        short = dlg['title_vi'].split(' — ')[0]
        s = story
        s = s.replace('<title>HSK 3 — Bài Tổng Kết · Nghe truyện (80 câu)</title>',
                      f'<title>HSK 3 — Hội thoại {num} · {short} ({len(turns)} lượt)</title>')
        s = s.replace('src="HSK3-TongKet-Story__4.mp3"', f'src="{slug}.wav"')
        s = s.replace('<p class="meta-line">80 câu · 16 cảnh · 10:12 · MP3 · 7,1 MB</p>',
                      f'<p class="meta-line">{len(turns)} lượt thoại · {fmt_dur(dur)} · WAV · {fmt_mb(size)} MB · Tiểu Hồng &amp; Tiểu Minh</p>')
        s = s.replace('10:12 · MP3 · 7,1 MB', f'{fmt_dur(dur)} · WAV · {fmt_mb(size)} MB')
        s = s.replace('>Nghe cả bài <', '>Nghe cả đoạn <')
        s = s.replace('<h1 class="video-title">HSK 3 — Bài Tổng Kết · Nghe truyện</h1>',
                      f'<h1 class="video-title">HSK 3 — Hội thoại {num} · {short}</h1>')
        s = s.replace('<div class="channel-sub">@vinhhsk · Luyện nghe HSK 3</div>',
                      '<div class="channel-sub">@vinhhsk · Hội thoại HSK 3</div>')
        s = s.replace('href="HSK3-TongKet-Story__4.mp3" download', f'href="{slug}.wav" download')
        s = s.replace('<span id="dur-time">10:12</span>', f'<span id="dur-time">{fmt_dur(dur)}</span>')
        old_meta = re.search(r'<div class="desc-meta">.*?</div>', s, re.S).group(0)
        s = s.replace(old_meta, f'<div class="desc-meta">Hội thoại {num}: {dlg["title_vi"]} · {dlg["title_zh"]} · Tiểu Hồng (nữ) và Tiểu Minh (nam) · giọng VibeVoice-1.5B.</div>')
        old_how = re.search(r'<p>Cách dùng:.*?</p>', s, re.S).group(0)
        s = s.replace(old_how, '<p>Cách dùng: nghe và đọc theo phụ đề chạy theo tiếng đọc. Bấm CC để bật/tắt phụ đề, Pinyin để ẩn/hiện pinyin, Dịch để hiện dịch nghĩa. Phụ lục bên dưới liệt kê các lượt thoại, bấm vào một lượt để nhảy tới đúng giờ đó.</p>')
        old_more = re.search(r'<div class="desc-more">.*?</div>\n    <button class="desc-toggle"', s, re.S).group(0)
        s = s.replace(old_more, '''<div class="desc-more">
      <p>Nhấn vào thanh tiến trình để nhảy tới đoạn muốn nghe. Nút 1× đổi tốc độ 0,75× – 1× – 1,25× – 1,5×. Nút A− / A+ chỉnh cỡ chữ phụ đề, máy sẽ nhớ lựa chọn của bạn. Bấm ⛶ để xem toàn màn hình.</p>
    </div>
    <button class="desc-toggle"''')
        s = s.replace('<h2>📑 Các cảnh trong truyện</h2>', '<h2>💬 Các lượt thoại</h2>')
        s = re.sub(r'var SUBS = \[.*?\];', 'var SUBS = ' + json.dumps(subs) + ';', s, count=1, flags=re.S)
        s = re.sub(r'var SUBTEXT = \[.*?\];', 'var SUBTEXT = ' + json.dumps(subtext, ensure_ascii=False) + ';', s, count=1, flags=re.S)
        s = re.sub(r'var SCENES = \[.*?\];', 'var SCENES = ' + json.dumps(chapters, ensure_ascii=False) + ';', s, count=1, flags=re.S)
        left = [ln for ln in s.splitlines() if 'Tong-Ket' in ln or '80 câu' in ln]
        assert not left, slug + ': leftover story refs: ' + ' | '.join(left[:3])
        out = BASE / f'{slug}.html'
        out.write_text(s, encoding='utf-8')
        shutil.copy(wav, BASE / f'{slug}.wav')
        print(f'{slug}: page {len(s)} B, wav {size} B, {fmt_dur(dur)}, {len(turns)} turns')
        index_rows.append((num, short, dlg['title_vi'], dlg['title_zh'], len(turns), fmt_dur(dur), slug))
    # index page
    rows = []
    for num, short, tvi, tzh, nturns, dur, slug in index_rows:
        rows.append(f'''  <a class="row" href="{slug}.html">
    <div class="num">{num}</div>
    <div><h2>{tvi}</h2><p>{tzh} · {nturns} lượt thoại</p></div>
    <span class="badge">{dur} · Nghe ngay</span>
  </a>''')
    index = f'''<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>HSK 3 — Hội thoại · Nghe truyện</title>
<style>
* {{ box-sizing: border-box; }}
body {{ font-family: Roboto, -apple-system, "Segoe UI", Arial, sans-serif; margin: 0; background: #fff; color: #0f0f0f; line-height: 1.5; }}
.wrap {{ max-width: 780px; margin: 0 auto; padding: 28px 16px 60px; }}
h1 {{ font-size: 24px; margin: 8px 0 6px; }}
h1::after {{ content: ""; display: block; width: 72px; height: 4px; border-radius: 4px; background: linear-gradient(90deg, #0f766e, #f59e0b); margin-top: 10px; }}
.sub {{ color: #606060; font-size: 14px; margin-bottom: 20px; }}
.row {{ display: flex; gap: 14px; align-items: center; padding: 16px; border: 1px solid #e5e5e5; border-radius: 14px; margin-bottom: 10px; text-decoration: none; color: #0f0f0f; }}
a.row:hover {{ background: #f9f9f9; border-color: #d4d4d4; }}
.num {{ width: 40px; height: 40px; flex: none; border-radius: 50%; background: #0f766e; color: #fff; font-weight: 700; display: flex; align-items: center; justify-content: center; font-size: 17px; }}
.row h2 {{ font-size: 17px; margin: 0 0 2px; }}
.row p {{ margin: 0; color: #606060; font-size: 14px; }}
.badge {{ margin-left: auto; flex: none; font-size: 13px; font-weight: 600; color: #0f766e; background: #ccfbf1; padding: 5px 12px; border-radius: 999px; }}
.story-link {{ margin-top: 22px; font-size: 14px; }}
.story-link a {{ color: #0f766e; font-weight: 600; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>🎧 HSK 3 — Hội thoại · Nghe truyện</h1>
  <div class="sub">7 đoạn hội thoại HSK 3 · 2 người nói (Tiểu Hồng &amp; Tiểu Minh) · giọng VibeVoice-1.5B (Xinran / Anchen)</div>
{chr(10).join(rows)}
  <p class="story-link">📚 Nghe truyện tổng kết HSK 3 (80 câu): <a href="Bai-Hoc-Tong-Ket-HSK3-Nghe.html">Bài Tổng Kết · Nghe truyện</a></p>
</div>
</body>
</html>
'''
    (BASE / 'index.html').write_text(index, encoding='utf-8')
    print('index written:', len(index))

if __name__ == '__main__':
    main()
