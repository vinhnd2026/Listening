"""Build the Chen Nan story listening page (HSK3-ChenNan-Nghe.html).

Modelled on build_sample01.py (bottom subtitle, fixed-width frame, mobile
caption bar below the player, 4 cartoon scene backgrounds, short description).
Chapters are the 13 paragraphs (big headings only) — NOT the 73 sentences.
Audio: HSK3-ChenNan-Story__Yu.mp3 (Yu voice + ElevenLabs music bed).
Timings/sentences come from story-yu-subs.json (Whisper-verified).
Pinyin via pypinyin (whisper-venv) with 3 heteronym fixes; Arabic digits
(5/35/39) get one ruby per number with the Chinese-numeral reading.
Leading '”' (a split artifact of the quoted “加油！加油！”) is stripped from
the displayed Chinese text. Vietnamese translations are hand-written below.
"""
import json, re, pathlib, html as htmlmod, sys
sys.path.insert(0, '/home/hatch/workspace/hsk3-listening')
from build_dialogues import fmt_dur, fmt_mb  # noqa: E402
from pypinyin import lazy_pinyin, Style  # noqa: E402

BASE = pathlib.Path('/home/hatch/workspace/hsk3-listening')

VI = [
    "Tôi tên là Trần Nam, trước đây sống ở nông thôn miền Nam.",
    "Quê tôi ở bên núi, sau nhà là cánh đồng rộng, tôi học tiểu học ở trong làng.",
    "Cuộc sống ở đó rất yên tĩnh, nhưng cửa hàng không nhiều, giao thông cũng không tiện lắm.",
    "Bây giờ, tôi đến thành phố miền Bắc học đại học, môi trường ở đây hoàn toàn khác, thành phố rất náo nhiệt, cửa hàng nhiều, người rất đông.",
    "Trường ở phía bắc thành phố, nhà ga ở phía đông, thư viện ở phía tây, phòng học ở trong một tòa nhà mới ở phía bắc.",
    "Bạn cùng phòng của tôi tên là Vương Cường, cậu ấy là bạn học của tôi, cũng là bạn luyện nói của tôi.",
    "Cậu ấy rất cao, cao hơn tôi nhiều, tôi thấp hơn cậu ấy một chút.",
    "Cậu ấy rất đẹp trai, mắt to, tóc dài, da trắng, mặc một chiếc áo phông vàng, trông rất khỏe khoắn.",
    "Nhưng cậu ấy hơi béo, tôi thì gầy hơn, cậu ấy bảo tôi nên chạy bộ nhiều hơn.",
    "Lúc Vương Cường mới đến, tiếng phổ thông chưa chuẩn lắm, nhưng cậu ấy rất cố gắng, bây giờ nói ngày càng rõ.",
    "Trước đây cậu ấy thường nói sai, hỏi tôi: \"Từ này nghĩa là gì?\"",
    "Tôi giới thiệu chi tiết trước, rồi dùng cách nhập bằng tay viết trên điện thoại cho cậu ấy xem.",
    "Cậu ấy vừa thấy từ mới là tra ngay, tiến bộ rất nhanh.",
    "Cậu ấy rất giỏi công nghệ, lên mạng, đăng ký, nạp tiền đều biết.",
    "Cậu ấy giúp tôi làm một cái thẻ, còn dạy tôi dùng WeChat gửi tin nhắn.",
    "Một buổi sáng, tôi phải đi làm thẻ xe buýt.",
    "Máy bán vé ở lối vào nhà ga, phía trước là máy bán vé tự động.",
    "Tôi bỏ tiền xu vào, lúc quẹt thẻ thì máy hỏng, nhân viên nói: \"Bạn có thể đến cửa trước hỏi, cũng có thể đến cửa sau tìm người.\"",
    "Trên xe rất đông, mọi người nhường ghế cho nhau.",
    "Khi người già lên xe, người trẻ lập tức đứng dậy.",
    "Lúc tôi xuống xe, thật trùng hợp, gặp một người quen.",
    "Ngày thứ ba sau khai giảng, trời rất nóng, nhiệt độ khoảng 35 độ.",
    "Ban ngày rất nóng, buổi tối rất mát mẻ.",
    "Tôi đi cửa hàng mua đồ trước, thấy một loại sữa tươi và bánh ngọt, muốn mua về mời khách.",
    "Ông chủ nói giá, tôi mặc cả với ông ấy, kết quả rẻ đi một chút.",
    "Về phòng, tôi đặt bánh lên bàn, mang cho bạn cùng phòng ăn.",
    "Không lâu sau, lớp chúng tôi sẽ tổ chức buổi gặp mặt.",
    "Mọi người thống nhất dùng hình thức AA, mỗi người tự trả phần của mình, không cần một người mời khách.",
    "Vương Cường là vị khách nhiệt tình nhất, cậu ấy mang theo quà, còn nói: \"Có đi có lại, sau này các bạn cũng phải đến nhà tôi.\"",
    "Lúc gặp mặt, mọi người trò chuyện bằng tiếng phổ thông, không khí đặc biệt náo nhiệt.",
    "Có một bạn kéo đàn nhị, biểu diễn rất hay, tiếng đàn nhị rất dễ nghe.",
    "Sau đó, tôi tìm được một công việc gia sư.",
    "Học sinh tuổi không lớn, học phí không cao, nhưng yêu cầu rất nghiêm, cần giảng bài chi tiết.",
    "Tôi không được lười, phải nghiêm túc, tập trung.",
    "Học sinh hỏi, tôi trả lời rõ ràng.",
    "Em ấy nói: \"Thầy ơi, thầy giảng rất dễ hiểu.\"",
    "Trong lòng tôi rất thoải mái, cũng cảm thấy mình ngày càng có thực lực.",
    "Vào mùa đông, trời ngày càng lạnh.",
    "Dự báo thời tiết nói ngày mai sẽ có tuyết, nhiệt độ rất thấp, chỉ khoảng âm 5 độ.",
    "Trước đây ở miền Nam, tôi rất ít thấy tuyết, mùa đông năm ngoái mới lần đầu thấy tuyết.",
    "Lúc gió thổi, đặc biệt lạnh, mọi người đều mặc quần áo rất dày.",
    "Mùa xuân ấm áp, mùa hè rất nóng, thường xuyên mưa, mùa thu mát mẻ, thời tiết thường rất tốt.",
    "Khi bão đến, mưa rất to, gió thổi rất mạnh, trường cho nghỉ học.",
    "Một hôm, tôi bị cảm, sốt, đau đầu, đầu rất đau, nhiệt độ cơ thể 39 độ.",
    "Tôi đo nhiệt độ, ăn không ngon, không muốn ăn, còn bị tiêu chảy.",
    "Tôi rất lo, lập tức bắt taxi đi bệnh viện khám.",
    "Bác sĩ hỏi tôi: \"Cháu đau ở đâu?\"",
    "Đau mấy ngày rồi?",
    "Tôi nói: \"Đau đầu, hôm qua đã bắt đầu đau.\"",
    "Bác sĩ bảo tôi tiêm, uống thuốc, dặn tôi nghỉ ngơi vài ngày, đừng quá căng thẳng.",
    "Lúc tiêm, tôi vừa thấy kim là căng thẳng, nhưng bác sĩ rất dịu dàng.",
    "Sau khi về nhà, tôi uống sữa, uống thuốc, ngủ một giấc, thấy dễ chịu hơn nhiều.",
    "Sau khi khỏi cảm, tôi càng chú ý sức khỏe, không thức khuya nữa.",
    "Chúng tôi đều thích bóng đá, là những cổ động viên thực thụ.",
    "Lúc World Cup, truyền hình trực tiếp rất hấp dẫn.",
    "Đội chúng tôi ủng hộ rất mạnh, cầu thủ đá rất hay, kỹ thuật cũng tốt.",
    "Khi trận đấu kết thúc, mọi người cùng hô: \"Cố lên!\"",
    "Cố lên!",
    "Có một lần, đội chúng tôi thua trước, sau lại thắng, kết quả mọi người đều rất vui.",
    "Đội trưởng nói: \"May mắn cũng rất quan trọng, nhưng quan trọng nhất là giúp đỡ lẫn nhau.\"",
    "Thua cũng đừng buồn, thắng cũng đừng kiêu ngạo.",
    "Trước buổi gặp mặt, chúng tôi đã đặt phòng trước khoảng một tuần, còn hỏi mọi người: cuối tuần đi chạy bộ hay nghỉ ngơi?",
    "Mọi người nói, có thể mưa, ở trong phòng trò chuyện thì tốt hơn.",
    "Đây là một cơ hội rất tốt, để mọi người hiểu nhau hơn.",
    "Bây giờ, cuộc sống của tôi ngày càng tốt hơn.",
    "Tôi hiểu thành phố này, cũng quen với cuộc sống ở đây.",
    "Trước đây tôi thấy nhiều việc rất khó, bây giờ thấy dễ hơn nhiều.",
    "Khi một mình ra ngoài, tôi xem bản đồ trước, chỗ xa trường thì đi xe, chỗ gần thì đi bộ.",
    "Đi vệ sinh, đi thang máy, đi thang cuốn đều rất tiện.",
    "Thang máy ở bên trái, thang cuốn ở bên phải, nhà vệ sinh ở tầng dưới, xuống lầu là tìm thấy.",
    "Cuối cùng, tôi muốn nói: một người đến thành phố mới, nhất định sẽ gặp nhiều khó khăn, nhưng chỉ cần cố gắng, mọi thứ sẽ tốt lên ngay.",
    "Các bạn cũng nên như vậy: đừng lười, đừng sợ, hỏi nhiều, học nhiều, kết bạn nhiều.",
    "Sau này, các bạn cũng sẽ nói: \"Cuộc sống ở đây tốt như trước, thậm chí còn tốt hơn!\"",
]

CHAPTERS = [
    "Quê nhà ở miền Nam", "Trường mới và bạn cùng phòng",
    "Vương Cường luyện tiếng phổ thông", "Đi làm thẻ xe buýt",
    "Ngày nóng và đi mua đồ", "Buổi gặp mặt của lớp", "Làm gia sư",
    "Mùa đông và tuyết", "Bị cảm và đi khám", "Bóng đá và World Cup",
    "Đặt phòng cho buổi gặp mặt", "Cuộc sống ngày càng tốt", "Lời nhắn cuối",
]
# first sentence index of each paragraph (from Story.txt)
CHAPTER_FIRST = [0, 4, 9, 15, 21, 26, 31, 37, 43, 53, 61, 64, 70]

CN_DIGITS = '零一二三四五六七八九'


def num_to_cn(n):
    if n < 10:
        return CN_DIGITS[n]
    if n < 20:
        return '十' + (CN_DIGITS[n % 10] if n % 10 else '')
    return CN_DIGITS[n // 10] + '十' + (CN_DIGITS[n % 10] if n % 10 else '')


# heteronym fixes: sentence index -> {CJK-char index: correct pinyin}
# 7: 头发很长 -> cháng (pypinyin gives zhǎng for both 长)
# 15: 我得去 -> děi (pypinyin gives dé)
# 44: 我量了体温 -> liáng (pypinyin gives liàng)
HETERO = {7: {12: 'cháng'}, 15: {5: 'děi'}, 44: {1: 'liáng'}}


def ruby_chennan(zh, sent_idx):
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
    d = json.load(open(BASE / 'story-yu-subs.json', encoding='utf-8'))
    sentences = d['sentences']
    subs = d['subs']
    total = d['total']
    assert len(sentences) == len(subs) == len(VI) == 73, (len(sentences), len(VI))
    assert len(CHAPTERS) == len(CHAPTER_FIRST) == 13
    mp3 = BASE / 'HSK3-ChenNan-Story__Yu.mp3'
    size = mp3.stat().st_size
    # Hiển thị thời lượng thật của file mp3 (gồm đuôi nhạc dài thêm sau câu cuối),
    # không phải thời lượng lời thoại (subs total)
    import subprocess as _sp
    _r = _sp.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                  '-of', 'csv=p=0', str(mp3)], capture_output=True, text=True)
    dur = fmt_dur(float(_r.stdout.strip())) if _r.returncode == 0 else fmt_dur(total)

    display = [s.lstrip('”') for s in sentences]
    subtext = [{'zh': ruby_chennan(z, i), 'vi': VI[i]} for i, z in enumerate(display)]
    chapters = [{'t': subs[f][0], 'title': CHAPTERS[k]} for k, f in enumerate(CHAPTER_FIRST)]

    story = (BASE / 'Bai-Hoc-Tong-Ket-HSK3-Nghe.html').read_text(encoding='utf-8')
    s = story
    s = s.replace('<title>HSK 3 — Bài Tổng Kết · Nghe truyện (80 câu)</title>',
                  '<title>HSK 3 — Truyện Trần Nam · Nghe truyện (73 câu)</title>')
    s = s.replace('src="HSK3-TongKet-Story__4.mp3"', 'src="HSK3-ChenNan-Story__Yu.mp3"')
    # Ghi công nhạc nền ở cuối trang (không để trong phần tóm tắt) — Heartwarming là CC BY 4.0, cần ghi công
    s = s.replace('<audio id="player" preload="metadata" src="HSK3-ChenNan-Story__Yu.mp3"></audio>',
                  '<p style="text-align:center; color:#94a3b8; font-size:12px; margin: 28px 0 4px;">Nhạc nền: đoạn “Trường học, bạn bè” — “Heartwarming” của Kevin MacLeod (incompetech.com, CC BY 4.0); đoạn “Cuộc sống thành phố” — “Pop on a Sunny Morning Square” (Otomusu, miễn phí).</p>\n<audio id="player" preload="metadata" src="HSK3-ChenNan-Story__Yu.mp3"></audio>')
    s = s.replace('<h1 class="video-title">HSK 3 — Bài Tổng Kết · Nghe truyện</h1>',
                  '<h1 class="video-title">HSK 3 — Truyện Trần Nam · Nghe truyện</h1>')
    anchor = '  </div>\n\n  <h1 class="video-title">HSK 3 — Truyện Trần Nam · Nghe truyện</h1>'
    assert anchor in s, 'player close anchor not found'
    s = s.replace(anchor, '  </div>\n  <div id="sub-slot"></div>\n\n  <h1 class="video-title">HSK 3 — Truyện Trần Nam · Nghe truyện</h1>', 1)
    s = s.replace('<p class="meta-line">80 câu · 16 cảnh · 10:12 · MP3 · 7,1 MB</p>',
                  f'<p class="meta-line">73 câu · 13 đề mục · {dur} · MP3 · {fmt_mb(size)} MB · Giọng Yu</p>')
    s = s.replace('<div class="channel-sub">@vinhhsk · Luyện nghe HSK 3</div>',
                  '<div class="channel-sub">@vinhhsk · Truyện HSK 3</div>')
    s = s.replace('href="HSK3-TongKet-Story__4.mp3" download', 'href="HSK3-ChenNan-Story__Yu.mp3" download')
    s = s.replace('<span id="dur-time">10:12</span>', f'<span id="dur-time">{dur}</span>')
    s = s.replace('<div class="desc-meta">80 câu · 16 cảnh · dùng đủ toàn bộ từ vựng HSK 3 — bản nghe của bài văn tổng kết.</div>',
                  '<div class="desc-meta">Trần Nam lớn lên ở một làng quê miền Nam yên tĩnh, nơi sau nhà là cánh đồng rộng. Rời quê lên thành phố miền Bắc học đại học, cậu bước vào một thế giới hoàn toàn khác: náo nhiệt, đông đúc và đầy những điều mới lạ. Ở đó cậu gặp Vương Cường, người bạn cùng phòng cao lớn, cùng nhau luyện tiếng phổ thông, đi xe buýt, đi mua sắm, mở tiệc với cả lớp và đi làm gia sư. Mùa đông đầu tiên, cậu run rẩy trong tuyết rơi rồi bị cảm phải vào bệnh viện, nhưng những ngày ấy dạy cậu cách tự chăm sóc mình; đến cuối câu chuyện, cậu đã quen với thành phố mới và cuộc sống ngày càng tốt hơn.</div>')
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
                  '<p>Nguồn truyện: truyện Trần Nam (HSK 3) — bản nghe giọng Yu, nhạc nền ElevenLabs.</p>')
    s = s.replace('/* Phụ lục 16 cảnh kiểu chapters: bấm để nhảy tới, cảnh đang nghe được tô sáng */',
                  '/* Phụ lục 13 đề mục kiểu chapters: bấm để nhảy tới, đề mục đang nghe được tô sáng */')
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

    # Scene backgrounds: 16 cartoon images, two per scene segment (start +
    # midpoint), switched by time. Scenes 1-8 = the original 8, 9-16 = midpoints.
    _starts = [subs[0][0], subs[4][0], subs[15][0], subs[26][0],
               subs[31][0], subs[37][0], subs[53][0], subs[61][0]]
    _files = ['chennan-scene1.jpg', 'chennan-scene2.jpg', 'chennan-scene5.jpg',
              'chennan-scene6.jpg', 'chennan-scene7.jpg', 'chennan-scene3.jpg',
              'chennan-scene4.jpg', 'chennan-scene8.jpg']
    _total = total
    pairs = list(zip(_starts, _files))
    for k in range(8):
        _end = _starts[k + 1] if k < 7 else _total
        pairs.append((round((_starts[k] + _end) / 2, 2), f'chennan-scene{9 + k}.jpg'))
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
    out = BASE / 'HSK3-ChenNan-Nghe.html'
    out.write_text(s, encoding='utf-8')
    print(f'chennan: page {len(s.encode("utf-8"))} B, audio {dur}, {len(sentences)} sentences, {len(chapters)} chapters, scenes at {scene_starts}')


if __name__ == '__main__':
    main()
