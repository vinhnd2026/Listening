#!/usr/bin/env python3
"""Add tap-on-subtitle to pause/play (with ripple) to all listening pages.

The subtitle (#subtitle) is moved below the player into #sub-slot on the
story pages (HSK123, Chen Nan) and dialogue 01, so tapping it did nothing
(the stage click handler only covers the image). On dialogues 02-07 the
subtitle stays inside #stage, so a tap there already bubbled to the stage —
the new handler stopPropagation()s so it does not double-toggle there.

Also changes .subtitle-overlay from position: static to position: relative
on the below-player pages, so the ripple (position: absolute) is placed
relative to the subtitle bar itself. Layout is unchanged (relative keeps
the element in normal flow).
"""
import pathlib, re

BASE = pathlib.Path('/home/hatch/workspace/hsk3-listening')
PAGES = ['Bai-Hoc-Tong-Ket-HSK3-Nghe.html', 'HSK123-TongKet-Nghe.html',
         'HSK3-ChenNan-Nghe.html',
         '01-mua-sam.html', '02-ga-tau.html', '03-nha-hang.html',
         '04-san-bay.html', '05-benh-vien.html', '06-hoi-duong.html',
         '07-khach-san.html']

ANCHOR = """stage.addEventListener('dblclick', function(e) {
  if (e.target.closest('.controls')) return;
  if (tapTimer) { clearTimeout(tapTimer); tapTimer = null; }
  if (document.fullscreenElement) { document.exitFullscreen(); }
  else { enterFullscreen(); }
});"""

ADD = ANCHOR + """
/* Chạm vào phụ đề cũng pause/play như chạm vào ảnh (kèm ripple tại điểm chạm) */
var subBar = document.getElementById('subtitle');
function spawnRippleIn(el, e) {
  var r = el.getBoundingClientRect();
  var ring = document.createElement('span');
  ring.className = 'ripple-ring';
  ring.style.left = (e.clientX - r.left) + 'px';
  ring.style.top = (e.clientY - r.top) + 'px';
  el.appendChild(ring);
  setTimeout(function() { ring.remove(); }, 850);
}
subBar.addEventListener('click', function(e) {
  e.stopPropagation();
  spawnRippleIn(subBar, e);
  if (tapTimer) return; /* second tap of a double-tap: wait for dblclick */
  tapTimer = setTimeout(function() { tapTimer = null; togglePlay(); }, 250);
});
subBar.addEventListener('dblclick', function(e) {
  e.stopPropagation();
  if (tapTimer) { clearTimeout(tapTimer); tapTimer = null; }
  if (document.fullscreenElement) { document.exitFullscreen(); }
  else { enterFullscreen(); }
});"""

for name in PAGES:
    p = BASE / name
    s = p.read_text(encoding='utf-8')
    if 'spawnRippleIn' in s:
        print(f'{name}: already patched, skip')
        continue
    assert ANCHOR in s, f'{name}: stage dblclick anchor not found'
    s = s.replace(ANCHOR, ADD, 1)
    # below-player pages use position: static for the caption bar; make it
    # relative so the ripple is positioned inside the bar (layout unchanged)
    s = s.replace('.subtitle-overlay { position: static;',
                  '.subtitle-overlay { position: relative;', 1)
    p.write_text(s, encoding='utf-8')
    print(f'{name}: patched')

# Keep future rebuilds correct: the story/dialogue build scripts set the
# below-player caption bar to position: static — change it to relative.
for script in ['build_chennan.py', 'story-hsk123/build_hsk123.py',
               'build_sample01.py']:
    p = BASE / script
    if not p.exists():
        print(f'{script}: not found, skip')
        continue
    s = p.read_text(encoding='utf-8')
    if 'position: static; width: 100%' in s:
        s = s.replace('".subtitle-overlay { position: static; width: 100%',
                      '".subtitle-overlay { position: relative; width: 100%', 1)
        p.write_text(s, encoding='utf-8')
        print(f'{script}: CSS updated to position: relative')
    else:
        print(f'{script}: no static subtitle CSS found (ok if it keeps the overlay)')
print('DONE')
