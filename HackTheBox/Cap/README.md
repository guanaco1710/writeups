---
title: Cap   # en HackTheBox debe coincidir con el nombre en HTB
platform: HackTheBox               # HackTheBox | HackMyVM | TryHackMe | VulnHub ...  (HackTheBox activa la consulta a la API)
os: Linux                        # Linux | Windows | ...
difficulty: Easy                 # Easy | Medium | Hard | Insane
date: 2026-12-15                 # fecha del write-up (AAAA-MM-DD)
tags: [nmap, idor, pcap-analysis, wireshark, credential-reuse, ftp, ssh, suid, pkexec, privilege-escalation, gobuster, fuzzing]
cves: [CVE-2021-4034]
---
Writeup: Cap (HackTheBox)

Informe de la práctica de intrusión y escalada de privilegios

Autor: Ivan Carmona Montoyo

# <span id="anchor"></span>Índice

# <span id="anchor-1"></span>1. Introducción

## <span id="anchor-2"></span>1.1. Objetivos

El objetivo de este trabajo es documentar el proceso completo de auditoría de seguridad realizado sobre la máquina vulnerable «Cap», publicada en la plataforma de prácticas HackTheBox. Se busca poner en práctica las fases típicas de un test de intrusión (reconocimiento, enumeración, explotación y escalada de privilegios) y afianzar los conceptos trabajados en el módulo de Hacking ético: escaneo de servicios, identificación de una vulnerabilidad de referencia directa a objetos insegura (IDOR), análisis de capturas de red, reutilización de credenciales entre servicios y escalada de privilegios explotando una vulnerabilidad conocida del sistema (CVE-2021-4034, PwnKit).

## <span id="anchor-3"></span>1.2. Alcance y límites

La práctica se ha realizado íntegramente en un entorno de laboratorio controlado (red de prácticas de HackTheBox), sobre una máquina virtual creada expresamente para este fin. El alcance se limita al host 10.129.249.187 (máquina «Cap»); en ningún momento se ha accedido ni se ha intentado acceder a sistemas o redes ajenos a este laboratorio. Las técnicas y herramientas descritas se aplican exclusivamente con fines educativos y no deben utilizarse sobre sistemas sin autorización expresa.

## <span id="anchor-4"></span>1.3. Metodología y estructura

Se ha seguido una metodología de caja negra: primero se identifica la máquina y los servicios expuestos (reconocimiento), después se enumera la aplicación web en busca de fallos de control de acceso (enumeración), a continuación se aprovecha la información obtenida para acceder al sistema (explotación) y, por último, se escala de un usuario sin privilegios hasta obtener acceso como root (escalada de privilegios). El documento se estructura siguiendo este mismo orden cronológico, acompañando cada paso con las capturas correspondientes.

# 

# <span id="anchor-5"></span>2. Desarrollo

## <span id="anchor-6"></span>2.1. Reconocimiento

Se realiza un escaneo de puertos con nmap sobre la máquina objetivo para identificar los servicios expuestos.

<img src="assets/Pictures/100000000000030D00000199D87743CE.png" style="width:16.999cm;height:8.901cm" />

Figura 1. Escaneo de puertos y servicios con nmap sobre 10.129.249.187. Se detectan los puertos 21 (FTP, vsftpd 3.0.3), 22 (SSH, OpenSSH 8.2p1) y 80 (HTTP, Gunicorn, aplicación «Security Dashboard»).

Se detectan tres servicios: FTP (puerto 21), SSH (puerto 22) y una aplicación web (puerto 80) llamada «Security Dashboard», pensada para administrar la red del dispositivo y descargar capturas de tráfico (.pcap) realizadas con Wireshark. Al analizar el primer archivo descargado (1.pcap) no se encuentra nada relevante a simple vista.

## 

## <span id="anchor-7"></span>2.2. Enumeración y explotación de un IDOR

En la propia aplicación web se observa un enlace con el parámetro «/data/1», lo que sugiere una posible vulnerabilidad de tipo IDOR (Insecure Direct Object Reference): si el servidor no comprueba a quién pertenece cada recurso, bastaría con cambiar el número final para acceder a capturas de otros usuarios. Para comprobarlo se realiza fuzzing numérico con gobuster sobre ese parámetro, probando valores del 0 al 100.

<img src="assets/Pictures/100000000000030B00000209001174B7.png" style="width:16.999cm;height:11.367cm" />

Figura 2. Fuzzing numérico con gobuster sobre el parámetro /data/{id}, probando valores del 0 al 100 para comprobar si existe una vulnerabilidad de tipo IDOR. Solo los identificadores 0, 1 y 2 devuelven una respuesta distinta al resto.

Solo los identificadores 0, 1 y 2 devuelven una respuesta distinta al resto (el 1 corresponde a la captura ya vista del propio usuario). El identificador 2 está vacío, pero el 0 presenta datos diferentes, por lo que se descarga y analiza esa captura.

<img src="assets/Pictures/100000000000067100000310C68C90BA.png" style="width:16.999cm;height:8.081cm" />

Figura 3. El recurso /data/0 muestra un panel con estadísticas de un archivo de captura de red (.pcap) correspondiente a otro usuario, confirmando el IDOR.

Esa captura contiene todo el tráfico en texto plano, incluyendo una autenticación FTP con el usuario nathan y su contraseña. Al probar esas credenciales se consigue acceder correctamente al servicio FTP.

<img src="assets/Pictures/10000000000004EB0000006AE3BD4095.png" style="width:16.002cm;height:1.346cm" />

Figura 4. Las credenciales del usuario nathan, extraídas del tráfico en texto plano contenido en el .pcap.

Dentro del directorio personal de nathan por FTP se encuentra un archivo user.txt, que corresponde a la flag de usuario.

<img src="assets/Pictures/100000000000021D00000075832859DD.png" style="width:14.315cm;height:3.096cm" />

Figura 5. Listado del directorio personal de nathan por FTP, donde se encuentra el archivo user.txt con la flag de usuario.

## 

## <span id="anchor-8"></span>2.3. Escalada de privilegios

Se prueban las mismas credenciales del usuario nathan en el servicio SSH, comprobando que se han reutilizado entre ambos servicios y obteniendo así una sesión interactiva completa en el sistema.

<img src="assets/Pictures/10000000000002D0000002ADBDF935E6.png" style="width:16.999cm;height:16.174cm" />

Figura 6. Las mismas credenciales de nathan resultan válidas también para el servicio SSH, confirmando la reutilización de contraseñas entre servicios.

Revisando los binarios con el bit SUID activo se localiza pkexec, que históricamente presenta una vulnerabilidad de escalada de privilegios (CVE-2021-4034, conocida como PwnKit) si el paquete policykit-1 no está actualizado. Se comprueba la versión exacta instalada, confirmando que es anterior a la versión parcheada (0.105-26ubuntu1.2).

<img src="assets/Pictures/10000000000003800000008D128E4044.png" style="width:16.999cm;height:2.675cm" />

Figura 7. Comprobación de la versión exacta de policykit-1 instalada (0.105-26ubuntu1), anterior a la versión parcheada frente a la CVE-2021-4034 (PwnKit).

Como las máquinas de HackTheBox no tienen acceso directo a internet, se transfiere el exploit público de la CVE-2021-4034 desde la máquina atacante a la víctima mediante un servidor HTTP temporal.

<img src="assets/Pictures/1000000000000394000000FE130AE938.png" style="width:16.999cm;height:4.714cm" />

Figura 8. Se transfiere a la máquina víctima el exploit PwnKit para la CVE-2021-4034, ya que las máquinas de HackTheBox no tienen acceso directo a internet.

Tras compilar y ejecutar el exploit, este abusa de una condición de carrera en pkexec para obtener directamente una shell con uid=0, confirmando la escalada de privilegios a root.

<img src="assets/Pictures/100000000000021E00000289D6B1C884.png" style="width:14.339cm;height:17.17cm" />

Figura 9. Compilación y ejecución del exploit PwnKit, que abusa de una condición de carrera en pkexec para obtener una shell con uid=0 (root).

Se trata la tty obtenida para disponer de una shell interactiva completa, lo que facilita trabajar con comandos que requieren terminal.

<img src="assets/Pictures/10000000000001CE00000055C51CF3E4.png" style="width:12.225cm;height:2.25cm" />

Figura 10. Se trata la tty para obtener una shell interactiva completa con python3 -c "import pty; pty.spawn('/bin/bash')".

Finalmente, se lee la flag del sistema en el directorio /root, confirmando el compromiso total de la máquina.

<img src="assets/Pictures/10000000000001B000000060C84D3DB8.png" style="width:11.431cm;height:2.541cm" />

Figura 11. Lectura de la flag final del sistema en /root/root.txt.

# <span id="anchor-9"></span>3. Conclusiones

Esta práctica me ha permitido recorrer una auditoría completa sobre una máquina de HackTheBox que combina varias técnicas: un fallo de control de acceso (IDOR) en una aplicación web, credenciales expuestas en texto plano dentro de una captura de red, su reutilización entre servicios y, por último, la explotación de una vulnerabilidad conocida del sistema. Valoro sobre todo entender por qué cambiar un simple identificador numérico en una URL puede exponer datos de otros usuarios.

El punto más fuerte ha sido relacionar hallazgos de fases distintas: detectar el IDOR, usarlo para acceder a una captura ajena y encontrar en ella credenciales reutilizables. La escalada también fue clara una vez identificado pkexec como SUID y confirmada la versión vulnerable, pues el exploit de PwnKit es público y está bien documentado.

Lo que más me costó fue decidir qué identificador probar primero en el fuzzing y distinguir las capturas con contenido real de las vacías. También tuve que recordar que la máquina no tenía salida a internet, por lo que el exploit se transfirió manualmente en vez de descargarlo en ella.

Como ampliación, se podría documentar cómo detectar este IDOR de forma automatizada (por ejemplo con Burp Suite Intruder) y comparar la escalada mediante PwnKit con otras técnicas de abuso de binarios SUID mal configurados.

# 

# <span id="anchor-10"></span>4. Webgrafía

Recursos consultados durante la resolución de la máquina para comprender y aplicar correctamente las distintas técnicas.

- PortSwigger. (2024). Insecure direct object references (IDOR). Web Security Academy. https://portswigger.net/web-security/access-control/idor (consultado el 14/12/2026).
- Qualys Security Advisory. (2022). PwnKit: Local Privilege Escalation Vulnerability Discovered in polkit's pkexec (CVE-2021-4034). Qualys.com. https://www.qualys.com/2022/01/25/cve-2021-4034/pwnkit.txt (consultado el 14/12/2026).
- NIST. (2022). CVE-2021-4034 Detail. National Vulnerability Database. https://nvd.nist.gov/vuln/detail/CVE-2021-4034 (consultado el 14/12/2026).
- Wireshark Foundation. (2024). Wireshark User's Guide. Wireshark.org. https://www.wireshark.org/docs/wsug_html_chunked/ (consultado el 14/12/2026).
- OJ Reeves y Christian Mehlmauer. (2024). gobuster. GitHub. https://github.com/OJ/gobuster (consultado el 14/12/2026).
