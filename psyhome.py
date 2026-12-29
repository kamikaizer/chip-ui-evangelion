#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""
PSYHOME - menu/launcher del PocketCHIP con estetica Evangelion/NERV.
Reloj grande, fila de accesos a carpetas (Musica/Imagenes/Videos/Documentos)
y las apps como ROMBOS. Python2 + pygame (SDL 1.2), 480x272, tactil + teclado.
"""
from __future__ import print_function
import os, sys, time, glob, subprocess, signal
os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
os.environ["TZ"] = "America/Santiago"
try: time.tzset()
except Exception: pass
import pygame

W, H = 480, 272
HOME = os.path.expanduser("~")
IPAJP = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"

# --- paleta NERV ---
BGD  = (0, 0, 0)
BORD = (255, 110, 0)
BORDI= (110, 52, 0)
TXT  = (255, 150, 30)
DIM  = (150, 80, 12)
AMB2 = (255, 196, 72)
ACC  = (236, 38, 38)
ACCD = (90, 6, 6)
GRN  = (120, 255, 150)
SELTX= (0, 0, 0)

# carpetas: (etiqueta, japones, ruta)
FOLDERS = [
    (u"MUSICA",    u"\u97F3\u697D", os.path.join(HOME, "Music")),
    (u"IMAGENES",  u"\u753B\u50CF", os.path.join(HOME, "Pictures")),
    (u"VIDEOS",    u"\u52D5\u753B", os.path.join(HOME, "Videos")),
    (u"DOCUMENTOS",u"\u6587\u66F8", os.path.join(HOME, "Documents")),
]
# paleta NERV para las terminales (valores 0-65535): ambar #ffc448 sobre negro
_TFG = ["-fc", "65535", "50372", "18504"]
_TBG = ["-bc", "0", "0", "0"]
_GTKRC = "GTK2_RC_FILES=" + os.path.join(HOME, ".nerv-gtkrc")  # tema NERV para apps GTK2

# apps por defecto de la imagen del PocketCHIP: (codigo, etiqueta, comando)
APPS = [
    (u"CMD", u"TERMINAL",  ["env", _GTKRC, "vala-terminal", "-fs", "8"] + _TFG + _TBG + ["-g", "20", "20"]),
    (u"P-8", u"PICO-8",    ["/usr/bin/pico8"]),
    (u"MUS", u"SUNVOX",    ["sunvox"]),
    (u"TXT", u"WRITE",     ["env", _GTKRC, "leafpad"]),
    (u"CFG", u"CONFIG",    ["@config"]),   # pantalla interna de ajustes (no lanza proceso)
    (u"WEB", u"NAVEGADOR", ["env", _GTKRC, "vala-terminal", "-fs", "9"] + _TFG + _TBG
                           + ["-e", "lynx", "-nocolor", "https://lite.duckduckgo.com/lite/"]),
]
JPNAME = {
    u"CMD": u"\u7AEF\u672B",  # 端末  terminal
    u"P-8": u"\u904A\u6232",  # 遊戯  juegos (PICO-8)
    u"MUS": u"\u97F3\u697D",  # 音楽  musica (Sunvox)
    u"TXT": u"\u6587\u66F8",  # 文書  escribir
    u"CFG": u"\u8A2D\u5B9A",  # 設定  configuracion
    u"WEB": u"\u901A\u4FE1",  # 通信  navegador
}

# rutas/controles de hardware del PocketCHIP para la pantalla de configuracion
BL_PATH  = "/sys/class/backlight/backlight/brightness"       # 0..max (escribible sin sudo)
BL_MAX   = "/sys/class/backlight/backlight/max_brightness"
AMIX_CTL = "Power Amplifier"                                 # control ALSA de volumen (0-63)
DAYS = [u"LUN", u"MAR", u"MIE", u"JUE", u"VIE", u"SAB", u"DOM"]
# menu de energia (boton de encendido): (etiqueta, accion, japones)
POWER = [
    (u"APAGAR",    "poweroff", u"\u96FB\u6E90\u5207\u65AD"),  # 電源切断
    (u"REINICIAR", "reboot",   u"\u518D\u8D77\u52D5"),        # 再起動
    (u"CANCELAR",  "cancel",   u"\u4E2D\u6B62"),              # 中止
]


class Home(object):
    def __init__(self):
        pygame.init()
        self.clock = pygame.time.Clock()
        self._open_screen()
        self.f_big = self._f(18, True); self.f_med = self._f(15, True)
        self.f_sm = self._f(12, True); self.f_clk = self._f(42, True)
        self.f_tiny = self._f(10, True)
        self.f_jp = {}; self._jpc = {}
        try:
            for z in (10, 11, 13, 16): self.f_jp[z] = pygame.font.Font(IPAJP, z)
        except Exception:
            self.f_jp = None
        # orden de foco: carpetas (0..3) + apps (4..8)
        self.nfold = len(FOLDERS); self.napp = len(APPS)
        self.sel = self.nfold  # arranca en la 1a app
        self.batt = "--"; self.last_b = 0; self.pwr = False
        self.ssid = ""; self.last_s = 0
        self.rects = []
        self.child = None
        self.msg = ""; self.msg_t = 0; self.blink = True
        # menu de energia
        self.power = None      # None | "menu" | "confirm"
        self.pw_sel = 0; self.pw_action = None; self.prects = []
        self._pw_req = False
        # pantalla de configuracion
        self.cfg = None        # None | "menu" | "net"
        self.cfg_sel = 0; self.crects = []
        self.bl_max = 10; self.bright = 8; self.vol = 0
        self.net_cache = (u"---", u"", u"---")
        # gestor de apps abiertas (ESC en el launcher)
        self.tasks = None; self.tk_sel = 0; self.tk_items = []; self.tkrects = []
        self._closing = set()
        try: signal.signal(signal.SIGUSR1, self._on_power_signal)
        except Exception: pass

    def _open_screen(self):
        try: self.screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
        except Exception: self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("pocket-home")
        pygame.mouse.set_visible(False)
        self.scan = pygame.Surface((W, H), pygame.SRCALPHA)
        for y in range(0, H, 3): pygame.draw.line(self.scan, (0, 0, 0, 55), (0, y), (W, y))

    def _f(self, size, bold):
        try:
            f = pygame.font.SysFont("dejavusanscondensed,dejavusans", size, bold=bold)
            if f: return f
        except Exception: pass
        return pygame.font.Font(None, size + 2)

    # ---- helpers de dibujo ----
    def text(self, s, font, color, x, y, center=False, right=False):
        img = font.render(s, True, color); r = img.get_rect()
        if center: r.center = (x, y)
        elif right: r.topright = (x, y)
        else: r.topleft = (x, y)
        self.screen.blit(img, r); return r

    def jp(self, st, size, color, x, y, center=False, right=False):
        if not self.f_jp: return None
        key = (st, size, color); img = self._jpc.get(key)
        if img is None:
            f = self.f_jp.get(size) or self.f_jp[min(self.f_jp)]
            img = f.render(st, True, color); self._jpc[key] = img
        r = img.get_rect()
        if center: r.center = (x, y)
        elif right: r.topright = (x, y)
        else: r.topleft = (x, y)
        self.screen.blit(img, r); return r

    def brackets(self, rect, color=BORD, L=8, wd=2):
        x1, y1, x2, y2 = rect.left, rect.top, rect.right - 1, rect.bottom - 1
        pygame.draw.rect(self.screen, BORDI, rect, 1)
        for cx, cy, dx, dy in ((x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)):
            pygame.draw.line(self.screen, color, (cx, cy), (cx + dx * L, cy), wd)
            pygame.draw.line(self.screen, color, (cx, cy), (cx, cy + dy * L), wd)

    def hazard(self, rect, col=BORD):
        s = pygame.Surface((rect.w, rect.h)); s.fill((0, 0, 0))
        for x in range(-rect.h, rect.w, 10):
            pygame.draw.polygon(s, col, [(x, 0), (x + 5, 0), (x + 5 - rect.h, rect.h), (x - rect.h, rect.h)])
        self.screen.blit(s, (rect.x, rect.y))

    def diamond(self, cx, cy, r, color, wd=2):
        pygame.draw.polygon(self.screen, color, [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], wd)

    def para(self, x, y, w, h, sk, color, wd=2):
        pygame.draw.polygon(self.screen, color, [(x + sk, y), (x + sk + w, y), (x + w, y + h), (x, y + h)], wd)

    def vtext(self, s, font, color, cx, cy):
        img = pygame.transform.rotate(font.render(s, True, color), 90)
        r = img.get_rect(); r.center = (cx, cy); self.screen.blit(img, r)

    def hbox(self, x, y, w, h, jpl, lbl, sel):
        c = 7
        pts = [(x + c, y), (x + w, y), (x + w, y + h - c), (x + w - c, y + h), (x, y + h), (x, y + c)]
        hz = (ACC if self.blink else AMB2) if sel else BORD   # el seleccionado parpadea rojo<->ambar
        pygame.draw.polygon(self.screen, (36, 14, 0) if sel else (15, 8, 0), pts, 0)
        pygame.draw.polygon(self.screen, hz, pts, 2)
        self.hazard(pygame.Rect(x + 7, y + 4, w - 14, 5), hz)
        self.hazard(pygame.Rect(x + 7, y + h - 9, w - 14, 5), hz)
        if jpl: self.jp(jpl, 13, GRN, x + w // 2, y + 19, center=True)
        self.text(lbl, self.f_sm, AMB2, x + w // 2, y + 34, center=True)

    def read_batt(self):
        if time.time() - self.last_b < 15: return
        self.last_b = time.time()
        self.pwr = False
        try:
            for f in glob.glob("/sys/class/power_supply/*/online"):
                if open(f).read().strip() == "1": self.pwr = True; break
        except Exception: pass
        try:
            v = os.popen("sudo -n i2cget -f -y 0 0x34 0xB9 2>/dev/null").read().strip()
            if v.startswith("0x"):
                self.batt = str(int(v, 16) & 0x7F) + "%"; return
        except Exception: pass
        try:
            caps = glob.glob("/sys/class/power_supply/*/capacity")
            if caps: self.batt = open(caps[0]).read().strip() + "%"
        except Exception: pass

    def read_ssid(self):
        if time.time() - self.last_s < 10: return
        self.last_s = time.time()
        try:
            v = os.popen("nmcli -t -f ACTIVE,SSID d wifi 2>/dev/null | awk -F: '$1==\"yes\"{print $2; exit}'").read().strip()
            if not v:
                v = os.popen("nmcli -t -f TYPE,NAME c show --active 2>/dev/null | awk -F: '$1 ~ /wireless/{print $2; exit}'").read().strip()
            if v: self.ssid = v
        except Exception: pass

    def flash(self, m): self.msg = m; self.msg_t = time.time()

    # ---- vista ----
    def draw(self):
        self.read_batt(); self.read_ssid(); self.screen.fill(BGD); self.rects = []
        now = time.time(); t = time.localtime(now); ms = int((now % 1) * 1000)
        self.blink = (int(now * 2) % 2 == 0)   # parpadeo del item seleccionado (~2 Hz)

        # cabecera roja (franja de peligro + titulo)
        hd = pygame.Rect(0, 0, W, 17); pygame.draw.rect(self.screen, ACCD, hd)
        self.hazard(pygame.Rect(0, 0, W, 3), ACC)
        self.jp(u"\u7279\u52D9\u6A5F\u95A2\u30CD\u30EB\u30D5", 11, AMB2, 6, 4)  # 特務機関ネルフ
        self.text("SYNCHRO / %s" % (self.ssid or "---"), self.f_sm, GRN, W - 6, 3, right=True)
        self.hazard(pygame.Rect(0, H - 3, W, 3), ACC)

        # --- RELOJ grande (rotulo DENTRO de la tarjeta) ---
        clk = pygame.Rect(8, 22, 296, 62); self.brackets(clk, BORD, 9, 2)
        self.jp(u"\u73FE\u5728\u6642\u523B", 11, ACC, clk.x + 8, clk.y + 3)  # 現在時刻
        self.text("// SYSTEM CLOCK", self.f_tiny, DIM, clk.x + 68, clk.y + 5)
        hms = time.strftime("%H:%M:%S", t); mss = ".%03d" % ms
        bw, bh = self.f_clk.size(hms); mw, mh = self.f_med.size(mss)
        cy = clk.y + 40; top = cy - bh // 2
        bx = clk.x + (clk.w - (bw + 4 + mw)) // 2
        self.screen.blit(self.f_clk.render(hms, True, (70, 10, 10)), (bx + 2, top + 2))
        self.screen.blit(self.f_clk.render(hms, True, ACC), (bx, top))
        # alinear los milisegundos por LINEA BASE con los digitos grandes
        base_y = top + self.f_clk.get_ascent()
        self.screen.blit(self.f_med.render(mss, True, AMB2), (bx + bw + 4, base_y - self.f_med.get_ascent()))

        # --- panel derecho: sincro (bateria) + fecha ---
        pr = pygame.Rect(308, 22, 166, 30); self.brackets(pr, BORD, 7, 2)
        self.jp(u"\u96FB\u6C60", 11, DIM, pr.x + 6, pr.y + 3)  # 電池
        self.text("BAT", self.f_tiny, DIM, pr.right - 6, pr.y + 3, right=True)
        if self.pwr:
            if int(time.time() * 2) % 2 == 0:
                self.text("CONNECTED", self.f_sm, GRN, pr.centerx, pr.bottom - 9, center=True)
        else:
            self.text(self.batt, self.f_med, GRN, pr.centerx, pr.bottom - 10, center=True)
        dr = pygame.Rect(308, 54, 166, 30); self.brackets(dr, BORD, 7, 2)
        self.text("DATE", self.f_tiny, DIM, dr.x + 6, dr.y + 3)
        self.text(DAYS[t.tm_wday], self.f_tiny, ACC, dr.right - 6, dr.y + 3, right=True)
        self.text(time.strftime("%Y.%m.%d", t), self.f_med, AMB2, dr.centerx, dr.bottom - 10, center=True)

        # --- fila de carpetas ---
        self.text("CARPETAS", self.f_tiny, AMB2, 8, 92)
        self.jp(u"// \u30D5\u30A9\u30EB\u30C0", 11, DIM, 72, 92)  # // フォルダ
        fw = (W - 12 - 3 * 6) // 4
        for i, (lbl, jpl, path) in enumerate(FOLDERS):
            x = 6 + i * (fw + 6); r = pygame.Rect(x, 106, fw, 32)
            sel = (self.sel == i)
            if sel:
                fill = BORD if self.blink else (120, 58, 0)
                brc = AMB2 if self.blink else BORD
                pygame.draw.rect(self.screen, fill, r); self.brackets(r, brc, 7, 2); col = SELTX
            else:
                pygame.draw.rect(self.screen, (16, 8, 0), r); self.brackets(r, BORD, 7, 2); col = TXT
            self.jp(jpl, 13, (SELTX if sel else AMB2), r.centerx, r.y + 10, center=True)
            self.text(lbl, self.f_tiny, (SELTX if sel else DIM), r.centerx, r.bottom - 8, center=True)
            self.rects.append((r, ("folder", i)))

        # --- apps: cajas de advertencia (hazard) ---
        cols, cw, ch = 3, 150, 52
        xs = (6, 164, 322); ys = (144, 202)
        for j, (code, lbl, cmd) in enumerate(APPS):
            x = xs[j % cols]; y = ys[j // cols]; idx = self.nfold + j
            self.hbox(x, y, cw, ch, JPNAME.get(code, u""), lbl, self.sel == idx)
            self.rects.append((pygame.Rect(x, y, cw, ch), ("app", j)))

        # pie: estado
        if self.msg and time.time() - self.msg_t < 2.0:
            mb = pygame.Rect(90, 120, 300, 30); pygame.draw.rect(self.screen, BGD, mb); self.brackets(mb, AMB2, 8, 2)
            self.text(self.msg, self.f_sm, AMB2, mb.centerx, mb.centery, center=True)

        if self.power: self.draw_power()
        if self.cfg: self.draw_config()
        if self.tasks: self.draw_tasks()
        self.screen.blit(self.scan, (0, 0))
        pygame.display.flip()

    # ---- acciones ----
    def _pids_named(self, name):
        try: return set(os.popen("pgrep -x %s 2>/dev/null" % name).read().split())
        except Exception: return set()

    def _has_win_of(self, pids):
        if not pids: return False
        try:
            for ln in os.popen("wmctrl -lp 2>/dev/null").read().splitlines():
                p = ln.split(None, 4)
                if len(p) >= 3 and p[2] in pids: return True
        except Exception: pass
        return False

    def launch(self, cmd, name, wait_window=None):
        try:
            child = subprocess.Popen(cmd, env=dict(os.environ, HOME=HOME))
        except Exception:
            self.flash(u"No se pudo abrir %s" % name); return
        # mostrar aviso, liberar la pantalla y esperar a que la app termine
        self.flash(u"Abriendo %s..." % name); self.draw(); pygame.time.delay(250)
        pygame.display.quit()
        try:
            if wait_window:
                # apps tipo daemon (pcmanfm): esperar a que su VENTANA aparezca y luego se cierre
                t0 = time.time()
                while time.time() - t0 < 4 and not self._has_win_of(self._pids_named(wait_window)):
                    time.sleep(0.2)
                while self._has_win_of(self._pids_named(wait_window)):
                    time.sleep(0.4)
            else:
                child.wait()
        except Exception: pass
        pygame.display.init()
        self._open_screen()
        pygame.event.clear()

    def open_folder(self, i):
        lbl, jpl, path = FOLDERS[i]
        try:
            if not os.path.isdir(path): os.makedirs(path)
        except Exception: pass
        self.launch(["pcmanfm", path], lbl, wait_window="pcmanfm")

    def activate(self, i):
        if i < self.nfold: self.open_folder(i); return
        cmd = APPS[i - self.nfold][2]
        if cmd and cmd[0] == "@config": self.open_config(); return
        self.launch(cmd, APPS[i - self.nfold][1])

    # --- navegacion en rejilla: carpetas = 1 fila (nfold col); apps = filas de 3 ---
    COLS_A = 3
    def _rowcol(self):
        if self.sel < self.nfold: return (0, self.sel)
        a = self.sel - self.nfold
        return (1 + a // self.COLS_A, a % self.COLS_A)
    def _rowwidth(self, row):
        if row == 0: return self.nfold
        a0 = (row - 1) * self.COLS_A
        return max(1, min(self.COLS_A, self.napp - a0))
    def _setrc(self, row, col):
        col = max(0, min(col, self._rowwidth(row) - 1))
        self.sel = col if row == 0 else self.nfold + (row - 1) * self.COLS_A + col
    def nav(self, dx, dy):
        row, col = self._rowcol()
        nrows = 1 + (self.napp + self.COLS_A - 1) // self.COLS_A
        if dx:  # horizontal: envuelve dentro de la fila
            w = self._rowwidth(row); col = (col + dx) % w
        if dy:  # vertical: cambia de fila (ajusta la columna al nuevo ancho)
            row = (row + dy) % nrows
        self._setrc(row, col)

    def on_tap(self, pos):
        if self.tasks: self.tasks_tap(pos); return
        if self.cfg: self.config_tap(pos); return
        if self.power: self.power_tap(pos); return
        for r, act in self.rects:
            if r.collidepoint(pos):
                if act[0] == "folder": self.sel = act[1]; self.activate(act[1])
                elif act[0] == "app": self.sel = self.nfold + act[1]; self.activate(self.sel)
                return

    def on_key(self, e):
        if self.tasks: self.tasks_key(e); return
        if self.cfg: self.config_key(e); return
        if self.power: self.power_key(e); return
        if e.key == pygame.K_RIGHT: self.nav(1, 0)
        elif e.key == pygame.K_LEFT: self.nav(-1, 0)
        elif e.key == pygame.K_DOWN: self.nav(0, 1)
        elif e.key == pygame.K_UP: self.nav(0, -1)
        elif e.key in (pygame.K_RETURN, pygame.K_SPACE): self.activate(self.sel)
        elif e.key == pygame.K_ESCAPE: self.open_tasks()   # gestor de apps abiertas

    # ---- menu de energia (boton de encendido) ----
    def _on_power_signal(self, *a):
        self._pw_req = True

    def draw_power(self):
        self.prects = []
        ov = pygame.Surface((W, H)); ov.set_alpha(190); ov.fill((0, 0, 0))
        self.screen.blit(ov, (0, 0))
        pw = pygame.Rect(96, 44, 288, 184); pygame.draw.rect(self.screen, BGD, pw)
        self.brackets(pw, ACC, 12, 2)
        self.hazard(pygame.Rect(pw.x + 7, pw.y + 7, pw.w - 14, 5), ACC)
        self.hazard(pygame.Rect(pw.x + 7, pw.bottom - 12, pw.w - 14, 5), ACC)
        if self.power == "confirm":
            self.jp(u"\u8B66\u544A", 22, ACC, pw.centerx, pw.y + 44, center=True)  # 警告
            q = u"\u00bfAPAGAR EL SISTEMA?" if self.pw_action == "poweroff" else u"\u00bfREINICIAR EL SISTEMA?"
            self.text(q, self.f_med, AMB2, pw.centerx, pw.y + 74, center=True)
            if self.pw_action == "reboot":
                self.text("(el equipo entra en modo flash)", self.f_tiny, DIM, pw.centerx, pw.y + 96, center=True)
            bw = 118
            for lbl, idx in ((u"SI", 0), (u"NO", 1)):
                r = pygame.Rect(pw.centerx - bw - 6 + idx * (bw + 12), pw.bottom - 50, bw, 34)
                col = ACC if idx == 0 else BORD; sel = (self.pw_sel == idx)
                if sel:
                    pygame.draw.rect(self.screen, col, r); self.text(lbl, self.f_med, SELTX, r.centerx, r.centery, center=True)
                else:
                    pygame.draw.rect(self.screen, (18, 9, 0), r); pygame.draw.rect(self.screen, col, r, 2)
                    self.text(lbl, self.f_med, col, r.centerx, r.centery, center=True)
                self.prects.append((r, ("pw_confirm", idx)))
        else:
            self.jp(u"\u30B7\u30B9\u30C6\u30E0", 13, ACC, pw.x + 14, pw.y + 14)  # システム
            self.text("SISTEMA", self.f_med, AMB2, pw.x + 14, pw.y + 30)
            for i, (lbl, act, jpl) in enumerate(POWER):
                r = pygame.Rect(pw.x + 16, pw.y + 62 + i * 38, pw.w - 32, 32)
                hz = BORD if act == "cancel" else ACC; sel = (self.pw_sel == i)
                if sel:
                    pygame.draw.rect(self.screen, hz, r); c = SELTX
                else:
                    pygame.draw.rect(self.screen, (18, 9, 0), r); pygame.draw.rect(self.screen, hz, r, 2)
                    c = AMB2 if act == "cancel" else TXT
                if jpl: self.jp(jpl, 13, (SELTX if sel else GRN), r.x + 10, r.centery - 7)
                self.text(lbl, self.f_med, c, r.centerx, r.centery, center=True)
                self.prects.append((r, ("pw_menu", i)))

    def power_choose(self, i):
        act = POWER[i][1]
        if act == "cancel":
            self.power = None
        else:
            self.pw_action = act; self.power = "confirm"; self.pw_sel = 1  # por defecto NO

    def do_power(self, act):
        self.flash(u"Apagando..." if act == "poweroff" else u"Reiniciando...")
        self.power = None; self.draw(); pygame.time.delay(400)
        os.system("sudo -n systemctl %s" % ("poweroff" if act == "poweroff" else "reboot"))

    def power_key(self, e):
        if self.power == "confirm":
            if e.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN): self.pw_sel ^= 1
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.pw_sel == 0: self.do_power(self.pw_action)
                else: self.power = "menu"; self.pw_sel = 0
            elif e.key == pygame.K_ESCAPE: self.power = "menu"; self.pw_sel = 0
            return
        n = len(POWER)
        if e.key in (pygame.K_DOWN, pygame.K_RIGHT): self.pw_sel = (self.pw_sel + 1) % n
        elif e.key in (pygame.K_UP, pygame.K_LEFT): self.pw_sel = (self.pw_sel - 1) % n
        elif e.key in (pygame.K_RETURN, pygame.K_SPACE): self.power_choose(self.pw_sel)
        elif e.key == pygame.K_ESCAPE: self.power = None

    def power_tap(self, pos):
        for r, a in self.prects:
            if r.collidepoint(pos):
                if a[0] == "pw_menu": self.pw_sel = a[1]; self.power_choose(a[1])
                elif a[0] == "pw_confirm":
                    self.pw_sel = a[1]
                    if a[1] == 0: self.do_power(self.pw_action)
                    else: self.power = "menu"; self.pw_sel = 0
                return

    # ---- pantalla de configuracion (brillo / volumen / red) ----
    def _read_int(self, path, default):
        try: return int(open(path).read().strip())
        except Exception: return default

    def get_bright(self): return self._read_int(BL_PATH, 5)
    def set_bright(self, v):
        v = max(1, min(self.bl_max, v))   # min 1: no apagar del todo la pantalla
        try: open(BL_PATH, "w").write(str(v))
        except Exception: self.flash(u"brillo: sin permiso")
        return self.get_bright()

    def get_vol(self):
        try:
            import re
            out = os.popen('amixer sget "%s" 2>/dev/null' % AMIX_CTL).read()
            m = re.search(r"\[(\d+)%\]", out)
            if m: return int(m.group(1))
        except Exception: pass
        return 0
    def set_vol(self, pct):
        pct = max(0, min(100, pct))
        try: os.system('amixer -q sset "%s" %d%% 2>/dev/null' % (AMIX_CTL, pct))
        except Exception: pass
        return pct

    def refresh_net(self):
        ssid = self.ssid or u"---"; sig = u""; ip = u"---"
        try:
            sig = os.popen("nmcli -t -f ACTIVE,SIGNAL d wifi 2>/dev/null"
                           " | awk -F: '$1==\"yes\"{print $2; exit}'").read().strip()
        except Exception: pass
        try:
            parts = os.popen("hostname -I 2>/dev/null").read().strip().split()
            good = [p for p in parts if not p.startswith("169.254") and ":" not in p]
            if good: ip = good[0]
            elif parts: ip = parts[0]
        except Exception: pass
        self.net_cache = (ssid, sig, ip)

    def open_config(self):
        self.bl_max = self._read_int(BL_MAX, 10)
        self.bright = self.get_bright(); self.vol = self.get_vol()
        self.cfg = "menu"; self.cfg_sel = 0

    CFG_ITEMS = [(u"BRILLO", "bright"), (u"VOLUMEN", "vol"), (u"RED", "net"), (u"CERRAR", "close")]
    NET_ITEMS = [(u"RE-ESCANEAR", "rescan"), (u"GESTOR DE RED", "mgr"), (u"VOLVER", "back")]

    def cfg_bar(self, x, y, w, h, val, mx, sel):
        pygame.draw.rect(self.screen, (18, 9, 0), (x, y, w, h))
        pygame.draw.rect(self.screen, BORD, (x, y, w, h), 1)
        n = 10; gap = 2; sw = (w - (n + 1) * gap) // n
        filled = int(round(val * 1.0 / mx * n)) if mx else 0
        for k in range(n):
            bx = x + gap + k * (sw + gap)
            on = k < filled
            col = ((ACC if self.blink else AMB2) if sel else BORD) if on else (40, 20, 0)
            pygame.draw.rect(self.screen, col, (bx, y + 2, sw, h - 4))
        return pygame.Rect(x, y, w, h)

    def draw_config(self):
        self.crects = []
        ov = pygame.Surface((W, H)); ov.set_alpha(190); ov.fill((0, 0, 0)); self.screen.blit(ov, (0, 0))
        pw = pygame.Rect(56, 34, 368, 204); pygame.draw.rect(self.screen, BGD, pw); self.brackets(pw, ACC, 12, 2)
        self.hazard(pygame.Rect(pw.x + 7, pw.y + 7, pw.w - 14, 5), ACC)
        self.hazard(pygame.Rect(pw.x + 7, pw.bottom - 12, pw.w - 14, 5), ACC)
        self.jp(u"\u8A2D\u5B9A", 13, ACC, pw.x + 14, pw.y + 12)  # 設定
        self.text("CONFIGURACION", self.f_med, AMB2, pw.x + 40, pw.y + 12)
        if self.cfg == "net": self.draw_config_net(pw); return
        y0 = pw.y + 48
        for i, (lbl, key) in enumerate(self.CFG_ITEMS):
            r = pygame.Rect(pw.x + 16, y0 + i * 36, pw.w - 32, 32)
            sel = (self.cfg_sel == i)
            brc = (ACC if self.blink else AMB2) if sel else BORD
            pygame.draw.rect(self.screen, (36, 14, 0) if sel else (16, 8, 0), r)
            pygame.draw.rect(self.screen, brc, r, 2)
            self.text(lbl, self.f_sm, AMB2 if sel else TXT, r.x + 12, r.centery - 7)
            if key in ("bright", "vol"):
                val = self.bright if key == "bright" else self.vol
                mx = self.bl_max if key == "bright" else 100
                br = self.cfg_bar(r.right - 150, r.centery - 6, 138, 12, val, mx, sel)
                vs = (u"%d/%d" % (val, mx)) if key == "bright" else (u"%d%%" % val)
                self.text(vs, self.f_tiny, DIM, r.right - 150 - 8, r.centery - 5, right=True)
                self.crects.append((br, ("cfgbar", key)))
            elif key == "net":
                self.text(u"\u25B8 " + (self.ssid or u"---"), self.f_sm, GRN, r.right - 12, r.centery - 7, right=True)
            self.crects.append((r, ("cfg", i)))

    def draw_config_net(self, pw):
        ssid, sig, ip = self.net_cache
        self.text("/ RED", self.f_sm, GRN, pw.right - 16, pw.y + 14, right=True)
        iy = pw.y + 44
        for lab, val in ((u"SSID", ssid), (u"SENAL", (sig + u"%") if sig else u"--"), (u"IP", ip)):
            self.text(lab, self.f_tiny, DIM, pw.x + 20, iy)
            self.text(val, self.f_sm, AMB2, pw.x + 96, iy - 2)
            iy += 22
        y0 = pw.y + 120
        for i, (lbl, key) in enumerate(self.NET_ITEMS):
            r = pygame.Rect(pw.x + 16, y0 + i * 30, pw.w - 32, 26)
            sel = (self.cfg_sel == i)
            brc = (ACC if self.blink else AMB2) if sel else BORD
            pygame.draw.rect(self.screen, (36, 14, 0) if sel else (16, 8, 0), r)
            pygame.draw.rect(self.screen, brc, r, 2)
            self.text(lbl, self.f_sm, AMB2 if sel else TXT, r.centerx, r.centery, center=True)
            self.crects.append((r, ("net", i)))

    def config_choose(self, i):
        key = self.CFG_ITEMS[i][1]
        if key == "net": self.cfg = "net"; self.cfg_sel = 0; self.refresh_net()
        elif key == "close": self.cfg = None

    def config_net_choose(self, i):
        key = self.NET_ITEMS[i][1]
        if key == "back": self.cfg = "menu"; self.cfg_sel = 2
        elif key == "rescan":
            self.flash(u"Re-escaneando..."); os.system("nmcli dev wifi rescan 2>/dev/null")
            self.last_s = 0; self.read_ssid(); self.refresh_net()
        elif key == "mgr":
            self.cfg = None; self.launch(["nm-connection-editor"], u"Red")

    def config_key(self, e):
        if self.cfg == "net":
            n = len(self.NET_ITEMS)
            if e.key in (pygame.K_DOWN, pygame.K_RIGHT): self.cfg_sel = (self.cfg_sel + 1) % n
            elif e.key in (pygame.K_UP, pygame.K_LEFT): self.cfg_sel = (self.cfg_sel - 1) % n
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE): self.config_net_choose(self.cfg_sel)
            elif e.key == pygame.K_ESCAPE: self.cfg = "menu"; self.cfg_sel = 2
            return
        key = self.CFG_ITEMS[self.cfg_sel][1]
        if e.key == pygame.K_DOWN: self.cfg_sel = (self.cfg_sel + 1) % len(self.CFG_ITEMS)
        elif e.key == pygame.K_UP: self.cfg_sel = (self.cfg_sel - 1) % len(self.CFG_ITEMS)
        elif e.key in (pygame.K_LEFT, pygame.K_RIGHT):
            d = 1 if e.key == pygame.K_RIGHT else -1
            if key == "bright": self.bright = self.set_bright(self.bright + d)
            elif key == "vol": self.vol = self.set_vol(self.vol + d * 10)
        elif e.key in (pygame.K_RETURN, pygame.K_SPACE): self.config_choose(self.cfg_sel)
        elif e.key == pygame.K_ESCAPE: self.cfg = None

    def config_tap(self, pos):
        for r, a in self.crects:
            if r.collidepoint(pos):
                if a[0] == "cfgbar":
                    frac = max(0.0, min(1.0, (pos[0] - r.x) * 1.0 / r.w))
                    if a[1] == "bright": self.bright = self.set_bright(int(round(frac * self.bl_max)))
                    else: self.vol = self.set_vol(int(round(frac * 100)))
                    return
                if a[0] == "net": self.cfg_sel = a[1]; self.config_net_choose(a[1]); return
                if a[0] == "cfg": self.cfg_sel = a[1]; self.config_choose(a[1]); return
        return

    # ---- gestor de apps abiertas (ESC en el launcher) ----
    def list_windows(self):
        items = []
        try:
            for ln in os.popen("wmctrl -lp 2>/dev/null").read().splitlines():
                p = ln.split(None, 4)
                if len(p) < 4: continue
                wid, pid = p[0], p[2]
                title = p[4] if len(p) >= 5 else u""
                if "pocket-home" in title: continue   # el propio launcher
                items.append((wid, pid, title or u"(sin titulo)"))
        except Exception: pass
        return items

    def open_tasks(self):
        self.tk_items = self.list_windows(); self.tk_sel = 0
        self._closing = set(); self.tasks = "list"

    def close_task(self, idx):
        if not self.tk_items or idx < 0 or idx >= len(self.tk_items): return
        wid, pid, title = self.tk_items[idx]
        if wid in self._closing and pid.isdigit():
            os.system("kill -9 %s 2>/dev/null" % pid)      # forzar si no cerro al 1er intento
        else:
            os.system("wmctrl -ic %s 2>/dev/null" % wid)   # cierre amable
            self._closing.add(wid)
        time.sleep(0.25)
        self.tk_items = self.list_windows()
        live = set(w for w, _, _ in self.tk_items)
        self._closing = set(w for w in self._closing if w in live)
        if self.tk_sel >= len(self.tk_items): self.tk_sel = max(0, len(self.tk_items) - 1)

    def draw_tasks(self):
        self.tkrects = []
        ov = pygame.Surface((W, H)); ov.set_alpha(190); ov.fill((0, 0, 0)); self.screen.blit(ov, (0, 0))
        pw = pygame.Rect(40, 30, 400, 212); pygame.draw.rect(self.screen, BGD, pw); self.brackets(pw, ACC, 12, 2)
        self.hazard(pygame.Rect(pw.x + 7, pw.y + 7, pw.w - 14, 5), ACC)
        self.hazard(pygame.Rect(pw.x + 7, pw.bottom - 12, pw.w - 14, 5), ACC)
        self.jp(u"\u30BF\u30B9\u30AF", 13, ACC, pw.x + 14, pw.y + 12)  # タスク
        self.text("APPS ABIERTAS", self.f_med, AMB2, pw.x + 46, pw.y + 12)
        if not self.tk_items:
            self.text(u"\u2014 sin apps abiertas \u2014", self.f_sm, DIM, pw.centerx, pw.centery - 6, center=True)
        else:
            y0 = pw.y + 44
            for i, (wid, pid, title) in enumerate(self.tk_items[:5]):
                r = pygame.Rect(pw.x + 16, y0 + i * 30, pw.w - 32, 26)
                sel = (self.tk_sel == i)
                brc = (ACC if self.blink else AMB2) if sel else BORD
                pygame.draw.rect(self.screen, (36, 14, 0) if sel else (16, 8, 0), r)
                pygame.draw.rect(self.screen, brc, r, 2)
                t = title if len(title) <= 38 else title[:37] + u"\u2026"
                self.text(t, self.f_sm, AMB2 if sel else TXT, r.x + 10, r.centery - 7)
                if wid in self._closing:
                    self.text(u"cerrando\u2026", self.f_tiny, ACC, r.right - 10, r.centery - 5, right=True)
                self.tkrects.append((r, i))
        self.text(u"Enter: cerrar  (otra vez: forzar)   \u00b7   ESC: volver",
                  self.f_tiny, DIM, pw.centerx, pw.bottom - 15, center=True)

    def tasks_key(self, e):
        if e.key == pygame.K_ESCAPE: self.tasks = None; return
        n = len(self.tk_items)
        if n == 0: return
        if e.key in (pygame.K_DOWN, pygame.K_RIGHT): self.tk_sel = (self.tk_sel + 1) % n
        elif e.key in (pygame.K_UP, pygame.K_LEFT): self.tk_sel = (self.tk_sel - 1) % n
        elif e.key in (pygame.K_RETURN, pygame.K_SPACE): self.close_task(self.tk_sel)

    def tasks_tap(self, pos):
        for r, i in self.tkrects:
            if r.collidepoint(pos):
                if self.tk_sel == i: self.close_task(i)
                else: self.tk_sel = i
                return

    def quit(self): pygame.quit(); sys.exit(0)

    def loop(self):
        while True:
            if self._pw_req:
                self._pw_req = False
                self.power = None if self.power else "menu"; self.pw_sel = 0
            for e in pygame.event.get():
                if e.type == pygame.QUIT: self.quit()
                elif e.type == pygame.KEYDOWN: self.on_key(e)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1: self.on_tap(e.pos)
            self.draw(); self.clock.tick(12)


if __name__ == "__main__":
    Home().loop()
