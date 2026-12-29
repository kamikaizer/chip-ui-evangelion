# chip-ui-evangelion

Un *launcher* con estética **Evangelion / NERV** para el **PocketCHIP** (Debian 8 "jessie", pantalla táctil de 480×272), escrito en **Python 2.7 + pygame 1.9 (SDL 1.2)**.

**`psyhome.py`** reemplaza a `pocket-home`: reloj grande tipo MAGI, indicador de red/batería, accesos a carpetas y a las **aplicaciones que trae por defecto la imagen del PocketCHIP**, mostradas como cajas de advertencia. El ítem seleccionado **parpadea**; incluye una **pantalla de configuración** (brillo, volumen y red) con el mismo estilo NERV, un **gestor de apps abiertas** (tecla **ESC** en el launcher: lista las ventanas abiertas y permite cerrarlas) y el **botón de encendido** abre un menú de energía (apagar / reiniciar) con confirmación.

Es un proyecto personal para un PocketCHIP real. La estética es un homenaje de fan a la interfaz de *Neon Genesis Evangelion*; no está afiliado ni respaldado por sus autores.

---

## Capturas

### Launcher (`psyhome.py`)
![Launcher psyhome](screenshots/01-launcher-psyhome.png)

| Configuración (brillo / volumen / red) | Red / WiFi |
|---|---|
| ![Configuración](screenshots/02-config.png) | ![Red](screenshots/03-config-net.png) |

| Menú de energía (botón de encendido) | Gestor de apps abiertas (ESC) |
|---|---|
| ![Menú de energía](screenshots/04-power-menu.png) | ![Gestor de apps](screenshots/09-gestor-apps.png) |

| Confirmación de energía |
|---|
| ![Confirmación](screenshots/05-power-confirm.png) |

### Apps con tema NERV

| Terminal | Navegador (`lynx`) |
|---|---|
| ![Terminal](screenshots/06-terminal.png) | ![Navegador lynx](screenshots/07-navegador-lynx.png) |

| Write (`leafpad`) |
|---|
| ![Write](screenshots/08-write.png) |

---

## Aplicaciones

El launcher abre las aplicaciones de la imagen de fábrica del PocketCHIP, más una pantalla propia de ajustes:

| App | Acción |
|---|---|
| Terminal | `vala-terminal` con paleta NERV (ámbar sobre negro) |
| PICO-8 | `pico8` |
| Sunvox (música) | `sunvox` |
| Write (editor) | `leafpad` con tema NERV (gtkrc) |
| **Config** | pantalla interna de configuración (no lanza proceso) |
| Navegador | `lynx` (de texto) dentro de la terminal temática |

Se editan en la lista `APPS` de `psyhome.py` (código, etiqueta y comando). La app con comando `["@config"]` abre la pantalla de ajustes en lugar de lanzar un programa.

### Estética coherente (tema NERV)

Las apps de texto comparten la paleta ámbar-sobre-negro:

- **Terminal y navegador** usan `vala-terminal` con `-fc` (texto ámbar `#ffc448`) y `-bc` (fondo negro); el navegador es **`lynx -nocolor`** (monocromo ámbar) apuntando a DuckDuckGo Lite.
- **Write** (`leafpad`) se lanza con `GTK2_RC_FILES=~/.nerv-gtkrc`, un tema GTK2 (incluido como `tools/nerv-gtkrc`) que pinta menús y área de texto en ámbar/negro.

`lynx` se instala desde el archivo de Debian jessie: `sudo apt-get install -y --force-yes lynx`.

## Configuración

La app **Config** abre un panel NERV con:

- **Brillo** — escribe `0..max` en `/sys/class/backlight/backlight/brightness` (en el PocketCHIP el archivo es escribible sin `sudo`).
- **Volumen** — ajusta el control ALSA `Power Amplifier` con `amixer` (en %).
- **Red** — muestra SSID, señal e IP; permite re-escanear WiFi o abrir el gestor de red (`nm-connection-editor`).

Con flechas ◀ ▶ se mueven los deslizadores; en pantalla táctil se puede tocar la barra para fijar el valor.

## Requisitos

Pensado para un **PocketCHIP** (armv7l) con la imagen de fábrica *pocket-home* (Debian 8 jessie):

- `python2.7` y `python-pygame` (pygame 1.9 sobre SDL 1.2).
- **Fuente CJK** para los kanji/katakana: `fonts-ipafont-gothic`
  (se carga desde `/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf`; si falta, el japonés simplemente se omite).
- Como launcher: gestor de ventanas **awesome** (o lanzarlo a mano).

La resolución está fijada a **480×272**.

## Uso

```sh
python2 psyhome.py
```

Navegación: **flechas en 2D** (◀ ▶ dentro de la fila, ▲ ▼ entre la fila de carpetas y las filas de apps) + Enter, o toque en la pantalla.

### Dejar `psyhome` como launcher (con awesome)

En `~/.config/awesome/rc.lua`, donde se lanza `pocket-home`, sustituir por:

```lua
awful.util.spawn_with_shell("python2 /home/chip/psyhome.py")
```

La ventana se titula `pocket-home` para que el WM la trate igual. En `tools/` está `ph_ctl.sh`, un ayudante para arrancar/detener el launcher por SSH durante el desarrollo.

Para que el **botón de encendido** abra el menú de energía, en el `rc.lua` de awesome se engancha la tecla `XF86PowerOff` para que avise a `psyhome` (que escucha `SIGUSR1`):

```lua
awful.key({ }, "XF86PowerOff",
    function () focus_home_screen(); awful.util.spawn_with_shell("pkill -USR1 -f psyhome.py") end),
```

> El menú ofrece **apagar** y **reiniciar**. No incluye suspender/hibernar porque el PocketCHIP no lo soporta (`/sys/power/state` vacío). En algunas unidades, *reiniciar* arranca en modo de flasheo (FEL).

## Licencia

Código bajo licencia **MIT** (ver [LICENSE](LICENSE)). *Neon Genesis Evangelion* y NERV son marcas de sus respectivos dueños; este proyecto es un homenaje no oficial.
