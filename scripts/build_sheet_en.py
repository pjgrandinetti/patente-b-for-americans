#!/usr/bin/env python3
"""The Ministry's road test sheet in English (20261106f).

Writes public_html/files/road-test-sheet-english.pdf, this app's translation of
the blank *Scheda esame pratico di guida* (public_html/files/
scheda-esame-pratico-guida-b.pdf, attached to circular 18501 of 7 September
2017). Edit the text here and rerun. It needs a Chromium binary to print the
page: CHROME=/path/to/chrome python3 scripts/build_sheet_en.py, or the
Playwright headless shell in ~/Library/Caches/ms-playwright is found by itself.
"""
import glob, html, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'public_html', 'files', 'road-test-sheet-english.pdf')

# (heading, note, [(group, [lines])]) per part; a group of None has no title.
PARTS = [
    ('Part 1: getting ready to drive', None, [
        ('Mandatory checks', None),
        ('1.1 Adjusting the seat to the correct driving position. Check that the candidate can:', [
            'sit at the right distance from the pedals',
            'sit at the right distance from the steering wheel',
            'adjust the height of the seat',
            'adjust the angle of the seat back',
        ]),
        ('1.2 Mirrors. Check that the candidate can correctly adjust:', [
            'the inside rearview mirror',
            'the left mirror',
            'the right mirror (if present)',
        ]),
        ('1.3 Seat belts. Check that the candidate can:', [
            'fasten the seat belt correctly',
            'adjust the height of the seat belt correctly (if possible)',
        ]),
        ('1.4 Head restraint. Check that the candidate can:', [
            'adjust the head restraint',
        ]),
        ('1.5 Closing the doors. Check that the candidate can:', [
            'set the child safety lock on the doors (if present)',
            'check that the doors are properly closed',
            'check that the trunk is properly closed (if present)',
            'point out the warning light for an open door (if present)',
            'open the hood',
        ]),
        ('Checks of the equipment (at least 2, picked at random)', None),
        ('1.6 Tires. Check that the candidate can:', [
            'check the tread depth by eye',
            'check the tire pressure by eye',
            'check that the tire size matches the one on the registration document',
            'find the recommended tire pressure',
            'check that the sidewalls show no cuts or bulges',
            'say whether the car has a full-size spare, a compact spare, or an inflate-and-repair kit',
        ]),
        ('1.7 Steering. Check that the candidate can:', [
            'point out the controls on the steering wheel',
            'check the steering for abnormal movement',
        ]),
        ('1.8 Brakes. Check that the candidate can:', [
            'check the brake pedal for free travel',
            'find and apply the parking brake',
            'point out the warning lights of the brake system',
        ]),
        ('1.9 Fluid levels. Check that the candidate can:', [
            'check the brake fluid level',
            'check the engine oil level',
            'check the coolant level',
            'show where the washer fluid is added',
            'show where the engine oil is added',
        ]),
        ('1.10 Lights and signals. Check that the candidate can:', [
            'check the general condition of the lights and reflectors',
            'turn on the low beams',
            'turn on the high beams',
            'point out the indicator lights for the lights and the high beams',
            'turn on the turn signals',
            'turn on the hazard lights, where present',
            'set the headlight leveling control for the load in the car',
            'turn on the front fog lights (if present)',
            'turn on the rear fog light (if present)',
        ]),
        ('1.11 Horn. Check that the candidate can:', [
            'sound the horn',
        ]),
    ]),
    ('Part 2: maneuvers', None, [
        ('2.1 Check that the candidate can perform:', [
            'reversing in a straight line, or around a corner to the right or the left, staying in the correct lane',
            'turning the car around, using both forward and reverse gears',
            'parking and pulling out of the space (parallel, at a right angle or at an angle; forward or in reverse; on the level or on a slope)',
            'braking to stop at a given point; an emergency stop is optional',
        ]),
    ]),
    ('Part 3: behavior in traffic', None, [
        ('3.1 Check that the candidate can perform:', [
            'moving off from a standstill: from a parking space, after a stop in traffic, out of a side road',
            'driving on a straight road: behavior toward oncoming vehicles, also where space is limited',
            'driving through curves',
            'junctions: approaching and crossing junctions and ramps',
            'changing direction: right and left turns; lane changes',
            'entering and leaving the autostrada (or a similar road): in by the acceleration lane, out by the deceleration lane',
            'passing: passing other vehicles (if possible); going around obstacles (for example parked cars); being passed by other vehicles (where it happens)',
            'special features of the road (where present): roundabouts; railroad crossings; bus and tram stops; pedestrian crossings; long uphill and downhill stretches; tunnels',
            'taking the necessary precautions when getting out of the car',
        ]),
    ]),
    ('Part for the trailer license only (B with code 96)', 'This part is not used in an ordinary category B test.', [
        ('1.1 Check that the candidate can perform:', [
            'accelerating and decelerating',
            'reversing',
            'driving through curves',
            'braking: stopping distance, and braking with avoidance',
            'changing lanes',
            'controlling the sway of a trailer',
            'uncoupling a trailer from the motor vehicle and coupling it again',
            'parking',
        ]),
    ]),
]

CSS = """
@page { size: A4; margin: 11mm 13mm 11mm 13mm; }
body { font: 9pt/1.26 -apple-system, 'Helvetica Neue', Arial, sans-serif; color: #111; margin: 0; }
.note { border: 1px solid #999; padding: 5pt 7pt; font-size: 8.6pt; margin: 0 0 8pt; }
h1 { font-size: 13pt; margin: 0 0 2pt; }
.sub { font-size: 9pt; margin: 0 0 7pt; color: #333; }
.name { margin: 0 0 8pt; }
h2 { font-size: 10pt; margin: 7pt 0 2pt; padding: 2pt 5pt; background: #e6e6e6; break-after: avoid; }
h3 { font-size: 8.8pt; margin: 4pt 0 1pt; text-transform: uppercase; letter-spacing: .03em; break-after: avoid; }
.pn { font-size: 8.6pt; font-style: italic; margin: 0 0 3pt; }
table { width: 100%; border-collapse: collapse; margin: 0 0 2pt; break-inside: avoid; }
th { text-align: left; font-weight: 600; padding: 2pt 0 .5pt; }
td { padding: .8pt 0 .8pt 9pt; vertical-align: top; border-bottom: .4pt solid #ccc; }
td.b { width: 30pt; padding-left: 4pt; text-align: center; white-space: nowrap; font-size: 8pt; }
.res { margin-top: 10pt; display: flex; gap: 30pt; font-weight: 600; }
.lines div { border-bottom: .5pt solid #777; height: 13pt; }
"""

def build_html():
    e = html.escape
    h = ['<!doctype html><html lang="en"><meta charset="utf-8"><title>Road test examination sheet, category B (English translation)</title>',
         '<style>' + CSS + '</style><body>',
         '<p class="note"><strong>Unofficial English translation.</strong> The original is the Italian Ministry of Transport\'s '
         '<em>Scheda esame pratico di guida</em> for category B, attached to circular 18501 of 7 September 2017. '
         'This translation was made by the Patente B study app (patente.physyapps.com) and is not a Ministry document. '
         'A later circular suspended the sheet\'s use, so a candidate is not given one.</p>',
         '<h1>Road test examination sheet</h1>',
         '<p class="sub">License categories B, B with code 96, and special licenses</p>',
         '<p class="name">Last name ______________________________ &nbsp; First name ______________________________</p>']
    for title, note, groups in PARTS:
        h.append('<h2>' + e(title) + '</h2>')
        if note:
            h.append('<p class="pn">' + e(note) + '</p>')
        for g, lines in groups:
            if lines is None:
                h.append('<h3>' + e(g) + '</h3>')
                continue
            h.append('<table><tr><th colspan="3">' + e(g) + '</th></tr>')
            for ln in lines:
                h.append('<tr><td>' + e(ln) + '</td><td class="b">YES &#9744;</td><td class="b">NO &#9744;</td></tr>')
            h.append('</table>')
    h.append('<div class="res"><span>&#9744; PASSED ____________________</span><span>&#9744; FAILED ____________________</span></div>')
    h.append('<h3>Notes</h3><div class="lines">' + '<div></div>' * 4 + '</div></body></html>')
    return '\n'.join(h)

def chrome():
    c = os.environ.get('CHROME')
    if c:
        return c
    hits = sorted(glob.glob(os.path.expanduser(
        '~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell')))
    if hits:
        return hits[-1]
    sys.exit('No Chromium found. Set CHROME=/path/to/chrome.')

def main():
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, 'sheet.html')
        open(src, 'w', encoding='utf-8').write(build_html())
        subprocess.run([chrome(), '--headless', '--no-pdf-header-footer', '--user-data-dir=' + os.path.join(d, 'p'),
                        '--print-to-pdf=' + OUT, 'file://' + src], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print('wrote', os.path.relpath(OUT, ROOT), os.path.getsize(OUT), 'bytes')

if __name__ == '__main__':
    main()
