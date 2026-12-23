#!/usr/bin/env python3
"""Genera un PDF de lectura con maquetación de novela (A5) a partir de los capítulos 1–13."""

from __future__ import annotations

import argparse
from html import escape
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
TITLE = "Entre tontos"
CHAPTERS = [
    "1 triunfador.md",
    "2 fallo.md",
    "3 colapso.md",
    "4 fondo.md",
    "5 vecinos.md",
    "6 calma.md",
    "7 cena.md",
    "8 agravamiento.md",
    "9 panico.md",
    "10 caos.md",
    "11 inaplazable.md",
    "12 cambio.md",
    "13 comienzo.md",
]

INLINE_RE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*)")
CHAPTER_HEAD_RE = re.compile(r"^(\d+)\.\s+(.+)$")


def render_inline(text: str) -> str:
    """Escapa HTML y convierte **negrita** y *cursiva* sencillas."""
    parts: list[str] = []
    pos = 0
    for match in INLINE_RE.finditer(text):
        if match.start() > pos:
            parts.append(escape(text[pos:match.start()]))
        token = match.group(0)
        if token.startswith("**"):
            parts.append(f"<strong>{escape(token[2:-2])}</strong>")
        else:
            parts.append(f"<em>{escape(token[1:-1])}</em>")
        pos = match.end()
    if pos < len(text):
        parts.append(escape(text[pos:]))
    return "".join(parts)


def markdown_to_html(text: str) -> str:
    """Convierte un capítulo en Markdown a HTML semántico de novela."""
    out: list[str] = []
    paragraph: list[str] = []
    first_after_break = True

    def flush() -> None:
        nonlocal first_after_break
        if not paragraph:
            return
        joined = " ".join(paragraph)
        is_dialogue = joined.startswith("—")
        classes = []
        if is_dialogue:
            classes.append("dialogue")
        elif first_after_break:
            classes.append("first")
        class_attr = f' class="{" ".join(classes)}"' if classes else ""
        out.append(f"<p{class_attr}>{render_inline(joined)}</p>")
        paragraph.clear()
        first_after_break = False

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            flush()
        elif stripped == "***":
            flush()
            out.append('<hr class="scene">')
            first_after_break = True
        elif stripped.startswith("# "):
            # El título general va en la portadilla.
            flush()
        elif stripped.startswith("### "):
            flush()
            raw = stripped[4:].strip()
            m = CHAPTER_HEAD_RE.match(raw)
            if m:
                num, name = m.group(1), m.group(2)
                out.append(
                    '<header class="chapter-head">'
                    f'<div class="chapter-num">Capítulo {escape(num)}</div>'
                    f"<h1>{escape(name)}</h1>"
                    "</header>"
                )
            else:
                out.append(
                    '<header class="chapter-head">'
                    f"<h1>{escape(raw)}</h1>"
                    "</header>"
                )
            first_after_break = True
        elif stripped.startswith("## "):
            flush()
            out.append(f"<h2>{escape(stripped[3:].strip())}</h2>")
            first_after_break = True
        else:
            paragraph.append(stripped)

    flush()
    return "\n".join(out)


def build_html(sections: list[str], page_size: str) -> str:
    font_size = "10pt" if page_size == "A5" else "11.5pt"
    margin = "19mm 17mm 20mm" if page_size == "A5" else "26mm 28mm 26mm"
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{escape(TITLE)}</title>
<style>
@page {{
  size: {page_size};
  margin: {margin};
  @bottom-center {{
    content: counter(page);
    font-family: "Noto Serif", "Bitstream Charter", "Liberation Serif", serif;
    font-size: 8.5pt;
    color: #666;
  }}
}}
@page :first {{
  @bottom-center {{
    content: none;
  }}
}}
html {{
  font-family: "Noto Serif", "Bitstream Charter", "Liberation Serif", serif;
  color: #1a1a1a;
  font-kerning: normal;
  font-variant-ligatures: common-ligatures;
}}
body {{
  margin: 0;
  font-size: {font_size};
  line-height: 1.48;
  text-rendering: optimizeLegibility;
}}
.cover {{
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  min-height: 75vh;
  text-align: center;
  break-after: page;
}}
.cover-title {{
  font-size: 26pt;
  font-weight: normal;
  letter-spacing: 0.04em;
  margin: 0;
}}
.cover-rule {{
  width: 24mm;
  height: 0.4pt;
  background: #888;
  border: 0;
  margin: 8mm auto 0;
}}
.chapter {{
  break-before: page;
}}
.chapter-head {{
  text-align: center;
  padding-top: 18mm;
  margin-bottom: 11mm;
  break-after: avoid;
}}
.chapter-num {{
  font-size: 8.5pt;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: #666;
  margin-bottom: 2.5mm;
}}
.chapter-head h1 {{
  font-size: 18pt;
  font-weight: normal;
  margin: 0;
  letter-spacing: 0.02em;
}}
h2 {{
  font-size: 13pt;
  font-weight: normal;
  margin: 1.4em 0 0.6em;
  break-after: avoid;
}}
p {{
  margin: 0 0 0.14em;
  text-indent: 1.4em;
  text-align: justify;
  hyphens: auto;
  -webkit-hyphens: auto;
  orphans: 2;
  widows: 2;
}}
p.first {{
  text-indent: 0;
}}
p.dialogue {{
  text-indent: 1.4em;
}}
hr.scene {{
  border: 0;
  text-align: center;
  margin: 1.25em 0;
  break-inside: avoid;
}}
hr.scene::after {{
  content: "*   *   *";
  color: #777;
  font-size: 9pt;
  letter-spacing: 0.25em;
}}
</style>
</head>
<body>
<section class="cover">
  <h1 class="cover-title">{escape(TITLE)}</h1>
  <hr class="cover-rule">
</section>
{"".join(sections)}
</body>
</html>
"""


def select_chapters(spec: str | None) -> list[str]:
    """Filtra la lista de capítulos a partir de un rango como '1', '1-3' o '1,2'."""
    if not spec:
        return CHAPTERS
    indices: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            start_s, end_s = part.split("-", 1)
            indices.extend(range(int(start_s), int(end_s) + 1))
        else:
            indices.append(int(part))
    selected = []
    for idx in indices:
        if idx < 1 or idx > len(CHAPTERS):
            raise SystemExit(f"Capítulo fuera de rango (1–{len(CHAPTERS)}): {idx}")
        selected.append(CHAPTERS[idx - 1])
    return selected


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera el PDF de lectura de Entre tontos.")
    parser.add_argument(
        "--size",
        choices=["A5", "A4"],
        default="A5",
        help="Tamaño de página (por defecto A5, formato libro).",
    )
    parser.add_argument(
        "--chapters",
        default=None,
        help="Capítulos a incluir (p. ej. '1', '1-3', '1,2'). Por defecto todos.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=ROOT / f"{TITLE}.pdf",
        help="Ruta del PDF de salida.",
    )
    args = parser.parse_args()

    chapters = select_chapters(args.chapters)
    missing = [name for name in chapters if not (ROOT / name).is_file()]
    if missing:
        raise SystemExit("Faltan capítulos: " + ", ".join(missing))

    chrome = (
        shutil.which("google-chrome")
        or shutil.which("chromium")
        or shutil.which("chromium-browser")
    )
    if not chrome:
        raise SystemExit("No encuentro Google Chrome/Chromium para exportar el PDF.")

    sections = []
    for name in chapters:
        body = markdown_to_html((ROOT / name).read_text(encoding="utf-8"))
        sections.append(f'<section class="chapter">\n{body}\n</section>\n')

    html = build_html(sections, args.size)
    output = args.output.resolve()

    with tempfile.TemporaryDirectory(prefix="entre-tontos-pdf-") as temp:
        html_path = Path(temp) / "manuscrito.html"
        html_path.write_text(html, encoding="utf-8")
        subprocess.run(
            [
                chrome,
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                f"--user-data-dir={Path(temp).resolve() / 'profile'}",
                "--no-pdf-header-footer",
                f"--print-to-pdf={output}",
                html_path.as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    print(f"PDF generado ({args.size}): {output}")


if __name__ == "__main__":
    main()
