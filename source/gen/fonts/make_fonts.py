"""Make the PDF fonts from the site's own web fonts (run only if those change; needs: pip install fonttools brotli).

The site serves Gelasio (since Dec 2026 its one typeface) as variable woff2 files, split into latin and latin-ext.
The PDF builder (reportlab) needs one static TrueType file per style, so this merges the two halves and fixes the
weight: Gelasio Regular (400) for the text, Italic (400) for titles of works; DM Serif Display for the name;
Radio Canada Big (500) for the title.
Advance widths are tightened by 0.6 %, which stands in for the kerning that reportlab does not apply, so lines
break about where a browser would break them."""
import os
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.merge import Merger, Options
HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, '..', '..', '..', 'public', 'webfonts')
TRACK = 0.994
def static(name, tmp, wght):
    f = TTFont(os.path.join(WEB, name + '.woff2')); f.flavor = None
    if 'fvar' in f: f = instancer.instantiateVariableFont(f, {'wght': wght})
    f.save(tmp); return tmp
def merged(family, wght):
    parts = [static(family % sub, os.path.join(HERE, '_%s.ttf' % sub), wght) for sub in ('latin', 'latin-ext')]
    f = Merger(options=Options(drop_tables=['GSUB', 'GPOS', 'GDEF'])).merge(parts)
    for p in parts: os.remove(p)
    hm = f['hmtx']
    for g, (adv, lsb) in list(hm.metrics.items()): hm.metrics[g] = (round(adv * TRACK), lsb)
    return f
def named(f, style, full, ps):
    for rec in f['name'].names:
        if rec.nameID in (2, 17): rec.string = style
        if rec.nameID == 4: rec.string = full
        if rec.nameID == 6: rec.string = ps
    return f
for style, fam, w in (('Regular', 'normal', 400), ('Italic', 'italic', 400)):
    f = named(merged('gelasio-%s-wght-' + fam, w), style, 'Gelasio ' + style, 'Gelasio-' + style)
    if style == 'Italic': f['post'].italicAngle = -10.0
    f.save(os.path.join(HERE, 'Gelasio-%s.ttf' % style))
# The name (DM Serif Display, the wordmark) and the title (Radio Canada Big 500), as on the site
named(merged('dm-serif-display-%s-400-normal', 400), 'Regular', 'DM Serif Display', 'DMSerifDisplay-Regular').save(os.path.join(HERE, 'DMSerifDisplay-Regular.ttf'))
named(merged('radio-canada-big-%s-wght-normal', 500), 'Medium', 'Radio Canada Big Medium', 'RadioCanadaBig-Medium').save(os.path.join(HERE, 'RadioCanadaBig-Medium.ttf'))
print('fonts written')
