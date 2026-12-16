---
# Plantilla para una máquina YA RETIRADA (o de otra plataforma): se copia como meta.md,
# junto al .odt, y scriptpandoc.sh la antepone al README.md. Todo esto será público.
title: TwoMillion   # en HackTheBox debe coincidir con el nombre en HTB
platform: HackTheBox               # HackTheBox | HackMyVM | TryHackMe | VulnHub ...  (HackTheBox activa la consulta a la API)
os: Linux                        # Linux | Windows | ...
difficulty: Easy                 # Easy | Medium | Hard | Insane
date: 2026-12-16                 # fecha del write-up (AAAA-MM-DD)
tags: [nmap, api-enumeration, burp-suite, javascript-deobfuscation, broken-function-level-authorization, os-command-injection, reverse-shell, credential-reuse, overlayfs, looney-tunables, privilege-escalation]
cves: [CVE-2023-0386, CVE-2023-4911]
---
Writeup: 2million (HackTheBox)

Informe de la práctica de intrusión y escalada de privilegios

Autor: Ivan Carmona Montoyo

# <span id="anchor"></span>Índice

# <span id="anchor-1"></span>1. Introducción

## <span id="anchor-2"></span>1.1. Objetivos

El objetivo de este trabajo es documentar el proceso completo de auditoría de seguridad realizado sobre la máquina vulnerable «2million», publicada en la plataforma de prácticas HackTheBox. Se busca poner en práctica las fases típicas de un test de intrusión (reconocimiento, enumeración, explotación y escalada de privilegios) y afianzar los conceptos trabajados en el módulo de Hacking ético: ingeniería inversa de un flujo de registro protegido, análisis y abuso de una API REST, explotación de un fallo de autorización a nivel de función (elevación a administrador), inyección de comandos del sistema operativo y escalada de privilegios aprovechando vulnerabilidades conocidas del kernel y de glibc.

## <span id="anchor-3"></span>1.2. Alcance y límites

La práctica se ha realizado íntegramente en un entorno de laboratorio controlado (red de prácticas de HackTheBox), sobre una máquina virtual creada expresamente para este fin. El alcance se limita al host 10.129.229.66 (máquina «2million»); en ningún momento se ha accedido ni se ha intentado acceder a sistemas o redes ajenos a este laboratorio. Las técnicas y herramientas descritas se aplican exclusivamente con fines educativos y no deben utilizarse sobre sistemas sin autorización expresa.

## <span id="anchor-4"></span>1.3. Metodología y estructura

Se ha seguido una metodología de caja negra: primero se identifica la máquina y los servicios expuestos (reconocimiento), después se analiza en profundidad la aplicación web y su API con ayuda de Burp Suite (enumeración), a continuación se encadenan varios fallos de la aplicación para conseguir ejecución remota de comandos (explotación) y, por último, se escala de un usuario del sistema hasta obtener acceso como root (escalada de privilegios). El documento se estructura siguiendo este mismo orden cronológico, acompañando cada paso con las capturas correspondientes.

# 

# <span id="anchor-5"></span>2. Desarrollo

## <span id="anchor-6"></span>2.1. Reconocimiento

Se lanza un escaneo de puertos con nmap para identificar los servicios expuestos por la máquina objetivo.

<img src="assets/Pictures/100000000000032F000001764DBED2F0.png" style="width:16.999cm;height:7.801cm" />

Figura 1. Escaneo de puertos y servicios con nmap sobre 10.129.229.66. Se detectan los puertos 22 (SSH, OpenSSH 8.9p1) y 80 (HTTP, nginx), con una redirección al dominio 2million.htb.

Se detecta un servicio web por el puerto 80, que redirige al dominio 2million.htb, y un servicio SSH por el puerto 22. Se añade el dominio al archivo /etc/hosts para poder resolverlo.

<img src="assets/Pictures/1000000000000207000000D51B245AC8.png" style="width:13.733cm;height:5.636cm" />

Figura 2. Se añade el dominio 2million.htb al archivo /etc/hosts para poder resolverlo localmente.

La página web resulta ser una plataforma con un aspecto muy similar al propio HackTheBox.

<img src="assets/Pictures/100000000000077F00000257BDE17D48.png" style="width:16.999cm;height:5.307cm" />

Figura 3. La página web muestra una plataforma con un aspecto muy similar al propio HackTheBox.

## <span id="anchor-7"></span>2.2. Bypass del código de invitación

Al intentar registrarse, la propia aplicación anima a «hackear» el sistema de invitaciones para conseguir un código válido.

<img src="assets/Pictures/10000000000001DD0000012B1ECEFB03.png" style="width:12.621cm;height:7.912cm" />

Figura 4. Al intentar registrarse, la propia aplicación invita a «hackear» el sistema de invitaciones para conseguir un código de registro.

Revisando la pestaña de red del navegador se localiza un archivo JavaScript correspondiente a la API de invitación, cuyo código resulta poco legible en un primer vistazo.

<img src="assets/Pictures/100000000000077F000000BAED86050E.png" style="width:16.999cm;height:1.646cm" />

Figura 5. En la pestaña de red del navegador se localiza un archivo .js correspondiente a la API de invitación.

Tras reformatear el código para hacerlo más legible, se identifican dos funciones: verifyInviteCode(), que verifica un código, y makeInviteCode(), que solicita uno nuevo. Al invocar esta última, el servidor responde con un texto cifrado en ROT13.

<img src="assets/Pictures/10000000000003E5000000CF7664C113.png" style="width:16.999cm;height:3.53cm" />

Figura 6. Tras reformatear el código para hacerlo legible, se identifican dos funciones: verifyInviteCode() y makeInviteCode(). Al invocar esta última, el servidor devuelve un texto cifrado en ROT13 con instrucciones.

El texto descifrado indica que hay que realizar una petición POST al endpoint /api/v1/invite/generate para obtener un código de invitación, que llega codificado en base64.

<img src="assets/Pictures/10000000000001F7000000AC9DDB950B.png" style="width:13.309cm;height:4.552cm" />

Figura 7. El texto descifrado indica que hay que hacer una petición POST a /api/v1/invite/generate para obtener un código de invitación, que llega codificado en base64.

El código se decodifica desde la terminal con base64 -d, obteniendo así un código de invitación válido.

<img src="assets/Pictures/10000000000001D400000076843688A1.png" style="width:12.383cm;height:3.123cm" />

Figura 8. El código de invitación se decodifica desde la terminal con base64 -d, obteniendo así un código válido para canjear en el registro.

Con ese código se completa el registro (usuario, correo electrónico, contraseña, etc.) y, tras iniciar sesión, se accede a una plataforma que simula el panel de usuario de HackTheBox.

<img src="assets/Pictures/100000000000077F00000345CBA5F788.png" style="width:16.999cm;height:7.414cm" />

Figura 9. Tras registrarse con el código obtenido e iniciar sesión, se accede a una plataforma que simula el propio panel de HackTheBox.

## <span id="anchor-8"></span>2.3. Enumeración y explotación de la API

Entre los recursos de la aplicación aparece un archivo htb-backend.js; tras desofuscarlo no se obtiene información adicional de utilidad.

<img src="assets/Pictures/100000000000065D000000B7A34655ED.png" style="width:16.999cm;height:1.909cm" />

Figura 10. Entre los recursos de la aplicación se encuentra un archivo htb-backend.js; tras desofuscarlo no se obtiene información adicional de utilidad.

Se observa que la opción para descargar el archivo de configuración VPN apunta a una ruta de la API. Esa petición se envía a Burp Suite (Repeater) para poder analizar la API con más profundidad.

<img src="assets/Pictures/1000000000000314000002FFD08E98A6.png" style="width:16.999cm;height:16.548cm" />

Figura 11. La opción de descarga del fichero VPN apunta a una ruta de la API. La petición se envía a Burp Suite (Repeater) para analizar la API con más profundidad.

Una petición al endpoint raíz /api/v1 devuelve un mapa completo de todas las rutas disponibles, tanto de usuario como de administración.

<img src="assets/Pictures/10000000000004DA0000024FE507C0B8.png" style="width:16.999cm;height:8.088cm" />

Figura 12. Una petición a /api/v1 devuelve un mapa completo de los endpoints disponibles de la API, incluyendo rutas de usuario y de administración.

Al consultar el endpoint /api/v1/admin/auth se confirma que el usuario actual no tiene privilegios de administrador.

<img src="assets/Pictures/10000000000004500000014E33F61E3E.png" style="width:16.999cm;height:5.143cm" />

Figura 13. El endpoint /api/v1/admin/auth confirma que el usuario autenticado no tiene privilegios de administrador.

Sin embargo, probando el endpoint /api/v1/admin/settings/update se comprueba que permite modificar el campo is_admin de un usuario sin ninguna comprobación adicional de permisos: se trata de un fallo de autorización a nivel de función. Se cambia ese valor a 1 (true).

<img src="assets/Pictures/100000000000046A000001AA5E06AEA3.png" style="width:16.999cm;height:6.407cm" />

Figura 14. Probando el endpoint /api/v1/admin/settings/update se comprueba que permite actualizar el campo is_admin de un usuario; se cambia su valor a 1 (true).

Se repite la consulta al endpoint de autenticación de administrador, confirmando que el usuario ya cuenta con privilegios de admin.

<img src="assets/Pictures/10000000000003F70000012C843CE5FD.png" style="width:16.999cm;height:5.024cm" />

Figura 15. Se consulta de nuevo el endpoint de autenticación de administrador, confirmando que ahora el usuario sí tiene privilegios de admin.

Con esos privilegios queda desbloqueado el endpoint para generar un archivo de configuración VPN de un usuario específico.

<img src="assets/Pictures/10000000000004DB000001BFC27BF89F.png" style="width:16.999cm;height:6.113cm" />

Figura 16. Con privilegios de administrador queda desbloqueado el endpoint para generar un archivo de configuración VPN para un usuario específico.

Probando a inyectar comandos en el campo de usuario de esa petición, se comprueba que intercalando los caracteres «;» y «#» entre dos valores es posible inyectar y ejecutar comandos del sistema con éxito, consiguiendo así ejecución remota de comandos.

<img src="assets/Pictures/10000000000004EC0000016A8BA353C9.png" style="width:16.999cm;height:4.883cm" />

Figura 17. Al probar a inyectar comandos en el campo de usuario de esa petición, se comprueba que intercalando «;» y «#» entre dos caracteres cualesquiera es posible inyectar y ejecutar comandos del sistema con éxito.

Aprovechando esta inyección se lanza una reverse shell para poder investigar el sistema con más profundidad desde una terminal interactiva.

<img src="assets/Pictures/10000000000003760000032494BB840A.png" style="width:16.999cm;height:15.424cm" />

Figura 18. Aprovechando la inyección de comandos se lanza una reverse shell para investigar el sistema con más profundidad.

## <span id="anchor-9"></span>2.4. Acceso como usuario

Tras tratar la tty para disponer de una shell interactiva completa, se listan los recursos de la aplicación web y se localiza un archivo .env.

<img src="assets/Pictures/10000001000001DE0000012EDE275BC1.png" style="width:12.648cm;height:7.989cm" />

Figura 19. Tras tratar la tty para disponer de una shell interactiva, se listan los recursos de la aplicación web y se localiza un archivo .env.

Al leer el archivo .env se encuentran unas credenciales de acceso a la base de datos.

<img src="assets/Pictures/10000001000001310000006DFD8CCA2C.png" style="width:8.071cm;height:2.885cm" />

Figura 20. El archivo .env contiene unas credenciales de acceso a la base de datos.

Esas credenciales coinciden con las del usuario del sistema admin.

<img src="assets/Pictures/10000001000001270000003DBE1261F3.png" style="width:7.804cm;height:1.615cm" />

Figura 21. Esas credenciales coinciden con las del usuario del sistema «admin».

Se prueba a autenticarse como ese usuario del sistema con las credenciales encontradas y el cambio de usuario se realiza correctamente.

<img src="assets/Pictures/10000001000002580000007AB8EB99E5.png" style="width:15.876cm;height:3.229cm" />

Figura 22. Se prueba a autenticarse como el usuario admin con esas credenciales y el cambio de usuario se realiza correctamente.

Ya como el usuario admin se obtiene la flag de usuario.

<img src="assets/Pictures/1000000100000258000000E509F7594E.png" style="width:15.876cm;height:6.06cm" />

Figura 23. Ya como el usuario admin se obtiene la flag de usuario.

## <span id="anchor-10"></span>2.5. Escalada de privilegios

Se revisan sin éxito los binarios con el bit SUID activo, los permisos de sudo (sudo -l) y las capabilities del sistema. Entre los correos del usuario se encuentra uno dirigido al administrador que avisa de una nueva vulnerabilidad de kernel y recomienda actualizarlo. Al comprobar la versión exacta con uname -a se confirma que el sistema es vulnerable a la CVE-2023-0386, una vulnerabilidad de OverlayFS que permite escalar privilegios.

<img src="assets/Pictures/10000001000003A10000003E4882ED86.png" style="width:16.999cm;height:1.133cm" />

Figura 24. Tras revisar sin éxito los permisos SUID, sudo -l y las capabilities del sistema, se encuentra un correo dirigido al administrador que avisa de una nueva vulnerabilidad de kernel. Al comprobar la versión con uname -a se confirma que el sistema es vulnerable a la CVE-2023-0386.

Se opta por usar el exploit público del repositorio xkaneiki/CVE-2023-0386 para esta escalada de privilegios. El exploit se transfiere a la máquina víctima mediante un servidor HTTP temporal.

<img src="assets/Pictures/1000000000000294000000E11C4EFB2E.png" style="width:16.999cm;height:5.793cm" />

Figura 25. Se transfiere a la máquina víctima el exploit público de la CVE-2023-0386 mediante un servidor HTTP temporal.

Siguiendo las instrucciones del propio exploit, se ejecuta en una terminal ./fuse ./ovlcap/lower ./gc y en otra ./exp.

<img src="assets/Pictures/10000001000002990000018671D105C7.png" style="width:16.999cm;height:9.97cm" />

Figura 26. Siguiendo las instrucciones del exploit se ejecuta ./fuse ./ovlcap/lower ./gc en una terminal y ./exp en otra.

El exploit se completa correctamente, obteniendo una shell con privilegios de root.

<img src="assets/Pictures/10000001000001C4000000469E460245.png" style="width:11.958cm;height:1.853cm" />

Figura 27. El exploit se completa correctamente y se obtiene una shell con privilegios de root.

Con la shell de root ya se puede leer la flag final del sistema, root.txt.

<img src="assets/Pictures/100000010000024000000130002461C1.png" style="width:15.241cm;height:8.042cm" />

Figura 28. Con la shell de root ya se puede leer la flag final del sistema, root.txt.

Como vía de escalada alternativa (opción B), se comprueba que la versión de glibc instalada (2.35) es vulnerable a la CVE-2023-4911, conocida como Looney Tunables, que también permite escalar privilegios a nivel local.

<img src="assets/Pictures/100000010000028500000085081D2346.png" style="width:16.999cm;height:3.506cm" />

Figura 29. Como vía de escalada alternativa (opción B), se comprueba que la versión de glibc instalada (2.35) es vulnerable a la CVE-2023-4911 (Looney Tunables).

Para esta vía se usa el exploit público del repositorio hadrian3689/looney-tunables-CVE-2023-4911, transferido igualmente a la máquina vulnerable.

<img src="assets/Pictures/100000010000027F000000D8FF602E2F.png" style="width:16.908cm;height:5.716cm" />

Figura 30. Se transfiere a la máquina vulnerable el exploit público de la CVE-2023-4911.

Tras un tiempo de ejecución, el exploit se completa y se consigue igualmente la escalada de privilegios a root por esta segunda vía. En general se recomienda la primera opción (CVE-2023-0386), ya que es más rápida: la segunda vía puede tardar hasta unos 20 minutos en completarse.

<img src="assets/Pictures/100000010000018E000000437477F17C.png" style="width:10.529cm;height:1.773cm" />

Figura 31. Tras un tiempo de ejecución, el exploit se completa y se consigue igualmente la escalada de privilegios a root por esta segunda vía.

# 

# <span id="anchor-11"></span>3. Conclusiones

Esta práctica me ha permitido recorrer una auditoría muy completa sobre una máquina de HackTheBox, con una cadena de explotación larga y variada: ingeniería inversa de un flujo de registro para conseguir un código de invitación, abuso de una API mal protegida que permitía elevarse a administrador sin comprobar permisos, inyección de comandos del sistema y, por último, escalada de privilegios explotando vulnerabilidades conocidas del kernel y de glibc.

El punto más fuerte ha sido la explotación de la API: detectar que el endpoint de actualización de usuario permitía cambiar is_admin sin validar quién hacía la petición, y aprovechar después el generador de VPN para inyectar comandos. También fue interesante comprobar dos vías de escalada distintas (CVE-2023-0386 y CVE-2023-4911) y comparar su fiabilidad y tiempo de ejecución.

Lo que más me costó fue entender el sistema de invitaciones, que combinaba código ofuscado, ROT13 y base64 antes de llegar al código real; sin revisar la API paso a paso con Burp Suite habría pasado por alto el endpoint vulnerable de administración.

Como ampliación, se podría automatizar el flujo de obtención del código de invitación con un script y documentar con más detalle el funcionamiento interno de las dos vulnerabilidades de escalada utilizadas.

# <span id="anchor-12"></span>4. Webgrafía

Recursos consultados durante la resolución de la máquina para comprender y aplicar correctamente las distintas técnicas.

- OWASP Foundation. (2023). API5:2023 Broken Function Level Authorization. OWASP API Security Top 10. https://owasp.org/API-Security/editions/2023/en/0xa5-broken-function-level-authorization/ (consultado el 15/12/2026).
- NIST. (2023). CVE-2023-0386 Detail. National Vulnerability Database. https://nvd.nist.gov/vuln/detail/CVE-2023-0386 (consultado el 15/12/2026).
- xkaneiki. (2023). CVE-2023-0386. GitHub. https://github.com/xkaneiki/CVE-2023-0386 (consultado el 15/12/2026).
- NIST. (2023). CVE-2023-4911 Detail. National Vulnerability Database. https://nvd.nist.gov/vuln/detail/CVE-2023-4911 (consultado el 15/12/2026).
- hadrian3689. (2023). looney-tunables-CVE-2023-4911. GitHub. https://github.com/hadrian3689/looney-tunables-CVE-2023-4911 (consultado el 15/12/2026).
