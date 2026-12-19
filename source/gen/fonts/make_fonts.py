"""Make the PDF fonts from the site's own web fonts (run only if those change; needs: pip install fonttools brotli).

The site serves each font as two woff2 files (latin and latin-ext) and Schibsted Grotesk as a variable font.
The PDF builder (reportlab) needs one static TrueType file per style, so this merges the two halves, fixes
Schibsted at weight 400 (500 for the name and title), and makes a slanted copy for titles, slanted the way browsers slant a font that has
no italic (skew 0.25). Advance widths of the Schibsted files are tightened by 0.6 %, which stands in for the
kerning that reportlab does not apply, so lines break where a browser would break them."""
import os
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.merge import Merger, Options
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, '..', '..', '..', 'public', 'webfonts')
TRACK = 0.994
def static(name, tmp, wght=400):
    f = TTFont(os.path.join(WEB, name + '.woff2')); f.flavor = None
    if 'fvar' in f: f = instancer.instantiateVariableFont(f, {'wght': wght})
    f.save(tmp); return tmp
def merged(family, out, wght=400):
    parts = [static(family % sub, os.path.join(HERE, '_%s.ttf' % sub), wght) for sub in ('latin', 'latin-ext')]
    f = Merger(options=Options(drop_tables=['GSUB', 'GPOS', 'GDEF'])).merge(parts)
    for p in parts: os.remove(p)
    return f
def track(f):
    hm = f['hmtx']
    for g, (adv, lsb) in list(hm.metrics.items()): hm.metrics[g] = (round(adv * TRACK), lsb)
# The name and title, as on the site since Dec 2026: Schibsted Grotesk at weight 500
m = merged('schibsted-grotesk-%s-wght-normal', None, 500); track(m)
for rec in m['name'].names:
    if rec.nameID in (2, 17): rec.string = 'Medium'
    if rec.nameID == 4: rec.string = 'Schibsted Grotesk Medium'
    if rec.nameID == 6: rec.string = 'SchibstedGrotesk-Medium'
m.save(os.path.join(HERE, 'SchibstedGrotesk-Medium.ttf'))
f = merged('schibsted-grotesk-%s-wght-normal', None); track(f)
f.save(os.path.join(HERE, 'SchibstedGrotesk-Regular.ttf'))
gs = f.getGlyphSet(); glyf = f['glyf']; new = {}
for name in f.getGlyphOrder():
    rec = DecomposingRecordingPen(gs); gs[name].draw(rec)   # decompose, so accents are not slanted twice
    pen = TTGlyphPen(None); rec.replay(TransformPen(pen, (1, 0, 0.25, 1, 0, 0))); new[name] = pen.glyph()
for name, g in new.items(): glyf[name] = g
for name in f.getGlyphOrder(): glyf[name].recalcBounds(glyf)
f['post'].italicAngle = -14.0
for rec in f['name'].names:
    if rec.nameID in (2, 17): rec.string = 'Italic'
    if rec.nameID == 4: rec.string = 'Schibsted Grotesk Italic'
    if rec.nameID == 6: rec.string = 'SchibstedGrotesk-Italic'
f.save(os.path.join(HERE, 'SchibstedGrotesk-Oblique.ttf'))
print('fonts written')
