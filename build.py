#!/usr/bin/env python3
"""Genera la web a partir de los write-ups del repo.

Uso:
    python build.py          # construye la web en ./site
    python build.py serve    # servidor local con recarga en http://127.0.0.1:8000

Qué hace:
  1. Busca todos los README.md con front matter (title + platform).
  2. Salta los que tengan `draft: true`.
  2b. Carpetas con `meta.md` pero sin `README.md` (máquina sin write-up aún) se publican como "Próximamente".
  3. Copia cada write-up a ./docs (sin meta.md ni .odt) y limpia el HTML sobrante de pandoc.
     Si el front matter tiene `retire:` en el futuro (máquina activa de HTB), NO se publica el
     contenido: solo una página "Próximamente" con cuenta atrás. El workflow se relanza cada pocas
     horas, así que al pasar la fecha el write-up completo aparece solo.
  4. Genera la portada (tabla filtrable), y la página de técnicas.
  5. Ejecuta mkdocs.

Las carpetas del repo no se tocan: ./docs y ./site se regeneran siempre y están en .gitignore.
"""
from __future__ import annotations

import atexit
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
SKIP_DIRS = {".git", ".github", "docs", "site", "node_modules", "venv", ".venv", "_template", "overrides", "wip"}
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


def parse_retire(value) -> datetime | None:
    """`retire:` admite fecha (2026-12-20 -> fin de ese día UTC) o datetime ISO (2026-12-20T19:00:00Z)."""
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, date):
        dt = datetime.combine(value, time(23, 59, 59))
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except ValueError:
            print(f"  ! retire inválido: {value!r}")
            return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# El token se lee una sola vez y se saca del entorno: así no lo heredan mkdocs ni sus plugins.
_HTB_TOKEN = os.environ.pop("HTB_TOKEN", "").strip()
_HTB_HOST = "https://labs.hackthebox.com/api/v4/"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """urllib reenvía las cabeceras (incluido Authorization) al seguir una redirección, incluso a otro
    dominio. Se prohíben las redirecciones para que el token solo viaje a labs.hackthebox.com."""

    def redirect_request(self, *args, **kwargs):
        return None


def htb_get(path: str) -> dict | None:
    """GET autenticado a la API de HTB. Nunca imprime ni propaga el token ni los mensajes de error
    (solo el tipo de excepción). Devuelve None ante cualquier fallo."""
    if not _HTB_TOKEN:
        return None
    req = urllib.request.Request(
        _HTB_HOST + path,
        headers={"Authorization": f"Bearer {_HTB_TOKEN}", "Accept": "application/json", "User-Agent": "Mozilla/5.0"},
    )
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=20) as r:
            return json.load(r)
    except Exception as exc:  # noqa: BLE001
        print(f"  ! API de HTB falló ({exc.__class__.__name__})")
        return None


def htb_retired(name: str) -> bool:
    """¿Está retirada esta máquina de HackTheBox? Falla cerrado: ante cualquier duda (sin token,
    error de red, token caducado, respuesta rara) devuelve False => se trata como activa y se bloquea."""
    data = htb_get(f"machine/profile/{urllib.parse.quote(name, safe='')}")
    try:
        info = data["info"]  # type: ignore[index]
        return info.get("retired") is True and str(info.get("name", "")).lower() == name.lower()
    except (TypeError, KeyError, AttributeError):
        print(f"  ! sin respuesta válida de HTB para {name}: se trata como activa")
        return False


_HTB_ACTIVE: dict[str, int] | None = None


def htb_active_rank(name: str) -> int | None:
    """Puesto (1 = la más antigua) de la máquina entre las activas de HTB, o None si no se puede saber."""
    global _HTB_ACTIVE
    if _HTB_ACTIVE is None:
        _HTB_ACTIVE = {}
        data = htb_get("machine/paginated?per_page=100")
        try:
            active = sorted((m["release"], m["name"]) for m in data["data"] if not m.get("retired") and m.get("release"))  # type: ignore[index]
            _HTB_ACTIVE = {n.lower(): i for i, (_, n) in enumerate(active, 1)}
        except (TypeError, KeyError, AttributeError):
            pass
    return _HTB_ACTIVE.get(name.lower())


def estimate_retire(rank: int) -> datetime:
    """HTB lanza una máquina cada sábado 19:00 UTC y retira la más antigua: puesto k => k-ésimo próximo sábado."""
    now = datetime.now(timezone.utc)
    sat = (now + timedelta(days=(5 - now.weekday()) % 7)).replace(hour=19, minute=0, second=0, microsecond=0)
    if sat <= now:
        sat += timedelta(days=7)
    return sat + timedelta(weeks=rank - 1)


SEALED = "writeup.tar.gz.age"  # write-up cifrado con age (README.md + assets/), junto a meta.md
# La clave privada de age se lee una vez y se saca del entorno (como el token de HTB).
_AGE_KEY = os.environ.pop("AGE_KEY", "").strip()
_TMP_DIRS: list[Path] = []
atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _TMP_DIRS])


def unseal(path: Path) -> Path | None:
    """Descifra writeup.tar.gz.age en un directorio temporal. Falla cerrado: None ante cualquier problema."""
    if not _AGE_KEY:
        print(f"  ! AGE_KEY no definido: {path.parent.name} se queda en 'Próximamente'")
        return None
    try:
        out = subprocess.run(
            ["age", "-d", "-i", "-", str(path)], input=_AGE_KEY.encode(), capture_output=True, timeout=60, check=True
        ).stdout
        dest = Path(tempfile.mkdtemp(prefix="wu-"))
        _TMP_DIRS.append(dest)
        with tarfile.open(fileobj=io.BytesIO(out), mode="r:gz") as tar:
            tar.extractall(dest, filter="data")
        return dest if (dest / "README.md").is_file() else None
    except Exception as exc:  # noqa: BLE001  (no se imprime stderr de age por prudencia)
        print(f"  ! no se pudo descifrar {path.parent.name} ({exc.__class__.__name__})")
        return None


def as_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(v).strip() for v in value if str(v).strip()]
    return [str(value).strip()]


def find_writeups() -> list[dict]:
    found = []
    sources = list(ROOT.rglob("README.md"))
    # Máquina aún sin write-up en el repo: basta un meta.md (solo front matter) junto al .odt local.
    sources += [m for m in ROOT.rglob("meta.md") if not (m.parent / "README.md").exists()]
    for readme in sorted(sources):
        meta_only = readme.name == "meta.md"
        sealed = meta_only and (readme.parent / SEALED).is_file()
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
        retire = parse_retire(meta.get("retire"))
        approx = False
        if meta_only and not sealed:  # sin contenido que publicar: siempre "Próximamente"
            locked = True
            if retire is None and str(meta["platform"]).lower() == "hackthebox":
                rank = htb_active_rank(str(meta["title"]))
                if rank:
                    retire, approx = estimate_retire(rank), True
        elif retire is not None:  # fecha manual: manda sobre la API
            locked = retire > datetime.now(timezone.utc)
        elif str(meta["platform"]).lower() == "hackthebox":
            locked = not htb_retired(str(meta["title"]))
            rank = htb_active_rank(str(meta["title"])) if locked else None
            if rank:  # solo para la cuenta atrás; publicar lo decide siempre `retired`
                retire, approx = estimate_retire(rank), True
        else:
            locked = False
        src_dir = readme.parent
        if sealed and not locked:  # retirada: se descifra aquí, en memoria/tmp, nunca dentro del repo
            opened = unseal(readme.parent / SEALED)
            if opened is None:
                locked = True
            else:
                src_dir = opened
                text = text.rstrip("\n") + "\n" + (opened / "README.md").read_text(encoding="utf-8")
        found.append(
            {
                "retire": retire,
                "approx": approx,
                "locked": locked,
                "dir": src_dir,
                "rel": rel.parent,  # p. ej. HackMyVM/teacher
                "top": rel.parts[0],  # carpeta de plataforma
                "title": str(meta["title"]),
                "platform": str(meta["platform"]),
                "os": str(meta.get("os", "")),
                "difficulty": str(meta.get("difficulty", "")),
                "date": str(meta.get("date", "")),
                "tags": [] if locked else as_list(meta.get("tags")),
                "cves": [] if locked else [c.upper() for c in as_list(meta.get("cves"))],
                "text": "" if (meta_only and (not sealed or locked)) else text,
            }
        )
    return found


def countdown_html(w: dict) -> str:
    if w["retire"] is None:  # bloqueada por la API: sin fecha conocida, sin cuenta atrás
        return "Próximamente"
    until = w["retire"].astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    approx = ' data-approx="1"' if w["approx"] else ""
    return f'<span class="wu-countdown" data-until="{until}"{approx}>Próximamente</span>'


def write_placeholder(w: dict) -> None:
    """Máquina activa: solo metadatos públicos, sin texto, capturas ni etiquetas (nada que haga spoiler)."""
    dest = DOCS / w["rel"]
    dest.mkdir(parents=True, exist_ok=True)
    body = (
        f"---\ntitle: {w['title']}\nhide:\n  - toc\n---\n\n"
        f"# {w['title']}\n\n"
        f"**{w['platform']}** · {w['os']} · {w['difficulty']}\n\n"
        "Esta máquina sigue activa, así que el write-up se publicará cuando se retire.\n\n"
        f'<p class="wu-soon">{countdown_html(w)}</p>\n'
    )
    (dest / "index.md").write_text(body, encoding="utf-8")


def copy_writeup(w: dict) -> None:
    if w["locked"]:
        write_placeholder(w)
        return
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


def sort_date(w: dict) -> str:
    return (w["retire"].strftime("%Y-%m-%d") if w["retire"] else "9999") if w["locked"] else w["date"]


def date_cell(w: dict) -> str:
    return countdown_html(w) if w["locked"] else esc(w["date"])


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
            f'<td data-sort="{esc(sort_date(w))}">{date_cell(w)}</td></tr>'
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
        print(f"  + {w['rel']}" + (f"  (próximamente, retira {w['retire']:%Y-%m-%d %H:%M} UTC)" if w["locked"] and w["retire"] else "  (próximamente)" if w["locked"] else ""))
    write_home(writeups)
    write_tags_page()
    print(f"{len(writeups)} write-up(s) listos en ./docs")
    return len(writeups)


def assert_no_token_in(path: Path) -> None:
    """Red de seguridad: si un secreto apareciera en algo que se va a publicar, el build falla."""
    needles = [_HTB_TOKEN] + [ln.strip() for ln in _AGE_KEY.splitlines() if ln.strip().startswith("AGE-SECRET-KEY")]
    needles = [n.encode() for n in needles if n]
    if not needles or not path.exists():
        return
    for f in path.rglob("*"):
        if f.is_file():
            data = f.read_bytes()
            if any(n in data for n in needles):
                sys.exit(f"ERROR: un secreto aparece en {f.relative_to(ROOT)}; no se publica nada.")


def main() -> None:
    assemble()
    assert_no_token_in(DOCS)
    serve = sys.argv[1:] == ["serve"]
    cmd = ["mkdocs", "serve"] if serve else ["mkdocs", "build", "--strict"]
    code = subprocess.call(cmd, cwd=ROOT)  # hereda el entorno ya sin HTB_TOKEN
    if code == 0 and not serve:
        assert_no_token_in(ROOT / "site")
    sys.exit(code)


if __name__ == "__main__":
    main()
