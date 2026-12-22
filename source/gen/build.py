#!/usr/bin/env python3
"""Build the site and the Biography PDF from the design template and the text tables.

  python3 source/gen/build.py            build every published language (LANGS below), check the texts
  python3 source/gen/build.py --status   list missing and out-of-date translations for every language
  python3 source/gen/build.py --status de   ... with the old and new English beside each out-of-date German text

Design: source/oliver-herbert-dot.html (markup, styles, script) with placeholders:
  {{key}}            a text from source/text/page.json (HTML; inside the script it is escaped for a JS string)
  {{bio:section n}}  paragraph n of that About section, assembled from source/text/bio.json
  {{data:name}}      source/text/<name>.json (concerts, films, albums, projects, chrono, tracks) as a JS value
Texts: any text that can differ by language is an object {"en": ..., "de": ..., "de_from": ..., "es": ..., "es_from": ...}.
"de_from" holds the English the German was made from; when "en" changes, the German counts as out of date until it is
updated and "de_from" set to the new English. Plain strings (names, dates, links) are the same in every language.
"""
import datetime, html, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'source', 'oliver-herbert-dot.html')
TEXT = os.path.join(ROOT, 'source', 'text')
LANGS = os.environ.get('LANGS', 'en de es').split()   # published languages, English first
ALL_LANGS = ['en', 'de', 'es']
URL = 'https://oliverherbertcello.com/'
DATA = ['concerts', 'films', 'albums', 'projects', 'chrono', 'tracks']
TEXT_KEYS = {'en', 'de', 'es', 'de_from', 'es_from', 'in', 'note'}


def is_text(o):
    return isinstance(o, dict) and 'en' in o and set(o) <= TEXT_KEYS


class Texts:
    def __init__(self):
        load = lambda n: json.load(open(os.path.join(TEXT, n + '.json'), encoding='utf-8'))
        self.page, self.bio = load('page'), load('bio')
        self.data = {n: load(n) for n in DATA}
        self.problems = {}   # lang -> list of (where, kind, obj)

    def pick(self, o, lang, where):
        if lang == 'en' or not is_text(o):
            return o['en'] if is_text(o) else o
        if o.get(lang) in (None, ''):
            self.problems.setdefault(lang, []).append((where, 'missing', o)); return o['en']
        if o.get(lang + '_from') != o['en']:
            self.problems.setdefault(lang, []).append((where, 'out of date', o))
        return o[lang]

    def resolve(self, o, lang, where):
        if is_text(o): return self.pick(o, lang, where)
        if isinstance(o, list): return [self.resolve(x, lang, '%s[%d]' % (where, i)) for i, x in enumerate(o)]
        if isinstance(o, dict): return {k: self.resolve(v, lang, '%s.%s' % (where, k)) for k, v in o.items()}
        return o

    def text(self, key, lang):
        if key not in self.page: sys.exit('build: no text "%s" in source/text/page.json' % key)
        return self.pick(self.page[key], lang, 'page:' + key)

    def sentence(self, sid, lang):
        return self.pick(self.bio['sentences'][sid], lang, 'bio:' + sid)

    def check_bio(self):
        S = self.bio['sentences']
        site = {i for paras in self.bio['site'].values() for p in paras for i in p}
        pdf = {i for p in self.bio['pdf'] for i in p}
        for i in site | pdf:
            if i not in S: sys.exit('build: bio.json uses sentence "%s", which is not in "sentences"' % i)
        for i, s in S.items():
            want = 'both' if (i in site and i in pdf) else 'site' if i in site else 'pdf' if i in pdf else 'unused'
            if s.get('in') != want:
                sys.exit('build: bio sentence "%s" is marked "%s" but the layouts use it for "%s". Fix "in" or the layouts.' % (i, s.get('in'), want))

    def every_text(self):
        """(where, obj) for every translatable text, for --status."""
        def walk(o, where):
            if is_text(o): yield where, o
            elif isinstance(o, list):
                for i, x in enumerate(o): yield from walk(x, '%s[%d]' % (where, i))
            elif isinstance(o, dict):
                for k, v in o.items(): yield from walk(v, '%s.%s' % (where, k))
        for k, v in self.page.items(): yield 'page:' + k, v
        for k, v in self.bio['sentences'].items(): yield 'bio:' + k, v
        for n in DATA: yield from walk(self.data[n], n)


# How a bio sentence reads in each version
def bio_site(t):
    t = re.sub(r'<pdf>.*?</pdf>', '', t, flags=re.S)
    return re.sub(r'</?(site|cite)>', '', t)


def bio_pdf_markup(t):
    t = re.sub(r'<site>.*?</site>', '', t, flags=re.S); t = re.sub(r'</?pdf>', '', t)
    t = t.replace('<cite>', '\x01').replace('</cite>', '\x02')
    t = html.unescape(re.sub(r'<[^>]+>', '', t))
    t = t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return t.replace('\x01', '<i>').replace('\x02', '</i>')


def js_value(name, rows):
    """The data as the page's script expects it (arrays for concerts, films, albums; as stored for the rest)."""
    if name == 'concerts':
        rows = [[c['start'], c['end'], c['title'], c['place'], c['program'], c['details'], c['url']] + ([c['link']] if 'link' in c else []) for c in rows]
    elif name == 'films':
        rows = [[f['composer'], f['title'], f['detail'], f['with'], f['youtube'], f['still'], f['start']] for f in rows]
    elif name == 'albums':
        rows = [[a['cover'], a['title'], a['detail'], a['with'], a['links']] + ([a['more']] if 'more' in a else []) for a in rows]
    dump = lambda x: json.dumps(x, ensure_ascii=False).replace('</', '<\\/')
    return '[\n    ' + ',\n    '.join(dump(r) for r in rows) + '\n  ]'


def js_str(s):
    return s.replace('\\', '\\\\').replace("'", "\\'").replace('"', '\\"').replace('\n', '\\n').replace('</', '<\\/')


LANG_NAMES = {'en': 'English', 'de': 'Deutsch', 'es': 'Español'}


def lang_href(here, to):
    """Relative link from one language's page to another's (relative, so a local or preview copy works too)."""
    if here == to: return './'
    return (to + '/' if to != 'en' else '') if here == 'en' else ('../' + (to + '/' if to != 'en' else ''))


def lang_links(T, lang, where):
    """The language switcher: EN · DE · ES, one link per published language. Empty while only English is published."""
    if len(LANGS) < 2: return ''
    links = ''.join('<a href="%s" hreflang="%s" lang="%s" data-lang="%s" aria-label="%s"%s>%s</a>' % (
        lang_href(lang, l), l, l, l, LANG_NAMES[l], ' aria-current="page"' if l == lang else '', l.upper()) for l in LANGS)
    if where == 'top': return '<span class="top-langs" role="group" aria-label="%s">%s</span>' % (T.text('nav.language', lang), links)
    if where == 'hero':   # phones: on the landing photo, with dots between
        dot = '<span class="sep" aria-hidden="true">·</span>'
        return '<nav class="hero-langs" aria-label="%s">%s</nav>' % (T.text('nav.language', lang), dot.join(re.findall(r'<a [^>]*>[A-Z]{2}</a>', links)))
    return links


def remember_script(lang):
    """In the head: a returning visitor who picked another language goes to it, before anything is drawn.
    Only a pick made on the switcher counts (never the browser's language); not when moving within the site,
    and not on Back, Forward or reload (those keep the page the visitor was on)."""
    if len(LANGS) < 2: return ''
    to = json.dumps({l: lang_href(lang, l) for l in LANGS})
    return ('<script>try{var l=localStorage.getItem("oh-lang"),u=%s[l],n=performance.getEntriesByType("navigation")[0];'
            'if(l&&l!=="%s"&&u&&(!n||n.type==="navigate")&&document.referrer.indexOf(location.origin)!==0)'
            'location.replace(u+location.hash)}catch(e){}</script>' % (to, lang))


def share_pages(T):
    """For an Explore page with "share" in projects.json: a small page at /explore/<id>/ (and /de/, /es/) whose head gives
    link previews (title, text, photo) and which sends a visitor on to the page itself (/#explore/<id>). Link previews read
    this head and run no script; people are sent on by the script at once. An old address of the page ("aliases") gets the
    same page, which points previews and visitors to the current address."""
    for p in T.data['projects']:
        sh = p.get('share')
        if not sh: continue
        for lang, name in [(l, n) for l in LANGS for n in [p['id']] + p.get('aliases', [])]:
            base = '/' if lang == 'en' else '/' + lang + '/'
            here = URL.rstrip('/') + base + 'explore/' + p['id']
            to = base + '#explore/' + p['id']
            e = lambda x: html.escape(x, quote=True)
            title = p.get('head') or T.pick(p['title'], lang, 'projects')
            page = ('<!doctype html><html lang="%s"><head><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width, initial-scale=1">'
                    '<title>%s · Oliver Herbert</title><meta name="description" content="%s">'
                    '<link rel="canonical" href="%s"><link rel="icon" href="/img/favicon.svg" type="image/svg+xml">'
                    '<meta property="og:type" content="article"><meta property="og:site_name" content="Oliver Herbert">'
                    '<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:url" content="%s">'
                    '<meta property="og:image" content="%simg/%s"><meta property="og:image:width" content="%d"><meta property="og:image:height" content="%d">'
                    '<meta property="og:image:alt" content="%s"><meta name="twitter:card" content="summary_large_image">'
                    '<style>.js body{visibility:hidden;animation:show 0s 3s forwards}@keyframes show{to{visibility:visible}}</style>'
                    '<script>document.documentElement.className="js";location.replace(%s)</script></head>'
                    '<body style="font-family:Georgia,serif;margin:40px"><p><a href="%s">%s</a></p></body></html>\n') % (
                p.get('lang', lang), e(title), e(sh['description']), here, e(title), e(sh['description']), here,
                URL, sh['image'], sh['w'], sh['h'], e(sh['alt']), json.dumps(to), e(to), e(title))
            out = os.path.join(ROOT, 'public', *([] if lang == 'en' else [lang]), 'explore', name, 'index.html')
            os.makedirs(os.path.dirname(out), exist_ok=True)
            if not os.path.exists(out) or open(out, encoding='utf-8').read() != page: open(out, 'w', encoding='utf-8').write(page)


def sitemap():
    url = lambda l: URL if l == 'en' else URL + l + '/'
    if len(LANGS) < 2:
        return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>%s</loc></url></urlset>\n' % URL
    alt = ''.join('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (l, url(l)) for l in LANGS)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'
            + ''.join('<url><loc>%s</loc>%s</url>' % (url(l), alt) for l in LANGS) + '</urlset>\n')


def relocate(page):
    """For /de/ and /es/: point relative asset paths one folder up."""
    page = re.sub(r'''(?<=["'(,\s])(img|files|audio|webfonts)/''', r'../\1/', page)
    return page


def next_concert(T, lang):
    """The next concert, for the portrait and the menu, written as the page's script writes it ("10 Jan · Title" and the place).
    Filled in at build time so the page never holds an old one; the script still updates it from today's date as concerts pass."""
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    up = [c for c in T.data['concerts'] if (c['end'] or c['start']) >= today]
    if not up: return {'what': '', 'where': '', 'menu': ''}
    c = up[-1]
    y, mo, d = (int(x) for x in c['start'].split('-'))
    month = T.text('date.' + ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'][mo - 1], lang)
    when = T.text('date.day', lang).replace('{d}', str(d)) + ' ' + month
    title, place = T.pick(c['title'], lang, 'concerts'), T.pick(c['place'], lang, 'concerts')
    return {'what': when + ' · ' + title, 'where': place, 'menu': when + ' · ' + title + ', ' + place}


def render(T, lang):
    tpl = open(SRC, encoding='utf-8').read()
    cut = tpl.index('<script>\n(function')
    markup, script = tpl[:cut], tpl[cut:]
    site = T.bio['site']

    def bio_par(m):
        sec, n = m.group(1), int(m.group(2))
        if sec not in site or n > len(site[sec]): sys.exit('build: template asks for {{bio:%s %d}}, which bio.json "site" does not have' % (sec, n))
        return ' '.join(bio_site(T.sentence(i, lang)) for i in site[sec][n - 1])
    used = set(re.findall(r'\{\{bio:(\w+) (\d+)\}\}', markup))
    have = {(s, str(i + 1)) for s, ps in site.items() for i in range(len(ps))}
    if used != have: sys.exit('build: bio paragraphs in the template %s and in bio.json "site" %s differ' % (sorted(used - have), sorted(have - used)))
    markup = re.sub(r'\{\{bio:(\w+) (\d+)\}\}', bio_par, markup)
    markup = re.sub(r'\{\{langs:(top|menu|hero)\}\}', lambda m: lang_links(T, lang, m.group(1)), markup)
    nxt = next_concert(T, lang)
    markup = re.sub(r'\{\{next:(what|where|menu)\}\}', lambda m: html.escape(nxt[m.group(1)], quote=False), markup)
    markup = re.sub(r'\{\{([\w.-]+)\}\}', lambda m: T.text(m.group(1), lang), markup)
    script = re.sub(r'\{\{data:(\w+)\}\}', lambda m: js_value(m.group(1), T.resolve(T.data[m.group(1)], lang, m.group(1))), script)
    script = re.sub(r'\{\{([\w.-]+)\}\}', lambda m: js_str(T.text(m.group(1), lang)), script)
    body = '\n'.join(l for l in (markup + script).split('\n') if not (l.startswith('<title>') or l.startswith('<link rel="icon"')))

    title, desc = html.escape(T.text('head.title', lang)), html.escape(T.text('head.description', lang))
    url = URL if lang == 'en' else URL + lang + '/'
    alt = ''
    if len(LANGS) > 1:
        alt = ''.join('<link rel="alternate" hreflang="%s" href="%s">' % (l, URL if l == 'en' else URL + l + '/') for l in LANGS)
        alt += '<link rel="alternate" hreflang="x-default" href="%s">' % URL
    head = [
        '<!doctype html><html lang="%s"><head><meta charset="utf-8">' % lang,
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
        '<title>%s</title><meta name="robots" content="index, follow">' % title,
        '<meta name="description" content="%s"><link rel="canonical" href="%s">%s%s' % (desc, url, alt, remember_script(lang)),
        '<link rel="icon" href="img/favicon.svg" type="image/svg+xml">',
        '<meta property="og:type" content="website"><meta property="og:site_name" content="Oliver Herbert"><meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:url" content="%s">' % (title, desc, url),
        '<meta property="og:image" content="%sog.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="%s">' % (URL, title),
        '<meta name="twitter:card" content="summary_large_image">',
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Person","name":"Oliver Herbert","jobTitle":"Cellist","url":"%s","sameAs":["https://www.youtube.com/@OliverHerbertCello","https://www.instagram.com/oliverherbert_/"]}</script>' % URL,
        # Before any frame: the ground at the top of the homepage is the portrait's from the start (oh-start), and the ground
        # does not fade while the page loads (oh-still); the design's script lifts both once the page is drawn
        '<style>[hidden]{display:none!important}body{margin:0}html.oh-start{background:#343426}'
        'html.oh-still body,html.oh-still .bar,html.oh-still .mono{transition:none!important}</style>',
        '<script>(function(){var r=document.documentElement,h=location.hash;r.classList.add("oh-still");'
        'if(!h||h==="#intro"||h==="#top")r.classList.add("oh-start")})()</script></head><body>']
    page = '\n'.join(head) + '\n' + body + ('' if body.endswith('\n') else '\n') + '</body></html>\n'
    return page if lang == 'en' else relocate(page)


def make_pdf(T, lang):
    try:
        import bio_pdf
    except ImportError as e:
        sys.exit('build: the Biography PDF needs the Python package reportlab (%s)' % e)
    paras = [' '.join(bio_pdf_markup(T.sentence(i, lang)) for i in p) for p in T.bio['pdf']]
    tpl = open(SRC, encoding='utf-8').read()
    m = re.search(r'<svg class="sig"[^>]*viewBox="([^"]+)"[^>]*><path[^>]*d="([^"]+)"', tpl)
    name = T.text('pdf.file', lang)
    if lang != 'en' and name == T.page['pdf.file']['en']: name = name.replace('.pdf', '-%s.pdf' % lang)   # never overwrite the English PDF
    out = os.path.join(ROOT, 'public', 'files', name)
    changed = bio_pdf.build(paras, out, T.text('pdf.title', lang), T.text('pdf.note', lang), (m.group(2), [float(x) for x in m.group(1).split()]), lang=lang)
    return out, changed


def status(T, show=None):
    for lang in ALL_LANGS[1:]:
        missing = stale = 0; total = 0
        for where, o in T.every_text():
            total += 1
            if o.get(lang) in (None, ''): missing += 1
            elif o.get(lang + '_from') != o['en']:
                stale += 1
                if show == lang:
                    print('\n%s\n  English then: %s\n  English now:  %s\n  %s:  %s' % (where, o.get(lang + '_from'), o['en'], lang, o[lang]))
        print('%s: %d texts, %d not translated, %d out of date%s' % (lang, total, missing, stale, ' (published)' if lang in LANGS else ''))


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    T = Texts(); T.check_bio()
    if '--status' in sys.argv:
        i = sys.argv.index('--status'); status(T, sys.argv[i + 1] if len(sys.argv) > i + 1 else None); return
    for lang in LANGS:
        page = render(T, lang)
        out = os.path.join(ROOT, 'public', 'index.html') if lang == 'en' else os.path.join(ROOT, 'public', lang, 'index.html')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'w', encoding='utf-8').write(page)
        pdf, changed = make_pdf(T, lang)
        print('built %s%s' % (os.path.relpath(out, ROOT), ', updated ' + os.path.relpath(pdf, ROOT) if changed else ''))
    share_pages(T)
    sm = os.path.join(ROOT, 'public', 'sitemap.xml')
    if open(sm, encoding='utf-8').read() != sitemap(): open(sm, 'w', encoding='utf-8').write(sitemap())
    bad = {l: p for l, p in T.problems.items() if l in LANGS}
    if bad:
        for l, p in bad.items():
            where = list(dict.fromkeys(w for w, _, _ in p))
            print('%s: %d texts not translated or out of date, e.g. %s' % (l, len(where), ', '.join(where[:5])))
        sys.exit('build: a published language has texts that need translating; run build.py --status <lang>')
    dashes = sum(open(os.path.join(ROOT, 'public', 'index.html' if l == 'en' else l + '/index.html'), encoding='utf-8').read().count('\u2014') for l in LANGS)
    if dashes: sys.exit('build: %d em-dashes in the built pages (house rule: none)' % dashes)


if __name__ == '__main__':
    main()
