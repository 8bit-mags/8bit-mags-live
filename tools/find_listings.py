#!/usr/bin/env python3
"""Detect where program listings start in a scanned magazine issue.

Scans the PDF's OCR text layer (via pdftotext -bbox) for "listing start"
marker phrases and reports where the ▶ RUN button belongs, as normalized
page-fraction coordinates ready to paste into a manifest's "anchors".

Usage:
  python tools/find_listings.py <pdf> [--offset N] [--marker "phrase"]...

  --offset N   scan page -> magazine page offset (mag = pdf - N); with it,
               output shows magazine page numbers, as manifests expect.
  --marker     add a marker phrase (repeatable). Defaults cover COMPUTE!'s
               boilerplate printed under every listing title.

Matching is fuzzy per-word (OCR of 1980s newsprint reads COMPUTE! as
COMPUTEI etc.), so marker phrases need not be exact.
"""
import argparse
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build import poppler_path

# Default markers: the instruction blurb COMPUTE! printed at the top of every
# program listing in this era (also used by COMPUTE!'s Gazette).
DEFAULT_MARKERS = [
    'for instructions on entering these listings',
    'refer to computes guide to typing in programs',
    # machine-language listings entered via the MLX utility carry this blurb
    'refer to the mlx article in this issue before entering',
]

WORD_RE = re.compile(r'[^a-z0-9]+')


def norm(word):
    return WORD_RE.sub('', word.lower())


def words_match(a, b):
    if a == b:
        return True
    if len(a) >= 4 and len(b) >= 4:
        return SequenceMatcher(None, a, b).ratio() >= 0.7
    return False


def find_phrase(page_words, phrase):
    """Return list of (start, end) index ranges where phrase matches."""
    target = [norm(w) for w in phrase.split()]
    text = [norm(w) for (w, _) in page_words]
    hits = []
    for i in range(len(text) - len(target) + 1):
        good = sum(1 for j, t in enumerate(target) if words_match(text[i + j], t))
        if good >= max(1, round(len(target) * 0.8)):
            hits.append((i, i + len(target)))
    return hits


def scan(pdf, markers):
    xml = subprocess.run([poppler_path('pdftotext'), '-bbox', str(pdf), '-'],
                         capture_output=True, text=True, encoding='utf-8',
                         errors='replace', check=True).stdout
    # pdftotext -bbox emits XHTML with a default namespace; strip it.
    xml = re.sub(r'xmlns="[^"]*"', '', xml, count=1)
    root = ET.fromstring(xml)
    results = []
    for page_no, page in enumerate(root.iter('page'), start=1):
        pw, ph = float(page.get('width')), float(page.get('height'))
        page_words = [(w.text or '',
                       (float(w.get('xMin')), float(w.get('yMin')),
                        float(w.get('xMax')), float(w.get('yMax'))))
                      for w in page.iter('word')]
        spans = []
        for marker in markers:
            spans += find_phrase(page_words, marker)
        if not spans:
            continue
        # Merge overlapping/nearby hits (multiple markers match the same blurb).
        spans.sort()
        merged = [list(spans[0])]
        for s, e in spans[1:]:
            if s <= merged[-1][1] + 8:
                merged[-1][1] = max(merged[-1][1], e)
            else:
                merged.append([s, e])
        page_hits = []
        for s, e in merged:
            boxes = [b for (_, b) in page_words[s:e]]
            x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
            x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
            page_hits.append({
                'pdfPage': page_no,
                'at': [round((x0 + x1) / 2 / pw, 3), round((y0 + y1) / 2 / ph, 3)],
                'text': ' '.join(w for (w, _) in page_words[s:e]),
            })
        # Different markers can hit the same physical blurb at separated word
        # indices; merge hits whose centers nearly coincide on the page.
        for hit in page_hits:
            near = next((h for h in results if h['pdfPage'] == page_no and
                         abs(h['at'][0] - hit['at'][0]) < 0.08 and
                         abs(h['at'][1] - hit['at'][1]) < 0.08), None)
            if near:
                near['at'] = [round((near['at'][0] + hit['at'][0]) / 2, 3),
                              round((near['at'][1] + hit['at'][1]) / 2, 3)]
                near['text'] += ' / ' + hit['text']
            else:
                results.append(hit)
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pdf')
    ap.add_argument('--offset', type=int, default=None,
                    help='scan-page to magazine-page offset (mag = pdf - N)')
    ap.add_argument('--marker', action='append', default=[],
                    help='marker phrase (repeatable); replaces defaults')
    args = ap.parse_args()

    markers = args.marker or DEFAULT_MARKERS
    for hit in scan(args.pdf, markers):
        mag = hit['pdfPage'] - args.offset if args.offset is not None else None
        loc = f"mag p.{mag} (pdf {hit['pdfPage']})" if mag else f"pdf p.{hit['pdfPage']}"
        print(f"{loc}: {hit['text']!r}")
        anchor = {'at': hit['at']}
        if mag:
            anchor['magPage'] = mag
        print(f"  anchor: {anchor}")


if __name__ == '__main__':
    main()
