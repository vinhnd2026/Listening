"""Measure the subtitle bar height needed for the LONGEST Chen Nan sentence
(pinyin ON, default font size) on desktop and on a phone, then set that as the
fixed min-height for the whole audio, so the frame never changes size while
playing and nothing below it shifts. Short sentences are vertically centred
in the fixed-height bar (flex + justify-content: center).
Run AFTER build_hsk123.py. Patches HSK123-TongKet-Nghe.html in place.
"""
import pathlib, re
from playwright.sync_api import sync_playwright

BASE = pathlib.Path('/home/hatch/workspace/hsk3-listening')
PAGE = BASE / 'HSK123-TongKet-Nghe.html'


def measure(viewport):
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport=viewport)
        pg.goto(f'file://{PAGE}')
        pg.wait_for_timeout(700)
        subs = pg.evaluate("() => SUBS")
        pg.click('#pinyin-btn')
        pg.wait_for_timeout(200)
        heights = []
        for i, (st, _en) in enumerate(subs):
            pg.evaluate(f"() => {{ const p = document.getElementById('player'); p.currentTime = {st + 0.2}; }}")
            pg.wait_for_timeout(60)
            h = pg.evaluate("() => document.getElementById('subtitle').offsetHeight")
            heights.append(h)
        b.close()
    mx = max(heights)
    arg = heights.index(mx)
    return mx, arg, heights


def main():
    d_h, d_i, _ = measure({'width': 960, 'height': 1300})
    m_h, m_i, _ = measure({'width': 390, 'height': 844})
    print(f'desktop max subtitle height: {d_h}px (sentence {d_i})')
    print(f'mobile  max subtitle height: {m_h}px (sentence {m_i})')
    s = PAGE.read_text(encoding='utf-8')
    # base rule (desktop): replace its min-height: 0
    pat_base = re.compile(
        r'(\.subtitle-overlay \{[^}]*min-height: )0(;\s*\})', flags=re.S)
    s2, n1 = pat_base.subn(lambda m: m.group(1) + f'{d_h}px' + m.group(2), s, count=1)
    assert n1 == 1, 'base min-height not found'
    # mobile media query rule
    pat_mob = re.compile(
        r'(@media \(max-width: 640px\) \{ \.subtitle-overlay \{ min-height: )0(;\s*\} \})')
    s3, n2 = pat_mob.subn(lambda m: m.group(1) + f'{m_h}px' + m.group(2), s2, count=1)
    assert n2 == 1, 'mobile min-height not found'
    PAGE.write_text(s3, encoding='utf-8')
    print(f'patched: desktop min-height {d_h}px, mobile min-height {m_h}px')


if __name__ == '__main__':
    main()
