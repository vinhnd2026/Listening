#!/usr/bin/env python3
"""Build the Beifang story listening page (Beifang-TuQuy-Nghe.html).

Story: 北方的四季与林老师的二胡 (Bốn mùa phương Bắc và tiếng đàn nhị
của thầy Lâm) — 5 chapters, 120 sentences, from story-beifang/new_106.txt
(Chinese script + Vietnamese translation, 1:1 aligned by the parser).
Audio: Beifang-TuQuy-Nghe.mp3 (5 chapter mp3s stitched, Whisper-aligned,
free music mixed QUIETLY at 0.05 per Anh "Nhạc nền không để to").
Chapters are the 5 big headings — NOT the 120 sentences.
Pinyin via pypinyin (whisper-venv) with 7 heteronym fixes; Arabic digits
(10/12/28/39/...) get one ruby per number with the Chinese-numeral reading.
Leading '”' (a split artifact of quoted dialogue) is stripped from the
displayed Chinese text. Scenes: 20 cartoon images, 4 per chapter.
"""
import json, re, pathlib, html as htmlmod, sys
sys.path.insert(0, '/home/hatch/workspace/hsk3-listening')
from build_dialogues import fmt_dur, fmt_mb  # noqa: E402
from pypinyin import lazy_pinyin, Style  # noqa: E402

BASE = pathlib.Path('/home/hatch/workspace/hsk3-listening')
DIR = BASE / 'story-beifang'

CN_DIGITS = '零一二三四五六七八九'


def num_to_cn(n):
    if n < 10:
        return CN_DIGITS[n]
    if n < 20:
        return '十' + (CN_DIGITS[n % 10] if n % 10 else '')
    return CN_DIGITS[n // 10] + '十' + (CN_DIGITS[n % 10] if n % 10 else '')


# heteronym fixes: sentence index -> {CJK-char index: correct pinyin}
# 27: 他得先回家 -> děi (must); 29: 长得特别帅 -> zhǎng;
# 41: 长头发 -> cháng; 70/73: 学长 -> zhǎng;
# 105: 你还得练好 -> děi; 111: 量了体温 -> liáng
HETERO = {27: {10: 'děi'}, 29: {27: 'zhǎng'}, 41: {3: 'cháng'},
          70: {16: 'zhǎng'}, 73: {2: 'zhǎng'}, 105: {12: 'děi'},
          111: {17: 'liáng'}}

# scene sentence indices: 4 per chapter (chapter start + 3 evenly spaced)
SCENE_SENTS = [0, 7, 14, 21,        # Ch1 arrival + Teacher Lin
               28, 34, 40, 46,       # Ch2 dorm + friends
               51, 58, 65, 72,       # Ch3 birthday + library
               79, 86, 93, 100,      # Ch4 cycling + Teacher Lin's home
               107, 110, 114, 117]   # Ch5 seasons + World Cup + erhu


def ruby_beifang(zh, sent_idx):
    fix = HETERO.get(sent_idx, {})
    out = []
    ci = 0
    for m in re.finditer(r'[\u4e00-\u9fff]+|[^\u4e00-\u9fff]+', zh):
        seg = m.group(0)
        if re.match(r'[\u4e00-\u9fff]', seg[0]):
            pys = lazy_pinyin(seg, style=Style.TONE)
            if len(pys) != len(seg):
                print(f'WARN sent {sent_idx}: CJK run pinyin {len(pys)} != {len(seg)}', flush=True)
                out.append(htmlmod.escape(seg))
                ci += len(seg)
                continue
            for k, c in enumerate(seg):
                py = pys[k]
                if ci in fix:
                    py = fix[ci]
                out.append(f'<ruby>{c}<rt>{py}</rt></ruby>')
                ci += 1
        else:
            i = 0
            while i < len(seg):
                c = seg[i]
                if c.isdigit():
                    j = i
                    while j < len(seg) and seg[j].isdigit():
                        j += 1
                    num = seg[i:j]
                    py = ' '.join(lazy_pinyin(num_to_cn(int(num)), style=Style.TONE))
                    out.append(f'<ruby>{num}<rt>{py}</rt></ruby>')
                    i = j
                elif re.match(r'[A-Za-z]', c):
                    out.append(f'<ruby>{c}<rt>{c}</rt></ruby>')
                    i += 1
                else:
                    out.append(htmlmod.escape(c))
                    i += 1
    return ''.join(out)


def main():
    d = json.load(open(DIR / 'story-beifang-subs.json', encoding='utf-8'))
    sentences = d['sentences']
    subs = d['subs']
    total = d['total']
    chapters = d['chapters']
    chapter_first = d['chapter_first']
    vi = json.load(open(DIR / 'story-beifang-vi.json', encoding='utf-8'))
    assert len(sentences) == len(subs) == len(vi) == 120, (len(sentences), len(vi))
    assert len(chapters) == len(chapter_first) == 5
    mp3 = BASE / 'Beifang-TuQuy-Nghe.mp3'
    size = mp3.stat().st_size
    import subprocess as _sp
    _r = _sp.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                  '-of', 'csv=p=0', str(mp3)], capture_output=True, text=True)
    dur = fmt_dur(float(_r.stdout.strip())) if _r.returncode == 0 else fmt_dur(total)

    # strip the leading closing-quote artifact (”) AND the paragraph-break
    # newline that follows it — a literal \n inside the JSON would break
    # the page's JavaScript (7 sentences start with '”\n')
    display = [s.lstrip('”').strip() for s in sentences]
    subtext = [{'zh': ruby_beifang(z, i), 'vi': vi[i]} for i, z in enumerate(display)]
    chapter_list = [{'t': subs[f][0], 'title': chapters[k]}
                    for k, f in enumerate(chapter_first)]

    story = (BASE / 'Bai-Hoc-Tong-Ket-HSK3-Nghe.html').read_text(encoding='utf-8')
    s = story
    s = s.replace('<title>HSK 3 — Bài Tổng Kết · Nghe truyện (80 câu)</title>',
                  '<title>Bắc phương tứ quý — Nghe truyện (120 câu)</title>')
    s = s.replace('src="HSK3-TongKet-Story__4.mp3"', 'src="Beifang-TuQuy-Nghe.mp3"')
    s = s.replace('<audio id="player" preload="metadata" src="Beifang-TuQuy-Nghe.mp3"></audio>',
                  '<p style="text-align:center; color:#94a3b8; font-size:12px; margin: 28px 0 4px;">Nhạc nền: “Heartwarming” của Kevin MacLeod (incompetech.com, CC BY 4.0); “Pop on a Sunny Morning Square” (Otomusu, miễn phí).</p>\n<audio id="player" preload="metadata" src="Beifang-TuQuy-Nghe.mp3"></audio>')
    s = s.replace('<h1 class="video-title">HSK 3 — Bài Tổng Kết · Nghe truyện</h1>',
                  '<h1 class="video-title">Bắc phương tứ quý — Nghe truyện</h1>')
    anchor = '  </div>\n\n  <h1 class="video-title">Bắc phương tứ quý — Nghe truyện</h1>'
    assert anchor in s, 'player close anchor not found'
    s = s.replace(anchor, '  </div>\n  <div id="sub-slot"></div>\n\n  <h1 class="video-title">Bắc phương tứ quý — Nghe truyện</h1>', 1)
    s = s.replace('<p class="meta-line">80 câu · 16 cảnh · 10:12 · MP3 · 7,1 MB</p>',
                  f'<p class="meta-line">120 câu · 5 đề mục · {dur} · MP3 · {fmt_mb(size)} MB</p>')
    s = s.replace('<div class="channel-sub">@vinhhsk · Luyện nghe HSK 3</div>',
                  '<div class="channel-sub">@vinhhsk · Nghe truyện</div>')
    s = s.replace('href="HSK3-TongKet-Story__4.mp3" download', 'href="Beifang-TuQuy-Nghe.mp3" download')
    s = s.replace('<span id="dur-time">10:12</span>', f'<span id="dur-time">{dur}</span>')
    s = s.replace('<div class="desc-meta">80 câu · 16 cảnh · dùng đủ toàn bộ từ vựng HSK 3 — bản nghe của bài văn tổng kết.</div>',
                  '<div class="desc-meta">Tháng Chín năm ngoái, một du học sinh vừa đặt chân đến thành phố lớn phương Bắc, vừa háo hức lại vừa lo âu. Ngay ở ga tàu, cậu gặp thầy Lâm — một cụ giáo về hưu hiền từ, người đã giúp cậu làm thẻ xe buýt, chỉ đường và mời cậu bát mì bò đầu tiên nơi đất khách. Từ căn phòng ký túc xá số 3, cậu quen Trần Vũ và Tiểu Vũ, cùng nhau chạy bộ buổi sáng, học tiếng ở góc cà phê, đón sinh nhật và ôn thi trong thư viện. Một chuyến đạp xe ngoại ô đưa cậu đến bữa cơm nhà thầy Lâm, nơi tiếng đàn nhị trên tường mở ra một tình thầy trò đặc biệt. Rồi bốn mùa phương Bắc trôi qua — bão mùa hè, tuyết mùa đông, trận ốm đầu tiên và đêm World Cup sôi động — cho đến khi cậu kéo vang cây đàn nhị đã luyện suốt một năm, gửi trọn buồn vui nơi đất khách vào tiếng đàn.</div>')
    s = s.replace('''    <div class="pill-group">
      <button id="like-btn">👍 <span id="like-count">0</span></button>
      <button id="dislike-btn">👎</button>
    </div>
''', '')
    like_js = """var liked = false, disliked = false;
document.getElementById('like-btn').addEventListener('click', function() {
  liked = !liked; if (liked) disliked = false;
  document.getElementById('like-count').textContent = liked ? 1 : 0;
  this.classList.toggle('active', liked);
  document.getElementById('dislike-btn').classList.toggle('active', disliked);
});
document.getElementById('dislike-btn').addEventListener('click', function() {
  disliked = !disliked; if (disliked) liked = false;
  document.getElementById('like-count').textContent = liked ? 1 : 0;
  this.classList.toggle('active', disliked);
  document.getElementById('like-btn').classList.toggle('active', liked);
});
"""
    assert like_js in s, 'like/dislike JS not found'
    s = s.replace(like_js, '')
    s2 = re.sub(r'    <p>Cách dùng:.*?</p>\s*<div class="desc-more">.*?</div>\s*<button class="desc-toggle"[^>]*>.*?</button>\n',
                '', s, count=1, flags=re.S)
    assert s2 != s, 'desc block not found'
    s = s2
    s = s.replace('<h2>📑 Các cảnh trong truyện</h2>', '<h2>📑 Các đề mục</h2>')
    s = s.replace('<p>Nguồn truyện: <a href="https://vinhhsk.io.vn/HSK3/Bai-Hoc-Tong-Ket-HSK3.html">Bài Học Tổng Kết HSK 3</a>.</p>',
                  '<p>Nguồn truyện: Bắc phương tứ quý — Bốn mùa phương Bắc và tiếng đàn nhị của thầy Lâm.</p>')
    s = s.replace('/* Phụ lục 16 cảnh kiểu chapters: bấm để nhảy tới, cảnh đang nghe được tô sáng */',
                  '/* Phụ lục 5 đề mục kiểu chapters: bấm để nhảy tới, đề mục đang nghe được tô sáng */')
    old_sub = ".subtitle-overlay { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); max-width: 88%; width: max-content; background: linear-gradient(135deg, rgba(59, 130, 246, .58), rgba(37, 99, 235, .52)); border-radius: 10px; padding: 14px 22px; text-align: center; }"
    new_sub = (".subtitle-overlay { position: relative; width: 100%; max-width: 100%; margin-top: 10px; padding: 12px 16px; "
               "background: linear-gradient(135deg, rgba(59, 130, 246, .58), rgba(37, 99, 235, .52)); border-radius: 10px; "
               "text-align: center; box-sizing: border-box; display: flex; flex-direction: column; justify-content: center; min-height: 0; }\n"
               "@media (max-width: 640px) { .subtitle-overlay { min-height: 0; } }")
    assert old_sub in s, 'subtitle CSS not found'
    s = s.replace(old_sub, new_sub)
    s = re.sub(r'var SUBS = \[.*?\];', 'var SUBS = ' + json.dumps(subs) + ';', s, count=1, flags=re.S)
    s = re.sub(r'var SUBTEXT = \[.*?\];', 'var SUBTEXT = ' + json.dumps(subtext, ensure_ascii=False) + ';', s, count=1, flags=re.S)
    s = re.sub(r'var SCENES = \[.*?\];', 'var SCENES = ' + json.dumps(chapter_list, ensure_ascii=False) + ';', s, count=1, flags=re.S)

    scene_starts = [subs[i][0] for i in SCENE_SENTS]
    scene_files = [f'beifang-scene{j + 1}.jpg' for j in range(len(SCENE_SENTS))]
    scene_divs = ['<div class="scene-bg" id="scene-bg">']
    for j, fname in enumerate(scene_files):
        on = ' on' if j == 0 else ''
        scene_divs.append(f'  <div class="scene{on}" style="background-image: linear-gradient(rgba(0,0,0,.22), rgba(0,0,0,.32)), url(\'{fname}\')"></div>')
    scene_divs.append('</div>')
    s = s.replace('  <div class="player paused" id="player-box">\n    <div class="stage" id="stage">',
                  '  <div class="player paused" id="player-box">\n' + '\n'.join(scene_divs) + '\n    <div class="stage" id="stage">', 1)
    place_js = """
/* Phụ đề luôn nằm dưới khung phát (tách khỏi hình minh hoạ) trên mọi màn hình */
var subSlotEl = document.getElementById('sub-slot');
var subBarEl = document.getElementById('subtitle');
if (subSlotEl && subBarEl && subBarEl.parentNode !== subSlotEl) subSlotEl.appendChild(subBarEl);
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
    assert 'Tong-Ket' not in s and '80 câu' not in s and '16 cảnh' not in s, 'leftover refs'
    assert 'updateSceneBg' in s and 'scene-bg' in s, 'scene code missing'
    assert 'Cách dùng' not in s and 'id="desc-toggle"' not in s, 'how-to text remains'
    listener = """document.getElementById('desc-toggle').addEventListener('click', function() {
  var open = document.getElementById('desc-box').classList.toggle('expanded');
  this.textContent = open ? 'Ẩn bớt' : '…thêm';
});
"""
    assert listener in s, 'desc-toggle listener not found'
    s = s.replace(listener, '')
    assert "getElementById('desc-toggle')" not in s, 'toggle listener remains'
    out = BASE / 'Beifang-TuQuy-Nghe.html'
    out.write_text(s, encoding='utf-8')
    print(f'beifang: page {len(s.encode("utf-8"))} B, audio {dur}, {len(sentences)} sentences, {len(chapters)} chapters, scenes at {scene_starts}')
    print('SCENE_SENTS:', SCENE_SENTS)


if __name__ == '__main__':
    main()
