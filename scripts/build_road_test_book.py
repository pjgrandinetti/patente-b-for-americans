#!/usr/bin/env python3
"""A short printed guide to the road test, typeset from the app's own content.

It reads the road test notes (DRIVING_TEST_MD) and the practice cards from
public_html/app.js and typesets them with XeLaTeX: the notes of each topic,
with their figures, followed by what the examiner can say or watch in that
topic, the answer to give, what to know, what to do and the mistakes to
avoid. Nothing is written here but labels, so the guide always matches the
app, and a correction is made in the app, never in the PDF. The Italian
edition is the one to hand to an instructor or a student; --en writes the
English edition, for proofreading.

    python3 scripts/build_road_test_book.py [--en] [--tex] [OUT.pdf]

The default output is in private/, which is not part of the repository.
--tex also keeps the LaTeX source beside the PDF. It needs node, xelatex, and
a Chromium binary to turn the SVG figures into PDF: CHROME=/path/to/chrome,
or the Playwright headless shell in ~/Library/Caches/ms-playwright.
"""
import glob, json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLAGS = {'--en', '--tex'}
ARGS = [a for a in sys.argv[1:] if a not in FLAGS]
EN = '--en' in sys.argv[1:]
KEEP_TEX = '--tex' in sys.argv[1:]
L = 'en' if EN else 'it'
OUT = ARGS[0] if ARGS else os.path.join(ROOT, 'private', 'road-test-guide-en.pdf' if EN else 'esame-di-guida-guida.pdf')
PUB = os.path.join(ROOT, 'public_html')

# The guide's own words. Everything else comes from the app.
W = {
    'title': ('L’esame di guida per la patente B', 'The road test for license B'),
    'sub': ('Tutte le istruzioni, come per un principiante', 'All the instructions, as for a beginner'),
    'draft': ('Bozza', 'Draft'),
    'box': ('All’esame', 'At the test'),
    'key': ('Sotto «All’esame», una frase tra virgolette è ciò che l’esaminatore può dire. Una riga senza virgolette è una situazione che l’esaminatore osserva.',
            'Under “At the test”, a sentence in quotation marks is what the examiner may say. A line without them is a situation the examiner watches.'),
    'answer': ('Risposta', 'Answer'),
    'know': ('Da sapere', 'What to know'),
    'do': ('Che cosa fare, in ordine', 'What to do, in order'),
    'fail': ('Errori da evitare', 'Mistakes to avoid'),
    'ends': ('Conclude subito l’esame', 'Ends the test at once'),
}

# The guide is written for an Italian speaker (the English edition is its
# translation). What the app adds for a learner with limited Italian, or for
# an American driver, is left out: two cards, and the card lines that open
# with one of these.
SKIP_CARDS = {'corr-non-capisco', 'corr-parole'}
SKIP_LINES = ('Concepts,', 'The two words differ', '*Abbagliante* means', 'If you are not sure which you heard',
              'The names are')
# English card lines that gloss an Italian word, where the Italian line says
# something else: the English edition prints a translation of the Italian.
EN_LINES = {
    'Italy has no all-way stop. The traffic on the other road does not stop.': 'The traffic on the other road has no STOP sign and does not stop.',
    'Neopatentato is the word for a new driver.': 'The three years count from the day the license is obtained.',
    'The dipstick is the astina.': 'The dipstick has two marks, minimum and maximum.',
    'The catadiottri are the reflectors.': "The reflectors return the light of other vehicles' headlights.",
    'Signaling to the right. Sinistra is left, and destra is right.': 'Signaling to the right.',
}
# The same in the English notes, which say more than the Italian ones do.
EN_ONLY = [(' and gives every direction in Italian', ' and gives every direction'),
           (' The examiner may also ask questions aloud, in Italian.', ' The examiner may also ask questions aloud.'),
           (' (PDF, in Italian)', ' (PDF)'),
           (', the Italian auto club,', '')]

# On paper a topic's notes and its cards sit one under the other, so a
# bullet of the notes that the cards state in full is printed once, in the
# cards. Per topic id, the bullets of its notes that are KEPT, by position
# (the two languages carry the same bullets in the same order). A topic not
# listed keeps all its notes. Chosen by reading each topic, not by a rule:
# a bullet goes only when every fact in it is in a card of the same topic.
KEEP_NOTES = {
    't-seat': [],            # every check is a card
    't-tires': [],           # the figure shows the line on the registration document
    't-steer': [],
    't-brakes': [],
    't-fluids': [0],
    't-lights': [],
    't-horn': [1],           # the wipers are not on the Ministry's sheet
    't-rev': [3, 4],         # why one hand is allowed; glances at the mirrors
    't-park': [2, 3],        # no method is set; the distance from the curb
    't-stop': [2],           # the hill start is not on the Ministry's sheet
    't-off': [],
    't-straight': [],
    't-curve': [],
    't-junction': [],
    't-turns': [],
    't-aut': [0],            # only where an autostrada is near the exam site
    't-pass': [],
    't-round': [0, 1, 4, 7],    # the four figures show the lane cases (maintainer: they need no explanation)
    't-special': [1],        # the Code's article on pedestrians
    't-out': [],
    't-corr-stop': [0, 3, 4],
    't-warn': [4],           # the brake light has its card under Brakes
    't-break': [2],          # no single national number
    't-neo': [3],            # what the road test is judged on
    't-turn': [],            # the three figures show the moves (maintainer: they need no explanation)
    # t-corr-what's notes are the areas judged, which no card repeats.
}

# How many bullets each trimmed topic's notes held when its entry in
# KEEP_NOTES was last read. The build stops when a count no longer matches.
NOTES_BULLETS = {
    't-seat': 5, 't-tires': 5, 't-steer': 2, 't-brakes': 4, 't-fluids': 4, 't-lights': 5, 't-horn': 2,
    't-rev': 6, 't-turn': 11, 't-park': 5, 't-stop': 3, 't-off': 5, 't-straight': 4, 't-curve': 3,
    't-junction': 4, 't-turns': 6, 't-aut': 6, 't-pass': 5, 't-round': 10, 't-special': 11, 't-out': 3,
    't-corr-stop': 5, 't-warn': 6, 't-break': 4, 't-neo': 5,
}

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


TEX_ESC = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_',
           '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}


def esc(t):
    return ''.join(TEX_ESC.get(ch, ch) for ch in t)


def inline(t):
    """Escape for LaTeX, then **bold**, *italic* and [text](url) as the notes write them."""
    t = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'\1', t)
    t = esc(t)
    t = re.sub(r'\*\*\*([^*]+)\*\*\*', r'\\textbf{\\emph{\1}}', t)
    t = re.sub(r'\*\*((?:[^*]|\*(?!\*))+)\*\*',
               lambda m: r'\textbf{' + re.sub(r'\*([^*]+)\*', r'\\emph{\1}', m.group(1)) + '}', t)
    return re.sub(r'\*([^*]+)\*', r'\\emph{\1}', t)


# A sentence the guide adds to a figure's caption, taken from the bullet the
# figure stood beside before the notes were trimmed: (Italian, English).
CAPTION_ADD = {
    'roundabout-left': ('Se il traffico intenso ti impedisce di prendere la corsia di sinistra, resta nella corsia di destra per tutto il giro.',
                        'If heavy traffic keeps you out of the left lane, stay in the right lane all the way round.'),
    'roundabout-uturn': ('La circolare non descrive questo caso, che segue dalla sua regola per l’uscita a sinistra.',
                         'The circular does not describe this case, which follows from its rule for a left exit.'),
}

IMG = re.compile(r'!\[(?:!(\w+) )?([^\]]*)\]\(([^)]+)\)')


class Figures:
    """Paths LaTeX can include: a JPEG as it is, an SVG printed to a PDF once."""
    def __init__(self, tmp):
        self.tmp, self.done = tmp, {}

    def path(self, src):
        full = os.path.join(PUB, src)
        if not src.endswith('.svg'):
            return full
        if src not in self.done:
            svg = open(full, encoding='utf-8').read()
            m = re.search(r'viewBox="[\d.\-]+ [\d.\-]+ ([\d.]+) ([\d.]+)"', svg)
            wv, hv = (float(m.group(1)), float(m.group(2))) if m else (800.0, 600.0)
            wmm = 160.0
            hmm = wmm * hv / wv
            name = 'fig%d' % len(self.done)
            page = os.path.join(self.tmp, name + '.html')
            with open(page, 'w', encoding='utf-8') as f:
                f.write(f'<!doctype html><style>@page{{size:{wmm}mm {hmm:.2f}mm;margin:0}}html,body{{margin:0}}'
                        f'img{{display:block;width:{wmm}mm;height:{hmm:.2f}mm}}</style><img src="file://{full}">')
            pdf = os.path.join(self.tmp, name + '.pdf')
            subprocess.run([chrome(), '--headless', '--no-pdf-header-footer', f'--user-data-dir={self.tmp}/prof',
                            '--allow-file-access-from-files', f'--print-to-pdf={pdf}', 'file://' + page],
                           check=True, capture_output=True)
            self.done[src] = pdf
        return self.done[src]


def figure_line(line, figs):
    pics = IMG.findall(line)
    if len(pics) == 1 and pics[0][0] != 'small':
        _, cap, src = pics[0]
        for key, add in CAPTION_ADD.items():
            if key in src:
                cap = cap.rstrip('.') + '. ' + add[1 if EN else 0]
        return ('BIGFIG', f'\\includegraphics[width=\\linewidth]{{{figs.path(src)}}}\\par\\vspace{{3pt}}\n'
                          f'{{\\footnotesize\\itshape {inline(cap)}\\par}}\n')
    cells = ' \\quad '.join(
        f'\\mbox{{\\raisebox{{-0.3\\height}}{{\\includegraphics[height=1.9em]{{{figs.path(src)}}}}}\\,{{\\footnotesize {inline(cap)}}}}}'
        for _, cap, src in pics)
    return '\\par\\smallskip{\\raggedright\\noindent ' + cells + '\\par}\\smallskip\n'


def render(md, figs):
    """The notes' Markdown subset: paragraphs, bullets, numbered points,
    a continuation paragraph inside a bullet, and figure lines."""
    out, para, lst, kind = [], [], [], None
    held = []    # a figure waiting for the list it illustrates

    def alone():
        # one figure centered; several in rows of two
        figs_, rows = list(held), []
        held.clear()
        if len(figs_) == 1:
            return '\\begin{center}\\begin{minipage}{0.5\\linewidth}\\centering\n' + figs_[0] + '\\end{minipage}\\end{center}\n'
        box = lambda f: '\\begin{minipage}[t]{0.485\\linewidth}\\centering\n' + f + '\\end{minipage}'
        for k in range(0, len(figs_), 2):
            pair = figs_[k:k + 2]
            inner = box(pair[0]) + '\\hfill' + box(pair[1]) if len(pair) == 2 else '\\hfill' + box(pair[0]) + '\\hfill\\mbox{}'
            rows.append('\\par\\medskip\\noindent' + inner + '\\par\n')
        return ''.join(rows) + '\\medskip\n\n'

    def flush_para():
        if para:
            out.append(inline(' '.join(para)) + '\n\n')
            para.clear()

    def flush_list():
        nonlocal kind
        if lst:
            env = 'itemize' if kind == 'ul' else 'enumerate'
            body = f'\\begin{{{env}}}\n' + ''.join(f'\\item {x}\n' for x in lst) + f'\\end{{{env}}}\n'
            if len(held) > 1:
                out.append(alone())
            if held:   # the figure on the left, its list on the right
                out.append('\\par\\medskip\\noindent\\begin{minipage}[c]{0.43\\linewidth}\\centering\n' + held.pop() +
                           '\\end{minipage}\\hfill\\begin{minipage}[c]{0.54\\linewidth}\\raggedright\n' + body + '\\end{minipage}\\par\\medskip\n\n')
            else:
                out.append(body + '\n')
            lst.clear()
        kind = None

    for raw in md.split('\n'):
        line = raw.rstrip()
        if not line.strip():
            flush_para()
            continue
        if line.startswith('!['):
            flush_para(); flush_list()
            f = figure_line(line, figs)
            if isinstance(f, tuple):
                held.append(f[1])
            else:
                out.append(f)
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
            lst[-1] += '\\par ' + inline(line.strip())
            continue
        flush_list()
        if held:
            out.append(alone())
        para.append(line.strip())
    flush_para(); flush_list()
    if held:
        out.append(alone())
    return ''.join(out)


def count_bullets(text):
    return len(re.findall(r'^(?:-|\d+\.) ', text, flags=re.M))


def keep_bullets(text, keep):
    """The notes without the bullets the cards repeat; other lines stay. A row
    of dashboard symbols goes with the bullet after it, since the cards show
    the same symbols."""
    out, n, on, sym = [], -1, True, None
    for line in text.split('\n'):
        if line.startswith('![!small'):
            sym = line
            continue
        if re.match(r'^(-|\d+\.) ', line):
            n += 1
            on = n in keep
            if on and sym:
                out.append(sym); out.append('')
            sym = None
        elif not line.startswith('  '):
            on = True
        if on:
            out.append(line)
    return '\n'.join(out)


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


def w(k):
    return esc(W[k][1 if EN else 0])


def card_tex(c, data, figs, seen):
    pair = lambda r: inline(EN_LINES.get(r[0], r[0]).replace(', the Italian auto club,', '') if EN else r[1])
    # Lines about the app's own screen, or written for a learner of Italian, are left out.
    # A line of what to know, of the mistakes or of what ends the test is
    # printed once in a topic: on paper the cards sit one under another, and
    # the reader has just read it. The steps are never thinned, since their
    # order is the point.
    def rows(rs, once=True):
        out = []
        for r in rs:
            if r[0].startswith(SKIP_LINES) or (once and r[0] in seen):
                continue
            if once:
                seen.add(r[0])
            out.append(r)
        return out
    lst = lambda rs, env: f'\\begin{{{env}}}\n' + ''.join(f'\\item {pair(r)}\n' for r in rs) + f'\\end{{{env}}}\n'
    pic = f'\\,\\raisebox{{-0.25\\height}}{{\\includegraphics[height=1.5em]{{{figs.path(c["img"])}}}}}' if c.get('img') else ''
    if c.get('sit'):
        h = f'\\textbf{{{esc(c["en"] if EN else c["q"])}}}{pic}\\par\\nopagebreak\n'
    else:
        h = f'\\textbf{{«{esc(c["q"])}»}}{pic}\\par\\nopagebreak\n'
        if EN:
            h += f'\\emph{{{esc(c["en"])}}}\\par\n'
    if c.get('a'):
        h += f'\\cardlab{{{w("answer")}}} «{esc(c["a"])}»' + (f' \\emph{{{esc(c["aEn"])}}}' if EN and c.get('aEn') else '') + '\\par\n'
    know = rows(c.get('know', []))
    if know:
        h += f'\\cardhead{{{w("know")}}}\n' + lst(know, 'itemize')
    if c.get('do'):
        h += f'\\cardhead{{{w("do")}}}\n' + lst(rows(c['do'], once=False), 'enumerate')
    fail = rows(c.get('fail', []))
    if fail:
        h += f'\\cardhead{{{w("fail")}}}\n' + lst(fail, 'itemize')
    ends = rows([data['ends'][k] for k in data['endsCards'].get(c['id'], [])])
    if ends:
        h += f'\\cardhead{{\\textcolor{{endred}}{{{w("ends")}}}}}\n' + lst(ends, 'itemize')
    return '\\begin{card}\n' + h + '\\end{card}\n'


def topic_box(t, data, cards, figs):
    seen = set()
    return ('\\begin{attest}{' + w('box') + '}\n' +
            ''.join(card_tex(cards[i], data, figs, seen) for i in t['cards'] if i not in SKIP_CARDS) + '\\end{attest}\n\n')


PREAMBLE = r"""\documentclass[10pt,a4paper]{article}
\usepackage{fontspec}
\usepackage{libertinus}
\usepackage[%(babel)s]{babel}
\usepackage[a4paper,left=24mm,right=24mm,top=22mm,bottom=24mm]{geometry}
\usepackage{microtype}
\usepackage{graphicx}
\usepackage{xcolor}
\usepackage{enumitem}
\usepackage{multicol}
\usepackage{titlesec}
\definecolor{accent}{HTML}{3F3A8C}
\definecolor{endred}{HTML}{A3221C}
\definecolor{rule}{HTML}{BBBBBB}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.45em}
\setlist{leftmargin=1.4em,itemsep=0.12em,topsep=0.2em,parsep=0pt,partopsep=0pt,beginpenalty=10000}
\titleformat{\section}{\sffamily\Large\bfseries}{\thesection}{0.6em}{}
\titleformat{\subsection}{\sffamily\large\bfseries}{\thesubsection}{0.6em}{}
\titlespacing*{\section}{0pt}{1.8em}{0.5em}
\titlespacing*{\subsection}{0pt}{1.3em}{0.3em}
\setlength{\columnsep}{7mm}
\setlength{\columnseprule}{0.3pt}
\renewcommand{\columnseprulecolor}{\color{rule}}
\newcommand{\cardlab}[1]{{\sffamily\footnotesize\bfseries #1.}}
\newcommand{\cardhead}[1]{\par\vspace{0.25em}{\sffamily\footnotesize\bfseries #1}\par\nobreak\vspace{-0.15em}\nobreak}
\newenvironment{card}{\par\pagebreak[2]\setlength{\parskip}{0.15em}\raggedright}{\par\vspace{0.9em}}
\newenvironment{attest}[1]{\par\vspace{0.6em}\begin{multicols}{2}[\begingroup\sffamily\footnotesize\bfseries\color{accent}\MakeUppercase{#1}\endgraf\vspace{0.15em}\hrule height 0.6pt\endgroup][6\baselineskip]\small}{\end{multicols}\vspace{-0.4em}{\color{rule}\hrule height 0.3pt}\vspace{0.6em}}
\raggedbottom
\widowpenalty=10000
\clubpenalty=10000
\frenchspacing
\begin{document}
"""


def main():
    data = json.loads(subprocess.run(['node', '-e', NODE, os.path.join(PUB, 'app.js')],
                                     check=True, capture_output=True, text=True).stdout)
    cards = {c['id']: c for c in data['cards']}
    parts = {p['id']: p for p in data['parts']}
    by_head = {data['sec'][t['sec']][L]: t for t in data['topics']}
    extra = [t for t in data['topics'] if parts[t['part']].get('extra')]
    extra_heads = {data['sec'][t['sec']][L] for t in extra}
    md = data['md'][L]
    if EN:   # the English-only sections are not part of the guide
        md = md.split('\n## For American drivers')[0]
    # Passages that speak of the app's own screens have no place on paper.
    md = re.sub(r'\n\*\*(What to study|Che cosa studiare)\.\*\*[^\n]*\n', '\n', md)
    md = re.sub(r' Questions of this kind, with answers in Italian, are at the end of this page\.', '', md)
    md = re.sub(r", or \[this app's English translation of it\]\([^)]*\) \(PDF\)", '', md)
    md = md.replace('This page follows', 'This guide follows', 1).replace('Questa pagina segue', 'Questa guida segue', 1)
    for a, b in EN_ONLY:
        if EN:
            assert a in md, a
            md = md.replace(a, b)
    if EN:
        md = re.sub(r', naming each in Italian[^.]*\.', '.', md)
    secs = sections(md)
    tmp = tempfile.mkdtemp()
    figs = Figures(tmp)
    body, held, used, changed = [], {}, set(), []
    for i, (level, head, text) in enumerate(secs):
        if level == 0:
            body.append(render(text, figs))
            body.append('{\\small\\itshape ' + w('key') + '\\par}\n\n')
            continue
        # A heading may carry more after the name the app looks up (an Italian
        # term in the English half), so match on how it begins, longest first.
        t = next((by_head[h] for h in sorted(by_head, key=len, reverse=True) if head.startswith(h)), None)
        if t and t['id'] in KEEP_NOTES:
            # KEEP_NOTES works by position, so a bullet added to or removed from
            # a topic's notes in the app must stop the build until that topic's
            # entry has been read again.
            n = count_bullets(text)
            if NOTES_BULLETS.get(t['id']) != n:
                changed.append(f"{t['id']}: {NOTES_BULLETS.get(t['id'])} bullets expected, {n} found")
            text = keep_bullets(text, KEEP_NOTES[t['id']])
        if level == 3 and any(head.startswith(h) for h in extra_heads):
            held[t['id']] = text          # the question topics form their own chapter
            continue
        if level == 2:
            if head == data['sec']['summary'][L] and extra:
                p = parts[extra[0]['part']]
                body.append(f'\\section{{{esc(p[L])}}}\n' + inline(p['note'][0 if EN else 1]) + '\n\n')
                for x in extra:
                    body.append(f'\\subsection{{{esc(x[L])}}}\n' + render(held.get(x['id'], ''), figs) + topic_box(x, data, cards, figs))
                    used.add(x['id'])
            if head == data['sec']['summary'][L]:
                continue          # the Summary repeats the body; the guide leaves it out
            body.append(f'\\section{{{inline(head)}}}\n' + render(text, figs))
        else:
            body.append(f'\\subsection{{{inline(head)}}}\n' + render(text, figs))
        if t and t['id'] not in used:
            # A topic whose notes are a whole chapter gets its cards once the
            # chapter's own subsections are done; a subsection gets them at once.
            nxt = secs[i + 1][0] if i + 1 < len(secs) else 2
            if level == 3 or nxt != 3:
                body.append(topic_box(t, data, cards, figs)); used.add(t['id'])
    if changed:
        sys.exit("The notes of these topics changed in the app. Read each topic's entry in KEEP_NOTES again, "
                 "then update NOTES_BULLETS:\n  " + '\n  '.join(changed))
    missing = [t['id'] for t in data['topics'] if t['id'] not in used]
    if missing:
        sys.exit('Topics with no place in the guide: ' + ', '.join(missing))
    head = ('{\\sffamily\\bfseries\\LARGE ' + w('title') + '\\par}\\vspace{0.2em}\n'
            '{\\sffamily\\large ' + w('sub') + '\\hfill{\\footnotesize\\scshape ' + w('draft') + '}\\par}\n'
            '\\vspace{0.3em}\\hrule\\vspace{1em}\n\n')
    tex = PREAMBLE % {'babel': 'english' if EN else 'italian'} + head + ''.join(body) + '\\end{document}\n'
    src = os.path.join(tmp, 'guide.tex')
    with open(src, 'w', encoding='utf-8') as f:
        f.write(tex)
    for _ in range(2):
        r = subprocess.run(['xelatex', '-interaction=nonstopmode', '-halt-on-error', 'guide.tex'],
                           cwd=tmp, capture_output=True, text=True)
        if r.returncode:
            sys.exit('xelatex failed:\n' + '\n'.join(r.stdout.split('\n')[-30:]) + f'\nSource kept at {src}')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    shutil.copy(os.path.join(tmp, 'guide.pdf'), OUT)
    if KEEP_TEX:
        shutil.copy(src, OUT[:-4] + '.tex')
    shutil.rmtree(tmp, ignore_errors=True)
    print(OUT, f'{len(used)} topics, {len(cards)} cards')


if __name__ == '__main__':
    main()
