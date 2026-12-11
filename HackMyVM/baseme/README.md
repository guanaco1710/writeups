---
title: NombreExactoDeLaMaquina
platform: HackMyVM
os: Linux
difficulty: Easy
date: 2026-12-03
tags: [fuzzing, base64, fuga de credenciales, lectura de archvios protegidos]
cves: []
---
<span id="anchor"></span>Writeup HackMyVM: BaseMe

Explotación de una máquina Linux mediante codificación Base64 (dificultad fácil)

Autor: Ivan Carmona Montoyo

# <span id="anchor-1"></span>Índice

# <span id="anchor-2"></span>1. Introducción

## <span id="anchor-3"></span>1.1. Objetivos

El objetivo de este trabajo es documentar de forma completa el proceso de ataque y explotación de la máquina vulnerable "BaseMe", disponible en la plataforma HackMyVM, aplicando una metodología ordenada de hacking ético. De forma más concreta se busca: practicar las fases de reconocimiento y enumeración de servicios de red; identificar y aprovechar pistas ocultas en contenido codificado en Base64 para descubrir rutas y credenciales; aplicar técnicas de fuerza bruta y cracking de contraseñas sobre una clave SSH protegida; obtener acceso inicial al sistema (foothold) y, finalmente, escalar privilegios hasta el usuario root, demostrando la captura de las dos flags (user.txt y root.txt).

## <span id="anchor-4"></span>1.2. Alcance y límites

El alcance de esta práctica se limita exclusivamente a la máquina virtual "BaseMe", desplegada en un entorno de laboratorio aislado (red local / VPN de HackMyVM), sin interacción con ningún otro sistema ni con infraestructura de producción real. Todas las pruebas se han realizado con fines exclusivamente educativos, dentro del marco autorizado por la propia plataforma. Como límite principal cabe señalar que se ha trabajado en condiciones de caja negra (sin acceso previo al código fuente de la aplicación web ni a documentación interna de la máquina), por lo que todo el análisis se apoya únicamente en la información observable desde la red y en el comportamiento del propio sistema.

## <span id="anchor-5"></span>1.3. Metodología y estructura

La metodología seguida reproduce el ciclo habitual de un test de intrusión: reconocimiento, enumeración, explotación (obtención de acceso inicial), escalada de privilegios y post-explotación. En el apartado de desarrollo cada fase se documenta siguiendo siempre el mismo esquema: el comando o la acción ejecutada, el resultado relevante obtenido y la interpretación o decisión tomada a partir de ese resultado, de modo que se pueda seguir el razonamiento completo que lleva de un puerto abierto hasta la obtención de la flag de root.

# 

# <span id="anchor-6"></span>2. Desarrollo

## <span id="anchor-7"></span>2.1. Reconocimiento y escaneo de puertos

Lo primero que haremos sera averiguar la IP de la máquina víctima con arp-scan o nmap<span id="anchor-8"></span>, en mi caso estoy usando ambas maquinas en la red solo aniftrión de virtualbox

(192.168.56.0/24)

sudo nmap -sn 192.168.56.0

sudo arp-scan –interface=eth1 192.168.56.0/24

<figure>
<img src="assets/Pictures/10000000000002EA00000111BC8A249F.png" style="width:16.002cm;height:5.854cm" alt="Figura 1: salida del comando arp-scan descubriendo el host 192.168.56.102" />
<figcaption>salida del comando arp-scan descubriendo el host 192.168.56.102</figcaption>
</figure>

<figure>
<img src="assets/Pictures/100000000000024D000000F8B896030F.png" style="width:15.584cm;height:6.562cm" alt="Figura 2: salida del comando nmap para descubrir hosts confirmando el host 192.168.56.102" />
<figcaption>salida del comando nmap para descubrir hosts confirmando el host 192.168.56.102</figcaption>
</figure>

Teniendo en cuenta que la ip 192.168.56.101 es nuestra maquina kali, la 192.168.56.100 es el servidor dhcp y la ip 192.168.56.1 es la puerta de salida. Podemos saber que la ip 192.168.56.102 es nuestra maquina víctima.

Como segundo paso se lanza un escaneo completo de puertos con detección de versión sobre la IP asignada a la máquina objetivo:

nmap -sS -sC -sV -T4 -p- --open 192.168.56.102

<figure>
<img src="assets/Pictures/10000000000002380000014B175512D6.png" style="width:15.028cm;height:8.758cm" alt="Figura 3: salida del comando de escaneo de puertos a la maquina víctima" />
<figcaption>salida del comando de escaneo de puertos a la maquina víctima</figcaption>
</figure>

El resultado muestra únicamente dos puertos abiertos: el 22/tcp con el servicio SSH (OpenSSH 7.9p1 sobre Debian) y el 80/tcp con un servidor web nginx 1.14.2. El sistema operativo corresponde a Linux (Debian 10). Con esta información se descartan otros vectores y se concentra el análisis en el servicio web, ya que el acceso por SSH requeriría credenciales que todavía no se poseen.

## <span id="anchor-9"></span>2.2. Enumeración web y pista en Base64

Al entrar a la pagina podemos ver un texto en base64. Que dice lo siguiente:\
“QuxMLCBhYnNvbHV0ZWx5IEFMTCB0aGF0IHlvdSBuZWVkIGlzIGluIEJBU0U2NC4KSW5jbHVkaW5nIHRoZSBwYXNzd29yZCB0aGF0IHlvdSBuZWVkIDopClJlbWVtYmVyLCBCQVNFNjQgaGFzIHRoZSBhbnN3ZXIgdG8gYWxsIHlvdXIgcXVlc3Rpb25zLgotbHVjYXMK” Al decodificarlo dice lo siguiente “ALL, absolutely ALL that you need is in BASE64.

Including the password that you need :)

Remember, BASE64 has the answer to all your questions.

-lucas”\
Que basicamente nos dice que todo lo que necesitamos en esta máquina esta codificado en base64 y que está firmado por un usuario llamado lucas.

Al solicitar la página principal con curl, en lugar de una página HTML podemos ver un texto oculto en la página principal:

curl http://192.168.56.102/

<figure>
<img src="assets/Pictures/1000000000000127000000F405A625D2.png" style="width:7.805cm;height:6.456cm" alt="Figura 4: solicitud de la página principal al servidor con curl" />
<figcaption>solicitud de la página principal al servidor con curl</figcaption>
</figure>

En esta imagen podremos probar a continuación para una posible contraseña.

## <span id="anchor-10"></span>2.3. Fuzzing de directorios codificados en Base64

Siguiendo la pista anterior, se deduce que los nombres de los recursos ocultos en el servidor también estarán codificados en Base64, lo que explica que un fuzzing con diccionarios de uso habitual (como common.txt o big.txt) no devuelva ningún resultado. Para solucionarlo se genera un diccionario alternativo, codificando en Base64 cada palabra de una wordlist estándar y conservando el salto de línea de cada entrada para evitar errores de relleno (padding):

while read line; do echo \$line \| base64 \>\> wordlistb64.txt; done \< /usr/share/wordlists/dirb/common.txt

Con ese diccionario se lanza un fuzzing de rutas contra la raíz del servidor:

gobuster dir -u http://192.168.56.102 -w wordlistb64.txt

<figure>
<img src="assets/Pictures/1000000000000208000001961A89878A.png" style="width:13.758cm;height:10.742cm" alt="Figura 5: salida del fuzzing web codificado a base64" />
<figcaption>salida del fuzzing web codificado a base64</figcaption>
</figure>

El escaneo encuentra dos rutas válidas que, al decodificarlas en Base64, corresponden a los nombres "id_rsa" y "robots.txt". El primer hallazgo es el más relevante: indica que el servidor está exponiendo, de forma intencionada para el reto, una clave privada SSH a través de un nombre de archivo disimulado en Base64.

## <span id="anchor-11"></span>2.4. Obtención de la clave SSH (acceso inicial)

Se descarga el recurso localizado en el paso anterior, usando directamente su nombre codificado como ruta, y se decodifica el contenido recibido para reconstruir la clave privada en texto plano:

curl -O http://192.168.56.102/aWRfcnNhCg== && base64 -d aWRfcnNhCg== \> id_rsa

chmod 600 id_rsa

<figure>
<img src="assets/Pictures/100000000000023B000002A8F928E7CC.png" style="width:15.108cm;height:17.992cm" alt="Figura 6: descarga y decodificacion de la clave privada ssh" />
<figcaption>descarga y decodificacion de la clave privada ssh</figcaption>
</figure>

A continuación se intenta iniciar sesión por SSH con el usuario lucas, identificado en el paso 2.2, usando la clave recién obtenida:

ssh -i id_rsa lucas@192.168.56.102

<figure>
<img src="assets/Pictures/1000000000000292000000E43CBE661D.png" style="width:16.002cm;height:5.544cm" alt="Figura 7: intento de conexión a ssh con la clave privada" />
<figcaption>intento de conexión a ssh con la clave privada</figcaption>
</figure>

El cliente solicita una passphrase para poder usar la clave, lo que confirma que ésta se encuentra protegida y no es directamente utilizable sin conocer dicha frase de paso.

## <span id="anchor-12"></span>2.5. Crackeo de la passphrase de la clave SSH

Para poder atacar la passphrase de forma offline, se extrae el hash de la clave privada con la herramienta ssh2john:

ssh2john id_rsa \> hash_ssh.txt

<figure>
<img src="assets/Pictures/10000000000001DF00000151FE5F4008.png" style="width:12.674cm;height:8.916cm" alt="Figura 8: extraccion del hash de la clave ssh privada" />
<figcaption>extraccion del hash de la clave ssh privada</figcaption>
</figure>

Un primer intento con un diccionario genérico (rockyou.txt) resulta demasiado lento y poco eficiente. Recordando de nuevo el sitio web (en el curl que habiamos hecho), se localiza una lista de palabras candidata que parece pensada específicamente para este reto. Siguiendo la misma lógica que se codifica en Base64 cada palabra de esa lista, puesto que la passphrase también debería estar en ese formato:

while read w; do echo -n "\$w" \| base64; done \< candidatas.txt \> candidatas_b64.txt

<figure>
<img src="assets/Pictures/10000000000002EA000000EF8D65305B.png" style="width:16.002cm;height:5.126cm" alt="Figura 9: traduccion de la lista de palabras a base64" />
<figcaption>traduccion de la lista de palabras a base64</figcaption>
</figure>

Ahora con la herramienta john probaremos a encontrar la contraseña de la clave ssh.

john -w=listapassb64.txt --format=ssh hash_ssh.txt

John the Ripper encuentra una coincidencia.

<figure>
<img src="assets/Pictures/100000000000025C000001349FF711BC.png" style="width:15.981cm;height:8.149cm" alt="Figura 10: password encontrada con la herramienta &quot;John the ripper&quot;" />
<figcaption>password encontrada con la herramienta "John the ripper"</figcaption>
</figure>

## <span id="anchor-13"></span>2.6. Acceso como usuario lucas (flag de usuario)

Con la passphrase obtenida se desbloquea la clave y se completa el acceso por SSH:

ssh -i id_rsa lucas@\<IP_OBJETIVO\>

\# Enter passphrase for key 'id_rsa': aWxvdmV5b3UK

<img src="assets/Pictures/100000000000028C0000011D6964B819.png" title="fig:" style="width:16.002cm;height:6.994cm" alt="Figura 11: inició de session con el usuario lucas" />Una vez dentro del sistema se realiza una pequeña enumeración de contexto (whoami, id, uname -a, cat /etc/os-release) que confirma el acceso como el usuario lucas (uid 1000) sobre un Debian 10 con kernel 4.19.\
<img src="assets/Pictures/10000000000003E30000010659547544.png" title="fig:" style="width:16.002cm;height:4.212cm" alt="Figura 12: pequeña enumeración de contexto al entrar por ssh" />\
En el directorio personal del usuario se localiza y se lee el archivo user.txt, obteniendo así la primera flag de la máquina.

<figure>
<img src="assets/Pictures/100000000000021F0000018BF1719797.png" style="width:14.367cm;height:10.451cm" alt="Figura 13: obtención de la flag de usuario" />
<figcaption>obtención de la flag de usuario</figcaption>
</figure>

## <span id="anchor-14"></span>2.7. Escalada de privilegios (sudo sobre base64)

El siguiente paso habitual tras obtener un primer acceso es comprobar los privilegios de sudo del usuario actual:

sudo -l

<figure>
<img src="assets/Pictures/10000000000001DB0000008ABB6262E2.png" style="width:12.568cm;height:3.651cm" alt="Figura 14: ver ejecuciones como usuario root mediante sudo" />
<figcaption>ver ejecuciones como usuario root mediante sudo</figcaption>
</figure>

El resultado muestra que el usuario lucas puede ejecutar el binario /usr/bin/base64 como root y sin necesidad de introducir contraseña (NOPASSWD). Consultando el repositorio GTFOBins para el binario base64, se confirma que este permiso puede aprovecharse para leer el contenido de cualquier archivo del sistema, incluidos los que normalmente solo son accesibles por root, codificándolo con privilegios elevados y decodificándolo después en el lado del usuario sin privilegios:

sudo /usr/bin/base64 /root/.ssh/id_rsa \| base64 -d

<figure>
<img src="assets/Pictures/1000000000000253000001DC7349F422.png" style="width:15.743cm;height:12.594cm" alt="Figura 15: lectura de clave ssh de root" />
<figcaption>lectura de clave ssh de root</figcaption>
</figure>

De esta forma podremos acceder a root con la clave de ssh de root si guardamos la salida en el fichero id_rsa_root para poder acceder a la máquina como root. De esta forma y de esta forma obtener la flag de root.

ssh -i id_rsa_root root@localhost

## <img src="assets/Pictures/100000000000036C000000CC736896F5.png" title="fig:" style="width:16.002cm;height:3.725cm" alt="Figura 16: obtención de la clave ssh y entrada a ssh con root mediante la clave" />

## 

## <span id="anchor-15"></span>2.8. Flag de root

Una vez dentro del usuario root, podremos leer y obtener la flag de root.

cat root.txt

# <img src="assets/Pictures/1000000000000217000001810B31649B.png" title="fig:" style="width:14.155cm;height:10.186cm" alt="Figura 17: obtención de la flag de root" />

# 

# <span id="anchor-16"></span>3. Conclusiones

Esta práctica ha permitido recorrer de principio a fin el proceso de explotación de una máquina Linux real, desde el escaneo inicial de puertos hasta la escalada de privilegios a root. El punto más interesante de BaseMe es que todo el hilo conductor del ataque gira en torno a una única idea, la codificación Base64, aplicada de forma consistente a rutas web, nombres de archivo y contraseñas, lo que obliga a razonar de forma lateral en lugar de limitarse a aplicar técnicas automáticas sin pensar en el contexto. Como puntos fuertes destacaría la fase de reconocimiento y el descubrimiento de la clave SSH mediante fuzzing con un diccionario personalizado, que considero la parte más original del reto. Lo que peor me salió al principio fue precisamente no darme cuenta a tiempo de que también los nombres de archivo estaban en Base64, por lo que perdí tiempo probando diccionarios convencionales sin éxito; en cuanto relacioné la pista inicial con el propio proceso de fuzzing, el reto avanzó con fluidez. En cuanto a la escalada de privilegios, el permiso sudo sobre /usr/bin/base64 es un buen ejemplo de cómo un binario aparentemente inofensivo puede convertirse en una vía directa a root si no se configuran correctamente los permisos de sudo, algo que recordaré a la hora de auditar configuraciones reales. Como posibles ampliaciones del trabajo se podría documentar también la vía alternativa de extraer la clave SSH privada de root para obtener una shell interactiva, o automatizar todo el proceso de generación y prueba de diccionarios en Base64 mediante un script propio.

# <span id="anchor-17"></span>4. Webgrafía

- HackMyVM. (s.f.). BaseMe. HackMyVM. https://hackmyvm.eu/machines/machine.php?vm=BaseMe (consultado el 02/12/2026).
- nutzh. (2025, 7 de noviembre). BaseMe (HackMyVM) Walkthrough. nutzh.top. https://www.nutzh.top/hackmyvm/baseme (consultado el 02/12/2026).
- Heater, B. (2024, 14 de noviembre). HackMyVM \| BaseME. benheater.com. https://benheater.com/hackmyvm-baseme/ (consultado el 02/12/2026).
- GTFOBins. (s.f.). base64. GTFOBins. https://gtfobins.github.io/gtfobins/base64/ (consultado el 02/12/2026).
