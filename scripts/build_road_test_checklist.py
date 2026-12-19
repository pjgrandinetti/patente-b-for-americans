#!/usr/bin/env python3
"""A printed checklist of the road test practice, in Italian, for a driving
instructor to correct with a pen.

It reads the topics and cards from public_html/app.js, so it always matches
the app, and writes a PDF of lists: each topic with the examiner's sentences
and the situations, then the questions with the short answers the app gives,
then four questions for the instructor. The default output is in private/,
which is not part of the repository.

    python3 scripts/build_road_test_checklist.py [OUT.pdf]

It needs node, and a Chromium binary to print the page: CHROME=/path/to/chrome,
or the Playwright headless shell in ~/Library/Caches/ms-playwright.
"""
import glob, html, json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'private', 'esame-di-guida-lista.pdf')

NODE = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
const a = src.indexOf('const DP_SEC = {'), b = src.indexOf('const DRIVE_ENDS = {');
const out = new Function(src.slice(a, b) + '\nreturn { cards: DRIVE_CARDS, parts: DRIVE_PARTS, topics: DRIVE_TOPICS };')();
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
    body = []
    said, answers = [], []
    for part in data['parts']:
        topics = [t for t in data['topics'] if t['part'] == part['id']]
        if not topics:
            continue
        body.append(f"<h2>{e(part['it'])}</h2>")
        for t in topics:
            rows = []
            for cid in t['cards']:
                c = cards[cid]
                q = c['q'] + (f" ({c['tag'][1]})" if c.get('tag') else '')
                if c.get('sit'):
                    rows.append(f"<li class='sit'>{e(q)}</li>")
                else:
                    rows.append(f"<li class='said'>&laquo;{e(q)}&raquo;</li>")
                if c.get('a'):
                    answers.append((q, c['a'], bool(c.get('sit'))))
            body.append(f"<div class='topic'><h3>{e(t['it'])}</h3><ul>{''.join(rows)}</ul></div>")
    ans = ''.join(
        f"<tr><td>{'' if sit else '&laquo;'}{e(q)}{'' if sit else '&raquo;'}</td><td>&laquo;{e(a)}&raquo;</td></tr>"
        for q, a, sit in answers)
    page = f"""<!doctype html><html lang="it"><head><meta charset="utf-8"><style>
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
.ask li {{ margin: 0 0 9mm; }}
.ask {{ padding-left: 5mm; }}
</style></head><body>
<h1>Esame di guida, patente B: che cosa mi aspetto</h1>
<p class="lead">Questa è la lista di ciò che mi aspetto all&rsquo;esame di guida. Manca qualcosa? C&rsquo;è qualcosa di sbagliato? Le correzioni a penna vanno benissimo.</p>
<p class="key">&laquo;Tra virgolette&raquo;: una frase che l&rsquo;esaminatore può dire. &#9632; Senza virgolette: una situazione che l&rsquo;esaminatore osserva.</p>
<div class="cols">{''.join(body)}</div>
<h2 style="break-before: page">Le risposte che darei</h2>
<table>{ans}</table>
<h2>Domande</h2>
<ol class="ask">
<li>Manca qualcosa in questa lista?</li>
<li>C&rsquo;è qualcosa di sbagliato, nella lista o nelle risposte?</li>
<li>Quali frasi usano davvero gli esaminatori, al posto di queste?</li>
<li>Con quale auto e su quali strade si svolge l&rsquo;esame?</li>
</ol>
</body></html>"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, 'lista.html')
        with open(src, 'w', encoding='utf-8') as f:
            f.write(page)
        subprocess.run([chrome(), '--headless', '--no-pdf-header-footer', f'--user-data-dir={tmp}/prof',
                        f'--print-to-pdf={OUT}', 'file://' + src], check=True, capture_output=True)
    print(OUT, f"{len(data['topics'])} topics, {len(cards)} cards, {len(answers)} answers")


if __name__ == '__main__':
    main()
