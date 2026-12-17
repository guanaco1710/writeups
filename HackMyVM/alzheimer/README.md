---
title: Alzhemier   # en HackTheBox debe coincidir con el nombre en HTB
platform: HackMyVM               # HackTheBox | HackMyVM | TryHackMe | VulnHub ...  (HackTheBox activa la consulta a la API)
os: Linux                        # Linux | Windows | ...
difficulty: Easy                 # Easy | Medium | Hard | Insane
date: 2026-12-17                 # fecha del write-up (AAAA-MM-DD)
tags: [arp-scan, nmap, ftp-anonymous, port knocking, credential hunting, ssh, suid binary, sudo baron samedit, privilege escalation]
cves: [CVE-2021-3156]
---
Writeup: Alzheimer (HackMyVM)

Informe de la práctica de intrusión y escalada de privilegios

Autor: Ivan Carmona Montoyo

# <span id="anchor"></span>Índice

# <span id="anchor-1"></span>1. Introducción

## <span id="anchor-2"></span>1.1. Objetivos

El objetivo de este trabajo es documentar el proceso completo de auditoría de seguridad realizado sobre la máquina vulnerable «Alzheimer», publicada en la plataforma de prácticas HackMyVM. Se busca poner en práctica las fases típicas de un test de intrusión (reconocimiento, enumeración, explotación y escalada de privilegios) y afianzar los conceptos trabajados en el módulo de Hacking ético: escaneo de puertos, acceso anónimo a servicios FTP, la técnica de port knocking para descubrir puertos ocultos tras un firewall, obtención de credenciales a partir de pistas repartidas por distintos servicios y escalada de privilegios explotando tanto binarios SUID mal configurados como una vulnerabilidad conocida de sudo.

## <span id="anchor-3"></span>1.2. Alcance y límites

La práctica se ha realizado íntegramente en un entorno de laboratorio controlado (red de prácticas de HackMyVM), sobre una máquina virtual creada expresamente para este fin. El alcance se limita al host 192.168.56.10 (máquina «Alzheimer»); en ningún momento se ha accedido ni se ha intentado acceder a sistemas o redes ajenos a este laboratorio. Las técnicas y herramientas descritas se aplican exclusivamente con fines educativos y no deben utilizarse sobre sistemas sin autorización expresa.

## <span id="anchor-4"></span>1.3. Metodología y estructura

Se ha seguido una metodología de caja negra: primero se identifica la máquina y los servicios expuestos (reconocimiento), después se enumera a fondo el único servicio accesible para descubrir puertos ocultos y pistas repartidas por el sistema (enumeración), a continuación se combina esa información para conseguir acceso (explotación) y, por último, se escala de un usuario sin privilegios hasta obtener acceso como root, comprobando dos vías distintas (escalada de privilegios). El documento se estructura siguiendo este mismo orden cronológico, acompañando cada paso con las capturas correspondientes.

# 

# <span id="anchor-5"></span>2. Desarrollo

## <span id="anchor-6"></span>2.1. Reconocimiento

Se lanza un descubrimiento de hosts con arp-scan sobre la red local para identificar la dirección IP de la máquina objetivo.

<img src="assets/Pictures/10000000000002EC0000012F7FCCCF67.png" style="width:16.999cm;height:6.885cm" />

Figura 1. Descubrimiento de hosts con arp-scan sobre la red 192.168.56.0/24. Se identifica la máquina víctima en 192.168.56.10.

Con la IP localizada, se realiza un escaneo de puertos con nmap, que únicamente muestra el puerto 21 (FTP) abierto y el acceso anónimo habilitado.

<img src="assets/Pictures/1000000000000307000001FA7F36AB2C.png" style="width:16.999cm;height:11.097cm" />

Figura 2. Escaneo de puertos y servicios con nmap sobre 192.168.56.10. Se detecta únicamente el puerto 21 (FTP) con acceso anónimo habilitado.

## <span id="anchor-7"></span>2.2. Enumeración del FTP y port knocking

Se accede al FTP de forma anónima y se localiza un archivo oculto, .secretnote.txt, que no aparece en un listado normal.

<img src="assets/Pictures/100000000000026A0000008C5F70B666.png" style="width:16.35cm;height:3.703cm" />

Figura 3. Listado del FTP anónimo, donde se encuentra un archivo oculto llamado .secretnote.txt.

El contenido de la nota indica que es necesario llamar a tres puertos concretos (1000, 2000 y 3000) para que se abra una puerta protegida por el firewall, y añade además lo que parece ser una contraseña.

<img src="assets/Pictures/100000000000010E000000CDDF4644D1.png" style="width:7.145cm;height:5.425cm" />

Figura 4. Contenido de .secretnote.txt: indica que hay que realizar port knocking sobre los puertos 1000, 2000 y 3000 para abrir un puerto protegido por el firewall, además de una posible contraseña.

Para realizar la secuencia de port knocking se utiliza la herramienta knock, indicando los tres puertos en el orden que dice la nota.

<img src="assets/Pictures/10000000000001CC000000A16306DF30.png" style="width:12.172cm;height:4.261cm" />

Figura 5. Se envía la secuencia de port knocking con la herramienta knock sobre los puertos 1000, 2000 y 3000 indicados en la nota.

Al repetir el escaneo con nmap tras la secuencia de knocking aparecen dos nuevos servicios: SSH (puerto 22) y una aplicación web (puerto 80), que antes estaban filtrados por el firewall.

<img src="assets/Pictures/100000000000030100000275AF29CBE8.png" style="width:16.999cm;height:13.906cm" />

Figura 6. Al repetir el escaneo con nmap tras el port knocking aparecen dos nuevos puertos abiertos: 22 (SSH) y 80 (aplicación web con nginx).

## <span id="anchor-8"></span>2.3. Acceso al sistema

La aplicación web recién descubierta muestra un mensaje en el que el usuario medusa comenta que no recuerda dónde guardó su contraseña, aunque sí recuerda que la escribió en un archivo de texto; esto aporta el nombre de usuario que faltaba.

<img src="assets/Pictures/1000000000000344000000A6B9FBA606.png" style="width:16.999cm;height:3.373cm" />

Figura 7. La aplicación web muestra una pista: el usuario «medusa» no recuerda dónde guardó su contraseña, solo que la escribió en un archivo .txt.

Combinando el usuario medusa con la contraseña incluida en la nota secreta del FTP se consigue iniciar sesión por SSH en el sistema.

<img src="assets/Pictures/10000000000002B100000159ECDFE972.png" style="width:16.999cm;height:8.512cm" />

Figura 8. Se combina el usuario medusa, obtenido en la web, con la contraseña encontrada en la nota secreta del FTP, consiguiendo acceso por SSH al sistema.

Ya dentro del sistema, se localiza y se lee la flag de usuario en el directorio personal de medusa.

<img src="assets/Pictures/10000000000001B1000000537F96501C.png" style="width:11.455cm;height:2.197cm" />

Figura 9. Lectura de la flag de usuario, user.txt, en el directorio personal de medusa.

## <span id="anchor-9"></span>2.4. Escalada de privilegios

Se revisan los permisos de sudo del usuario con sudo -l, que muestra que medusa puede ejecutar /bin/id como root sin contraseña. Tras investigar, se descarta esta vía como escalada real: id solo informa del identificador con el que se ejecuta ese comando puntual.

<img src="assets/Pictures/1000000000000389000000AF8EB18F12.png" style="width:16.999cm;height:3.285cm" />

Figura 10. El comando sudo -l revela que medusa puede ejecutar /bin/id como root sin contraseña.

Se revisan a continuación los binarios con el bit SUID activo y se localiza /usr/sbin/capsh, un binario que, mal configurado, permite asumir directamente la identidad de root.

<img src="assets/Pictures/10000000000001DE0000002AD030512F.png" style="width:12.648cm;height:1.11cm" />

Figura 11. Revisando los binarios con el bit SUID activo se localiza /usr/sbin/capsh, que permite escalar privilegios hasta obtener una shell como root.

Ejecutando capsh con los parámetros adecuados se obtiene una shell con privilegios de root, con la que se lee la flag final del sistema.

<img src="assets/Pictures/100000000000018200000049DBBFBFDB.png" style="width:10.214cm;height:1.93cm" />

Figura 12. Lectura de la flag final del sistema, root.txt, confirmando el compromiso total de la máquina.

Como vía de escalada alternativa, se comprueba que la versión de sudo instalada en el sistema es vulnerable a la CVE-2021-3156 (conocida como «Baron Samedit»), un desbordamiento de búfer en sudo. Para esta vía se utiliza el exploit público del repositorio worawit/CVE-2021-3156, transferido a la máquina mediante un servidor HTTP temporal.

<img src="assets/Pictures/1000000000000268000000E9BA94DFCE.png" style="width:16.297cm;height:6.166cm" />

Figura 13. Como vía de escalada alternativa, se comprueba que la versión de sudo instalada es vulnerable a la CVE-2021-3156 y se transfiere a la máquina el exploit público del repositorio worawit/CVE-2021-3156 mediante un servidor HTTP temporal.

Tras ejecutar el exploit se obtiene igualmente una shell con privilegios de root, confirmando que el sistema es vulnerable a esta segunda vía de escalada.

<img src="assets/Pictures/100000000000040B0000007461907A8C.png" style="width:16.999cm;height:1.906cm" />

Figura 14. Se ejecuta el exploit de la CVE-2021-3156 (sudo Baron Samedit), obteniendo una shell con privilegios de root.

# <span id="anchor-10"></span>3. Conclusiones

Esta práctica me ha permitido recorrer una auditoría completa sobre una máquina de HackMyVM con una cadena de explotación poco habitual: en lugar de depender de un solo fallo grave, la máquina obliga a ir recogiendo pistas sueltas repartidas entre distintos servicios hasta poder combinarlas.

El punto más interesante ha sido entender el port knocking: comprobar que un servicio puede permanecer completamente oculto para un escaneo normal hasta que se envía la secuencia correcta de paquetes a los puertos indicados, y que esa secuencia puede venir escondida en un archivo.

Lo que más me costó fue unir correctamente las dos mitades de las credenciales, ya que el usuario y la contraseña aparecían en dos servicios distintos y en ningún sitio se indicaba explícitamente que había que juntarlos. También tuve que descartar una vía de escalada que en un primer momento parecía prometedora, pero que solo permitía ejecutar un comando puntual como root sin llegar a dar una shell.

# 

# <span id="anchor-11"></span>4. Webgrafía

Recursos consultados durante la resolución de la máquina para comprender y aplicar correctamente las distintas técnicas.

- GTFOBins. (2024). capsh. GTFOBins.github.io. https://gtfobins.github.io/gtfobins/capsh/ (consultado el 16/12/2026).
- NIST. (2021). CVE-2021-3156 Detail. National Vulnerability Database. https://nvd.nist.gov/vuln/detail/CVE-2021-3156 (consultado el 16/12/2026).
- worawit. (2021). CVE-2021-3156. GitHub. https://github.com/worawit/CVE-2021-3156 (consultado el 16/12/2026).
- Debian Project. (2024). knockd(8) — Debian manpages. Manpages.debian.org. https://manpages.debian.org/testing/knockd/knockd.8.en.html (consultado el 16/12/2026).
- Nmap Project. (2024). ftp-anon NSE Script. Nmap.org. https://nmap.org/nsedoc/scripts/ftp-anon.html (consultado el 16/12/2026).
