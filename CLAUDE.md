# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Qué es este repo

Colección de write-ups (en español) de máquinas/retos de HackMyVM, HackTheBox, TryHackMe, VulnHub, etc., publicada como web estática con MkDocs Material en https://guanaco1710.github.io/writeups/. Todo es con fines educativos en laboratorios autorizados. No hay tests ni linter.

## Comandos

```bash
pip install -r requirements.txt   # mkdocs, mkdocs-material, pyyaml (hay un .venv/ local)
python build.py                   # genera ./docs y ejecuta `mkdocs build --strict` -> ./site
python build.py serve             # igual, pero `mkdocs serve` en http://127.0.0.1:8000
```

`./docs` y `./site` se regeneran siempre y están en `.gitignore`: nunca se editan a mano. Para cambiar la portada o la página de técnicas hay que editar `build.py` (`write_home`, `table_html`, `write_tags_page`); para estilos/filtros, `overrides/extra.css` y `overrides/filter.js` (build.py los copia a `docs/stylesheets` y `docs/javascripts`).

El despliegue es automático: `.github/workflows/deploy.yml` ejecuta `python build.py` en cada push a `main` y publica `site/` en GitHub Pages. Como se usa `--strict`, cualquier warning de mkdocs (enlaces rotos, etc.) rompe el build.

## Arquitectura

- **Fuente de verdad**: `<Plataforma>/<Máquina>/README.md` + `assets/`. `build.py` descubre cada `README.md` (a profundidad ≥ 2, ignorando `SKIP_DIRS` y carpetas ocultas) que tenga front matter YAML con al menos `title` y `platform`; el resto se ignora. `draft: true` lo omite.
- **Front matter** esperado: `title, platform, os, difficulty, date, tags: [...], cves: [...]`. Alimenta la tabla filtrable de la portada (columnas, `data-*` y orden por dificultad vía `DIFFICULTY_RANK`) y el plugin `tags` de Material (página Técnicas).
- **Ensamblado** (`assemble()`): borra y recrea `docs/`, copia cada write-up como `docs/<Plataforma>/<Máquina>/index.md` junto a sus assets (excluye `meta.md`, `*.odt`, locks de LibreOffice), elimina los `<span id="anchor…">` que deja pandoc, y genera `docs/index.md` y `docs/tags.md`. El `nav` de `mkdocs.yml` solo lista Inicio y Técnicas; los write-ups se abren desde la tabla.
- **Flujo de creación de un write-up** (`scriptpandoc.sh`, se ejecuta dentro de la carpeta de la máquina): se escribe el write-up en un `.odt` (ignorado por git), se mantiene el front matter en `meta.md`, y el script concatena `meta.md` + `pandoc *.odt -t gfm --extract-media=assets` en `README.md`. Las imágenes extraídas quedan en `assets/Pictures/`. Si se regenera el README, hay que volver a pasar por este script en vez de editar a mano el resultado (se perdería).

## Máquinas activas (próximamente + cuenta atrás)

Si el front matter lleva `retire: 2026-12-20T19:00:00Z` (ISO; solo fecha = fin de ese día UTC) y esa fecha es futura, `build.py` **no publica el contenido**: genera una página "Próximamente" (solo título, plataforma, SO, dificultad) sin capturas ni tags/CVEs, y la tabla muestra una cuenta atrás (JS en `overrides/filter.js`). El workflow se ejecuta también por `cron` una vez al día (21:00 UTC, y cada 15 min los sábados de 19:00 a 23:00 UTC), así que al pasar `retire` el write-up completo se publica solo. Si un write-up de HackTheBox **no** lleva `retire:`, `build.py` consulta `GET labs.hackthebox.com/api/v4/machine/profile/<title>` (Bearer `HTB_TOKEN`, secret de Actions) y publica solo si `info.retired` es `true`; ante cualquier fallo (sin token, red, token caducado) falla cerrado y lo trata como activa. La API no da fecha de retirada: la cuenta atrás es una estimación (`estimate_retire`: puesto por antigüedad entre las activas de `machine/paginated` → k-ésimo próximo sábado 19:00 UTC, mostrada con `~`); solo es cosmética, publicar lo decide siempre `retired`. Sin token no hay cuenta atrás. `title` debe coincidir con el nombre de la máquina en HTB. Un `retire:` manual manda sobre la API. Protección del token: se lee una vez y se saca de `os.environ` (mkdocs no lo hereda), las redirecciones están prohibidas (urllib reenvía `Authorization`), solo se imprime el tipo de excepción, y `assert_no_token_in` aborta el build si el token aparece en `docs/` o `site/`. Mantener todo esto al tocar `htb_get`/`main`. No quitar esta lógica: el sitio es público aunque el repo sea privado, y todo lo que se copie a `docs/` se publica.

### Máquinas activas mientras el repo sea público

Dos formas de subir una máquina activa a `HackTheBox/<Máquina>/`:
- **Solo `meta.md`** (sin `README.md`): se publica siempre como "Próximamente". Al retirarse, `scriptpandoc.sh` + commit + push a mano.
- **Sellada** (`meta.md` + `writeup.tar.gz.age`): `sellar.sh <fichero.odt>` (desde la carpeta de la máquina) ejecuta pandoc en un tmp y cifra `README.md` + `assets/` con la clave pública de `age_recipient.txt`. El `.odt` queda local (ignorado). Cuando `retired` es true (o `retire:` pasó), `build.py` descifra en un tmp con `AGE_KEY` (secret, se saca de `os.environ` igual que `HTB_TOKEN`; `age -d -i -` por stdin) y publica; si falla algo, falla cerrado y queda "Próximamente". Requiere `age` en el runner (el workflow lo instala). La clave privada nunca va al repo (`*.key`, `age-key*.txt` ignorados); `assert_no_token_in` también busca la línea `AGE-SECRET-KEY-` en `docs/`/`site/`. Sin `README.md`/`assets/` en claro dentro de la carpeta de una máquina activa.

Si el repo pasa a privado se puede subir el README directamente: `build.py` oculta el contenido hasta que la máquina esté retirada. (`wip/` también está ignorada por git y por `build.py`.)

## Normas de contenido

- Solo write-ups de máquinas retiradas donde la plataforma lo exija.
- Sin flags, credenciales personales ni ficheros de conexión (`*.ovpn`, `.env`, `loot/` están en `.gitignore`).
- Licencia CC BY 4.0.
