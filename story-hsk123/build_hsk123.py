"""Build the HSK 1-2-3 summary story listening page (HSK123-TongKet-Nghe.html).

Modelled on build_chennan.py (subtitle below the player on all screens,
fixed-height subtitle frame, 8 cartoon scene backgrounds, prose description,
no like/dislike). Chapters are the 17 paragraphs (big headings only) — NOT
the 178 sentences. Audio: HSK123-TongKet-Story__EvanZhao.mp3 (Evan Zhao voice,
narration + free background music). Timings/sentences come from
story-hsk123-subs.json (Whisper-aligned from the stitched narration: main
audio + missing-clip); Vietnamese translations from story-hsk123-vi.json
(178, hand-checked).
Pinyin via pypinyin (whisper-venv) with heteronym fixes; Arabic digits get
one ruby per number with the Chinese-numeral reading. Leading '”' (a split
artifact) is stripped from the displayed Chinese text (and the leading "
from the displayed Vietnamese).
"""
import json, re, pathlib, html as htmlmod, sys
sys.path.insert(0, '/home/hatch/workspace/hsk3-listening')
from build_dialogues import fmt_dur, fmt_mb  # noqa: E402
from pypinyin import lazy_pinyin, Style  # noqa: E402

BASE = pathlib.Path('/home/hatch/workspace/hsk3-listening')
H123 = BASE / 'story-hsk123'

VI = json.load(open(H123 / 'story-hsk123-vi.json', encoding='utf-8'))

CHAPTERS = [
    "Quê nhà ở miền Nam", "Sinh nhật ở quê", "Lên Bắc Kinh học đại học",
    "Bay đến Bắc Kinh", "Trường mới và bạn cùng phòng", "Ngày đầu đi học",
    "Làm gia sư", "Ngữ bạn Lý Minh", "Mùa đông và bị cảm", "Đá bóng",
    "Tiệc lớp", "Một năm sau", "Đi mua sắm", "Chủ nhật và thư viện",
    "Gặp lưu học sinh", "Xe buýt và thời tiết", "Gọi điện về nhà",
]
# first sentence index of each paragraph (17 paragraphs, 178 sentences)
CHAPTER_FIRST = [0, 9, 20, 30, 37, 45, 56, 64, 77, 88, 99, 109, 115, 130, 141, 155, 169]

CN_DIGITS = '零一二三四五六七八九'


def num_to_cn(n):
    if n < 10:
        return CN_DIGITS[n]
    if n < 20:
        return '十' + (CN_DIGITS[n % 10] if n % 10 else '')
    return CN_DIGITS[n // 10] + '十' + (CN_DIGITS[n % 10] if n % 10 else '')


# heteronym fixes: sentence index -> {CJK-char index: correct pinyin}
# pypinyin gives zhǎng for 头发很长 (should be cháng) and dé for complement 得
# (说得/笑得/跑得/唱得/过得 — should be neutral de); it already handles 觉得 (de)
# and 长高 (zhǎng) correctly.
HETERO = {
    40: {14: 'cháng'},
    41: {14: 'de'},
    55: {7: 'de'},
    90: {19: 'de'},
    104: {16: 'de'},
    172: {5: 'de'},
}


def ruby_hsk123(zh, sent_idx):
    # lazy_pinyin tokenises the input: ““ is dropped, a digit run ("35") and
    # a Latin run ("AA") each yield ONE entry, so a whole-string call cannot
    # be zipped with the characters. Split into CJK / non-CJK runs instead:
    # a pure CJK run yields exactly one pinyin per character (word-level
    # heteronym resolution inside the run is preserved).
    fix = HETERO.get(sent_idx, {})
    out = []
    ci = 0  # CJK char index (for heteronym fixes)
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
    d = json.load(open(BASE / 'story-hsk123-subs.json', encoding='utf-8'))
    sentences = d['sentences']
    subs = d['subs']
    total = d['total']
    assert len(sentences) == len(subs) == len(VI) == 178, (len(sentences), len(VI))
    assert len(CHAPTERS) == len(CHAPTER_FIRST) == 17
    mp3 = BASE / 'HSK123-TongKet-Story__EvanZhao.mp3'
    size = mp3.stat().st_size
    # Hiển thị thời lượng thật của file mp3, không phải thời lượng lời thoại
    import subprocess as _sp
    _r = _sp.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                  '-of', 'csv=p=0', str(mp3)], capture_output=True, text=True)
    dur = fmt_dur(float(_r.stdout.strip())) if _r.returncode == 0 else fmt_dur(total)

    display = [s.lstrip('”') for s in sentences]
    display_vi = [v.lstrip('"') for v in VI]
    subtext = [{'zh': ruby_hsk123(z, i), 'vi': display_vi[i]} for i, z in enumerate(display)]
    chapters = [{'t': subs[f][0], 'title': CHAPTERS[k]} for k, f in enumerate(CHAPTER_FIRST)]

    story = (BASE / 'Bai-Hoc-Tong-Ket-HSK3-Nghe.html').read_text(encoding='utf-8')
    s = story
    s = s.replace('<title>HSK 3 — Bài Tổng Kết · Nghe truyện (80 câu)</title>',
                  '<title>HSK 1-2-3 — Truyện Lâm Tiểu Mai · Nghe truyện (178 câu)</title>')
    s = s.replace('src="HSK3-TongKet-Story__4.mp3"', 'src="HSK123-TongKet-Story__EvanZhao.mp3"')
    # Ghi công nhạc nền ở cuối trang (không để trong phần tóm tắt) — Heartwarming là CC BY 4.0, cần ghi công
    s = s.replace('<audio id="player" preload="metadata" src="HSK123-TongKet-Story__EvanZhao.mp3"></audio>',
                  '<p style="text-align:center; color:#94a3b8; font-size:12px; margin: 28px 0 4px;">Nhạc nền: “Heartwarming” của Kevin MacLeod (incompetech.com, CC BY 4.0); “Pop on a Sunny Morning Square” (Otomusu, miễn phí).</p>\n<audio id="player" preload="metadata" src="HSK123-TongKet-Story__EvanZhao.mp3"></audio>')
    s = s.replace('<h1 class="video-title">HSK 3 — Bài Tổng Kết · Nghe truyện</h1>',
                  '<h1 class="video-title">HSK 1-2-3 — Truyện Lâm Tiểu Mai · Nghe truyện</h1>')
    anchor = '  </div>\n\n  <h1 class="video-title">HSK 1-2-3 — Truyện Lâm Tiểu Mai · Nghe truyện</h1>'
    assert anchor in s, 'player close anchor not found'
    s = s.replace(anchor, '  </div>\n  <div id="sub-slot"></div>\n\n  <h1 class="video-title">HSK 1-2-3 — Truyện Lâm Tiểu Mai · Nghe truyện</h1>', 1)
    s = s.replace('<p class="meta-line">80 câu · 16 cảnh · 10:12 · MP3 · 7,1 MB</p>',
                  f'<p class="meta-line">178 câu · 17 đề mục · {dur} · MP3 · {fmt_mb(size)} MB · Giọng Evan Zhao</p>')
    s = s.replace('<div class="channel-sub">@vinhhsk · Luyện nghe HSK 3</div>',
                  '<div class="channel-sub">@vinhhsk · Truyện HSK 1-2-3</div>')
    s = s.replace('href="HSK3-TongKet-Story__4.mp3" download', 'href="HSK123-TongKet-Story__EvanZhao.mp3" download')
    s = s.replace('<span id="dur-time">10:12</span>', f'<span id="dur-time">{dur}</span>')
    s = s.replace('<div class="desc-meta">80 câu · 16 cảnh · dùng đủ toàn bộ từ vựng HSK 3 — bản nghe của bài văn tổng kết.</div>',
                  '<div class="desc-meta">Lâm Tiểu Mai là một cô gái miền Nam lên Bắc Kinh học đại học. Từ làng quê yên tĩnh đến thành phố đông đúc, cô học cách tự sống một mình: đi xe buýt, đi mua sắm, làm gia sư, luyện tiếng phổ thông với ngữ bạn Lý Minh. Có những ngày đông lạnh đến run người, có những trận bóng đá thua rồi lại thắng, có cả những lần nhớ nhà đến không ngủ được. Nhưng từng chút một, cô trưởng thành hơn, tự tin hơn, và cuối cùng gọi điện về nhà báo tin: cuộc sống ở thành phố mới ngày càng tốt hơn.</div>')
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
                  '<p>Nguồn truyện: truyện tổng kết HSK 1-2-3 (từ mới trong các file Excel của vinhnd2026/HSK1, HSK2, HSK3) — bản nghe giọng Evan Zhao.</p>')
    s = s.replace('/* Phụ lục 16 cảnh kiểu chapters: bấm để nhảy tới, cảnh đang nghe được tô sáng */',
                  '/* Phụ lục 17 đề mục kiểu chapters: bấm để nhảy tới, đề mục đang nghe được tô sáng */')
    # Phụ đề LUÔN nằm dưới khung phát (tách khỏi hình minh hoạ) trên mọi màn hình,
    # khung cao cố định (min-height được đo theo câu dài nhất, xem patch_sub_height.py)
    old_sub = ".subtitle-overlay { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); max-width: 88%; width: max-content; background: linear-gradient(135deg, rgba(59, 130, 246, .58), rgba(37, 99, 235, .52)); border-radius: 10px; padding: 14px 22px; text-align: center; }"
    new_sub = (".subtitle-overlay { position: relative; width: 100%; max-width: 100%; margin-top: 10px; padding: 12px 16px; "
               "background: linear-gradient(135deg, rgba(59, 130, 246, .58), rgba(37, 99, 235, .52)); border-radius: 10px; "
               "text-align: center; box-sizing: border-box; display: flex; flex-direction: column; justify-content: center; min-height: 0; }\n"
               "@media (max-width: 640px) { .subtitle-overlay { min-height: 0; } }")
    assert old_sub in s, 'subtitle CSS not found'
    s = s.replace(old_sub, new_sub)
    s = re.sub(r'var SUBS = \[.*?\];', 'var SUBS = ' + json.dumps(subs) + ';', s, count=1, flags=re.S)
    s = re.sub(r'var SUBTEXT = \[.*?\];', 'var SUBTEXT = ' + json.dumps(subtext, ensure_ascii=False) + ';', s, count=1, flags=re.S)
    s = re.sub(r'var SCENES = \[.*?\];', 'var SCENES = ' + json.dumps(chapters, ensure_ascii=False) + ';', s, count=1, flags=re.S)

    # Scene backgrounds: 34 cartoon images, two per chapter (start + midpoint),
    # switched by time. Scenes 1-17 = chapter starts, 18-34 = chapter midpoints.
    mid_first = [4, 14, 24, 33, 40, 50, 59, 70, 82, 93, 103, 111, 122, 135, 147, 161, 173]
    pairs = []
    for k, f in enumerate(CHAPTER_FIRST):
        pairs.append((subs[f][0], f'hsk123-scene{k + 1}.jpg'))
    for k, m in enumerate(mid_first):
        pairs.append((subs[m][0], f'hsk123-scene{18 + k}.jpg'))
    pairs.sort(key=lambda p: p[0])
    scene_starts = [p[0] for p in pairs]
    scene_files = [p[1] for p in pairs]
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
    out = BASE / 'HSK123-TongKet-Nghe.html'
    out.write_text(s, encoding='utf-8')
    print(f'hsk123: page {len(s.encode("utf-8"))} B, audio {dur}, {len(sentences)} sentences, {len(chapters)} chapters, scenes at {scene_starts}')


if __name__ == '__main__':
    main()
