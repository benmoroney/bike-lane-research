"""Build the Cantonese and Mandarin versions of the flyer.

Sources (hand-translated; edit these, never the generated html/pdf):
  report/flyer/i18n/flyer-<lang>.body.html     flyer body (two .page divs)
The stylesheet is reused from the English report/flyer/flyer.html.

Outputs in report/flyer/: flyer-<lang>.html and flyer-<lang>.pdf

  <lang> = cantonese  -> Traditional characters, written Cantonese (lang yue-Hant)
  <lang> = mandarin   -> Simplified characters, standard Mandarin   (lang zh-Hans)

Run:  .venv/bin/python tools/report/build_i18n.py
"""
import re
from pathlib import Path

from weasyprint import HTML

FLYER = Path(__file__).resolve().parents[2] / "report" / "flyer"
LANGS = {
    "cantonese": {"lang": "yue-Hant", "title": "為橋港加建受保護單車道：更安全嘅街道，有事實支持"},
    "mandarin": {"lang": "zh-Hans", "title": "为桥港增建受保护自行车道：更安全的街道，有事实支撑"},
}
FONT = '"Droid Sans Fallback","Noto Sans CJK SC","Noto Sans CJK TC","Liberation Sans",Arial,sans-serif'


def flyer_css():
    src = (FLYER / "flyer.html").read_text(encoding="utf-8")
    css = re.search(r"<style>(.*?)</style>", src, re.S).group(1)
    css = css.replace('font-family: "Helvetica Neue", Arial, sans-serif;', f"font-family: {FONT};")
    css = css.replace("text-transform: uppercase;", "").replace("letter-spacing: -0.3px;", "")
    css = css.replace("line-height: 1.28;", "line-height: 1.34;")
    return css


def build(lang):
    body = (FLYER / "i18n" / f"flyer-{lang}.body.html").read_text(encoding="utf-8")
    html = (
        f'<!DOCTYPE html>\n<html lang="{LANGS[lang]["lang"]}">\n<head>\n<meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        f"<title>{LANGS[lang]['title']}</title>\n<style>{flyer_css()}</style>\n</head>\n<body>\n{body}\n</body>\n</html>\n"
    )
    out = FLYER / f"flyer-{lang}.html"
    out.write_text(html, encoding="utf-8")
    HTML(filename=str(out)).write_pdf(str(out.with_suffix(".pdf")))
    print(out)


if __name__ == "__main__":
    for lang in LANGS:
        build(lang)
