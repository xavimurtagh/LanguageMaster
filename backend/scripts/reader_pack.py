"""The pack for a native Spanish reader: one PDF to send by message and read on a phone. Nothing to fill in: the reader
writes back the number of a line that sounds wrong, and what they would say instead.

    python scripts/reader_pack.py                       Latin America
    python scripts/reader_pack.py --variant es-ES       Spain

First our own doubts, then the phrase cards (learners already see them), then the phrasebook (hidden until it is read). The numbers
follow the order of the files: don't add or remove a phrase between sending a pack and working in the answers.
Needs a Chromium (CHROMIUM=path, else the pre-installed one). To print and tick on paper: reader_sheet.py.
"""

import argparse
import html
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.course import content  # noqa: E402

CHROMIUM = os.environ.get("CHROMIUM", "/opt/pw-browsers/chromium")
PLACES = {"es-419": ("Latin America", "América Latina", "latin-america"), "es-ES": ("Spain", "España", "spain")}

# What Claude doubted when reading them. A card by its id, a phrasebook line by its words.
DOUBTS = {
    "es-419": [
        ("es-f05-09", "Ves un sombrero sin precio. ¿Preguntas esto, o «¿Cuánto cuesta?»?"),
        ("es-f03-04", "Un amigo está raro. ¿Suena a preocupación, o a enojo?"),
        ("es-f04-03", "Le pasas la sal a una amiga. ¿Dices esto, o «Ten», «Toma»?"),
        ("es-f04-10", "Una amiga llega a tu casa. ¿Dices esto, o «Estás en tu casa»?"),
        ("es-f06-05", "Sales un minuto. ¿Dices esto, o «Ya vuelvo», «Ahorita vuelvo»?"),
        ("es-f13-04", "¿Dices esto, o «Se me olvidó»?"),
        ("es-f16-05", "¿Dices «médico» o «doctor»?"),
        ("es-f18-03", "¿Dices esto, o «Voy en camino»?"),
        ("es-f18-08", "En una videollamada. ¿Dices esto, o «¿Me escuchas?»?"),
        ("es-f19-06", "¿Dices esto, o «¿Viste mis lentes?»?"),
        ("es-f19-09", "¿Dices esto, o «Qué gusto verte»?"),
        ("es-f19-10", "Hay un solo helado para varias personas. ¿Se entiende? ¿Qué dirías tú?"),
        ("Quisiera un café con leche.", "¿Lo dices así en un café, o suena a libro?"),
        ("Tengo alergia a los frutos secos.", "Aquí un malentendido es peligroso. ¿Se entiende que hablas de nueces y almendras?"),
        ("Un boleto para Cusco, por favor.", "¿Boleto, pasaje o tiquete? ¿Cómo se dice en tu país?"),
        ("Me robaron la bolsa.", "¿Bolsa, bolso o cartera? ¿Cómo se dice en tu país?"),
    ],
    "es-ES": [
        ("es-f05-09", "Ves un sombrero sin precio. ¿Preguntas esto, o «¿Cuánto cuesta?»?"),
        ("es-f01-05", "Quieres bajar del autobús. A gente que no conoces, ¿le hablas de tú o de usted?"),
        ("es-f02-10", "¿Dices las dos cosas juntas, o solo «Vale»?"),
        ("es-f03-04", "Un amigo está raro. ¿Suena a preocupación, o a enfado?"),
        ("es-f13-04", "Acabas de volver sin la leche. ¿Dices esto, o «Se me ha olvidado»?"),
        ("es-f14-02", "Hablas del concierto de anoche. ¿Dices esto, o «Estuvo genial», «Ha sido genial»?"),
        ("es-f18-03", "¿Dices esto, o «Voy de camino»?"),
        ("es-f19-10", "Hay un solo helado para varias personas. ¿Se entiende? ¿Qué dirías tú?"),
        ("es-f20-07", "Alguien llega tarde. ¿Dices «¡Por fin llegaste!» o «¡Por fin has llegado!»?"),
        ("es-f20-08", "¿Dices «Menos mal que viniste» o «Menos mal que has venido»?"),
        ("Quisiera un café con leche.", "¿Lo dices así en un bar, o suena a libro?"),
        ("Disculpe, una pregunta.", "Paras a alguien en la calle. ¿Dices esto, o «Perdona», «Perdone»?"),
        ("¿Me da un recibo, por favor?", "¿Recibo, tique o factura?"),
    ],
}

CSS = """@page{size:100mm 216mm;margin:7mm 7mm 10mm;@bottom-center{content:counter(page);font:8pt "Liberation Sans",Arial,sans-serif;color:#5b6676}}
*{box-sizing:border-box;-webkit-print-color-adjust:exact}body{margin:0;font:11pt/1.38 "Liberation Sans",Arial,sans-serif;color:#1e2a3b}
h1{font-size:23pt;line-height:1.1;margin:0 0 1mm}h2{font-size:17pt;line-height:1.15;margin:0 0 2mm}h3{font-size:12.5pt;margin:5mm 0 0;color:#276b43}
h3,h3+article{break-after:avoid}h3 small{font-weight:400;color:#5b6676}p{margin:0 0 2.2mm}.part{break-before:page}
.en{color:#5b6676;font-size:9pt}.place{font-size:12pt;color:#276b43;font-weight:700;margin-bottom:4mm}
.say{background:#e9f3ec;border-radius:2.5mm;padding:3mm 3.5mm;margin:3mm 0}.say p:last-child{margin:0}
article{display:flex;gap:2.5mm;break-inside:avoid;padding:1.9mm 0;border-bottom:.3mm solid #d9dee5}article>b{flex:none;width:9mm;color:#c8442e;font-size:10.5pt;line-height:1.5}
article>div{flex:1;min-width:0}.when{font-size:9pt;color:#5b6676}.es{font-size:13pt;font-weight:700;line-height:1.3}.means{font-size:10pt}
.more{font-size:10.5pt;margin-top:.8mm}.more span{color:#5b6676;font-size:9pt}.more small{color:#c8442e;font-weight:700;font-size:9pt}.note{font-size:9pt;color:#5b6676;margin-top:.8mm}"""


class Row(NamedTuple):
    """One numbered entry. The smaller sentences under it have letters: 12a, 12b."""

    key: str
    text: str
    en: str
    when: str
    more: list[tuple[str, str]]
    note: str


def parts(variant: str) -> tuple[list[tuple[str, str, list[Row]]], list[tuple[str, str, list[Row]]]]:
    """The cards and the phrasebook, each by chapter."""
    cards = [(s.title, s.title_en, [Row(p.id, p.text, p.en, p.cue, p.swaps, p.note) for p in s.phrases])
             for s in content.phrase_sets("es", variant)]
    book = [(s.title, s.title_en, [Row(p.text, p.text, p.en, "", [(h.text, h.en) for h in p.hear], p.note) for p in s.phrases])
            for s in content.phrasebook("es", variant)]
    return cards, book


def _text(text: str) -> str:
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", html.escape(text, quote=False))


def page(variant: str) -> str:
    english, spanish, _ = PLACES[variant]
    cards, book = parts(variant)
    rows = [r for part in (cards, book) for _, _, some in part for r in some]
    number = {r.key: n for n, r in enumerate(rows, 1)}
    by_key = {r.key: r for r in rows}

    def chapters(part: list[tuple[str, str, list[Row]]]) -> str:
        out = []
        for title, title_en, some in part:
            out.append(f"<h3 lang=es>{_text(title)} <small lang=en>{_text(title_en)}</small></h3>")
            for r in some:
                more = "".join(f"<div class=more><small>{number[r.key]}{letter}</small> <b lang=es>{_text(t)}</b> <span>{_text(en)}</span></div>"
                               for letter, (t, en) in zip("abcd", r.more, strict=False))
                out.append(f"<article><b>{number[r.key]}</b><div>" + (f"<div class=when>{_text(r.when)}</div>" if r.when else "")
                           + f"<div class=es lang=es>{_text(r.text)}</div><div class=means>{_text(r.en)}</div>{more}"
                           + (f"<div class=note>{_text(r.note)}</div>" if r.note else "") + "</div></article>")
        return "".join(out)

    doubts = "".join(f"<article><b>{number[key]}</b><div><div class=es lang=es>{_text(by_key[key].text)}</div>"
                     f"<div class=means lang=es>{_text(ask)}</div></div></article>" for key, ask in DOUBTS[variant])
    minutes = [5 * round(sum(len(" ".join((r.text, r.en, r.when, r.note, *(w for m in r.more for w in m))).split())
                             for _, _, some in part for r in some) / 200 / 5) for part in (cards, book)]  # 200 words a minute
    steps = f"<b>Nuestras dudas:</b> 5 minutos.<br><b>Las tarjetas:</b> unos {minutes[0]}.<br><b>Para viajar:</b> unos {minutes[1]}."
    last_card = sum(len(some) for _, _, some in cards)
    return f"""<!doctype html><html lang=en><meta charset=utf-8><title>¿Se dice así? ({english})</title><style>{CSS}</style>
<h1 lang=es>¿Se dice así?</h1><p class=place>Español de {spanish}</p>
<div lang=es><p><b>Gracias por leer.</b> Son frases de una app para aprender español. Las escribió una inteligencia artificial y
todavía no las ha revisado ningún hablante nativo. Por eso te necesitamos.</p>
<p>Lee cada frase y piensa: <b>¿la diría yo, o la gente de mi país?</b></p>
<div class=say><p><b>Si está bien,</b> no hagas nada.</p><p><b>Si suena rara,</b> traducida, antigua o brusca, mándame un mensaje con el número
y lo que tú dirías. Un audio también sirve.</p><p>Por ejemplo: <b>«12: yo diría…»</b></p></div>
<p>Dime también <b>de qué país eres</b> y <b>hasta qué número llegaste</b>. Puedes parar cuando quieras: lo más importante está al principio.</p>
<p>{steps}</p></div>
<p class=en>For each line: would you, or people in your country, say it? If yes, do nothing. If it sounds odd, translated, old-fashioned or rude,
send me its number and what you would say. Tell me your country and the last number you read. Stop whenever you like.</p>
<section class=part><h2 lang=es>Primero, nuestras dudas</h2><p lang=es>Si solo tienes cinco minutos, contesta estas {len(DOUBTS[variant])}.</p>{doubts}</section>
<section class=part><h2 lang=es>1. Las tarjetas <small>(1–{last_card})</small></h2><p lang=es>Quien usa la app ya las está aprendiendo. En gris, arriba, está la situación en
inglés. Con letra (1a, 1b), otras frases parecidas.</p>{chapters(cards)}</section>
<section class=part><h2 lang=es>2. Para viajar <small>({last_card + 1}–{len(rows)})</small></h2><p lang=es>Frases para decir en la calle, en una tienda o en un hotel. Con letra, lo que te
pueden contestar. Nadie las ve en la app hasta que alguien como tú las lea.</p>{chapters(book)}</section>
<article><b>✓</b><div><div class=es lang=es>¡Gracias!</div><div class=means lang=es>¿Falta alguna frase que usas todos los días? Mándamela también.</div></div></article>"""


def main() -> int:
    ask = argparse.ArgumentParser(description="The pack for a native Spanish reader, as a PDF for a phone.")
    ask.add_argument("--variant", choices=tuple(PLACES), default="es-419")
    ask.add_argument("--out", help="the file to write")
    args = ask.parse_args()
    content.try_drafts()
    out = Path(args.out or f"spanish-reader-pack-{PLACES[args.variant][2]}.pdf").resolve()
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "pack.html"
        source.write_text(page(args.variant), encoding="utf-8")
        subprocess.run([CHROMIUM, "--headless", "--no-sandbox", "--no-pdf-header-footer", f"--print-to-pdf={out}", source.as_uri()],
                       check=True, capture_output=True, timeout=100)
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
