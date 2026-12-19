#!/usr/bin/env python3
"""A short textbook for the road test, printed from the app's own content.

It reads the road test notes (DRIVING_TEST_MD) and the practice cards from
public_html/app.js and lays them out as a booklet: the notes of each topic,
with their figures, followed by what the examiner can say or watch in that
topic, the answer to give, what to know, what to do and the mistakes to
avoid. Nothing is written here that is not in the app, so the booklet always
matches it. The Italian edition is the one to hand to an instructor or a
student; --en writes the English edition, for proofreading.

    python3 scripts/build_road_test_book.py [--en] [OUT.pdf]

The default output is in private/, which is not part of the repository. It
needs node, and a Chromium binary to print the page: CHROME=/path/to/chrome,
or the Playwright headless shell in ~/Library/Caches/ms-playwright.
"""
import glob, html, json, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGS = [a for a in sys.argv[1:] if a != '--en']
EN = '--en' in sys.argv[1:]
L = 'en' if EN else 'it'
OUT = ARGS[0] if ARGS else os.path.join(ROOT, 'private', 'road-test-book-en.pdf' if EN else 'esame-di-guida-manuale.pdf')
PUB = 'file://' + os.path.join(ROOT, 'public_html')

# The booklet's own words. Everything else comes from the app.
W = {
    'title': ("L’esame di guida per la patente B", 'The road test for license B'),
    'sub': ('Che cosa aspettarsi e come prepararsi', 'What to expect and how to prepare'),
    'draft': ('Bozza', 'Draft'),
    'toc': ('Indice', 'Contents'),
    'box': ("All’esame", 'At the test'),
    'says': ("L’esaminatore dice", 'The examiner says'),
    'watch': ("L’esaminatore osserva", 'The examiner watches'),
    'means': ('Significa', 'It means'),
    'answer': ('Risposta', 'Answer'),
    'know': ('Da sapere', 'What to know'),
    'do': ('Che cosa fare, in ordine', 'What to do, in order'),
    'fail': ('Errori da evitare', 'Mistakes to avoid'),
    'ends': ("Conclude subito l’esame", 'Ends the test at once'),
}


def w(k):
    return html.escape(W[k][1 if EN else 0])


NODE = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
const a = src.indexOf('const DP_SEC = {');
const k = src.indexOf('const DRIVE_ENDS_CARDS = {'), b = src.indexOf('\n};', k) + 3;
const out = new Function(src.slice(a, b) + '\nreturn { sec: DP_SEC, cards: DRIVE_CARDS, parts: DRIVE_PARTS, topics: DRIVE_TOPICS, ends: DRIVE_ENDS, endsCards: DRIVE_ENDS_CARDS };')();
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


def inline(t):
    """Escape, then **bold**, *italic* and [text](url) as the notes write them."""
    t = html.escape(t, quote=False)
    t = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'\1', t)
    t = re.sub(r'\*\*\*([^*]+)\*\*\*', r'<strong><em>\1</em></strong>', t)
    t = re.sub(r'\*\*((?:[^*]|\*(?!\*))+)\*\*', lambda m: '<strong>' + re.sub(r'\*([^*]+)\*', r'<em>\1</em>', m.group(1)) + '</strong>', t)
    return re.sub(r'\*([^*]+)\*', r'<em>\1</em>', t)


IMG = re.compile(r'!\[(?:!(\w+) )?([^\]]*)\]\(([^)]+)\)')


def figure_line(line):
    pics = IMG.findall(line)
    if len(pics) == 1 and pics[0][0] != 'small':
        size, cap, src = pics[0]
        return f"<figure class='big'><img src='{PUB}/{html.escape(src)}'><figcaption>{inline(cap)}</figcaption></figure>"
    return "<div class='syms'>" + ''.join(
        f"<figure class='sym'><img src='{PUB}/{html.escape(src)}'><figcaption>{inline(cap)}</figcaption></figure>"
        for _, cap, src in pics) + '</div>'


def render(md):
    """The notes' Markdown subset: paragraphs, bullets, numbered points,
    a continuation paragraph inside a bullet, and figure lines."""
    out, para, lst, kind = [], [], [], None

    def flush_para():
        if para:
            out.append('<p>' + inline(' '.join(para)) + '</p>')
            para.clear()

    def flush_list():
        nonlocal kind
        if lst:
            out.append(f"<{kind}>" + ''.join(f'<li>{x}</li>' for x in lst) + f"</{kind}>")
            lst.clear()
        kind = None

    for raw in md.split('\n'):
        line = raw.rstrip()
        if not line.strip():
            flush_para()
            continue
        if line.startswith('!['):
            flush_para(); flush_list()
            out.append(figure_line(line))
            continue
        m = re.match(r'^(-|\d+\.) (.*)$', line)
        if m:
            flush_para()
            k = 'ul' if m.group(1) == '-' else 'ol'
            if kind and kind != k:
                flush_list()
            kind = k
            lst.append(inline(m.group(2)))
            continue
        if line.startswith('  ') and lst:
            lst[-1] += "<p class='cont'>" + inline(line.strip()) + '</p>'
            continue
        flush_list()
        para.append(line.strip())
    flush_para(); flush_list()
    return ''.join(out)


def sections(md):
    """[(level, heading, body)], level 0 being the text before any heading."""
    out, level, head, body = [], 0, '', []
    for line in md.split('\n'):
        m = re.match(r'^(#{2,3}) (.*)$', line)
        if m:
            out.append((level, head, '\n'.join(body)))
            level, head, body = len(m.group(1)), m.group(2).strip(), []
        else:
            body.append(line)
    out.append((level, head, '\n'.join(body)))
    return out


def card_html(c, data):
    e = html.escape
    pair = lambda r: inline(r[0 if EN else 1])
    # A line that points at the app's own screen has no place on paper.
    lst = lambda rows, tag: f"<{tag}>" + ''.join(f'<li>{pair(r)}</li>' for r in rows if not r[0].startswith('Concepts,')) + f"</{tag}>"
    pic = f"<img class='csym' src='{PUB}/{e(c['img'])}'>" if c.get('img') else ''
    if c.get('sit'):
        h = f"<p class='cq'><span class='lab'>{w('watch')}</span> <strong>{e(c['en'] if EN else c['q'])}</strong>{pic}</p>"
    else:
        h = f"<p class='cq'><span class='lab'>{w('says')}</span> <strong lang='it'>&laquo;{e(c['q'])}&raquo;</strong>{pic}</p>"
        if EN:
            h += f"<p class='crow'><span class='lab'>{w('means')}</span> {e(c['en'])}</p>"
    if c.get('a'):
        h += f"<p class='crow'><span class='lab'>{w('answer')}</span> <span lang='it'>&laquo;{e(c['a'])}&raquo;</span>" + \
             (f" <span class='gloss'>{e(c['aEn'])}</span>" if EN and c.get('aEn') else '') + '</p>'
    if c.get('know'):
        h += f"<p class='ch'>{w('know')}</p>" + lst(c['know'], 'ul')
    if c.get('do'):
        h += f"<p class='ch'>{w('do')}</p>" + lst(c['do'], 'ol')
    if c.get('fail'):
        h += f"<p class='ch'>{w('fail')}</p>" + lst(c['fail'], 'ul')
    ends = [data['ends'][k] for k in data['endsCards'].get(c['id'], [])]
    if ends:
        h += f"<p class='ch red'>{w('ends')}</p><div class='redbox'>" + lst(ends, 'ul') + '</div>'
    return f"<div class='card'>{h}</div>"


def topic_box(t, data, cards):
    return f"<div class='box'><p class='boxh'>{w('box')}</p><div class='cards'>" + ''.join(card_html(cards[i], data) for i in t['cards']) + '</div></div>'


CSS = """
@page { size: A4; margin: 17mm 18mm 18mm; @bottom-center { content: counter(page); font: 8.5pt -apple-system, "Helvetica Neue", Arial, sans-serif; color: #666; } }
@page :first { @bottom-center { content: ""; } }
body { font: 10.5pt/1.45 Georgia, "Times New Roman", serif; color: #111; }
.cover { height: 250mm; display: flex; flex-direction: column; justify-content: center; break-after: page; }
.cover h1 { font-size: 28pt; line-height: 1.15; margin: 0 0 4mm; }
.cover .sub { font-size: 14pt; color: #444; margin: 0 0 14mm; }
.cover .draft { font: 9.5pt -apple-system, "Helvetica Neue", Arial, sans-serif; color: #777; text-transform: uppercase; letter-spacing: .12em; }
.toc { break-after: page; }
.toc ol { padding-left: 6mm; }
.toc li { margin: 1.2mm 0; }
.toc ul { list-style: none; padding-left: 4mm; margin: .6mm 0 1.5mm; color: #444; font-size: 9.5pt; columns: 2; }
h2 { font: 600 17pt/1.2 -apple-system, "Helvetica Neue", Arial, sans-serif; margin: 0 0 4mm; padding-bottom: 1.5mm; border-bottom: 1.5px solid #222; margin-top: 9mm; break-after: avoid; }
h2.brk { break-before: page; margin-top: 0; }
h3 { font: 600 12.5pt/1.25 -apple-system, "Helvetica Neue", Arial, sans-serif; margin: 7mm 0 2mm; break-after: avoid; }
p { margin: 0 0 2.2mm; }
ul, ol { margin: 0 0 2.5mm; padding-left: 5.5mm; }
li { margin: 0 0 1mm; }
p.cont { margin: 1.2mm 0 0; }
figure { margin: 3mm 0; break-inside: avoid; }
figure.big { width: 118mm; margin: 3mm auto; }
figure.big img { width: 100%; border: 1px solid #ccc; }
figcaption { font: 8.5pt/1.3 -apple-system, "Helvetica Neue", Arial, sans-serif; color: #444; margin-top: .8mm; }
.syms { display: flex; flex-wrap: wrap; gap: 3mm 7mm; margin: 2.5mm 0; break-inside: avoid; }
figure.sym { margin: 0; display: flex; align-items: center; gap: 2mm; }
figure.sym img { height: 9mm; }
figure.sym figcaption { margin: 0; }
.box { margin: 4mm 0 2mm; padding: 3mm 4mm 1.5mm; background: #f4f2ee; border-left: 2.5px solid #5b4bc4; font: 9.5pt/1.4 -apple-system, "Helvetica Neue", Arial, sans-serif; }
.boxh { font-weight: 700; font-size: 8.5pt; text-transform: uppercase; letter-spacing: .1em; color: #5b4bc4; margin: 0 0 2mm; }
.cards { columns: 2; column-gap: 7mm; column-rule: 1px solid #d9d5cc; }
.card { break-inside: avoid; padding: 0 0 2.5mm; margin: 0; }
.cq { margin: 0 0 1mm; }
.lab { font-size: 8pt; text-transform: uppercase; letter-spacing: .06em; color: #666; margin-right: 1mm; }
.crow { margin: 0 0 1mm; }
.gloss { color: #555; }
.ch { font-weight: 700; margin: 1.5mm 0 .6mm; }
.ch.red { color: #b3261e; }
.redbox { border-left: 2.5px solid #b3261e; padding-left: 1.5mm; }
.box ul, .box ol { margin: 0 0 1mm; padding-left: 5mm; }
.box li { margin: 0 0 .4mm; }
img.csym { height: 6mm; vertical-align: middle; margin-left: 2mm; }
.note { font: 9.5pt/1.4 -apple-system, "Helvetica Neue", Arial, sans-serif; color: #333; margin: 0 0 3mm; }
"""


def main():
    data = json.loads(subprocess.run(['node', '-e', NODE, os.path.join(ROOT, 'public_html', 'app.js')],
                                     check=True, capture_output=True, text=True).stdout)
    cards = {c['id']: c for c in data['cards']}
    parts = {p['id']: p for p in data['parts']}
    by_head = {data['sec'][t['sec']][L]: t for t in data['topics']}
    extra = [t for t in data['topics'] if parts[t['part']].get('extra')]
    extra_heads = {data['sec'][t['sec']][L] for t in extra}
    md = data['md'][L]
    if EN:   # the English-only sections are not part of the booklet
        md = md.split('\n## For American drivers')[0]
    # Passages that speak of the app's own screens have no place on paper.
    md = re.sub(r'\n\*\*(What to study|Che cosa studiare)\.\*\*[^\n]*\n', '\n', md)
    md = re.sub(r' Questions of this kind, with answers in Italian, are at the end of this page\.', '', md)
    md = re.sub(r", or \[this app's English translation of it\]\([^)]*\) \(PDF\)", '', md)
    md = md.replace('This page follows', 'This booklet follows', 1).replace('Questa pagina segue', 'Questo testo segue', 1)
    secs = sections(md)
    e = html.escape
    body, toc, held, used = [], [], {}, set()
    first = True
    for i, (level, head, text) in enumerate(secs):
        if level == 0:
            body.append("<div class='intro'>" + render(text) + '</div>')
            continue
        # A heading may carry more after the name the app looks up (an Italian
        # term in the English half), so match on how it begins, longest first.
        t = next((by_head[h] for h in sorted(by_head, key=len, reverse=True) if head.startswith(h)), None)
        plain = re.sub(r'[*]', '', head)
        if level == 3 and any(head.startswith(h) for h in extra_heads):
            held[head] = text          # the question topics form their own chapter
            continue
        if level == 2:
            if head == data['sec']['summary'][L] and extra:
                p = parts[extra[0]['part']]
                body.append(f"<h2 class='brk'>{e(p[L])}</h2><p class='note'>{inline(p['note'][0 if EN else 1])}</p>")
                toc.append((p[L], []))
                for x in extra:
                    h = data['sec'][x['sec']][L]
                    body.append(f"<h3>{e(x[L])}</h3>" + render(held.get(h, '')) + topic_box(x, data, cards))
                    toc[-1][1].append(x[L]); used.add(x['id'])
            brk = re.match(r'(Part \d|Prima fase|Seconda fase|Terza fase)', head) or head == data['sec']['summary'][L]
            body.append(f"<h2{' class=brk' if brk else ''}>{inline(head)}</h2>" + render(text))
            first = False
            toc.append((plain, []))
        else:
            body.append(f"<h3>{inline(head)}</h3>" + render(text))
            toc[-1][1].append(plain)
        if t and t['id'] not in used:
            # A topic whose notes are a whole chapter gets its cards once the
            # chapter's own subsections are done; a subsection gets them at once.
            nxt = secs[i + 1][0] if i + 1 < len(secs) else 2
            if level == 3 or nxt != 3:
                body.append(topic_box(t, data, cards)); used.add(t['id'])
    missing = [t['id'] for t in data['topics'] if t['id'] not in used]
    if missing:
        sys.exit('Topics with no place in the booklet: ' + ', '.join(missing))
    toc_html = '<ol>' + ''.join(
        f"<li>{e(h)}" + ('<ul>' + ''.join(f'<li>{e(s)}</li>' for s in subs) + '</ul>' if subs else '') + '</li>'
        for h, subs in toc) + '</ol>'
    page = f"""<!doctype html><html lang="{L}"><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="cover"><h1>{w('title')}</h1><p class="sub">{w('sub')}</p><p class="draft">{w('draft')}</p></div>
<div class="toc"><h2 style="margin-top:0">{w('toc')}</h2>{toc_html}</div>
{''.join(body)}
</body></html>"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, 'book.html')
        with open(src, 'w', encoding='utf-8') as f:
            f.write(page)
        subprocess.run([chrome(), '--headless', '--no-pdf-header-footer', f'--user-data-dir={tmp}/prof',
                        '--allow-file-access-from-files', f'--print-to-pdf={OUT}', 'file://' + src],
                       check=True, capture_output=True)
    print(OUT, f"{len(toc)} chapters, {len(used)} topics, {len(cards)} cards")


if __name__ == '__main__':
    main()
