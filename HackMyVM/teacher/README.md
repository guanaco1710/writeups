---
title: teacher
platform: HackMyVM
os: Linux
difficulty: Easy
date: 2026-12-09
tags: [log poisoning, sudo, webshells, rce]
cves: []
---
Writeup: Teacher (HackMyVM)

Autor: Ivan Carmona Montoyo

# <span id="anchor"></span>Índice

# <span id="anchor-1"></span>1. Introducción

## <span id="anchor-2"></span>1.1. Objetivos

El objetivo de este trabajo es documentar el proceso completo de auditoría de seguridad realizado sobre la máquina vulnerable «Teacher», publicada en la plataforma de prácticas HackMyVM. Se busca poner en práctica las fases típicas de un test de intrusión (reconocimiento, enumeración, explotación y escalada de privilegios) y afianzar los conceptos trabajados en el módulo de Hacking ético: escaneo de redes y servicios, fuzzing web, identificación y explotación de vulnerabilidades de inyección, y técnicas de escalada de privilegios en sistemas Linux.

## <span id="anchor-3"></span>1.2. Alcance y límites

La práctica se ha realizado íntegramente en un entorno de laboratorio controlado y aislado (red interna 192.168.56.0/24, en VirtualBox), sobre una máquina virtual descargada de HackMyVM creada expresamente para este fin. El alcance se limita al host 192.168.56.9 (máquina «Teacher»); en ningún momento se ha accedido ni se ha intentado acceder a sistemas o redes ajenos a este laboratorio. Las técnicas y herramientas descritas se aplican exclusivamente con fines educativos y no deben utilizarse sobre sistemas sin autorización expresa.

## <span id="anchor-4"></span>1.3. Metodología y estructura

Se ha seguido una metodología de caja negra, habitual en este tipo de retos: primero se identifica la máquina y los servicios expuestos (reconocimiento), después se enumeran en profundidad los recursos del servicio web (enumeración), a continuación se busca y explota una vulnerabilidad que permita ejecutar comandos en el servidor (explotación), y por último se escala de un usuario sin privilegios hasta obtener acceso como root (escalada de privilegios). El documento se estructura siguiendo este mismo orden cronológico, acompañando cada paso con las capturas de pantalla correspondientes y una breve explicación de lo realizado.

# 

# <span id="anchor-5"></span>2. Desarrollo

## <span id="anchor-6"></span>2.1. Reconocimiento

Se parte de la dirección de la red y se lanza un escaner de ARP para localizar la máquina objetivo.

<img src="assets/Pictures/10000000000002E2000000DDBA41B511.png" title="fig:" style="width:16.999cm;height:5.091cm" alt="Figura 1: Escaneo de red 192.168.56.0/24 y la IP objetivo es 192.168.56.9" />

Una vez identificada la IP 192.168.56.9, se realiza un escaneo de puertos con nmap para conocer los servicios expuestos.

<img src="assets/Pictures/100000000000031100000185116AF62F.png" title="fig:" style="width:16.999cm;height:8.423cm" alt="Figura 2: Escaneo de puertos con nmap sobre 192.168.56.9" />

El resultado muestra dos puertos abiertos: el 22 con un servidor SSH y el 80 con un servidor web Apache. Se decide empezar por el servicio web.

## 

## <span id="anchor-7"></span>2.2. Enumeración web

La página principal solo muestra un mensaje dirigido a un alumno, pidiendo que asegure el servidor porque uno anterior ya fue hackeado.

<figure>
<img src="assets/Pictures/100000000000066B000000EBFF414823.png" style="width:16.999cm;height:2.431cm" alt="Figura 3: Página principal del servicio web" />
<figcaption>Página principal del servicio web</figcaption>
</figure>

Para descubrir contenido oculto se lanza gobuster en modo de enumeración de directorios, primero con un diccionario orientado a nombres de archivos PHP habituales.

<figure>
<img src="assets/Pictures/10000000000004EB00000199C6F24F0E.png" style="width:16.999cm;height:5.524cm" alt="Figura 4: Fuzzing de archivos con gobuster" />
<figcaption>Fuzzing de archivos con gobuster</figcaption>
</figure>

Se localizan dos archivos interesantes: log.php y access.php. Repitiendo el fuzzing con un diccionario más amplio de directorios se descubre además la ruta /manual, correspondiente a la documentación de Apache.

<figure>
<img src="assets/Pictures/1000000000000417000001A533EB1329.png" style="width:16.999cm;height:6.836cm" alt="Figura 5: Segunda pasada de gobuster con un diccionario de directorios, que muestra la carpeta /manual (documentación de Apache) y /server-status con codigo 403 forbbiden." />
<figcaption>Segunda pasada de gobuster con un diccionario de directorios, que muestra la carpeta /manual (documentación de Apache) y /server-status con codigo 403 forbbiden.</figcaption>
</figure>

<figure>
<img src="assets/Pictures/100000000000076E0000030B9F82FA3D.png" style="width:16.999cm;height:6.963cm" alt="Figura 6: Documentación de Apache HTTP Server accesible en /manual" />
<figcaption>Documentación de Apache HTTP Server accesible en /manual</figcaption>
</figure>

## <span id="anchor-8"></span>2.3. Fuzzing de parámetros y explotación

Puesto que access.php no devuelve contenido visible sin parámetros, se realiza fuzzing de nombres de parámetros sobre dicho recurso.

<figure>
<img src="assets/Pictures/10000000000005210000018B35FB7116.png" style="width:16.999cm;height:5.114cm" alt="Figura 7: Fuzzing de parámetros GET sobre access.php con gobuster. Se identifica el parámetro «id»" />
<figcaption>Fuzzing de parámetros GET sobre access.php con gobuster. Se identifica el parámetro «id»</figcaption>
</figure>

Se obtiene una respuesta distinta al usar el parámetro «id», por lo que se prueba manualmente access.php?id=test. La página sigue sin mostrar nada en el navegador, pero al revisar log.php se observa que el valor enviado se refleja en un registro de log.

<figure>
<img src="assets/Pictures/100000000000036100000107991F332C.png" style="width:16.999cm;height:5.167cm" alt="Figura 8: Petición a access.php?id=test." />
<figcaption>Petición a access.php?id=test.</figcaption>
</figure>

<figure>
<img src="assets/Pictures/100000000000032D000001013C3DA194.png" style="width:16.999cm;height:5.374cm" alt="Figura 9: Al consultar log.php se observa que el valor enviado al parámetro «id» queda reflejado en un registro" />
<figcaption>Al consultar log.php se observa que el valor enviado al parámetro «id» queda reflejado en un registro</figcaption>
</figure>

Esto indica que el contenido del parámetro «id» se está escribiendo tal cual en log.php, lo que abre la puerta a una inyección de código PHP si este archivo interpreta su contenido como código.

<figure>
<img src="assets/Pictures/100000000000037E000000F607F421C3.png" style="width:16.999cm;height:4.679cm" alt="Figura 10: Se envía código PHP a través del parámetro «id» (&lt;?php system(&#39;id&#39;) ?&gt;) " />
<figcaption>Se envía código PHP a través del parámetro «id» (&lt;?php system('id') ?&gt;) </figcaption>
</figure>

<figure>
<img src="assets/Pictures/100000000000035D000000DFBE29A800.png" style="width:16.999cm;height:4.403cm" alt="Figura 11: Al visitar log.php el código inyectado se ejecuta en el servidor, devolviendo la salida del comando «id» " />
<figcaption>Al visitar log.php el código inyectado se ejecuta en el servidor, devolviendo la salida del comando «id» </figcaption>
</figure>

Efectivamente, al visitar log.php el código PHP inyectado se ejecuta en el servidor, confirmando una vulnerabilidad de inyección de código a través de un archivo de log mal configurado. A partir de aquí se adapta la inyección para poder ejecutar cualquier comando recibido por parámetro, obteniendo así una shell funcional.

<img src="assets/Pictures/100000000000036F000000BD6FFB75FE.png" title="fig:" style="width:16.999cm;height:3.656cm" alt="Figura 12: se hace un parametro en php para aceptar comandos por el parametro “cmd”(&lt;?php system($_GET[&#39;cmd&#39;]); ?&gt;), consiguiendo así una webshell." />

<figure>
<img src="assets/Pictures/1000000000000484000000B17BE45EB5.png" style="width:16.999cm;height:2.603cm" alt="Figura 13: Prueba de la webshell ejecutando un comando a través del parametro “cmd”, confirmando la ejecución remota de comandos." />
<figcaption>Prueba de la webshell ejecutando un comando a través del parametro “cmd”, confirmando la ejecución remota de comandos.</figcaption>
</figure>

Con la webshell operativa se envía una reverse shell codificada en base64 (para evitar problemas con caracteres especiales en la URL), consiguiendo así una terminal interactiva en el servidor con el usuario del servicio web, www-data.

<figure>
<img src="assets/Pictures/1000000000000535000001E4D162E868.png" style="width:16.999cm;height:6.173cm" alt="Figura 14: Envío de una reverse shell codificada en base64" />
<figcaption>Envío de una reverse shell codificada en base64</figcaption>
</figure>

## 

## <span id="anchor-9"></span>2.4. Acceso como usuario

Explorando el sistema de archivos en busca de información sensible, se encuentra un documento PDF con apuntes escaneados de un alumno. En una de las páginas aparece una contraseña, pero está tachada.

<figure>
<img src="assets/Pictures/10000000000003D900000344A1A780FF.png" style="width:16.999cm;height:14.429cm" alt="Figura 15: Entre los archivos del servidor hay un PDF con apuntes de un alumno en el que aparece una contraseña, pero tachada." />
<figcaption>Entre los archivos del servidor hay un PDF con apuntes de un alumno en el que aparece una contraseña, pero tachada.</figcaption>
</figure>

En la página anterior del cuaderno la misma contraseña vuelve a estar escrita, aunque del revés. Al voltear la imagen horizontalmente se puede leer con claridad.

<figure>
<img src="assets/Pictures/10000000000003A9000000EE2F2ED11F.png" style="width:16.999cm;height:4.319cm" alt="Figura 16: En la página anterior del cuaderno está la contraseña vuelve a aparecer escrita pero al revés" />
<figcaption>En la página anterior del cuaderno está la contraseña vuelve a aparecer escrita pero al revés</figcaption>
</figure>

<figure>
<img src="assets/Pictures/10000000000002EC000000E7C3ECF762.png" style="width:16.999cm;height:5.248cm" alt="Figura 17: Al voltear la imagen horizontalmente, el texto se lee la contraseña que es «ThankYouTeachers»." />
<figcaption>Al voltear la imagen horizontalmente, el texto se lee la contraseña que es «ThankYouTeachers».</figcaption>
</figure>

En el servidor existe un usuario del sistema llamado mrteacher, por lo que se prueba la contraseña recuperada para autenticarse por SSH con dicho usuario, resultando válida.

<figure>
<img src="assets/Pictures/100000000000021E000000492AAAED83.png" style="width:14.339cm;height:1.93cm" alt="Figura 18: Dentro del servidor se comprueba la existencia de un usuario del sistema llamado mrteacher." />
<figcaption>Dentro del servidor se comprueba la existencia de un usuario del sistema llamado mrteacher.</figcaption>
</figure>

<figure>
<img src="assets/Pictures/100000000000029E000001B29EB088CB.png" style="width:16.999cm;height:11.013cm" alt="Figura 19: Conexión por SSH con el usuario mrteacher y la contraseña obtenida del cuaderno, que resulta ser correcta." />
<figcaption>Conexión por SSH con el usuario mrteacher y la contraseña obtenida del cuaderno, que resulta ser correcta.</figcaption>
</figure>

Ya dentro del sistema como mrteacher se obtiene la flag de usuario.

<figure>
<img src="assets/Pictures/100000000000020F00000119BA9CDAFD.png" style="width:13.944cm;height:7.436cm" alt="Figura 20: Lectura de la flag de usuario" />
<figcaption>Lectura de la flag de usuario</figcaption>
</figure>

## 

## <span id="anchor-10"></span>2.5. Escalada de privilegios

Se comprueban los permisos de sudo del usuario mrteacher, que puede ejecutar sin contraseña dos binarios como root: /bin/gedit (un editor de texto gráfico) y /bin/xauth (herramienta de gestión de cookies de autenticación para la redirección gráfica X11).

<figure>
<img src="assets/Pictures/10000000000003620000008D51C5C87F.png" style="width:16.999cm;height:2.768cm" alt="Figura 21: Comprobación de privilegios con sudo -l. El usuario mrteacher puede ejecutar /bin/gedit y /bin/xauth como root sin contraseña." />
<figcaption>Comprobación de privilegios con sudo -l. El usuario mrteacher puede ejecutar /bin/gedit y /bin/xauth como root sin contraseña.</figcaption>
</figure>

Esta combinación resulta especialmente interesante porque gedit es una aplicación gráfica: si se consigue mostrarla en la pantalla del atacante mediante reenvío X11, se podría abrir como root un selector de archivos y navegar libremente por el sistema. Se comprueba primero que el servidor SSH tiene habilitado el reenvío gráfico.

<figure>
<img src="assets/Pictures/10000000000002150000004DE5A001F7.png" style="width:14.101cm;height:2.036cm" alt="Figura 22: En la configuración del servicio SSH que el reenvío gráfico está habilitado." />
<figcaption>En la configuración del servicio SSH que el reenvío gráfico está habilitado.</figcaption>
</figure>

Se abre una nueva sesión SSH indicando la opción -Y, que habilita el reenvío X11 hacia el equipo del atacante.

<figure>
<img src="assets/Pictures/10000000000002830000010073CC55E2.png" style="width:16.999cm;height:6.769cm" alt="Figura 23: Nueva conexión SSH con la opción -Y para habilitar el reenvío gráfico (X11)" />
<figcaption>Nueva conexión SSH con la opción -Y para habilitar el reenvío gráfico (X11)</figcaption>
</figure>

Para que una aplicación lanzada como root pueda dibujarse en la pantalla del atacante, es necesario que root disponga de la cookie xauth correspondiente a la variable de entorno \$DISPLAY. Gracias al permiso de sudo sobre /bin/xauth, se puede añadir la cookie a la sesión de root.

<figure>
<img src="assets/Pictures/1000000000000211000000479A118C63.png" style="width:13.995cm;height:1.879cm" alt="Figura 24: Se añade al usuario root la cookie de autenticación xauth asociada a la variable $DISPLAY, de forma que pueda abrir aplicaciones gráficas en la pantalla del atacante." />
<figcaption>Se añade al usuario root la cookie de autenticación xauth asociada a la variable $DISPLAY, de forma que pueda abrir aplicaciones gráficas en la pantalla del atacante.</figcaption>
</figure>

Con la cookie añadida, se ejecuta sudo gedit, que se abre correctamente en el entorno gráfico local gracias al reenvío X11. Desde el cuadro de diálogo «Abrir archivo» de gedit es posible navegar por cualquier directorio del sistema con los privilegios de root, donde se encuentran la clave privada SSH y la flag de root.

<figure>
<img src="assets/Pictures/10000000000004B00000016A9649D27D.png" style="width:16.999cm;height:5.128cm" alt="Figura 25: Con gedit ejecutado como root , se puede acceder al selector de archivos y se navega por al directorio /root, pudiendo leer cualquier archivo de la maquina." />
<figcaption>Con gedit ejecutado como root , se puede acceder al selector de archivos y se navega por al directorio /root, pudiendo leer cualquier archivo de la maquina.</figcaption>
</figure>

No hay ningun archivo de authorized_keys asi que la clave privada es completamente inútil. He decidido generar un par de claves ssh, crear el archivo authorized_keys en root con gedit y añadir la clave pública.

<figure>
<img src="assets/Pictures/100000000000042F00000205CC6A13D3.png" style="width:16.999cm;height:8.206cm" alt="Figura 26: Generación de un nuevo par de claves SSH con ssh-keygen" />
<figcaption>Generación de un nuevo par de claves SSH con ssh-keygen</figcaption>
</figure>

Tras guardar la clave pública en authorized_keys, es posible conectarse por SSH directamente como root utilizando la clave privada.

<figure>
<img src="assets/Pictures/100000000000037F0000014BABDBB68E.png" style="width:16.999cm;height:6.287cm" alt="Figura 27: Tras añadir la clave pública al archivo authorized_keys de root (editado a través de gedit), se obtiene acceso SSH directo como root." />
<figcaption>Tras añadir la clave pública al archivo authorized_keys de root (editado a través de gedit), se obtiene acceso SSH directo como root.</figcaption>
</figure>

Finalmente, se leed la flag de root.

<figure>
<img src="assets/Pictures/10000000000000EE000000505FD5C990.png" style="width:6.298cm;height:2.117cm" alt="Figura 28: Lectura de la flag de root" />
<figcaption>Lectura de la flag de root</figcaption>
</figure>

# <span id="anchor-11"></span>3. Conclusiones

Esta práctica me ha permitido recorrer una auditoría completa sobre una máquina Linux: desde el escaneo de red hasta la explotación de una vulnerabilidad web y una escalada de privilegios poco habitual, basada en un mal uso de sudo junto con el reenvío gráfico X11. Valoro sobre todo haber entendido por qué funcionaba cada técnica, en especial el log poisoning en access.php/log.php y el abuso de sudo sobre gedit y xauth.

El punto más fuerte ha sido la explotación web: identificar que el parámetro reflejado en el log podía interpretarse como código PHP y aprovecharlo para construir una webshell. La escalada de privilegios también me enseño muchas cosas , al combinar conceptos poco habituales juntos.

Lo que más me costó fue detectar la pista de la contraseña oculta en el PDF, tachada y escrita en espejo en la hoja anterior; hasta que no volteé la imagen no pude avanzar. También tuve que reconducir el acceso a root, pues la clave privada del sistema no era utilizable, así que generé mi propio par de claves y la añadí a authorized_keys con el mismo gedit.

Como ampliación, se podría automatizar la enumeración y la explotación con un script, o documentar una vía de escalada alternativa aprovechando solo el permiso sobre /bin/gedit, lo que permitiría comparar distintas técnicas de abuso de sudo sobre aplicaciones gráficas.

# <span id="anchor-12"></span>4. Webgrafía

Recursos consultados durante la resolución de la máquina para comprender y aplicar correctamente las distintas técnicas.

- OWASP Foundation. (2021). Log Injection. OWASP Foundation. https://owasp.org/www-community/attacks/Log_Injection (consultado el 09/12/2026).

- HackTricks. (2024). PHP - RCE abusing object instantiation. HackTricks. https://book.hacktricks.xyz/pentesting-web/php-tricks-esp (consultado el 09/12/2026).

- GTFOBins. (2024). Gedit. GTFOBins. https://gtfobins.github.io/gtfobins/gedit/ (consultado el 09/12/2026).

- GTFOBins. (2024). Xauth. GTFOBins. https://gtfobins.github.io/gtfobins/xauth/ (consultado el 09/12/2026).

- OJ Reeves y Christian Mehlmauer. (2024). gobuster. GitHub. https://github.com/OJ/gobuster (consultado el 09/12/2026).

- <span id="anchor-13"></span>The Nmap Project. (2024). Nmap Reference Guide. Nmap.org. https://nmap.org/book/man.html (consultado el 09/12/2026).

- 0dayCTF. (s. f.). Online - Reverse Shell Generator. Revshells.com.

  https://revshells.com/ (consultado el 09/12/2026).
