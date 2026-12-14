---
title: Connection   # en HackTheBox debe coincidir con el nombre en HTB
platform: HackMyVM               # HackTheBox | HackMyVM | TryHackMe | VulnHub ...  (HackTheBox activa la consulta a la API)
os: Linux                        # Linux | Windows | ...
difficulty: Easy                 # Easy | Medium | Hard | Insane
date: 2026-12-14                 # fecha del write-up (AAAA-MM-DD)
tags: [arp-scan, nmap, smb, unrestricted file upload, webshell, RCE, reverse shell, suid]     # técnicas, en minúsculas; alimentan filtros y la página Técnicas
cves: []                         # p. ej. [CVE-2021-41773]
---
Writeup: Connection (HackMyVM)

Informe de la práctica de intrusión y escalada de privilegios

**Autor**: Ivan Carmona Montoyo

# <span id="anchor"></span>Índice

# <span id="anchor-1"></span>1. Introducción

## <span id="anchor-2"></span>1.1. Objetivos

El objetivo de este trabajo es documentar el proceso completo de auditoría de seguridad realizado sobre la máquina vulnerable «Connection», publicada en la plataforma de prácticas HackMyVM. Se busca poner en práctica las fases típicas de un test de intrusión (reconocimiento, enumeración, explotación y escalada de privilegios) y afianzar los conceptos trabajados en el módulo de Hacking ético: escaneo de redes y servicios, enumeración de recursos compartidos SMB, explotación de una subida de archivos sin restricciones para lograr ejecución remota de código, y escalada de privilegios abusando de binarios con el bit SUID activo.

## <span id="anchor-3"></span>1.2. Alcance y límites

La práctica se ha realizado íntegramente en un entorno de laboratorio controlado y aislado (red interna 192.168.56.0/24, en VirtualBox), sobre una máquina virtual descargada de HackMyVM creada expresamente para este fin. El alcance se limita al host 192.168.56.103 (máquina «Connection»); en ningún momento se ha accedido ni se ha intentado acceder a sistemas o redes ajenos a este laboratorio. Las técnicas y herramientas descritas se aplican exclusivamente con fines educativos y no deben utilizarse sobre sistemas sin autorización expresa.

## <span id="anchor-4"></span>1.3. Metodología y estructura

Se ha seguido una metodología de caja negra: primero se identifica la máquina y los servicios expuestos (reconocimiento), después se enumeran los recursos compartidos y el servicio web (enumeración), a continuación se aprovecha una mala configuración para ejecutar comandos en el servidor (explotación) y, por último, se escala de un usuario sin privilegios hasta obtener acceso como root (escalada de privilegios). El documento se estructura siguiendo este mismo orden cronológico, acompañando cada paso con las capturas correspondientes.

# 

# <span id="anchor-5"></span>2. Desarrollo

## <span id="anchor-6"></span>2.1. Reconocimiento

Se parte de la red del laboratorio y se lanza un barrido ARP para localizar la máquina objetivo entre los hosts activos.

<img src="assets/Pictures/100000010000030D0000011022C06165.png" style="width:16.999cm;height:5.92cm" />

Figura 1. Barrido con arp-scan sobre la red 192.168.56.0/24 para localizar la máquina víctima, que responde en 192.168.56.103.

Con la IP 192.168.56.103 identificada, se realiza un escaneo de puertos con nmap.

<img src="assets/Pictures/1000000100000315000002C4C6367AD8.png" style="width:16.999cm;height:15.255cm" />

Figura 2. Escaneo de puertos con nmap. Se detectan los puertos 22 (SSH), 80 (HTTP) y 139/445 (SMB, Samba 4.9.5).

El resultado muestra un servidor web Apache en el puerto 80, SSH en el puerto 22 y un servicio Samba en los puertos 139 y 445. La página web resulta ser la página por defecto de Apache, sin contenido propio.

<img src="assets/Pictures/10000001000007690000016DCF9C538B.png" style="width:16.999cm;height:3.269cm" />

Figura 3. Página por defecto de Apache.

Dado que el servicio SMB suele ser una vía habitual de acceso cuando no requiere autenticación, se prueba a conectar con smbclient usando un inicio de sesión anónimo, que resulta aceptado. El recurso compartido «share» contiene una carpeta llamada html, lo que se cree que ese recurso es el que se muestra directamente a la raíz del servidor web.

<img src="assets/Pictures/1000000100000266000000C7C575338D.png" style="width:16.244cm;height:5.264cm" />

Figura 4. Conexión al servicio SMB con smbclient. El recurso “share” contiene una carpeta llamada html.

## <span id="anchor-7"></span>2.2. Explotación

Se comprueba que es posible escribir en el recurso compartido. Como este se sirve a través del servidor web, basta con subir un archivo PHP con una webshell para conseguir ejecución remota de comandos. El payload empleado es "\<?php system(\$\_GET\['cmd'\]) ?\>", de forma que todo lo que se envíe en el parámetro «cmd» se interpreta como un comando del sistema.

<img src="assets/Pictures/10000001000002BC000000C147322D58.png" style="width:16.999cm;height:4.687cm" />

Figura 5. Ejecucion del comando “id” sobre el servidor mediante la webshell

Para trabajar con una terminal interactiva en lugar de ir ejecutando comandos uno a uno desde el navegador, se envía a través de la propia webshell una reverse shell hacia la máquina atacante, obteniendo acceso como el usuario del servicio web, www-data.

<img src="assets/Pictures/10000001000004EC000001BD1BEB1743.png" style="width:16.999cm;height:6.003cm" />

Figura 6. A través de la webshell se envía una reverse shell, obteniendo una terminal interactiva en el servidor como www-data.

Ya dentro del sistema, se comprueba que el directorio personal del usuario connection es accesible, por lo que se obtiene directamente la flag de usuario.

<img src="assets/Pictures/10000001000001AC0000006C8E5F2803.png" style="width:11.323cm;height:2.858cm" />

Figura 7. Se comprueba que el directorio personal del usuario connection se puede leer y se obtiene la flag de usuario (local.txt).

## <span id="anchor-8"></span>2.3. Escalada de privilegios

Se buscan en el sistema binarios con el bit SUID activo, encontrando entre ellos gdb, el depurador de GNU. Al ejecutarse con permisos de root y no estar restringido, gdb permite ejecutar código arbitrario como root a través de su propio intérprete de Python. Lanzando gdb con una orden que fija el UID del proceso a 0 y después abre una shell, se obtiene directamente una terminal con privilegios de root.

<img src="assets/Pictures/100000010000037B00000127860459B8.png" style="width:16.999cm;height:5.629cm" />

Figura 8. fijando el UID efectivo en 0 y ejecucion de una shell con usuario root mediante gdb

Con la shell de root ya disponible, se lee la flag de root, confirmando el compromiso total de la máquina.

<img src="assets/Pictures/10000001000001390000005DAA329BD4.png" style="width:8.28cm;height:2.461cm" />

Figura 9. lectura de la flag de root (proof.txt).

# <span id="anchor-9"></span>3. Conclusiones

Esta práctica me ha permitido recorrer una auditoría completa sobre una máquina Linux sencilla pero ilustrativa: una mala configuración de un recurso SMB anónimo con permisos de escritura, que además coincidía con la raíz del servidor web, bastó para conseguir ejecución remota de código sin explotar ninguna vulnerabilidad compleja. Valoro haber entendido por qué un recurso compartido sin autenticación puede ser la puerta de entrada completa a un sistema.

El punto más fuerte ha sido relacionar dos hallazgos que por separado no eran graves (SMB anónimo y escritura en el recurso) y ver que ese recurso era accesible desde la web. La escalada también fue clara: al revisar los binarios SUID, gdb permite ejecutar cualquier instrucción como root a través de su intérprete de Python.

Lo que más me costó fue decidir qué probar primero al ver tres servicios abiertos (web, SSH y SMB); hasta que no conecté al recurso compartido no vi la relación con la carpeta html del servidor web. También tuve que revisar varias veces la sintaxis del comando de gdb para fijar el UID correctamente antes de lanzar la shell.

Como ampliación, se podría documentar cómo detectar estas configuraciones de forma preventiva (auditando los recursos SMB con smbmap o enum4linux-ng) y comparar la escalada mediante gdb con otras técnicas de abuso de binarios SUID.

# 

# <span id="anchor-10"></span>4. Webgrafía

Recursos consultados durante la resolución de la máquina para comprender y aplicar correctamente las distintas técnicas.

- GTFOBins. (2024). Gdb. GTFOBins. https://gtfobins.github.io/gtfobins/gdb/ (consultado el 13/12/2026).
- OWASP Foundation. (2023). Unrestricted File Upload. OWASP Foundation. https://owasp.org/www-community/vulnerabilities/Unrestricted_File_Upload (consultado el 13/12/2026).
- The Samba Team. (2024). smb.conf(5). Samba Documentation. https://www.samba.org/samba/docs/current/man-html/smb.conf.5.html (consultado el 13/12/2026).
- The Nmap Project. (2024). Nmap Reference Guide. Nmap.org. https://nmap.org/book/man.html (consultado el 13/12/2026).
- pentestmonkey. (2009). Reverse Shell Cheat Sheet. pentestmonkey.net. https://pentestmonkey.net/cheat-sheet/shells/reverse-shell-cheat-sheet (consultado el 13/12/2026).
