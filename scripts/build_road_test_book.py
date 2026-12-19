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

    python3 scripts/build_road_test_book.py [--en] [--tex] [--clean] [OUT.pdf]

The default output is in private/, which is not part of the repository.
--tex also keeps the LaTeX source beside the PDF. The questions for the
instructor who reviews the guide are printed in marked boxes; --clean leaves
them out. It needs node, xelatex, and
a Chromium binary to turn the SVG figures into PDF: CHROME=/path/to/chrome,
or the Playwright headless shell in ~/Library/Caches/ms-playwright.
"""
import glob, json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLAGS = {'--en', '--tex', '--clean'}
ARGS = [a for a in sys.argv[1:] if a not in FLAGS]
EN = '--en' in sys.argv[1:]
KEEP_TEX = '--tex' in sys.argv[1:]
CLEAN = '--clean' in sys.argv[1:]
L = 'en' if EN else 'it'
OUT = ARGS[0] if ARGS else os.path.join(ROOT, 'private', 'road-test-guide-en.pdf' if EN else 'esame-di-guida-guida.pdf')
PUB = os.path.join(ROOT, 'public_html')

# The guide's own words. Everything else comes from the app.
W = {
    'title': ('L’esame di guida per la patente B', 'The road test for license B'),
    'sub': ('Che cosa aspettarsi e come prepararsi', 'What to expect and how to prepare'),
    'draft': ('Bozza', 'Draft'),
    'box': ('All’esame', 'At the test'),
    'key': ('Sotto «All’esame», una frase tra virgolette è ciò che l’esaminatore può dire. Una riga senza virgolette è una situazione che l’esaminatore osserva.',
            'Under “At the test”, a sentence in quotation marks is what the examiner may say. A line without them is a situation the examiner watches.'),
    'ask': ("Domanda per l'istruttore", 'Question for the instructor'),
    'asknote': ("Le domande per l'istruttore sono nei riquadri arancioni, numerate. C'è spazio per rispondere sotto ognuna.", 'The questions for the instructor are in the orange boxes, numbered. There is room to answer under each one.'),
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
              'The names are', 'Neopatentato is the word', 'Italy has no all-way stop')
# The same in the English notes, which say more than the Italian ones do.
EN_ONLY = [(' and gives every direction in Italian', ' and gives every direction'),
           (' The examiner may also ask questions aloud, in Italian.', ' The examiner may also ask questions aloud.'),
           (' (PDF, in Italian)', ' (PDF)'),
           (', the Italian auto club,', '')]

# Questions for the instructor who reviews the guide, printed in a marked box
# where each one arises: (Italian, English). Keyed by a topic's id, or by
# 'how' (after "How the test works"), 'q' (the questions chapter) and 'end'.
# They are about what no written source settles. --clean leaves them out,
# for the copy a student reads.
QUESTIONS = {
    'how': [
        ("Le frasi tra virgolette in questa guida sono italiano corrente, non le parole esatte di un esaminatore. Quali frasi usano davvero gli esaminatori? Segni quelle che non ha mai sentito e aggiunga quelle che mancano.",
         "The sentences in quotation marks in this guide are ordinary Italian, not an examiner's exact words. Which sentences do examiners really use? Mark the ones you have never heard and add the ones that are missing."),
        ("Le manovre e la guida nel traffico si svolgono in due momenti distinti, o insieme nello stesso percorso? Dove si fanno di solito le manovre?",
         "Are the maneuvers and the driving in traffic done at two separate times, or together in one drive? Where are the maneuvers usually done?"),
        ("L'auto dell'esame è sempre quella usata per le guide?",
         "Is the test car always the one used for the lessons?"),
    ],
    't-fluids': [
        ("I controlli descritti nella prima fase (olio, liquido di raffreddamento, liquido dei freni, pedale del freno, gioco dello sterzo, pressione degli pneumatici) sono corretti per l'auto della scuola? L'esaminatore chiede di farli, o solo di descriverli?",
         "Are the checks described in Part 1 (oil, coolant, brake fluid, brake pedal, steering play, tire pressure) correct for the school's car? Does the examiner ask the candidate to do them, or only to describe them?"),
    ],
    't-stop': [
        ("La frenata di emergenza viene chiesta all'esame? Come vogliono che sia eseguita?",
         "Is the emergency stop asked for at the test? How do examiners want it done?"),
        ("La partenza in salita viene chiesta? Il metodo descritto qui è quello giusto per l'auto della scuola?",
         "Is the hill start asked for? Is the method described here right for the school's car?"),
        ("Spegnere il motore più volte può far concludere l'esame?",
         "Can stalling the engine several times end the test?"),
    ],
    't-aut': [
        ("Gli esaminatori di questa sede portano mai i candidati in autostrada? Se no, usano una strada extraurbana principale al suo posto? Lo ha visto accadere, o è possibile solo sulla carta?",
         "Do examiners at this exam site ever take candidates onto the autostrada? If not, do they use a main extra-urban road in its place? Have you seen it happen, or is it possible only on paper?"),
    ],
    't-round': [
        ("Le quattro figure delle rotatorie a due corsie corrispondono a ciò che insegna? In particolare il ritorno indietro, che la circolare del Ministero non descrive.",
         "Do the four figures of two-lane roundabouts match what you teach? In particular going back the way you came, which the Ministry's circular does not describe."),
    ],
    'q': [
        ("Gli esaminatori fanno davvero domande di teoria prima della guida? Quali? Una risposta sbagliata ha conseguenze?",
         "Do examiners really ask theory questions before the drive? Which ones? Does a wrong answer have consequences?"),
    ],
    'end': [
        ("Che cosa manca in questa guida? Che cosa viene chiesto o osservato all'esame e qui non c'è?",
         "What is missing from this guide? What is asked or watched at the test and is not here?"),
        ("Che cosa è sbagliato, o diverso da come lo insegna?",
         "What is wrong, or different from how you teach it?"),
        ("Quali sono gli errori che più spesso fanno concludere l'esame in questa sede?",
         "Which mistakes most often end the test at this exam site?"),
    ],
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

    def alone(fig):
        return '\\begin{center}\\begin{minipage}{0.5\\linewidth}\\centering\n' + fig + '\\end{minipage}\\end{center}\n'

    def flush_para():
        if para:
            out.append(inline(' '.join(para)) + '\n\n')
            para.clear()

    def flush_list():
        nonlocal kind
        if lst:
            env = 'itemize' if kind == 'ul' else 'enumerate'
            body = f'\\begin{{{env}}}\n' + ''.join(f'\\item {x}\n' for x in lst) + f'\\end{{{env}}}\n'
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
                if held:
                    out.append(alone(held.pop()))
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
            out.append(alone(held.pop()))
        para.append(line.strip())
    flush_para(); flush_list()
    if held:
        out.append(alone(held.pop()))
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


def w(k):
    return esc(W[k][1 if EN else 0])


def card_tex(c, data, figs, seen):
    pair = lambda r: inline(r[0].replace(', the Italian auto club,', '') if EN else r[1])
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
        h += f'\\cardhead{{\\color{{endred}}{w("ends")}}}\n' + lst(ends, 'itemize')
    return '\\begin{card}\n' + h + '\\end{card}\n'


def ask(key):
    if CLEAN:
        return ''
    return ''.join('\\begin{ask}{' + w('ask') + '}\n' + esc(q[1 if EN else 0]) + '\n\\end{ask}\n\n' for q in QUESTIONS.get(key, []))


def topic_box(t, data, cards, figs):
    seen = set()
    return ('\\begin{attest}{' + w('box') + '}\n' +
            ''.join(card_tex(cards[i], data, figs, seen) for i in t['cards'] if i not in SKIP_CARDS) + '\\end{attest}\n\n' + ask(t['id']))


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
\usepackage[most]{tcolorbox}
\definecolor{askc}{HTML}{C2570C}
\newcounter{ask}
\newenvironment{ask}[1]{\refstepcounter{ask}\begin{tcolorbox}[enhanced,breakable=false,colback=askc!7,colframe=askc,boxrule=0.5pt,leftrule=3pt,arc=1.5pt,left=3mm,right=3mm,top=2mm,bottom=2mm,before skip=0.9em,after skip=0.9em]{\sffamily\footnotesize\bfseries\color{askc}\MakeUppercase{#1} \theask}\par\vspace{0.2em}}{\par\vspace{0.5em}{\color{askc!55}\dotfill\par\vspace{0.9em}\dotfill\par\vspace{0.9em}\dotfill}\end{tcolorbox}}
\definecolor{accent}{HTML}{3F3A8C}
\definecolor{endred}{HTML}{A3221C}
\definecolor{rule}{HTML}{BBBBBB}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.45em}
\setlist{leftmargin=1.4em,itemsep=0.12em,topsep=0.2em,parsep=0pt,partopsep=0pt}
\titleformat{\section}{\sffamily\Large\bfseries}{\thesection}{0.6em}{}
\titleformat{\subsection}{\sffamily\large\bfseries}{\thesubsection}{0.6em}{}
\titlespacing*{\section}{0pt}{1.8em}{0.5em}
\titlespacing*{\subsection}{0pt}{1.3em}{0.3em}
\setlength{\columnsep}{7mm}
\setlength{\columnseprule}{0.3pt}
\renewcommand{\columnseprulecolor}{\color{rule}}
\newcommand{\cardlab}[1]{{\sffamily\footnotesize\bfseries #1.}}
\newcommand{\cardhead}[1]{\par\vspace{0.25em}{\sffamily\footnotesize\bfseries #1}\par\nopagebreak\vspace{-0.15em}}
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
    body, held, used = [], {}, set()
    for i, (level, head, text) in enumerate(secs):
        if level == 0:
            body.append(render(text, figs))
            body.append('{\\small\\itshape ' + w('key') + ('' if CLEAN else ' ' + w('asknote')) + '\\par}\n\n')
            continue
        # A heading may carry more after the name the app looks up (an Italian
        # term in the English half), so match on how it begins, longest first.
        t = next((by_head[h] for h in sorted(by_head, key=len, reverse=True) if head.startswith(h)), None)
        if level == 3 and any(head.startswith(h) for h in extra_heads):
            held[t['id']] = text          # the question topics form their own chapter
            continue
        if level == 2:
            if head == data['sec']['summary'][L] and extra:
                p = parts[extra[0]['part']]
                body.append(f'\\section{{{esc(p[L])}}}\n' + inline(p['note'][0 if EN else 1]) + '\n\n' + ask('q'))
                for x in extra:
                    body.append(f'\\subsection{{{esc(x[L])}}}\n' + render(held.get(x['id'], ''), figs) + topic_box(x, data, cards, figs))
                    used.add(x['id'])
            if head == data['sec']['summary'][L]:
                continue          # the Summary repeats the body; the guide leaves it out
            body.append(f'\\section{{{inline(head)}}}\n' + render(text, figs) + (ask('how') if head.startswith(data['sec']['how'][L]) else ''))
        else:
            body.append(f'\\subsection{{{inline(head)}}}\n' + render(text, figs))
        if t and t['id'] not in used:
            # A topic whose notes are a whole chapter gets its cards once the
            # chapter's own subsections are done; a subsection gets them at once.
            nxt = secs[i + 1][0] if i + 1 < len(secs) else 2
            if level == 3 or nxt != 3:
                body.append(topic_box(t, data, cards, figs)); used.add(t['id'])
    body.append(ask('end'))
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
