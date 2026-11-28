import re, pathlib

src = pathlib.Path('/tmp/story_section.html').read_text(encoding='utf-8')

# 1. Remove TTS voice row + note
src = re.sub(r'<div class="tts-voice-row">.*?</div><div class="hint" id="tts-voice-note-story">.*?</div>', '', src, count=1, flags=re.S)
# 2. Remove TTS controls row
src = re.sub(r'<div class="reading-Controls dlg-controls-row">.*?</div>\s*', '', src, count=1, flags=re.S)
# 3. Remove inline CHUNK_DATA story script
src = re.sub(r'<script>window\.CHUNK_DATA.*?</script>\s*', '', src, count=1, flags=re.S)
# 4. Remove per-scene TTS buttons
src = re.sub(r' <button class="tts-btn" onclick="playChunked\(\'story\'[^<]*</button>', '', src)
assert 'playChunked' not in src, 'TTS button left'
assert 'CHUNK_DATA' not in src
assert 'tts-voice' not in src

# 5. Add scene anchors c1..c16 and collect titles
titles = []
def add_id(m):
    titles.append(re.sub(r'<[^>]+>', '', m.group(1)).strip())
    return f'<h3 id="c{len(titles)}" style="margin:14px 0 6px;">{m.group(1)}</h3>'
src = re.sub(r'<h3 style="margin:14px 0 6px;">(.*?)</h3>', add_id, src, flags=re.S)
assert len(titles) == 16, titles
assert src.count('class="reading-line"') == 80, src.count('class="reading-line"')
assert src.count('class="story-trans"') == 80, src.count('class="story-trans"')

nav = ''.join(f'<a class="chip" href="#c{i+1}">{t}</a>' for i, t in enumerate(titles))

# 6. Replace the card heading/sub with listening version
src = re.sub(
    r'<h2>.*?</h2>\s*<div class="sub"[^>]*>.*?</div>',
    '<h2>\U0001f3a7 \u0110o\u1ea1n v\u0103n t\u1ed5ng k\u1ebft \u2014 Nghe truy\u1ec7n <span class="badge">80 c\u00e2u \u00b7 16 c\u1ea3nh \u00b7 10:12</span></h2>'
    '<div class="sub">Nghe file \u0111\u1ecdc c\u1ee7a anh, v\u1eeba \u0111\u1ecdc theo ch\u1eef H\u00e1n c\u00f3 pinyin. D\u1ecbch ngh\u0129a ti\u1ebfng Vi\u1ec7t m\u1eb7c \u0111\u1ecbnh \u0111ang \u1ea9n \u2014 b\u1ea5m \U0001f441\ufe0f \u0111\u1ec3 hi\u1ec7n ra khi c\u1ea7n.</div>',
    src, count=1, flags=re.S)

# 7. Strip the outer reading-box wrapper classes we no longer need, keep inner story div
src = src.replace('<div class="reading-box">', '<div id="story">')
src = re.sub(r'<div class="reading-zh[^"]*" id="story-zh">', '<div id="story-zh">', src)
# The extracted segment carries one extra trailing </div> from the source page's
# wrapper; drop it so the new file balances.
assert src.rstrip().endswith('</div>')
src = src.rstrip()
src = src[:src.rfind('</div>')].rstrip() + '\n'
import re as _re
assert len(_re.findall(r'<div\b', src)) == len(_re.findall(r'</div>', src)), (
    len(_re.findall(r'<div\b', src)), len(_re.findall(r'</div>', src)))

html = f'''<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>HSK 3 — Bài Tổng Kết · Nghe truyện (80 câu)</title>
<style>
* {{ box-sizing: border-box; }}
body {{ font-family: -apple-system, "Segoe UI", Roboto, sans-serif; margin: 0; background: #f4f1ea; color: #22252b; line-height: 1.55; }}
.wrap {{ max-width: 740px; margin: 0 auto; padding: 12px 14px 50px; }}
h1 {{ font-size: 22px; margin: 10px 0 4px; }}
.sub {{ color: #6b7280; font-size: 14px; margin-bottom: 14px; }}
.card {{ background: #fff; border-radius: 14px; padding: 18px 20px; margin: 16px 0; box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
.card h2 {{ font-size: 18px; margin: 0 0 12px; border-bottom: 2px solid #f4f1ea; padding-bottom: 8px; }}
.badge {{ font-size: 12px; font-weight: 600; background: #eef2ff; color: #3730a3; padding: 3px 8px; border-radius: 6px; }}
.hint {{ color: #6b7280; font-size: 13px; }}
.btn-sm {{ font-size: 12px; padding: 5px 9px; border-radius: 6px; border: 1px solid #d1d5db; background: #f9fafb; cursor: pointer; color: #374151; font-weight: 600; }}
.btn-sm:hover {{ background: #f3f4f6; }}
.btn-sm.active {{ background: #2563eb; color: #fff; border-color: #2563eb; }}
.audio-card {{ position: sticky; top: 0; z-index: 30; }}
.audio-card audio {{ width: 100%; margin: 10px 0 6px; }}
.rate-row {{ display: flex; gap: 6px; align-items: center; flex-wrap: wrap; font-size: 13px; color: #4b5563; }}
.rate-row .btn-sm.on {{ background: #2563eb; color: #fff; border-color: #2563eb; }}
.nav {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.chip {{ display: inline-block; font-size: 13px; background: #eef2ff; color: #3730a3; padding: 4px 10px; border-radius: 999px; text-decoration: none; font-weight: 600; }}
.chip:hover {{ background: #dbeafe; }}
.reading-line {{ font-size: 19px; font-weight: 600; line-height: 2.1; }}
ruby {{ line-height: 1.95; }}
ruby rt {{ font-size: .52em; color: #2563eb; font-weight: 400; }}
body.hide-pinyin ruby rt {{ display: none; }}
.story-trans {{ font-size: 14px; color: #475569; margin: 2px 0 10px; line-height: 1.6; }}
body.hide-trans .story-trans {{ display: none; }}
h3 {{ scroll-margin-top: 170px; }}
a {{ color: #2563eb; }}
</style>
</head>
<body class="hide-trans">
<div class="wrap">
  <h1>\U0001f4da HSK 3 — Bài Tổng Kết · Nghe truyện</h1>
  <div class="sub">80 câu · 16 cảnh · dùng đủ toàn bộ từ vựng HSK 3 — bản nghe của bài văn tổng kết</div>

  <div class="card audio-card">
    <h2>\U0001f3a7 Nghe cả bài <span class="badge">10:12 · MP3 · 7,1 MB</span></h2>
    <audio id="player" controls preload="metadata" src="HSK3-TongKet-Story__4.mp3"></audio>
    <div class="rate-row">
      <span>Tốc độ:</span>
      <button class="btn-sm" data-rate="0.75" onclick="setRate(0.75, this)">0,75×</button>
      <button class="btn-sm on" data-rate="1" onclick="setRate(1, this)">1×</button>
      <button class="btn-sm" data-rate="1.25" onclick="setRate(1.25, this)">1,25×</button>
      <button class="btn-sm" data-rate="1.5" onclick="setRate(1.5, this)">1,5×</button>
      <button class="btn-sm" onclick="restart()">↺ Nghe lại từ đầu</button>
      <a href="HSK3-TongKet-Story__4.mp3" download>⬇ Tải file nghe</a>
    </div>
    <p class="hint" style="margin:10px 0 0;">Cách dùng: nghe một lượt không nhìn chữ trước, rồi nghe lại vừa đọc theo. Bấm 👁️ để hiện dịch nghĩa, bấm Pinyin để ẩn/hiện pinyin.</p>
    <div style="margin-top:10px; display:flex; gap:6px; flex-wrap:wrap;">
      <button class="btn-sm" id="trans-btn" onclick="toggleTrans()">👁️ Hiện dịch nghĩa</button>
      <button class="btn-sm active" id="pinyin-btn" onclick="togglePinyin()">Pinyin: BẬT</button>
    </div>
  </div>

  <div class="card">
    <h2>🗂️ Các cảnh trong truyện</h2>
    <div class="nav">{nav}</div>
  </div>

{src}

  <div class="card">
    <p class="hint">Nguồn truyện: <a href="https://vinhhsk.io.vn/HSK3/Bai-Hoc-Tong-Ket-HSK3.html">HSK 3 — Bài Tổng Kết (198 từ)</a> · File nghe: HSK3-TongKet-Story__4.mp3 — bản đọc anh chuẩn bị sẵn.</p>
  </div>
</div>
<script>
var player = document.getElementById('player');
function setRate(r, btn) {{
  player.playbackRate = r;
  document.querySelectorAll('.rate-row .btn-sm[data-rate]').forEach(function(b) {{ b.classList.remove('on'); }});
  btn.classList.add('on');
}}
function restart() {{ player.currentTime = 0; player.play(); }}
function toggleTrans() {{
  var hidden = document.body.classList.toggle('hide-trans');
  document.getElementById('trans-btn').textContent = hidden ? '👁️ Hiện dịch nghĩa' : '👁️ Ẩn dịch nghĩa';
}}
function togglePinyin() {{
  var hidden = document.body.classList.toggle('hide-pinyin');
  var btn = document.getElementById('pinyin-btn');
  btn.textContent = hidden ? 'Pinyin: TẮT' : 'Pinyin: BẬT';
  btn.classList.toggle('active', !hidden);
}}
</script>
</body>
</html>
'''

out = pathlib.Path('/home/hatch/workspace/hsk3-listening/Bai-Hoc-Tong-Ket-HSK3-Nghe.html')
out.write_text(html, encoding='utf-8')
print('wrote', out, len(html), 'bytes')
print('scenes:', titles)
