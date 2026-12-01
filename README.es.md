<p align="center">
  <img src="docs/img/banner.png" alt="Mirezepam — escritorio remoto para la Old 3DS" width="100%">
</p>

<p align="center">
  <b>Usa tu PC con Windows desde una Old 3DS.</b><br>
  Una alternativa ligera a Moonlight + Sunshine para las consolas que no tienen el decodificador de vídeo de la New 3DS.
</p>

<p align="center">
  <a href="https://github.com/Mirezepam/mirezepam-3ds/releases/latest"><img alt="Descargar" src="https://img.shields.io/badge/descargar-.cia%20%2B%20.exe-1e5aa8?style=for-the-badge"></a>
  <img alt="Old 3DS" src="https://img.shields.io/badge/hecho%20para-Old%203DS%20%2F%202DS-0b2a57?style=for-the-badge">
  <a href="README.md"><img alt="English" src="https://img.shields.io/badge/read%20in-English-8ec1f2?style=for-the-badge"></a>
</p>

---

## ¿Por qué?

[Moonlight-N3DS](https://github.com/zoeyjodon/moonlight-N3DS) funciona muy bien en una **New** 3DS porque usa su decodificador H.264 por hardware. La 3DS original, la 3DS XL y la 2DS no tienen ese chip: hay que desactivarlo y los fps caen muchísimo. Los usuarios hablan de unos 5 fps, que en la práctica no se puede usar.

**Mirezepam está hecho al revés: primero para la Old 3DS.** No envía vídeo a pantalla completa. Solo viajan los trozos de la pantalla que cambiaron, como JPEG pequeños que la 3DS decodifica directamente en la memoria de la pantalla. La pantalla de abajo es un panel táctil local, así que la consola nunca decodifica dos pantallas de vídeo.

<p align="center"><img src="docs/img/steam.png" alt="Un PC real en la 3DS: Steam con Monster Hunter Wilds" width="80%"></p>

<p align="center"><img src="docs/img/capturas.png" alt="Capturas: inicio, antes de conectar, sesión con el panel, PC en las dos pantallas" width="100%"></p>

Estilo «caja de medicamento»: azul y blanco, letra pixelada y botones con forma de pastilla. Idiomas: **inglés** por defecto, y **español** o **japonés** si la consola (o Windows) está en ese idioma.

| Parte | Archivo | Qué hace |
|---|---|---|
| App de la 3DS | `mirezepam.cia` (o `.3dsx`) | Muestra el PC y manda los controles. |
| App del PC | `Mirezepam.exe` | **Es el servidor.** Ventana con la clave, el estado y los ajustes; se queda en la bandeja. |
| Relay (opcional) | `relay/` | Servidor mínimo para un VPS gratuito: acceso desde internet garantizado. |

Descárgalos en [Releases](https://github.com/Mirezepam/mirezepam-3ds/releases/latest).

---

## 1. En el PC: `Mirezepam.exe`

Ábrelo y listo: el servidor se enciende solo (interruptor **ON/off**). No hace falta instalar Python.

* **Clave para la 3DS:** se muestra con el formato `k7qm-2xpd-9hwa`. Se escribe una sola vez en cada 3DS, y los guiones, los espacios y las mayúsculas no importan.
* **En uso ahora:** muestra los fps, la latencia, la calidad y el modo de imagen, y tiene un botón para desconectar la 3DS.
* **Posología:** iniciar con Windows, quedarse en la bandeja al cerrar, calidad automática y **Configuración avanzada** (idioma, imagen, mando, red y seguridad).
* **Firewall:** Windows pide permiso la primera vez; acepta en **redes privadas**.
* **Puerto:** si el 47900 está ocupado, usa el siguiente libre y la 3DS lo encuentra igual.

Para que la 3DS funcione como **mando de Xbox** hace falta el driver [ViGEmBus](https://github.com/nefarius/ViGEmBus/releases). Sin él, el ratón y el teclado funcionan igual.

## 2. En la 3DS

1. Instala `mirezepam.cia` con **FBI**, o copia el `.3dsx` a `sd:/3ds/`.
2. Ve a **Agregar → Buscar en mi Wi-Fi**: encuentra el PC solo. Escribe la clave **una vez**.
3. Listo. A partir de ahí, al abrir la app **se conecta sola** al PC con ★ (con 3 segundos para cancelar).

### Pantallas

* **Inicio:** botón grande **Conectar**, Mis PC, Agregar, Ajustes y Salir.
* **Antes de conectar:**
  * La dosis de imagen:
    * **Estable 400 px:** fluida.
    * **HD 800 px:** nítida.
    * **Ultra:** 800 px a color completo y calidad 95.
  * **Dónde ves el PC:** arriba con el panel abajo, **solo abajo** o en las dos pantallas.
  * Botones como ratón o como mando, el zoom inicial y «Recordar, no preguntar».
* **Mis PC:** hasta 8 PC. ★ marca al que se conecta al abrir. Si el router le cambia la IP al PC, lo vuelve a encontrar por su nombre.
* **Agregar:** buscar en tu Wi-Fi, por internet o escribir la IP.
* **Ajustes**, con cuatro pestañas:
  * **General:** idioma, conectar al abrir, cuenta atrás, preguntar antes de conectar y volver a buscar el PC.
  * **Imagen:** modo (Estable, HD o Ultra), calidad máxima, fps, calidad automática y zoom.
  * **Control:** ratón o mando, A/B estilo Xbox o Nintendo, L/R como gatillos, velocidad del trackpad y en qué pantalla se ve el PC.
  * **Red:** puerto, reintentos, tiempo de espera y restablecer.

### En sesión (pantalla de abajo)

* **Trackpad:** tocar = clic; dos toques y mover = arrastrar. La franja de la derecha es la **rueda**, y **Z+ / Z−** hacen zoom.
* **Teclado:** el nativo de la 3DS, con «+ Enter». También hay **Buscar** (abre la búsqueda de Windows) e **Ir a web**.
* **Clics:** el izquierdo y el derecho son pastillas con la mitad pintada.
* **Más ›:** Tab, Alt+Tab, Deshacer, Supr, Guardar, F5, Alt+F4, Win, volumen, Play, Administrador de tareas, Mostrar escritorio y Captura.
* **Ajustes ›:** zoom, ratón o mando, gatillos, monitor, calidad, velocidad del trackpad, Imagen (Estable → HD → Ultra), **Ambas**, **PC abajo** y Salir.
* **Con el PC en la pantalla de abajo,** la pastilla **‹ Panel** de la esquina te devuelve al panel (también con SELECT+A).
* **Atajos con SELECT:**
  * SELECT+R: zoom.
  * SELECT+L: ratón o mando.
  * SELECT+X: teclado.
  * SELECT+A: panel o ver el PC.
  * SELECT+START: desconectar.

## 3. Desde cualquier red

En la app del PC, **Desde internet** muestra lo que tienes que escribir en la 3DS (en Agregar → Por internet).

| Modo | Cómo funciona | Cuándo |
|---|---|---|
| **Router (UPnP)** | La app abre el puerto del router sola. | Si tu proveedor te da IP pública. La app avisa si usa **CGNAT**. |
| **Túnel** | La app sale hacia un servidor [bore](https://github.com/ekzhang/bore) y recibe una dirección fija. | Sin abrir puertos. |
| **Relay** | El PC y la 3DS se conectan hacia afuera a tu propio relay. | **Siempre funciona**, también con CGNAT. |

**Relay propio gratis (Oracle Cloud Free Tier u otro VPS):**
1. Copia la carpeta `relay/` al servidor y ejecuta `sh instalar_relay.sh`.
2. Abre el puerto TCP 47901.
3. En la app del PC elige **Relay**.

Todo va cifrado de punta a punta (ChaCha20-Poly1305) con la clave: ni el túnel ni el relay pueden ver nada.

## Pensado para la Old 3DS

* **Solo viaja el rectángulo que cambió.** Mover el ratón o escribir gasta ~80 % menos. Con el escritorio quieto, el tráfico es cero.
* **El cursor lo dibuja la 3DS.** El PC solo manda su posición, así que se mueve al instante y no gasta vídeo.
* **Ultra sin tirones:** calidad 95 a color completo mientras la 3DS da abasto. Si se satura, lo que se mueve va ligero un instante y en cuanto se queda quieto se reenvía a Ultra exacto, idéntico píxel a píxel.
* **JPEG:**
  * Huffman optimizado: los mismos píxeles en ~7 % menos datos.
  * Ya rotado: la 3DS decodifica directamente en la memoria de pantalla.
* **Panel local abajo:** solo se decodifica una pantalla. En **solo abajo**, el PC ni captura ni envía la de arriba.
* **Interfaz sin parpadeo:** se dibuja fuera de pantalla y se cambia en el VBlank.
* **Límites para no saturar la consola:**
  * Tope de 20 fps en HD en la Old 3DS, para que le quede CPU a los controles.
  * Sin hilos en el núcleo 1, que el sistema usa para el Wi-Fi.

**Estado:** probado de punta a punta en el emulador Azahar y con un cliente de prueba; **todavía no en una Old 3DS real**. Si lo pruebas, abre un *issue* con tu modelo y lo que viste.

## Compilar

* **3DS:**
  1. Instala devkitPro y `pacman -S 3ds-libjpeg-turbo`.
  2. Ejecuta `powershell -File cliente3ds\hacer_cia.ps1`; genera el `.3dsx` y el `.cia`.
  3. Si cambian los textos (`cliente3ds/source/textos_def.h`), regenera la fuente con `python herramientas\generar_fuente.py`.
* **PC:** `host\hacer_exe.bat` genera `dist\Mirezepam.exe`. También puedes ejecutar directamente `python host\mirezepam_host.py`.
* **Arte:** `python herramientas\generar_marca.py capturas` regenera todo `docs/img`.

Fuentes: Pixelify Sans y DotGothic16, licencia SIL Open Font (ver `herramientas/fuentes`).

*Sin relación con Nintendo, Moonlight ni Sunshine. «Nintendo 3DS» es una marca de Nintendo.*
