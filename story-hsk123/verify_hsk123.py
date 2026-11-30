#!/usr/bin/env python3
"""Verify the HSK123 page in Playwright (desktop + mobile):
- page loads, no JS errors
- subtitle bar height is CONSTANT across sentences (desktop 180px, mobile 319px)
- scenes switch by chapter
- audio plays and duration is ~714.87s
- controls all on one line on mobile
"""
import pathlib
from playwright.sync_api import sync_playwright

BASE = pathlib.Path('/home/hatch/workspace/hsk3-listening')
PAGE = BASE / 'HSK123-TongKet-Nghe.html'


def check(viewport, label):
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport=viewport)
        errors = []
        pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto(f'file://{PAGE}')
        pg.wait_for_timeout(900)
        dur = pg.evaluate("() => { const a = document.getElementById('player'); return a.duration; }")
        subs = pg.evaluate("() => SUBS")
        # turn pinyin ON, then sample subtitle heights across sentences
        pg.click('#pinyin-btn')
        pg.wait_for_timeout(200)
        heights = []
        for i in (0, 8, 22, 93, 136, 176):
            st = subs[i][0]
            pg.evaluate(f"() => {{ document.getElementById('player').currentTime = {st + 0.2}; }}")
            pg.wait_for_timeout(80)
            h = pg.evaluate("() => document.getElementById('subtitle').offsetHeight")
            heights.append(h)
        # scene switching: seek to chapter starts, read the bg image
        scenes = []
        for t in (0, 142.54, 299.52, 510.96, 667.52):
            pg.evaluate(f"() => {{ document.getElementById('player').currentTime = {t + 0.2}; }}")
            pg.wait_for_timeout(120)
            bg = pg.evaluate("() => document.getElementById('stage').style.backgroundImage")
            scenes.append(bg.split('/')[-1].replace('\")', '') if bg else '?')
        # play/pause + ripple
        pg.click('#play-btn')
        pg.wait_for_timeout(400)
        playing = pg.evaluate("() => !document.getElementById('player').paused")
        # controls row: check buttons share one line (mobile)
        row = pg.evaluate("""() => {
            const c = document.querySelector('.controls');
            const r = c.getBoundingClientRect();
            const btns = [...c.querySelectorAll('button')].map(b => b.getBoundingClientRect());
            const tops = new Set(btns.map(x => Math.round(x.top)));
            return {h: Math.round(r.height), tops: [...tops].length, n: btns.length};
        }""")
        b.close()
    print(f'[{label}] duration={dur:.2f}s subs={len(subs)} heights={heights} '
          f'scenes={scenes} playing={playing} controls={row} errors={errors}')


check({'width': 960, 'height': 1300}, 'desktop')
check({'width': 390, 'height': 844}, 'mobile')
print('DONE')
