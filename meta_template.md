---
# Plantilla para una máquina YA RETIRADA (o de otra plataforma): se copia como meta.md,
# junto al .odt, y scriptpandoc.sh la antepone al README.md. Todo esto será público.
title: NombreExactoDeLaMaquina   # en HackTheBox debe coincidir con el nombre en HTB
platform: HackMyVM               # HackTheBox | HackMyVM | TryHackMe | VulnHub ...  (HackTheBox activa la consulta a la API)
os: Linux                        # Linux | Windows | ...
difficulty: Easy                 # Easy | Medium | Hard | Insane
date: 2026-01-01                 # fecha del write-up (AAAA-MM-DD)
tags: [tecnica 1, tecnica 2]     # técnicas, en minúsculas; alimentan filtros y la página Técnicas
cves: []                         # p. ej. [CVE-2021-41773]
# draft: true                    # descomenta para que build.py lo omita
---
