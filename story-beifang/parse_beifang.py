#!/usr/bin/env python3
"""Parse story-beifang/new_106.txt into sentences + translations.

The txt file has 5 chapters (### Chương N: title), each with Chinese text
followed by a Vietnamese translation in a blockquote (> **Bản dịch:**).
Chinese sentences split on 。？！ (per paragraph, keeps the ending mark).
Vietnamese sentences split on . ! ? — but a ! or ? inside double quotes
(e.g. hô vang "Cố lên!") is NOT a sentence boundary; the real boundary is
the . after the closing quote. Protect those before splitting.
Output: story-beifang-sents.json {sentences, chapters, chapter_first} and
story-beifang-vi.json [translations, 1:1 aligned].
"""
import json, re

BASE = '/home/hatch/workspace/hsk3-listening/story-beifang'
text = open(f'{BASE}/new_106.txt', encoding='utf-8').read()
parts = re.split(r'### Chương \d+: ', text)
assert len(parts) == 6, len(parts)

chapters = []
chapter_first = []
sentences = []
translations = []


def split_vi(s):
    # A ! or ? inside quotes is a sentence boundary when the quoted
    # utterance ends there (e.g. "Xin lỗi cậu!" – ông vội nói.) — the
    # naive split handles those correctly and they align 1:1 with the
    # Chinese fragments. The ONLY case to protect is when the quoted
    # mark is followed by ". (quote + period), i.e. the whole sentence
    # ends right after the quote (e.g. hô vang "Cố lên!".): there the
    # ! is not a boundary, the . is. Protect just that pattern.
    s = s.replace('!".', '\x01".').replace('?".', '\x02".')
    out = re.findall(r'[^.!?]+[.!?]', s)
    out = [x.replace('\x01', '!').replace('\x02', '?').strip() for x in out]
    return [x for x in out if x]


for ci, part in enumerate(parts[1:], 6 - 5):
    title = part.split('\n', 1)[0].strip()
    chapters.append(title)
    zh_part = part.split('> **Bản dịch:**')[0]
    zh_lines = [l.strip() for l in zh_part.split('\n')
                if l.strip() and not l.strip().startswith('#')]
    # first line is the title (no sentence-ending mark); skip it
    zh_text = '\n'.join(zh_lines[1:])
    vi_part = part.split('> **Bản dịch:**', 1)[1]
    vi_lines = [l.lstrip('> ').strip() for l in vi_part.split('\n')
                if l.strip().startswith('>')]
    vi_text = ' '.join(vi_lines)
    zh_sents = re.findall(r'[^。？！]+[。？！]', zh_text)
    # strip a leading newline/space artifact (paragraph breaks leave '\n' at the start)
    zh_sents = [s.strip() for s in zh_sents]
    vi_sents = split_vi(vi_text)
    assert len(zh_sents) == len(vi_sents), (
        f'Ch{ci} {title}: zh {len(zh_sents)} != vi {len(vi_sents)}')
    chapter_first.append(len(sentences))
    sentences.extend(zh_sents)
    translations.extend(vi_sents)
    print(f'Ch{ci} {title}: {len(zh_sents)} sentences', flush=True)

print(f'TOTAL: {len(sentences)} sentences, chapters at {chapter_first}', flush=True)
json.dump({'sentences': sentences, 'chapters': chapters,
           'chapter_first': chapter_first},
          open(f'{BASE}/story-beifang-sents.json', 'w'), ensure_ascii=False)
json.dump(translations, open(f'{BASE}/story-beifang-vi.json', 'w'),
          ensure_ascii=False)
print('DONE', flush=True)
