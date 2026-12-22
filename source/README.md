# oliverherbertcello.com: how the site works

Live at https://oliverherbertcello.com (Netlify, publishes `public/`). Domain registered at Weebly; DNS managed in Wix
(A @ 75.2.60.5, CNAME www to oliverherbertcello.netlify.app, MX + SPF for ImprovMX). Email: contact@oliverherbertcello.com
forwards to Oliver's Gmail via ImprovMX (free plan, receive only). Contact form: Netlify Forms, notifications to his Gmail.

## Editing
The design and the words are kept apart, so English, German and Spanish can share one design.
- **Design:** `source/oliver-herbert-dot.html` (all views: home, full calendar, About, Explore pages, Impressum, Privacy;
  markup, styles and script). Where a text goes, it holds a placeholder: `{{key}}` for a text from `page.json`,
  `{{bio:section n}}` for an About paragraph, `{{data:name}}` for a data list. Never edit `public/index.html`.
- **Words:** `source/text/`, the one place for every text on the site:
  - `page.json`: every label, heading, caption, alt text, review and page text, by key (`common.concerts`, `privacy.hosting` …).
    Values are HTML (entities and inline tags allowed); the few used by the script are plain text.
  - `concerts.json`, newest first, one entry per concert: `start` "YYYY-MM-DD", `end` or "", `title`, `place`, `program`
    (one line), `details` (performers. venue.), `url` (presenter page or ""), optional `link` (label for that link).
    Upcoming/past and the homepage "next concert" are computed from today's date. Upcoming links read "Details and tickets", past ones "Presenter".
  - `films.json` (videos), `albums.json`, `tracks.json` (audio player; files in `public/audio/`), `projects.json` (Explore pages), `chrono.json` (timeline).
  - `bio.json`: the biography, shared by the About page and the Biography PDF (below).
  - Explore pages have their own address: `/#explore/<id>` (Netlify sends `/explore/<id>`, `/de/explore/<id>`, `/es/explore/<id>` there).
    The browser's Back returns home; arriving at one directly, its Explore button lands on the Explore list.
  - An essay in Oliver's own words (`"essay": true`, first: "Remembering MTT" at /explore/mtt, Dec 2026): the page stays in its own language
    (`"lang": "en"`) on every version of the site, so its texts are plain strings (the same everywhere, nothing to translate) and
    the article carries `lang="en"`. Only the Explore title and line under it (`title`, `sub`) are translated.
    `body` is a list of blocks: `{"p": text}` (optionally with `"watch": [label, YouTube id, start seconds]` or `"link": [label, url]`
    after it), `{"figs": [[img, caption, w, h], ...]}` (one row, photos share a height, never cropped), `{"poem": text}`
    (stanzas split by blank lines); then `gallery` (same photo format) and `lead`. Photos in `public/img/michael/`.
  - `"share"` (image, w, h, alt, description) makes the build write `public/explore/<id>/index.html` (and `/de/`, `/es/`): a small page
    whose head gives link previews (title, text, a 1200x630 photo) and whose script sends visitors on to `/#explore/<id>`.
    Netlify serves that file before the `/explore/:id` redirect.
  - `"aliases"` lists a page's old ids (the MTT essay was `michael` until Dec 20, now `mtt`). The build writes the same share page at
    each old address, pointing to the current one, and the site turns `#explore/<old id>` into `#explore/<id>`.
- **A text that can differ by language** is an object:
  `{"en": "Concerts", "de": "Konzerte", "de_from": "Concerts", "es": "Conciertos", "es_from": "Concerts"}`.
  `de_from` and `es_from` hold the English each translation was made from. A plain string (a name, date, link or file name)
  is the same in every language; wrap it as `{"en": …}` the day it needs a translation.
- Images in `public/img/`, fonts in `public/webfonts/` (self-hosted; no Google requests), downloads in `public/files/`.
- **Type (Dec 2026):** three typefaces, each with one job (all SIL Open Font License, self-hosted). Radio Canada Big (`--ui`) for
  what organizes the page: page and section titles, sub-headings, the Explore list, the About and Listen bubbles, menus,
  buttons, dates, labels and captions. Gelasio (`--display`) for everything you read: concert, album and video titles,
  quotes and all text. DM Serif Display (`--mark`) for the name in the corner only, as a wordmark. Rules: the block
  "Three typefaces, three jobs" at the end of the design's styles. One fixed scale, a perfect fourth up from the 17px text:
  13 · 17 · 23 · 30 · 40 · 54 · 72 (`--fs-*` in `:root`; phones one step lower at the top). Tiers: page title 72, section
  heading 54, sub-heading 30, item title 23, text and buttons 17, labels 13. No text larger than the heading above it.
  Line heights on a 4px grid. Headings are drawn back by their first letter's side bearing so their edges line up with the
  text (script "Optical left edge" at the end of the design; its table is measured from Radio Canada Big).
  The PDF uses the same three. Other font files in `public/webfonts/` are no longer used by the page.

## How a text change reaches every language and the PDF
1. Change the English (`"en"`) in `source/text/`.
2. In the same edit, update `"de"` and `"es"` beside it, and set `"de_from"` and `"es_from"` to the new English.
3. Build. A translation whose `*_from` no longer matches its English counts as out of date.
   `python3 source/gen/build.py --status de` lists each one with the English then, the English now and the German.
   The build refuses a published language (one in `LANGS`) with any text missing or out of date, so a stale translation cannot go live.
4. The Biography PDF is rebuilt from the same sentences on every build, so an edit to a shared bio sentence reaches the About page
   and the PDF, in every language, in one publish.

## The biography: one set of sentences, two versions
`bio.json` has three parts:
- `sentences`: each sentence once, with `"in"`: `"site"`, `"pdf"` or `"both"`. Fix a `"both"` sentence once and it changes on the page and in the PDF.
- `site`: for each About section (orchestras, chamber, repertoire, across, recordings, teaching, beginnings), its paragraphs as
  lists of sentence ids. The design holds one `{{bio:section n}}` per paragraph, so a new paragraph needs a placeholder there too.
- `pdf`: the PDF's paragraphs as lists of sentence ids. The PDF is the tighter version.

Inside a sentence: `<site>…</site>` marks words only the page has (such as orchestras left out of the PDF list),
`<pdf>…</pdf>` words only the PDF has, `<cite>…</cite>` a title (italic in the PDF, plain on the page, as before).
Names keep `<span class="nm">` (bold on the page, plain in the PDF). The build checks that each sentence's `"in"` matches
where the layouts use it. Translations keep the same tags.

## The Biography PDF
`source/gen/bio_pdf.py` draws `public/files/Oliver-Herbert-Biography.pdf` (other languages: the file name in `page.json` `pdf.file`)
with reportlab: A4, the monogram (taken from the design's footer logo) and name, "Biography", the bio paragraphs, and the footer
(site · email · "Please do not alter without permission."). Fonts: `source/gen/fonts/`, static copies of the site's own fonts made by
`make_fonts.py` (Gelasio Regular and Italic for the text, DM Serif Display for the name, Radio Canada Big for the title). Output is deterministic, so the file is only
rewritten when its text changes. If a language runs long, the type steps down slightly to stay on one page before flowing to a second.

## Loading (Dec 2026)
Nothing the script changes may be visible in the first frame. A small script at the very top of the design decides, before
anything is drawn: `js` on `<html>`; `overture` on a first visit in a browser session (or with `#intro`; never with reduced
motion), which hides the page and the monogram until the monogram animation opens it; `deep` when arriving at `#biography`,
an Explore page, Impressum or Privacy, which hides the homepage until that page opens; and the portrait's ground at the top of
the homepage. Before that, the page head (written by `build.py`) gives the window the portrait's ground and stops the
ground from fading while the page loads (`oh-start`, `oh-still`), so a frame drawn early is never white with a dark top bar. The overture script at the end only plays what was decided there. If the page has not landed after 4 seconds
(a script error), it shows anyway. The next concert on the portrait and in the menu is written by `build.py` from
`concerts.json` (`{{next:what}}`, `{{next:where}}`, `{{next:menu}}`); the script still updates it from today's date.
Never type a concert into the design.

## Publishing
1. `NOPUSH=1 source/gen/deploy.sh x` runs `source/gen/build.py`: builds `public/index.html` (adds the head: title, description,
   link previews, schema) and the Biography PDF, and checks the bio layout, the translations of published languages and em-dashes.
2. `python3 source/gen/check.py` must print ALL CLEAR (accessibility on home/calendar/About, no failed requests,
   no broken images, no script errors, no em-dashes). It needs Playwright's Chromium, which cannot be downloaded in Claude's
   cloud sessions; there, check instead that the build passes, `node --check` accepts the page script, and no local file is missing.
3. `source/gen/deploy.sh "what changed"` builds, commits and pushes. Netlify publishes in about a minute.
   Netlify builds only when `public/` or `netlify.toml` changes (saves build credits). Batch changes; don't redeploy needlessly.
   Needs Python 3 with reportlab.

## House rules (from Oliver)
- No em-dashes. Short-to-medium sentences. Facts over adjectives; direct, never pretentious.
- Quotes and attributions exact (trimming with … is fine, as in press quotes). Explore pages: third person, uniform tense.
- Uncropped photos where possible. Don't highlight Kronberg Academy in captions. No "based in X".
- No postal address in the Impressum (his decision, risk accepted).

## German and Spanish (decided 2 Nov 2026; restructure done 19 Dec 2026; German and Spanish translated 19 Dec 2026)
- Spanish: neutral Latin American. German: the restrained register of German concert programs.
  Translate for meaning and register, not word for word; keep a glossary so recurring terms stay uniform.
- Everything is translated, including the Explore program notes. The Impressum stays German in every language.
- Translation guide (style guides, glossary, check sheet for proofreaders): the project folder `i18n/` (outside this repo).
  German follows it: Präteritum for career facts, English orchestra names kept and neuter ("dem San Francisco Symphony"),
  work forms in German ("Cellokonzert Nr. 1", "op.", "Es-Dur"), „ “ quotation marks, "Sie".
- Press quotes: on German and Spanish pages, in translation only, with the publication named (Oliver's choice, 19 Dec 2026).
  The English original stays in `"en"`. Translate faithfully, same meaning and length.
- People's gender is not guessed in German: where a role noun would need it, the text names the instrument instead
  ("mit Dora Bratchkova (Violine)") or rephrases.
- Every text is in `source/text/` with room for `de`/`es` beside the English, and translations remember their English.
  The build makes `/de/` and `/es/` from the same design (asset paths one folder up, `lang`, canonical and hreflang tags)
  for each language in `LANGS` (default `"en de es"` in build.py). English only stays possible: `LANGS="en"`.
- Language switcher: the build writes it from `LANGS` into `{{langs:top}}` (top bar, desktop), `{{langs:menu}}` (the phone menu) and `{{langs:hero}}`
  (phones only: bottom right of the landing photo, level with the next concert; Oliver's pick, 19 Dec 2026),
  kept above the next-concert link (z-index 2), whose box is as wide as its title and on narrow phones reaches under EN and DE,
  one link per published language, current one marked. With one language it is empty.
  Switching keeps the place (About, Impressum, Privacy, or the section in view) by adding its `#` to the address.
- A visitor's pick is remembered (`localStorage` "oh-lang", mentioned on the Privacy page): a small script in the head sends a returning
  visitor to the language they picked, unless they arrived from another page of the site or came back by Back, Forward or reload.
  Never by browser language. In the phone menu each language link is a 48px tap target.
- Dates: month names are `date.*`, the day is `date.day` ("{d}" in English, "{d}." in German: "9.–11. Apr.").
  Quotation marks built by the script: `quote.open` / `quote.close`. Press kit on non-English pages: `pdf.other` (the English PDF link).
  Each language's Biography PDF is named by `pdf.file` (German: `Oliver-Herbert-Biografie.pdf`).
- `sitemap.xml` is written by the build, with each language and its alternates.
- Spanish follows the Spanish guide: neutral Latin American, "usted", orchestras named as Latin American programs do ("la Sinfónica de San Francisco"),
  RAE forms (Shostakóvich, Chaikovski, n.º), “ ” quotation marks, conductors as "dirección". Spanish dates: "9–11 abr.". PDF: `Oliver-Herbert-Biografia.pdf`.
- Still to do: a look at `/de/` and `/es/` in a browser (check.py cannot run in Claude's cloud sessions).
