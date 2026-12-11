#!/usr/bin/env bash
# Sella un write-up para poder subirlo cifrado mientras la máquina sigue activa.
# Uso, desde la carpeta de la máquina (donde está meta.md):
#   ../../sellar.sh mi-writeup.odt
# Genera writeup.tar.gz.age (README.md + assets/ cifrados con la clave pública de age_recipient.txt).
# No deja README.md ni assets/ en la carpeta. Cuando la máquina se retire, build.py lo descifra en CI.
set -euo pipefail
odt="${1:?uso: ../../sellar.sh fichero.odt}"
root="$(git rev-parse --show-toplevel)"
recipients="$root/age_recipient.txt"
[ -s "$recipients" ] || { echo "Falta $recipients (clave pública de: age-keygen -o ~/.config/writeups-age.key)"; exit 1; }
[ -f meta.md ] || { echo "Ejecútalo en la carpeta de la máquina (falta meta.md)"; exit 1; }
command -v age >/dev/null || { echo "Instala age (sudo pacman -S age)"; exit 1; }
command -v pandoc >/dev/null || { echo "Instala pandoc"; exit 1; }
out="$PWD/writeup.tar.gz.age"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
cp "$odt" "$tmp/in.odt"
mkdir -p "$tmp/assets"
( cd "$tmp" && pandoc in.odt -f odt -t gfm --extract-media=assets --wrap=none -o README.md && rm in.odt )
tar czf - -C "$tmp" README.md assets | age -R "$recipients" -o "$out"
echo "Sellado: $out"
