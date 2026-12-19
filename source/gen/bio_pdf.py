"""The downloadable Biography PDF, drawn from the bio text (source/text/bio.json) by build.py.

Matches the look of the earlier hand-made PDF: A4, off-white page, the OH monogram and name, a large
"Biography" heading, the bio in Schibsted Grotesk, and a one-line footer. Titles marked <cite> in the
bio are set in italic (a slanted Schibsted, as browsers draw it). If a language runs long, the type
steps down a little to keep one page, and only then flows onto a second page.
Needs the Python package reportlab. The fonts are in source/gen/fonts (static copies of the site's web fonts).
"""
import io, os, re
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph

HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, PAPER, RED = HexColor('#111213'), HexColor('#666666'), HexColor('#FBFBF9'), HexColor('#C0362C')
W, H = A4
LEFT = 59.52; WIDTH = W - 2 * LEFT
TOP_BODY = 140.95            # baseline of the first line of text, from the top of the page
SIZES = [9.75, 9.5, 9.25, 9.0]  # 9.75 pt (13 px) is the original; smaller only to stay on one page
_fonts = False


# Left side bearings of Schibsted Grotesk 500 capitals, as a share of the em (from SchibstedGrotesk-Medium.ttf)
LSB_HEAD = {"A": 0.008, "B": 0.077, "C": 0.041, "D": 0.077, "E": 0.077, "F": 0.077, "G": 0.042, "H": 0.077, "I": 0.04, "J": 0.023, "K": 0.077, "L": 0.077, "M": 0.058, "N": 0.077, "O": 0.042, "P": 0.077, "Q": 0.042, "R": 0.077, "S": 0.029, "T": 0.024, "U": 0.065, "V": 0.021, "W": 0.027, "X": 0.021, "Y": 0.019, "Z": 0.028}
def lsb(text, size):
    """How far the first letter's ink sits right of its origin, in points."""
    return LSB_HEAD.get(text[:1].upper(), 0) * size

def fonts():
    global _fonts
    if _fonts: return
    for name, f in [('OH-Head', 'SchibstedGrotesk-Medium'), ('OH-Sans', 'SchibstedGrotesk-Regular'), ('OH-Sans-It', 'SchibstedGrotesk-Oblique')]:
        pdfmetrics.registerFont(TTFont(name, os.path.join(HERE, 'fonts', f + '.ttf')))
    addMapping('OH-Sans', 0, 0, 'OH-Sans'); addMapping('OH-Sans', 0, 1, 'OH-Sans-It')
    addMapping('OH-Sans', 1, 0, 'OH-Sans'); addMapping('OH-Sans', 1, 1, 'OH-Sans-It')
    _fonts = True


def path_ops(d):
    """Parse an SVG path made of absolute M, L, C and Z commands."""
    out = []
    for cmd, nums in re.findall(r'([MLCZ])([^MLCZ]*)', d):
        v = [float(x) for x in re.findall(r'-?\d*\.?\d+(?:e-?\d+)?', nums)]
        if cmd == 'Z': out.append(('Z', [])); continue
        n = {'M': 2, 'L': 2, 'C': 6}[cmd]
        for i in range(0, len(v), n):
            out.append((cmd if not (cmd == 'M' and i) else 'L', v[i:i + n]))
    return out


def draw_mono(c, ops, viewbox, x, top, width):
    vx, vy, vw, vh = viewbox; s = width / vw
    p = c.beginPath()
    X = lambda a: x + (a - vx) * s
    Y = lambda b: H - (top + (b - vy) * s)
    for cmd, v in ops:
        if cmd == 'M': p.moveTo(X(v[0]), Y(v[1]))
        elif cmd == 'L': p.lineTo(X(v[0]), Y(v[1]))
        elif cmd == 'C': p.curveTo(X(v[0]), Y(v[1]), X(v[2]), Y(v[3]), X(v[4]), Y(v[5]))
        else: p.close()
    c.setFillColor(RED); c.drawPath(p, stroke=0, fill=1, fillMode=0)


def build(paragraphs, out_path, title, note, mono, lang='en', name='Oliver Herbert',
          site='oliverherbertcello.com', email='contact@oliverherbertcello.com'):
    """paragraphs: list of strings with <i> for titles (already escaped for reportlab)."""
    fonts()
    ops, viewbox = path_ops(mono[0]), mono[1]

    def page(c, doc):
        c.saveState()
        c.setFillColor(PAPER); c.rect(0, 0, W, H, stroke=0, fill=1)
        c.setFillColor(MUTED); c.setFont('OH-Sans', 8.5)
        items = [site, email, note]; gap = 50.8
        widths = [pdfmetrics.stringWidth(t, 'OH-Sans', 8.5) for t in items]
        x = (W - sum(widths) - gap * (len(items) - 1)) / 2
        for t, w in zip(items, widths):
            c.drawString(x, H - 811.46, t); x += w + gap
        if doc.page == 1:
            draw_mono(c, ops, viewbox, LEFT, 49.08, 24.7)
            # Name and title in Schibsted Grotesk 500, as on the site; the title drawn back by its first letter's
            # left side bearing so its edge lines up with the text below, and tracked a little tighter at size.
            c.setFillColor(INK); c.setFont('OH-Head', 15); c.drawString(94.02, H - 63.75, name, charSpace=-0.15)
            c.setFont('OH-Head', 30); c.drawString(LEFT - lsb(title, 30), H - 111.72, title, charSpace=-0.66)
        c.restoreState()

    for i, size in enumerate(SIZES):
        style = ParagraphStyle('bio', fontName='OH-Sans', fontSize=size, leading=size * 14.17 / 9.75,
                               textColor=INK, spaceAfter=6.8 * size / 9.75)
        flow = [Paragraph(p, style) for p in paragraphs]
        first_top = H - TOP_BODY + size   # reportlab sets the first baseline one font size below the frame top
        bottom = H - 802   # the last line of text may sit about 20 pt above the footer line, as in the original
        f1 = Frame(LEFT, bottom, WIDTH, first_top - bottom, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id='f1')
        f2 = Frame(LEFT, bottom, WIDTH, H - 60 - bottom, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id='f2')
        buf = io.BytesIO()
        doc = BaseDocTemplate(buf, pagesize=A4, invariant=1, initialFontName='OH-Sans', initialFontSize=size, title='%s, %s' % (name, title), author=name, lang=lang,
                              leftMargin=LEFT, rightMargin=LEFT, topMargin=0, bottomMargin=0)
        doc.addPageTemplates([PageTemplate('first', [f1], onPage=page, autoNextPageTemplate='rest'),
                              PageTemplate('rest', [f2], onPage=page)])
        doc.build(flow)
        if doc.page == 1 or i == len(SIZES) - 1: break
    data = buf.getvalue()
    old = open(out_path, 'rb').read() if os.path.exists(out_path) else None
    if data != old:
        with open(out_path, 'wb') as fh: fh.write(data)
        return True
    return False
