"""The phrasebook as a small book to read on a phone or print (docs/phrasebook/). A5 pages, two fit on one A4 sheet.

    npm i @fontsource/atkinson-hyperlegible @fontsource/fraunces @fontsource/noto-sans-jp   (in any folder)
    pip install pypdf
    python scripts/phrasebook_pdf.py path/to/node_modules [es-419 es-ES ja]

The sentences come from drafts/<lang>/phrasebook.toml. Needs a Chromium (CHROMIUM=path, else the pre-installed one).
"""

import os
import re
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.course import content  # noqa: E402
from app.course.answers import ja_romaji  # noqa: E402
from app.tutor.ruby import annotate  # noqa: E402

PICS = BACKEND.parent / "frontend" / "public" / "pics"
OUT = BACKEND.parent / "docs" / "phrasebook"
CHROMIUM = os.environ.get("CHROMIUM", "/opt/pw-browsers/chromium")

BOOKS = {
    "es-419": ("es", "Spanish", "Latin America", "Frases para salir del paso", "phrasebook-spanish-latin-america.pdf"),
    "es-ES": ("es", "Spanish", "Spain", "Frases para salir del paso", "phrasebook-spanish-spain.pdf"),
    "ja": ("ja", "Japanese", "", "たびの ことば", "phrasebook-japanese.pdf"),
}
# Two drawings for each section, in the order of the book.
ICONS = {
    "es": ["waving-hand speech-balloon", "thinking-face ear", "hot-beverage taco", "shopping-bags money-bag", "world-map compass",
           "bus taxi", "bellhop-bell airplane", "handshake speaking-head", "house-with-garden pot-of-food", "mobile-phone laptop",
           "stethoscope thermometer", "sos-button warning", "smiling-face-with-smiling-eyes raised-hand"],
    "ja": ["waving-hand speech-balloon", "thinking-face ear", "person-bowing name-badge", "steaming-bowl sushi", "bullet-train world-map",
           "bellhop-bell bed", "shopping-bags yen-banknote", "stethoscope thermometer", "sos-button warning",
           "two-hearts clinking-glasses", "speech-balloon ok-hand", "mantelpiece-clock calendar"],
}
BANDS = ["#c8442e", "#3b4a9e", "#276b43", "#1e2a3b"]
JAPANESE = r"[぀-ヿ㐀-鿿々〜ー…。、？！!? ]*[぀-ヿ㐀-鿿々]+[぀-ヿ㐀-鿿々〜ー…。、？！!?　]*(?: [぀-ヿ㐀-鿿々ー…。、？！!?]+)*"

READ = {
    "es": [
        ("Read what you see", "Every letter has one sound, nearly always the same one. The vowels are short and clear: **a** as in *father*, **e** as in *met*, **i** as in *machine*, **o** as in *more*, **u** as in *rule*."),
        ("h", "is never heard: *hola* is “ola”."),
        ("j, ge, gi", "a strong h from the throat: *jueves*, *gente*."),
        ("ll, y", "like the y in *yes*: *calle*, *yo*. Some countries make it stronger."),
        ("ñ", "like the ny in *canyon*: *mañana*."),
        ("qu", "a plain k: *qué* is “keh”."),
        ("rr, r at the start", "rolled: *perro*, *rojo*. Badly rolled is understood too."),
        ("z, ce, ci", None),
        ("The accent mark", "shows the part to say louder: *está*, *teléfono*."),
        ("¿ ¡", "open a question and an exclamation, so you know the melody before you start."),
    ],
    "ja": [
        ("Three ways to read each line", "The Japanese as you'll see it on signs, the small characters above it that show how it's read, and the same in our letters below."),
        ("a, i, u, e, o", "short and clear, always the same: *father, machine, rule, met, more*."),
        ("ou, oo, uu, ei", "the vowel is held twice as long. *Arigatou* ends in a long o."),
        ("kk, pp, ss, tt", "a tiny stop before the sound: *chotto* is “chot-to”."),
        ("u and i", "often almost vanish: *desu* sounds like “dess”, *shimasu* like “shimass”."),
        ("r", "between r and l, one light tap of the tongue."),
        ("Every beat equally long", "No part is said louder. Flat is better than sing-song."),
        ("…", "put your own word there, or point."),
    ],
}
NUMBERS = {
    "es": "0 cero|1 uno|2 dos|3 tres|4 cuatro|5 cinco|6 seis|7 siete|8 ocho|9 nueve|10 diez|11 once|12 doce|13 trece|14 catorce|15 quince|"
          "16 dieciséis|17 diecisiete|18 dieciocho|19 diecinueve|20 veinte|21 veintiuno|30 treinta|31 treinta y uno|40 cuarenta|50 cincuenta|60 sesenta|"
          "70 setenta|80 ochenta|90 noventa|100 cien|101 ciento uno|200 doscientos|500 quinientos|1000 mil|2000 dos mil",
    "ja": "1 いち|2 に|3 さん|4 よん|5 ご|6 ろく|7 なな|8 はち|9 きゅう|10 じゅう|11 じゅういち|20 にじゅう|50 ごじゅう|100 ひゃく|"
          "200 にひゃく|300 さんびゃく|500 ごひゃく|600 ろっぴゃく|800 はっぴゃく|1000 せん|2000 にせん|3000 さんぜん|5000 ごせん|8000 はっせん|"
          "10 000 いちまん|20 000 にまん",
}


def pic(name: str, cls: str = "") -> str:
    return f'<img class="{cls}" src="{(PICS / f"{name}.svg").as_uri()}" alt="">'


def romaji(text: str) -> str:
    return re.sub(r"\s+([.,?!…])", r"\1", ja_romaji(text)).strip(" .")


def target(text: str, lang: str) -> str:
    """The sentence, with small kana over the kanji."""
    segs = annotate(text, "ja") if lang == "ja" else None
    if not segs:
        return f'<span lang="{lang}">{escape(text)}</span>'
    words = "".join(f"<ruby>{escape(s['t'])}<rt>{s['furi']}</rt></ruby>" if s.get("furi") else escape(s["t"]) for s in segs)
    return f'<span lang="ja">{words}</span>'


def prose(text: str, lang: str) -> str:
    """A note: *words* of the language stand out, and Japanese ones get their reading."""
    html = escape(text, quote=False)
    if lang == "ja":
        html = re.sub(rf"\*({JAPANESE})\*|({JAPANESE})",
                      lambda m: f" <b>{target((m[1] or m[2]).strip(), 'ja')}</b> <i>({escape(romaji((m[1] or m[2]).strip()))})</i> ", html)
        html = re.sub(r" +([.,;:)?])", r"\1", re.sub(r"  +", " ", html)).strip()
    html = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html)
    return re.sub(r"\*(.+?)\*", r'<i class="say">\1</i>', html)


def spoken(text: str, lang: str) -> str:
    return target(text, lang) + (f'<span class="roma">{escape(romaji(text))}</span>' if lang == "ja" else "")


def book(which: str, fonts: Path, pages: dict[str, int]) -> str:
    lang, name, place, own, _ = BOOKS[which]
    sections = content.phrasebook(lang, which if lang == "es" else None)
    assert len(sections) == len(ICONS[lang]), "one pair of drawings for each section"
    count = sum(len(s.phrases) for s in sections)

    def head(n: int, title: str, title_en: str, icons: str, ref: str) -> str:
        pics = "".join(pic(i) for i in icons.split())
        big = f'<h2 id="{ref}">{escape(title_en)}</h2>' + (f"<p>{spoken(title, lang)}</p>" if title else "")
        return f'<header style="background:{BANDS[n % len(BANDS)]}"><div>{big}</div><div class="pics">{pics}</div></header>'

    body, contents = [], []

    def entry(ref: str, title: str, icon: str) -> None:
        contents.append(f'<li>{pic(icon)}<a href="#{ref}">{escape(title)}</a><i></i><span>{pages.get(ref, "")}</span></li>')

    entry("read", f"How to read {name}", "open-book")
    rows = []
    for term, how in READ[lang]:
        if how is None:
            how = ("like th in *think*: *gracias* is “grathias”. In the south and the Canaries, a plain s." if which == "es-ES"
                   else "a plain s: *gracias*, *cerveza*. (In most of Spain it is th.)")
        rows.append(f"<dt>{escape(term)}</dt><dd>{prose(how, 'es')}</dd>")
    body.append(f'<section>{head(3, "", f"How to read {name}", "open-book ear", "read")}<dl class="read">{"".join(rows)}</dl></section>')

    for n, s in enumerate(sections):
        icons = ICONS[lang][n]
        entry(f"s{n}", s.title_en, icons.split()[0])
        items = []
        for p in s.phrases:
            hear = "".join(f"<li>{spoken(h.text, lang)}<em>{prose(h.en, 'es')}</em></li>" for h in p.hear)
            items.append(
                f'<article><h3>{spoken(p.text, lang)}</h3><p class="en">{prose(p.en, "es")}</p>'
                + (f'<div class="hear"><small>You may hear</small><ul>{hear}</ul></div>' if hear else "")
                + (f'<p class="note">{prose(p.note, lang)}</p>' if p.note else "") + "</article>"
            )
        top = head(n, s.title, s.title_en, icons, f"s{n}")
        body.append(f'<section{" class=on" if n else ""}><div class="together">{top}{items[0]}</div>{"".join(items[1:])}</section>')

    entry("numbers", "Numbers", "hundred-points")
    cells = []
    for item in NUMBERS[lang].split("|"):
        figure, word = re.match(r"([\d ]+) (\D.*)", item).groups()
        cells.append(f"<li><b>{figure}</b><span>{spoken(word, lang)}</span></li>")
    body.append(f'<section>{head(len(sections), "", "Numbers", "hundred-points money-bag", "numbers")}<ul class="numbers">{"".join(cells)}</ul></section>')
    entry("own", "My own phrases", "pen")
    body.append(f'<section>{head(len(sections) + 1, "", "My own phrases", "pen memo", "own")}<div class="lines">{"<hr>" * 13}</div></section>')

    def face(package: str, family: str, weight: int, style: str = "normal") -> str:
        folder = fonts / "@fontsource" / package
        css = (folder / f"{weight}{'-italic' if style == 'italic' else ''}.css").read_text(encoding="utf-8")
        css = re.sub(r"url\(\./files/", f"url({(folder / 'files').as_uri()}/", css)
        return re.sub(r"font-family: '[^']+'", f"font-family: '{family}'", css)

    faces = [face("atkinson-hyperlegible", "Body", 400), face("atkinson-hyperlegible", "Body", 700),
             face("atkinson-hyperlegible", "Body", 400, "italic"), face("fraunces", "Display", 700)]
    if lang == "ja":
        faces += [face("noto-sans-jp", "JP", 400), face("noto-sans-jp", "JP", 700)]
    cover = "".join(pic(i.split()[k]) for k in (0, 1) for i in ICONS[lang][:9])
    where = f'<p class="place">{place}</p>' if place else ""
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>{name} phrasebook{f" ({place})" if place else ""}</title><style>
{"".join(faces)}
@page {{ size: 148mm 210mm; margin: 13mm 13mm 15mm; background: #fffdf8;
  @bottom-center {{ content: counter(page); font: 8.5pt Body; color: #5b6676; }} }}
@page cover {{ margin: 0; background: #1e2a3b; @bottom-center {{ content: none; }} }}
* {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ margin: 0; font: 10pt/1.42 Body, JP, sans-serif; color: #1e2a3b; }}
h1, h2, h3, p, ul, dl, dd {{ margin: 0; padding: 0; }} ul {{ list-style: none; }}
.cover {{ page: cover; height: 210mm; color: #fffdf8; padding: 20mm 15mm 14mm; display: flex; flex-direction: column; break-after: page; }}
.cover .stripe {{ height: 5mm; margin: -20mm -15mm 18mm; background: repeating-linear-gradient(90deg, #c8442e 0 8mm, #f6c445 8mm 16mm, #276b43 16mm 24mm, #3b4a9e 24mm 32mm); }}
.cover h1 {{ font: 700 40pt/1.02 Display; }} .cover .own {{ font: 700 17pt/1.3 Display, JP; color: #f6c445; margin-top: 4mm; }}
.place {{ font-size: 15pt; margin-top: 2mm; }}
.cover .what {{ font-size: 11pt; margin-top: 6mm; max-width: 95mm; }}
.cover .grid {{ margin-top: auto; display: grid; grid-template-columns: repeat(6, 1fr); gap: 4mm; background: #fffdf8; border-radius: 4mm; padding: 6mm; }}
.cover .grid img {{ width: 100%; height: 11mm; object-fit: contain; }}
.contents {{ break-after: page; }} .contents h2 {{ font: 700 22pt/1.1 Display; margin-bottom: 5mm; }}
.contents li {{ display: flex; align-items: center; gap: 2.5mm; padding: 1.35mm 0; font-size: 11pt; }}
.contents li img {{ width: 6mm; height: 6mm; }} .contents li i {{ flex: 1; border-bottom: 1px dotted #b9ab92; }}
.contents a {{ color: inherit; text-decoration: none; font-weight: 700; }}
.honest {{ margin-top: 5mm; padding: 3mm 3.5mm; background: #fcebc0; border-radius: 2.5mm; font-size: 9pt; }}
section {{ break-before: page; }} .contents + section {{ break-before: auto; }}
section.on {{ break-before: auto; margin-top: 7mm; }} .together {{ break-inside: avoid; }}
header {{ display: flex; justify-content: space-between; align-items: center; gap: 4mm; color: #fffdf8; border-radius: 3mm; padding: 4mm 5mm; margin-bottom: 3mm; }}
header h2 {{ font: 700 18pt/1.1 Display; }} header p {{ font-size: 10.5pt; margin-top: 1.4mm; }} header .roma {{ color: inherit; opacity: 0.85; }}
.pics {{ display: flex; gap: 1.5mm; background: #fffdf8; border-radius: 2.5mm; padding: 1.8mm 2.2mm; }} .pics img {{ width: 9mm; height: 9mm; }}
article {{ break-inside: avoid; padding: 2.6mm 0; border-bottom: 1px solid #e4dac7; }} article:last-child {{ border: 0; }}
h3 {{ font: 700 13pt/1.3 Body, JP; }} [lang=ja] {{ font-family: JP; }} h3 [lang=ja] {{ font-size: 13pt; line-height: 1.75; }}
ruby {{ ruby-align: center; }} rt {{ font-size: 6.2pt; font-weight: 400; color: #5b6676; }} header rt {{ color: inherit; }}
.roma {{ display: block; font: italic 400 10pt/1.35 Body; color: #3b4a9e; }}
.en {{ font-size: 10.5pt; }}
.hear {{ margin-top: 1.4mm; padding: 1mm 0 1mm 3mm; border-left: 0.8mm solid #f6c445; }}
.hear small {{ font-size: 7.5pt; font-weight: 700; letter-spacing: 0.04em; color: #5b6676; }}
.hear li {{ font-size: 9.6pt; line-height: 1.4; }} .hear li [lang] {{ font-weight: 700; margin-right: 1.8mm; }} .hear em {{ font-style: normal; color: #4a5565; }}
.hear li + li {{ margin-top: 0.8mm; }} .hear [lang=ja] {{ line-height: 1.8; }} .hear .roma {{ display: inline; font-size: 9pt; margin-right: 1.8mm; }}
.note {{ margin-top: 1.4mm; font-size: 9pt; color: #4a5565; }} .note b {{ color: #1e2a3b; }} .note i:not(.say) {{ color: #3b4a9e; }} .note .say {{ color: #1e2a3b; font-weight: 700; font-style: normal; }}
.read dt {{ font-weight: 700; font-size: 12pt; margin-top: 3mm; }} .read .say {{ font-style: italic; }}
.numbers {{ columns: 2; column-gap: 8mm; }} .numbers li {{ display: flex; gap: 3mm; align-items: baseline; break-inside: avoid; padding: 1.2mm 0; border-bottom: 1px solid #e4dac7; font-size: 11pt; }}
.numbers b {{ min-width: 13mm; }} .numbers .roma {{ display: inline; margin-left: 2mm; }}
.lines hr {{ border: 0; border-bottom: 1px solid #b9ab92; margin: 0 0 11.5mm; padding-top: 1px; }}
</style>
<div class="cover"><div class="stripe"></div><h1>{name}<br>phrasebook</h1>{where}<p class="own">{escape(own)}</p>
<p class="what">{count} sentences ready to say, and what you may hear back.</p><div class="grid">{cover}</div></div>
<div class="contents"><h2>Contents</h2><ul>{"".join(contents)}</ul>
<p class="honest"><b>First draft.</b> Written with the help of AI and checked by computer. No native speaker has read it yet: please don't sell it or print it in numbers before one has.</p></div>
{"".join(body)}</html>"""


def make(which: str, fonts: Path) -> None:
    from pypdf import PdfReader

    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / BOOKS[which][4]
    pages: dict[str, int] = {}
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "book.html"
        for _ in range(2):  # the second time with the page numbers the first one showed
            source.write_text(book(which, fonts, pages), encoding="utf-8")
            subprocess.run([CHROMIUM, "--headless", "--no-sandbox", "--no-pdf-header-footer", f"--print-to-pdf={out}", source.as_uri()],
                           check=True, capture_output=True, timeout=100)
            pdf = PdfReader(out)
            pages = {ref.lstrip("/"): pdf.get_destination_page_number(d) + 1 for ref, d in pdf.named_destinations.items()}
    print(f"{out.name}: {len(pdf.pages)} pages, {out.stat().st_size // 1024} kB")


if __name__ == "__main__":
    content.try_drafts()
    for book_name in sys.argv[2:] or BOOKS:
        make(book_name, Path(sys.argv[1]).resolve())
