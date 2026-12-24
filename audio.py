#!/usr/bin/env python3
"""Genera archivos MP3 de lectura a partir de los capítulos 1–13 usando edge-tts."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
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

CHAPTER_HEAD_RE = re.compile(r"^(\d+)\.\s+(.+)$")


def clean_markdown_for_tts(text: str) -> str:
    """Convierte el Markdown de un capítulo en texto limpio y cómodo para TTS."""
    lines: list[str] = []
    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            lines.append("")
            continue
        if s.startswith("# "):
            continue
        if s.startswith("### "):
            title = s[4:].strip()
            m = CHAPTER_HEAD_RE.match(title)
            if m:
                lines.append(f"Capítulo {m.group(1)}. {m.group(2)}.")
            else:
                lines.append(f"{title}.")
            lines.append("")
            continue
        if s.startswith("## "):
            lines.append(f"{s[3:].strip()}.")
            continue
        if s == "***":
            lines.append("...")
            continue

        # Quitar marcas Markdown de énfasis.
        s = s.replace("**", "").replace("*", "")
        # Quitar rayas de diálogo al inicio y normalizar incisos («—dijo Marta—.»).
        if s.startswith("—"):
            s = s[1:].lstrip()
        s = re.sub(r"\s+—([^—]+)—([.,;:?!])", r", \1\2", s)
        s = re.sub(r"\s+—([^—]+)—", r", \1,", s)
        s = re.sub(r"\s+—", ", ", s)
        s = s.replace("—", ", ")
        s = re.sub(r"\s+([.,;:?!])", r"\1", s)
        lines.append(s)

    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned + "\n"


def select_chapters(spec: str | None) -> list[str]:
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


async def synthesize(text: str, out_path: Path, voice: str, rate: str) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
    await communicate.save(str(out_path))


def concat_mp3(paths: list[Path], output: Path) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
        list_path = Path(fh.name)
        for p in paths:
            escaped = str(p.resolve()).replace("'", "'\\''")
            fh.write(f"file '{escaped}'\n")
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_path), "-c", "copy", str(output)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        list_path.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera audio MP3 de Entre tontos con edge-tts.")
    parser.add_argument("--chapters", default=None, help="Ej.: '1', '1-2', '1,3'. Por defecto todos.")
    parser.add_argument("--voice", default="es-ES-AlvaroNeural", help="Voz de edge-tts.")
    parser.add_argument("--rate", default="+0%", help="Velocidad, p. ej. '-5%%' o '+5%%'.")
    parser.add_argument("--outdir", type=Path, default=ROOT / "audio", help="Carpeta de salida.")
    parser.add_argument("--merge", type=Path, default=None, help="Unir capítulos en un único MP3.")
    args = parser.parse_args()

    chapters = select_chapters(args.chapters)
    args.outdir.mkdir(parents=True, exist_ok=True)

    generated: list[Path] = []
    for name in chapters:
        src = ROOT / name
        if not src.is_file():
            raise SystemExit(f"Falta: {name}")
        text = clean_markdown_for_tts(src.read_text(encoding="utf-8"))
        out_path = args.outdir / f"{src.stem}.mp3"
        print(f"Generando {out_path.name} ({len(text)} caracteres)...")
        asyncio.run(synthesize(text, out_path, args.voice, args.rate))
        generated.append(out_path)
        print(f"  OK: {out_path}")

    if args.merge and len(generated) > 0:
        concat_mp3(generated, args.merge.resolve())
        print(f"Unido en: {args.merge.resolve()}")


if __name__ == "__main__":
    main()
