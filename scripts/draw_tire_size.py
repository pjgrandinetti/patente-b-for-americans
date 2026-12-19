#!/usr/bin/env python3
"""Draw the tire-size figure of the driving test page (20261105n).

review_media/tire-size-{en,it}.svg: where the tire size is read, twice. Above,
the marking on the tire's sidewall with each part named. Below, a schematic of
the registration document (carta di circolazione), four numbered panels, with
panel 3 enlarged and the line ELENCO PNEUMATICI AMMESSI marked.

The document's LAYOUT follows a real carta di circolazione of 2026 (Mod.
MC 820 D): four panels, the tire sizes in panel 3. Nothing else of that
document is drawn: the other lines are gray bars, and the size shown is an
example, not that car's. The words on the document stay Italian in both
files, since they are what is printed. Light colors only.
Edit the labels HERE and rerun; both files come from one drawing.
"""
from pathlib import Path
OUT = Path(__file__).resolve().parents[1] / "public_html" / "review_media"

SIZE = ["195", "/", "55", "R", "16", "87", "H"]
L = {
 "en": dict(
    parts=[["width", "in mm"], ["height, as", "% of width"], ["radial", "tire"], ["rim, in", "inches"], ["load", "index"], ["speed", "code"]],
    tire="On the sidewall of the tire",
    same=["The size on the tire must be one of the sizes", "listed on the registration document."],
    doc="Registration document", panel="Panel 3, enlarged",
    title="Where the tire size is read. Above, the marking 195/55 R16 87H on the sidewall of a tire, with each part named: width in millimeters, height as a percentage of the width, radial tire, rim diameter in inches, load index and speed code. Below, the registration document with its four numbered panels, and panel 3 enlarged, where the line ELENCO PNEUMATICI AMMESSI is followed by the same size."),
 "it": dict(
    parts=[["larghezza", "in mm"], ["altezza, in %", "della larghezza"], ["pneumatico", "radiale"], ["cerchio,", "in pollici"], ["indice", "di carico"], ["codice di", "velocità"]],
    tire="Sul fianco dello pneumatico",
    same=["La misura sullo pneumatico deve essere una di quelle", "elencate sulla carta di circolazione."],
    doc="Carta di circolazione", panel="Riquadro 3, ingrandito",
    title="Dove si legge la misura dello pneumatico. In alto, la sigla 195/55 R16 87H sul fianco di uno pneumatico, con il nome di ogni parte: larghezza in millimetri, altezza in percentuale della larghezza, pneumatico radiale, diametro del cerchio in pollici, indice di carico e codice di velocità. In basso, la carta di circolazione con i suoi quattro riquadri numerati, e il riquadro 3 ingrandito, dove la riga ELENCO PNEUMATICI AMMESSI è seguita dalla stessa misura."),
}
FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
W, H = 640, 640
INK, MUTE, BLUE, MARK = "#1F2937", "#5B6472", "#1D4ED8", "#FDE68A"
RUBBER, RIM, PAPER, EDGE, BAR = "#374151", "#CBD5E1", "#FBF7E2", "#7D97D6", "#D9D3B4"

def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")

def draw(lang):
    t = L[lang]; o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" font-family="{FONT}">')
    o.append(f'<title>{esc(t["title"])}</title>')
    o.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')

    # ── The tire: a slice of the sidewall, the size written along it ──
    cx, cy = 320, 560
    o.append('<defs><clipPath id="slice"><rect x="30" y="34" width="580" height="96"/></clipPath>'
             f'<path id="arc" d="M {cx-470} {cy} A 470 470 0 0 1 {cx+470} {cy}"/></defs>')
    o.append(f'<text x="320" y="24" text-anchor="middle" font-size="16" font-weight="600" fill="{INK}">{esc(t["tire"])}</text>')
    o.append('<g clip-path="url(#slice)">'
             f'<circle cx="{cx}" cy="{cy}" r="520" fill="{RUBBER}"/>'
             f'<circle cx="{cx}" cy="{cy}" r="520" fill="none" stroke="#111827" stroke-width="10" stroke-dasharray="14 10"/>'
             f'<circle cx="{cx}" cy="{cy}" r="440" fill="{RIM}"/>'
             f'<circle cx="{cx}" cy="{cy}" r="440" fill="none" stroke="#94A3B8" stroke-width="3"/></g>')
    o.append(f'<text font-family="{MONO}" font-size="30" font-weight="700" fill="#ffffff" letter-spacing="2"><textPath href="#arc" startOffset="50%" text-anchor="middle">{"".join(SIZE[:3])} {"".join(SIZE[3:5])} {"".join(SIZE[5:])}</textPath></text>')

    # ── The size taken apart: one column per part ──
    xs = [70, 150, 200, 290, 375, 475, 565]          # 195 / 55 R 16 87 H
    y = 186
    for x, s in zip(xs, SIZE):
        o.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-family="{MONO}" font-size="38" font-weight="700" fill="{MUTE if s == "/" else INK}">{s}</text>')
    cols = [xs[0], xs[2], xs[3], xs[4], xs[5], xs[6]]
    half = [36, 26, 14, 26, 26, 14]
    for x, h, lab in zip(cols, half, t["parts"]):
        o.append(f'<path d="M {x-h} {y+10} v 6 h {2*h} v -6" fill="none" stroke="{BLUE}" stroke-width="2"/>')
        for k, line in enumerate(lab):
            o.append(f'<text x="{x}" y="{y+36+k*18}" text-anchor="middle" font-size="14" fill="{INK}">{esc(line)}</text>')

    # ── The sentence that joins the two ──
    for k, line in enumerate(t["same"]):
        o.append(f'<text x="320" y="{282+k*21}" text-anchor="middle" font-size="16" font-weight="600" fill="{BLUE}">{esc(line)}</text>')

    # ── The document: four panels, panel 3 marked ──
    o.append(f'<text x="125" y="350" text-anchor="middle" font-size="16" font-weight="600" fill="{INK}">{esc(t["doc"])}</text>')
    pw, ph, gx, gy, x0, y0 = 88, 118, 10, 10, 32, 364
    for n in range(4):
        px = x0 + (n % 2) * (pw + gx); py = y0 + (n // 2) * (ph + gy)
        hot = n == 2
        o.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="3" fill="{PAPER}" stroke="{BLUE if hot else EDGE}" stroke-width="{3 if hot else 1.5}"/>')
        o.append(f'<rect x="{px+pw-24}" y="{py+6}" width="18" height="18" rx="2" fill="{BLUE if hot else EDGE}"/>')
        o.append(f'<text x="{px+pw-15}" y="{py+20}" text-anchor="middle" font-size="14" font-weight="700" fill="#ffffff">{n+1}</text>')
        rows = [0.55, 0.7, 0.5, 0.75, 0.6, 0.45] if n != 3 else []
        for k, f in enumerate(rows):
            mark = hot and k == 3
            o.append(f'<rect x="{px+8}" y="{py+34+k*13}" width="{(pw-16)*f:.0f}" height="6" rx="2" fill="{"#F59E0B" if mark else BAR}"/>')
    # ── Panel 3, enlarged ──
    zx, zy, zw, zh = 262, 338, 348, 284
    o.append(f'<path d="M {x0+pw} {y0+ph+gy+20} L {zx} {zy+16} M {x0+pw} {y0+2*ph+gy-8} L {zx} {zy+zh-16}" stroke="{BLUE}" stroke-width="1.5" stroke-dasharray="5 4" fill="none"/>')
    o.append(f'<rect x="{zx}" y="{zy}" width="{zw}" height="{zh}" rx="5" fill="{PAPER}" stroke="{BLUE}" stroke-width="3"/>')
    o.append(f'<rect x="{zx+zw-40}" y="{zy+10}" width="30" height="30" rx="3" fill="{BLUE}"/>')
    o.append(f'<text x="{zx+zw-25}" y="{zy+33}" text-anchor="middle" font-size="22" font-weight="700" fill="#ffffff">3</text>')
    o.append(f'<text x="{zx+16}" y="{zy+31}" font-size="15" font-weight="600" fill="{INK}">{esc(t["panel"])}</text>')
    ly = zy + 62
    for f in (0.62, 0.78, 0.5, 0.7):
        o.append(f'<rect x="{zx+16}" y="{ly-9}" width="{(zw-32)*f:.0f}" height="10" rx="3" fill="{BAR}"/>'); ly += 24
    o.append(f'<text x="{zx+16}" y="{ly+4}" font-family="{MONO}" font-size="17" font-weight="700" fill="{INK}">ELENCO PNEUMATICI AMMESSI</text>'); ly += 30
    o.append(f'<rect x="{zx+10}" y="{ly-18}" width="{zw-20}" height="30" rx="4" fill="{MARK}" stroke="#F59E0B" stroke-width="2"/>')
    o.append(f'<text x="{zx+16}" y="{ly+5}" font-family="{MONO}" font-size="20" font-weight="700" fill="{INK}">195/55 R16 87H</text>'); ly += 40
    for f in (0.55, 0.8, 0.66):
        o.append(f'<rect x="{zx+16}" y="{ly-9}" width="{(zw-32)*f:.0f}" height="10" rx="3" fill="{BAR}"/>'); ly += 24
    o.append('</svg>')
    return "\n".join(o) + "\n"

if __name__ == "__main__":
    for lang in ("en", "it"):
        p = OUT / f"tire-size-{lang}.svg"
        p.write_text(draw(lang), encoding="utf-8")
        print("wrote", p.relative_to(OUT.parents[1]))
