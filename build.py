#!/usr/bin/env python3
"""Genera la web a partir de los write-ups del repo.

Uso:
    python build.py          # construye la web en ./site
    python build.py serve    # servidor local con recarga en http://127.0.0.1:8000

Qué hace:
  1. Busca todos los README.md con front matter (title + platform).
  2. Salta los que tengan `draft: true`.
  3. Copia cada write-up a ./docs (sin meta.md ni .odt) y limpia el HTML sobrante de pandoc.
  4. Genera la portada (tabla filtrable), y la página de técnicas.
  5. Ejecuta mkdocs.

Las carpetas del repo no se tocan: ./docs y ./site se regeneran siempre y están en .gitignore.
"""
from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
SKIP_DIRS = {".git", ".github", "docs", "site", "node_modules", "venv", ".venv", "_template", "overrides"}
SKIP_FILES = {"meta.md"}
SKIP_SUFFIXES = {".odt"}
FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
PANDOC_ANCHOR = re.compile(r'<span id="anchor[^"]*"></span>')


def parse_front_matter(path: Path) -> tuple[dict, str] | None:
    text = path.read_text(encoding="utf-8")
    m = FRONT_MATTER.match(text)
    if not m:
        return None
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as exc:
        print(f"  ! front matter inválido en {path.relative_to(ROOT)}: {exc}")
        return None
    if not isinstance(meta, dict) or "title" not in meta or "platform" not in meta:
        return None
    return meta, text


def as_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(v).strip() for v in value if str(v).strip()]
    return [str(value).strip()]


def find_writeups() -> list[dict]:
    found = []
    for readme in sorted(ROOT.rglob("README.md")):
        rel = readme.relative_to(ROOT)
        if len(rel.parts) < 2 or any(p in SKIP_DIRS or p.startswith(".") for p in rel.parts[:-1]):
            continue
        parsed = parse_front_matter(readme)
        if parsed is None:
            continue
        meta, text = parsed
        if meta.get("draft") is True:
            print(f"  - borrador omitido: {rel.parent}")
            continue
        found.append(
            {
                "dir": readme.parent,
                "rel": rel.parent,  # p. ej. HackMyVM/teacher
                "top": rel.parts[0],  # carpeta de plataforma
                "title": str(meta["title"]),
                "platform": str(meta["platform"]),
                "os": str(meta.get("os", "")),
                "difficulty": str(meta.get("difficulty", "")),
                "date": str(meta.get("date", "")),
                "tags": as_list(meta.get("tags")),
                "cves": [c.upper() for c in as_list(meta.get("cves"))],
                "text": text,
            }
        )
    return found


def copy_writeup(w: dict) -> None:
    dest = DOCS / w["rel"]
    dest.mkdir(parents=True, exist_ok=True)
    for item in w["dir"].iterdir():
        if item.name in SKIP_FILES or item.suffix.lower() in SKIP_SUFFIXES:
            continue
        if item.name.startswith(".~lock") or item.name == "README.md":
            continue
        if item.is_dir():
            shutil.copytree(item, dest / item.name, dirs_exist_ok=True)
        else:
            shutil.copy2(item, dest / item.name)
    text = PANDOC_ANCHOR.sub("", w["text"])
    (dest / "index.md").write_text(text, encoding="utf-8")


DIFFICULTY_RANK = {"easy": 1, "fácil": 1, "medium": 2, "media": 2, "hard": 3, "difícil": 3, "insane": 4}


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def table_html(writeups: list[dict]) -> str:
    """Tabla HTML filtrable; los filtros los construye overrides/filter.js a partir de estos datos."""
    head = ["Máquina", "Plataforma", "SO", "Dificultad", "Técnicas", "CVEs", "Fecha"]
    out = ['<div class="wu-wrap">', '<table id="wu-table" class="wu-table">', "<thead><tr>"]
    out += [f'<th scope="col" data-col="{i}" tabindex="0">{h}</th>' for i, h in enumerate(head)]
    out += ["</tr></thead>", "<tbody>"]
    for w in sorted(writeups, key=lambda x: (x["date"], x["title"]), reverse=True):
        rank = DIFFICULTY_RANK.get(w["difficulty"].lower(), 9)
        chips = " ".join(
            f'<button type="button" class="wu-chip" data-tag="{esc(t)}">{esc(t)}</button>' for t in w["tags"]
        )
        out.append(
            f'<tr data-platform="{esc(w["platform"])}" data-os="{esc(w["os"])}" '
            f'data-difficulty="{esc(w["difficulty"])}">'
            f'<td data-sort="{esc(w["title"].lower())}"><a href="{esc(w["rel"].as_posix())}/">{esc(w["title"])}</a></td>'
            f'<td>{esc(w["platform"])}</td><td>{esc(w["os"])}</td>'
            f'<td data-sort="{rank}">{esc(w["difficulty"])}</td>'
            f"<td>{chips}</td><td>{esc(', '.join(w['cves']))}</td>"
            f'<td data-sort="{esc(w["date"])}">{esc(w["date"])}</td></tr>'
        )
    out += ["</tbody>", "</table>", "</div>"]
    return "\n".join(out)


def write_home(writeups: list[dict]) -> None:
    body = """---
title: Inicio
hide:
  - navigation
  - toc
---

# Write-ups

Write-ups de máquinas y retos de **HackMyVM**, **HackTheBox**, **TryHackMe**, **VulnHub** y otras plataformas, escritos mientras aprendo pentesting y seguridad ofensiva.

> Todo el contenido es con fines educativos y se ha realizado en entornos de laboratorio autorizados.

"""
    body += table_html(writeups) if writeups else "_Aún no hay write-ups publicados._"
    body += "\n"
    (DOCS / "index.md").write_text(body, encoding="utf-8")


def write_tags_page() -> None:
    # El plugin `tags` de Material rellena el marcador con el índice de etiquetas.
    (DOCS / "tags.md").write_text(
        "---\ntitle: Técnicas\n---\n\n# Técnicas\n\nWrite-ups agrupados por técnica.\n\n<!-- material/tags -->\n",
        encoding="utf-8",
    )


def assemble() -> int:
    if DOCS.exists():
        shutil.rmtree(DOCS)
    DOCS.mkdir()
    for src, sub in (("extra.css", "stylesheets"), ("filter.js", "javascripts")):
        if (ROOT / "overrides" / src).exists():
            (DOCS / sub).mkdir(exist_ok=True)
            shutil.copy2(ROOT / "overrides" / src, DOCS / sub / src)
    print("Buscando write-ups...")
    writeups = find_writeups()
    for w in writeups:
        copy_writeup(w)
        print(f"  + {w['rel']}")
    write_home(writeups)
    write_tags_page()
    print(f"{len(writeups)} write-up(s) listos en ./docs")
    return len(writeups)


def main() -> None:
    assemble()
    cmd = ["mkdocs", "serve"] if sys.argv[1:] == ["serve"] else ["mkdocs", "build", "--strict"]
    sys.exit(subprocess.call(cmd, cwd=ROOT))


if __name__ == "__main__":
    main()
