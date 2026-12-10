{ cat meta.md; pandoc *.odt -f odt -t gfm --extract-media=assets --wrap=none; } > README.md
