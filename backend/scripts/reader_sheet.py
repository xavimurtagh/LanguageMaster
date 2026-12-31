"""A sheet for a native speaker: every line, what it should mean, a box to tick and room to write.

    python scripts/reader_sheet.py phrasebook                        Latin America
    python scripts/reader_sheet.py phrasebook --variant es-ES        Spain
    python scripts/reader_sheet.py sentences:1-10                    the sentences for Review of units 1 to 10
    python scripts/reader_sheet.py es-p01 es-p02 --out packs.html    word packs; units and stories too

It writes a web page: open it in a browser and print it, or save it as a PDF. Drafts are included.
"""

import argparse
import html
import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.course import content  # noqa: E402

PLACES = {"es-419": ("Latin America", "América Latina"), "es-ES": ("Spain", "España")}
CSS = """@page{size:A4;margin:13mm 12mm 14mm;@bottom-right{content:counter(page) " / " counter(pages);font:8pt sans-serif}}
body{font:10pt/1.35 "DejaVu Sans","Segoe UI",Arial,sans-serif;color:#111;margin:0 auto;max-width:190mm}
h1{font-size:18pt;margin:0 0 4pt}h2{font-size:12.5pt;margin:14pt 0 4pt;break-after:avoid}h2 small{font-weight:400;color:#555}
.how{border:1px solid #888;border-radius:4pt;padding:7pt 10pt;margin:8pt 0}.how p{margin:3pt 0}.en{color:#555}
.who{display:flex;gap:14pt;margin:9pt 0}.who span{flex:1;border-bottom:1px solid #111;padding-bottom:12pt}
table{border-collapse:collapse;width:100%;font-size:9.5pt;table-layout:fixed}thead{display:table-header-group}
th{background:#eee;text-align:left;font-size:8.5pt}th,td{border:1px solid #aaa;padding:3.5pt 5pt;vertical-align:top}
tr{break-inside:avoid}.n{width:9mm;color:#555;font-size:8.5pt}.ok{width:9mm;text-align:center}.ok i{display:inline-block;width:4mm;height:4mm;border:1px solid #111}
.e{width:42mm;color:#444;font-size:8.5pt}.w{width:48mm}.end{break-inside:avoid;margin-top:12pt}td.s{font-size:10.5pt}tr.a td.s{padding-left:14pt;font-size:9.5pt}tr.a td.s:before{content:"↳ ";color:#555}
.note{display:block;color:#555;font-size:8pt;margin-top:1pt}"""


def rows(item) -> list[tuple[str, str, str, bool]]:
    """(the Spanish, what it should mean, a note, is it an answer you may hear)"""
    kind = type(item).__name__
    if kind == "BookSection":
        return [r for p in item.phrases
                for r in ((p.text, p.en, p.note, False), *((h.text, h.en, "", True) for h in p.hear))]
    if kind == "Pack":
        return [r for w in item.words for r in ((w.term, w.meaning, w.note, False), (w.example, w.example_en, "", True))
                ] + [(f"{x.speaker}: {x.text}", x.en, "", False) for x in item.listen]
    if kind == "Unit":
        lines = [x for s in item.scenes for x in s.lines] or item.dialogue
        return [(w.example, w.example_en, "", False) for w in item.words] + [
            (p.text, p.en, "", False) for p in item.phrases] + [(f"{x.speaker}: {x.text}", x.en, "", False) for x in lines]
    if kind == "Story":
        return [(f"{p.speaker}: {p.text}", p.en, "", False) for p in item.panels]
    if kind == "tuple":  # sentences for Review
        return [(s.plain, s.en, s.when, False) for s in item]
    raise SystemExit(f"No sheet for a {kind} yet.")


def _text(text: str) -> str:
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", html.escape(text))


def page(names: list[str], variant: str) -> str:
    content.try_drafts()
    parts = []
    for name in names:
        if name == "phrasebook":
            parts += [(s.title, s.title_en, s) for s in content.phrasebook("es", variant)]
            continue
        if name.startswith("sentences"):
            first, _, last = name.partition(":")[2].partition("-")
            chosen = range(int(first or 1), int(last or first or 99) + 1)
            for u in (u for u in content.units("es", variant) if u.order in chosen):
                some = tuple(s for s in content.sentences("es", variant) if s.after == u.order)
                parts += [(f"{u.order}. {u.title}", f"Learned after unit {u.order}, {u.title_en}", some)] if some else []
            continue
        found = [i for i in (*content.units("es", variant), *content.packs("es", variant), *content.stories("es", variant))
                 if i.id == name]
        if not found:
            raise SystemExit(f"There is no {name}.")
        parts += [(i.title, i.title_en, i) for i in found]
    english, spanish = PLACES[variant]
    n, out = 0, []
    for title, title_en, item in parts:
        out.append(f"<h2 lang=es>{_text(title)} <small lang=en>{_text(title_en)}</small></h2><table><thead><tr><th class=n>"
                   "<th>Se dice…<th class=e>Should mean<th class=ok>✓<th class=w>Yo diría… / I'd say…</thead>")
        for text, meaning, note, answer in rows(item):
            n += 1
            more = f"<span class=note lang=en>{_text(note)}</span>" if note else ""
            out.append(f"<tr{' class=a' if answer else ''}><td class=n>{n}<td class=s lang=es>{_text(text)}{more}"
                       f"<td class=e>{_text(meaning)}<td class=ok><i></i><td class=w>")
        out.append("</table>")
    what = ", ".join("Phrasebook" if n == "phrasebook" else n.replace("sentences:", "Everyday sentences, units ").replace("-", "–")
                     if n.startswith("sentences:") else n for n in names)
    return f"""<!doctype html><html lang=en><meta charset=utf-8><title>{html.escape(what)}: {english}</title><style>{CSS}</style>
<h1>¿Se dice así? <small class=en style="font-size:11pt;font-weight:400">{html.escape(what)} · {english} · {n} lines</small></h1>
<div class=how><p lang=es><b>Gracias por leer.</b> Estas frases son para personas que aprenden español de <b>{spanish}</b>. En cada línea:
¿la dirías así, o la dice la gente donde vives? <b>Sí:</b> marca la casilla. <b>No:</b> escribe cómo la dirías. Si algo suena traducido,
anticuado, brusco o raro, escríbelo, aunque sea correcto. No hace falta explicar la gramática.</p>
<p class=en>For each line: would you, or people where you live, say it like this? Yes: tick the box. No: write what you'd say. Please also
mark what is correct but sounds translated, old-fashioned, rude or odd. ↳ is something you may hear back, or an example.</p></div>
<div class=who><span>Nombre / Name</span><span>País y ciudad / Country and city</span><span>Fecha / Date</span></div>
{''.join(out)}<div class=end><p class=en>¿Falta alguna frase que usas todos los días? / Is a sentence missing that you use every day?</p>
<div class=who style="flex-direction:column"><span></span><span></span><span></span><span></span></div></div>"""


def main() -> int:
    ask = argparse.ArgumentParser(description="A sheet for a native speaker to read and mark.")
    ask.add_argument("what", nargs="+", help="phrasebook, sentences:1-10, a unit (es-23), a word pack (es-p01) or a story (es-s12)")
    ask.add_argument("--variant", choices=tuple(PLACES), default="es-419")
    ask.add_argument("--out", help="the file to write")
    args = ask.parse_args()
    out = Path(args.out or f"{args.what[0].replace(':', '-')}-{args.variant}.html")
    out.write_text(page(args.what, args.variant), "utf-8")
    print(f"Wrote {out}. Open it in a browser and print it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
