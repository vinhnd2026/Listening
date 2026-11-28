"""Build the SAMPLE dialogue-01 page: ElevenLabs audio + cartoon scene
backgrounds + short description (about the dialogue, no model/how-to text).
Reads the story template (which already carries the tap-ripple), applies the
dialogue-01 substitutions with the exact per-turn times from the stitched
ElevenLabs mp3 (/tmp/sample01_subs.json). Overwrites 01-mua-sam.html.
Run AFTER build_dialogues.py (which regenerates all 7 pages from the template).
"""
import json, re, pathlib, sys
sys.path.insert(0, '/home/hatch/workspace/hsk3-listening')
from build_dialogues import ruby_html, fmt_dur, fmt_mb, PUNCT  # noqa: E402

BASE = pathlib.Path('/home/hatch/workspace/hsk3-listening')

def main():
    story = (BASE / 'Bai-Hoc-Tong-Ket-HSK3-Nghe.html').read_text(encoding='utf-8')
    d = json.load(open(BASE / 'dialogues/scripts.json', encoding='utf-8'))
    dlg = d['dialogues'][0]
    turns = dlg['turns']
    speakers = d['speakers']
    subs = json.load(open('/tmp/sample01_subs.json', encoding='utf-8'))['subs']
    assert len(subs) == len(turns) == 19
    mp3 = BASE / '01-mua-sam.mp3'
    size = mp3.stat().st_size
    total = subs[-1][1]
    dur = fmt_dur(total)

    subtext = [{'zh': ruby_html(t['zh'], t['py']), 'vi': t['vi']} for t in turns]
    chapters = []
    for i, t in enumerate(turns):
        plain = re.sub(r'[，。？！；：、,.?!;:]', '', t['zh'])
        chapters.append({'t': subs[i][0], 'title': f"{speakers[t['s']]['vi']}: {plain[:16]}"})

    s = story
    s = s.replace('<title>HSK 3 — Bài Tổng Kết · Nghe truyện (80 câu)</title>',
                  '<title>HSK 3 — Hội thoại 1 · Đi mua sắm (19 lượt)</title>')
    s = s.replace('src="HSK3-TongKet-Story__4.mp3"', 'src="01-mua-sam.mp3"')
    s = s.replace('<h1 class="video-title">HSK 3 — Bài Tổng Kết · Nghe truyện</h1>',
                  '<h1 class="video-title">HSK 3 — Hội thoại 1 · Đi mua sắm</h1>')
    # Slot for the subtitle caption bar on phones (below the player)
    anchor = '  </div>\n\n  <h1 class="video-title">HSK 3 — Hội thoại 1 · Đi mua sắm</h1>'
    assert anchor in s, 'player close anchor not found'
    s = s.replace(anchor, '  </div>\n  <div id="sub-slot"></div>\n\n  <h1 class="video-title">HSK 3 — Hội thoại 1 · Đi mua sắm</h1>', 1)
    s = s.replace('<p class="meta-line">80 câu · 16 cảnh · 10:12 · MP3 · 7,1 MB</p>',
                  f'<p class="meta-line">19 lượt thoại · {dur} · MP3 · {fmt_mb(size)} MB · Tiểu Hồng &amp; Tiểu Minh</p>')
    s = s.replace('<div class="channel-sub">@vinhhsk · Luyện nghe HSK 3</div>',
                  '<div class="channel-sub">@vinhhsk · Hội thoại HSK 3</div>')
    s = s.replace('href="HSK3-TongKet-Story__4.mp3" download', 'href="01-mua-sam.mp3" download')
    s = s.replace('<span id="dur-time">10:12</span>', f'<span id="dur-time">{dur}</span>')
    s = s.replace('>Nghe cả bài <', '>Nghe cả đoạn <')
    # Short description, about the dialogue itself (no voice model, no how-to)
    s = s.replace('<div class="desc-meta">80 câu · 16 cảnh · dùng đủ toàn bộ từ vựng HSK 3 — bản nghe của bài văn tổng kết.</div>',
                  '<div class="desc-meta">Tiểu Hồng và Tiểu Minh đi mua quần áo: Tiểu Hồng thích một chiếc áo phông trắng giá một trăm đồng, hai bạn mặc cả với nhân viên rồi mua thêm một đôi dép. Tổng cộng một trăm sáu mươi đồng.</div>')
    # Remove the how-to paragraph, the expandable extra text and its toggle button
    s2 = re.sub(r'    <p>Cách dùng:.*?</p>\s*<div class="desc-more">.*?</div>\s*<button class="desc-toggle"[^>]*>.*?</button>\n',
                '', s, count=1, flags=re.S)
    assert s2 != s, 'desc block not found'
    s = s2
    s = s.replace('<h2>📑 Các cảnh trong truyện</h2>', '<h2>💬 Các lượt thoại</h2>')
    # Subtitle at the bottom of the player, like video captions (sample only):
    # the cartoon fills the frame, so the caption sits above the controls.
    old_sub = ".subtitle-overlay { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); max-width: 88%; width: max-content; background: linear-gradient(135deg, rgba(59, 130, 246, .58), rgba(37, 99, 235, .52)); border-radius: 10px; padding: 14px 22px; text-align: center; }"
    new_sub = ".subtitle-overlay { position: absolute; left: 50%; top: auto; bottom: 64px; transform: translateX(-50%); max-width: 92%; width: max-content; background: linear-gradient(135deg, rgba(59, 130, 246, .58), rgba(37, 99, 235, .52)); border-radius: 10px; padding: 14px 22px; text-align: center; }\n@media (max-width: 640px) { .subtitle-overlay { position: static; transform: none; left: auto; top: auto; bottom: auto; width: 100%; max-width: 100%; margin-top: 10px; padding: 12px 16px; } }"
    assert old_sub in s, 'subtitle CSS not found'
    s = s.replace(old_sub, new_sub)
    s = re.sub(r'var SUBS = \[.*?\];', 'var SUBS = ' + json.dumps(subs) + ';', s, count=1, flags=re.S)
    s = re.sub(r'var SUBTEXT = \[.*?\];', 'var SUBTEXT = ' + json.dumps(subtext, ensure_ascii=False) + ';', s, count=1, flags=re.S)
    s = re.sub(r'var SCENES = \[.*?\];', 'var SCENES = ' + json.dumps(chapters, ensure_ascii=False) + ';', s, count=1, flags=re.S)

    # Scene backgrounds: 4 cartoon images, switched by turn range
    scene_starts = [subs[0][0], subs[3][0], subs[7][0], subs[12][0]]
    scene_divs = ['<div class="scene-bg" id="scene-bg">']
    for j in range(4):
        on = ' on' if j == 0 else ''
        scene_divs.append(f'  <div class="scene{on}" style="background-image: linear-gradient(rgba(0,0,0,.22), rgba(0,0,0,.32)), url(\'01-scene{j+1}.jpg\')"></div>')
    scene_divs.append('</div>')
    s = s.replace('  <div class="player paused" id="player-box">\n    <div class="stage" id="stage">',
                  '  <div class="player paused" id="player-box">\n' + '\n'.join(scene_divs) + '\n    <div class="stage" id="stage">', 1)
    place_js = """
/* Phụ đề trên điện thoại: đưa xuống dưới khung phát để cả câu luôn hiển thị */
var subSlotEl = document.getElementById('sub-slot');
var stageEl = document.getElementById('stage');
var subBarEl = document.getElementById('subtitle');
function placeSubtitle() {
  if (!subSlotEl || !subBarEl) return;
  if (window.innerWidth <= 640) {
    if (subBarEl.parentNode !== subSlotEl) subSlotEl.appendChild(subBarEl);
  } else {
    if (subBarEl.parentNode !== stageEl) stageEl.insertBefore(subBarEl, stageEl.firstChild);
  }
}
placeSubtitle();
window.addEventListener('resize', placeSubtitle);
"""
    scene_js = place_js + f"""
var SCENE_TIMES = {json.dumps(scene_starts)};
var sceneEls = document.querySelectorAll('#scene-bg .scene');
var activeSceneBg = 0;
function updateSceneBg(t) {{
  var cur = 0;
  for (var k = 0; k < SCENE_TIMES.length; k++) {{ if (t >= SCENE_TIMES[k]) cur = k; }}
  if (cur === activeSceneBg) return;
  activeSceneBg = cur;
  sceneEls.forEach(function(el, i) {{ el.classList.toggle('on', i === cur); }});
}}
"""
    s = s.replace("/* Nút tương tác kiểu YouTube (chỉ lưu trong trang) */",
                  scene_js + "/* Nút tương tác kiểu YouTube (chỉ lưu trong trang) */", 1)
    s = s.replace("""  showSub(currentSentence(player.currentTime));
  updateChapter(player.currentTime);
  if (player.duration)""",
                  """  showSub(currentSentence(player.currentTime));
  updateChapter(player.currentTime);
  updateSceneBg(player.currentTime);
  if (player.duration)""", 1)
    s = s.replace("""player.addEventListener('seeked', function() {
  showSub(currentSentence(player.currentTime));
  updateChapter(player.currentTime);
});""",
                  """player.addEventListener('seeked', function() {
  showSub(currentSentence(player.currentTime));
  updateChapter(player.currentTime);
  updateSceneBg(player.currentTime);
});""", 1)
    assert 'Tong-Ket' not in s and '80 câu' not in s and 'VibeVoice' not in s, 'leftover refs'
    assert 'updateSceneBg' in s and 'scene-bg' in s, 'scene code missing'
    assert 'Cách dùng' not in s and 'id="desc-toggle"' not in s, 'how-to text remains'
    # The removed toggle button also had a click listener at the end of the script
    listener = """document.getElementById('desc-toggle').addEventListener('click', function() {
  var open = document.getElementById('desc-box').classList.toggle('expanded');
  this.textContent = open ? 'Ẩn bớt' : '…thêm';
});
"""
    assert listener in s, 'desc-toggle listener not found'
    s = s.replace(listener, '')
    assert "getElementById('desc-toggle')" not in s, 'toggle listener remains'
    out = BASE / '01-mua-sam.html'
    out.write_text(s, encoding='utf-8')
    print(f'sample 01: page {len(s.encode("utf-8"))} B, audio {dur}, {len(turns)} turns, scenes at {scene_starts}')

if __name__ == '__main__':
    main()
