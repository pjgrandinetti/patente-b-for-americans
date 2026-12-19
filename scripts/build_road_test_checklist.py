#!/usr/bin/env python3
"""A printed checklist of the road test practice, in Italian, for a driving
instructor to correct with a pen.

It reads the topics and cards from public_html/app.js, so it always matches
the app, and writes a PDF of lists: each topic with the examiner's sentences
and the situations, then the questions with the short answers the app gives,
then four questions for the instructor. The default output is in private/,
which is not part of the repository.

    python3 scripts/build_road_test_checklist.py [--en] [OUT.pdf]

--en writes the same document in English, for proofreading, to
private/road-test-checklist-en.pdf.

It needs node, and a Chromium binary to print the page: CHROME=/path/to/chrome,
or the Playwright headless shell in ~/Library/Caches/ms-playwright.
"""
import glob, html, json, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGS = [a for a in sys.argv[1:] if a != '--en']
EN = '--en' in sys.argv[1:]
OUT = ARGS[0] if ARGS else os.path.join(ROOT, 'private', 'road-test-checklist-en.pdf' if EN else 'esame-di-guida-lista.pdf')
# The document's own words, Italian and English.
W = {
    'title': ('Esame di guida, patente B: che cosa mi aspetto', 'Road test, license B: what I expect'),
    'lead': ('Questa è la lista di ciò che mi aspetto all’esame di guida. Manca qualcosa? C’è qualcosa di sbagliato? Le correzioni a penna vanno benissimo.',
             'This is the list of what I expect at the road test. Is anything missing? Is anything wrong? Corrections in pen are welcome.'),
    'key': ('«Tra virgolette»: una frase che l’esaminatore può dire. ■ Senza virgolette: una situazione che l’esaminatore osserva.',
            '«In quotation marks»: a sentence the examiner may say. ■ Without them: a situation the examiner watches.'),
    'figs': ('Le figure', 'The figures'),
    'answers': ('Le risposte che darei', 'The answers I would give'),
    'ask': ('Domande', 'Questions'),
    'q1': ('Manca qualcosa in questa lista?', 'Is anything missing from this list?'),
    'q2': ('C’è qualcosa di sbagliato, nella lista o nelle risposte?', 'Is anything wrong, in the list or in the answers?'),
    'q3': ('Quali frasi usano davvero gli esaminatori, al posto di queste?', 'Which sentences do examiners really use, in place of these?'),
    'q4': ('Con quale auto e su quali strade si svolge l’esame?', 'In which car and on which roads is the test held?'),
}
def w(k): return html.escape(W[k][1 if EN else 0])

NODE = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
const a = src.indexOf('const DP_SEC = {'), b = src.indexOf('const DRIVE_ENDS = {');
const out = new Function(src.slice(a, b) + '\nreturn { cards: DRIVE_CARDS, parts: DRIVE_PARTS, topics: DRIVE_TOPICS };')();
const m = src.indexOf('const DRIVING_TEST_MD = {'), n = src.indexOf('\n};', m);
out.md = new Function(src.slice(m, n + 3) + '\nreturn DRIVING_TEST_MD;')();
process.stdout.write(JSON.stringify(out));
"""


def chrome():
    c = os.environ.get('CHROME')
    if c:
        return c
    found = sorted(glob.glob(os.path.expanduser(
        '~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell')))
    if not found:
        sys.exit('No Chromium found. Set CHROME=/path/to/chrome.')
    return found[-1]


def main():
    data = json.loads(subprocess.run(['node', '-e', NODE, os.path.join(ROOT, 'public_html', 'app.js')],
                                     check=True, capture_output=True, text=True).stdout)
    cards = {c['id']: c for c in data['cards']}
    e = html.escape
    PUB = 'file://' + os.path.join(ROOT, 'public_html')
    L = 'en' if EN else 'it'
    body = []
    said, answers = [], []
    for part in data['parts']:
        topics = [t for t in data['topics'] if t['part'] == part['id']]
        if not topics:
            continue
        body.append(f"<h2>{e(part[L])}</h2>")
        for t in topics:
            rows = []
            for cid in t['cards']:
                c = cards[cid]
                q = (c['en'] if EN else c['q']) + (f" ({c['tag'][0 if EN else 1]})" if c.get('tag') else '')
                pic = f"<img class='sym' src='{PUB}/{e(c['img'])}'>" if c.get('img') else ''
                if c.get('sit'):
                    rows.append(f"<li class='sit'>{e(q)}{pic}</li>")
                else:
                    rows.append(f"<li class='said'>&laquo;{e(q)}&raquo;{pic}</li>")
                if c.get('a'):
                    answers.append((q, c.get('aEn', c['a']) if EN else c['a'], bool(c.get('sit'))))
            body.append(f"<div class='topic'><h3>{e(t[L])}</h3><ul>{''.join(rows)}</ul></div>")
    # The drawings of the notes, in this language: the roundabouts, the
    # turnaround and the tire size, each with its caption.
    figs, seen = [], set()
    for cap, src in re.findall(r"!\[(?:!\w+ )?([^\]]*)\]\((review_media/[^)]+)\)", data['md'][L]):
        if src not in seen:
            seen.add(src)
            figs.append(f"<figure{' class=\"wide\"' if 'tire-size' in src else ''}><img src='{PUB}/{e(src)}'><figcaption>{e(cap)}</figcaption></figure>")
    ans = ''.join(
        f"<tr><td>{'' if sit else '&laquo;'}{e(q)}{'' if sit else '&raquo;'}</td><td>&laquo;{e(a)}&raquo;</td></tr>"
        for q, a, sit in answers)
    page = f"""<!doctype html><html lang="{L}"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 14mm 15mm; }}
body {{ font: 10pt/1.35 -apple-system, "Helvetica Neue", Arial, sans-serif; color: #111; }}
h1 {{ font-size: 15pt; margin: 0 0 2mm; }}
.lead {{ margin: 0 0 4mm; }}
h2 {{ font-size: 11.5pt; margin: 5mm 0 1.5mm; padding-bottom: .8mm; border-bottom: 1px solid #999; break-after: avoid; }}
.cols {{ column-count: 2; column-gap: 9mm; }}
.topic {{ break-inside: avoid; margin: 0 0 2.5mm; }}
h3 {{ font-size: 10pt; margin: 0 0 .6mm; }}
ul {{ margin: 0; padding-left: 4.5mm; }}
li {{ margin: 0; }}
li.sit {{ list-style: square; color: #333; }}
.key {{ font-size: 8.5pt; color: #444; margin: 0 0 2mm; }}
table {{ width: 100%; border-collapse: collapse; font-size: 9pt; }}
td {{ border-bottom: 1px solid #ccc; padding: .9mm 1.5mm .9mm 0; vertical-align: top; width: 50%; }}
tr {{ break-inside: avoid; }}
img.sym {{ height: 5.2mm; vertical-align: middle; margin-left: 1.5mm; }}
.figs {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4mm 6mm; }}
figure {{ margin: 0; break-inside: avoid; }}
figure.wide {{ grid-column: 1 / -1; width: 105mm; margin: 0 auto; }}
figure img {{ width: 100%; border: 1px solid #ccc; }}
figcaption {{ font-size: 8.5pt; color: #333; margin-top: .5mm; }}
.ask li {{ margin: 0 0 9mm; }}
.ask {{ padding-left: 5mm; }}
</style></head><body>
<h1>{w('title')}</h1>
<p class="lead">{w('lead')}</p>
<p class="key">{w('key')}</p>
<div class="cols">{''.join(body)}</div>
<h2 style="break-before: page">{w('figs')}</h2>
<div class="figs">{''.join(figs)}</div>
<h2 style="break-before: page">{w('answers')}</h2>
<table>{ans}</table>
<h2>{w('ask')}</h2>
<ol class="ask">
<li>{w('q1')}</li>
<li>{w('q2')}</li>
<li>{w('q3')}</li>
<li>{w('q4')}</li>
</ol>
</body></html>"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, 'lista.html')
        with open(src, 'w', encoding='utf-8') as f:
            f.write(page)
        subprocess.run([chrome(), '--headless', '--no-pdf-header-footer', f'--user-data-dir={tmp}/prof',
                        '--allow-file-access-from-files', f'--print-to-pdf={OUT}', 'file://' + src], check=True, capture_output=True)
    print(OUT, f"{len(data['topics'])} topics, {len(cards)} cards, {len(answers)} answers")


if __name__ == '__main__':
    main()
