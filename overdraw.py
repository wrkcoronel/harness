"""
Overdraw - ferramenta de desenho sobre a tela, estilo Excalidraw.

Aperte o atalho global (padrao F8) para abrir/fechar o Overdraw.
Ao abrir, a tela atual e capturada e voce desenha por cima dela.
Pela barra lateral voce pode trocar o fundo por uma cor lisa.

Funciona somente no Windows.
"""
import ctypes
import math
import os
import queue
import sys
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import colorchooser, font as tkfont, messagebox

from PIL import ImageGrab, ImageTk

VERSION = "1.3.0"  # mesma versao do scripts/overdraw.iss e da tag da release no GitHub
REPO = "wrkcoronel/overdraw"
UI_FONT = "Segoe UI"

# ----------------------------------------------------------------- config
HOTKEY = "F8"  # exemplos: "F8", "ctrl+shift+d", "ctrl+alt+q"
SAVE_DIR = os.path.join(os.path.expanduser("~"), "Pictures", "Overdraw")

COLORS = ["#e03131", "#f08c00", "#fcc419", "#2f9e44",
          "#1971c2", "#9c36b5", "#ffffff", "#1e1e1e"]
# tamanhos iniciais e presets (Fino/Medio/Grosso) por ferramenta
DEFAULT_SIZE = 4
TOOL_SIZES = {"marker": 16, "text": 24, "eraser": 12, "laser": 14, "blur": 12}  # blur: tamanho do bloco
PRESETS = {"text": (16, 24, 36), "eraser": (6, 12, 24)}
# limites e passo do Ctrl+scroll: (min, max, passo)
SIZE_LIMITS = {"text": (8, 200, 2), "marker": (2, 120, 2), "eraser": (2, 200, 2), "laser": (2, 120, 2),
               "blur": (4, 60, 2)}
DEFAULT_LIMITS = (1, 80, 1)
ROT_STEP = 15  # graus por passo (Shift+scroll e Shift ao girar)
BG_PRESETS = [("Branco", "#ffffff"), ("Escuro", "#1e1e1e"), ("Verde", "#0b8f3c")]

TOOLS = [  # (id, rotulo, tecla)
    ("select", "↖  Selecionar / mover", "v"),
    ("rect", "▭  Retângulo", "r"),
    ("diamond", "◇  Losango", "d"),
    ("ellipse", "◯  Elipse", "o"),
    ("arrow", "→  Seta", "a"),
    ("line", "╱  Linha", "l"),
    ("pen", "✎  Caneta", "p"),
    ("text", "T  Texto", "t"),
    ("eraser", "⌫  Borracha", "e"),
    ("laser", "◉  Laser", "k"),
    ("triangle", "△  Triângulo", "g"),
    ("marker", "▬  Marca-texto", "m"),
    ("snip", "✂  Print da área", "s"),
    ("picker", "◐  Conta-gotas", "i"),
    ("blur", "▒  Embaçar (censurar)", "b"),
]

# atalhos numericos e extras, iguais aos do Excalidraw
TOOL_ALT = {"1": "select", "2": "rect", "3": "diamond", "4": "ellipse", "5": "arrow",
            "6": "line", "7": "pen", "x": "pen", "8": "text", "0": "eraser"}
TOOL_NUM = {t: n for n, t in TOOL_ALT.items() if n.isdigit()}
SHAPES = ("rect", "diamond", "ellipse", "triangle")  # ficam agrupadas num botao so
NO_SIZE = ("select", "snip", "picker")  # ferramentas sem espessura/tamanho
ICON = {"select": "selecionar", "rect": "retangulo", "diamond": "losango", "ellipse": "elipse",
        "arrow": "seta", "line": "linha", "pen": "caneta", "text": "texto", "eraser": "borracha",
        "laser": "laser", "triangle": "triangulo", "marker": "marca-texto", "snip": "capturar",
        "picker": "conta-gotas", "blur": "mistura"}
GRID_ORDER = ["select", "pen", "marker", "line", "arrow", "shape", "text", "eraser", "laser", "blur",
              "picker", "snip"]
TIMER_PRESETS = (1, 2, 5, 10, 15, 20, 30, 45, 60)  # minutos no menu do temporizador
MARKER_STIPPLE = "gray25"  # quanto do marca-texto cobre a tela: gray12 (leve), gray25, gray50 (forte)
LASER_HOLD = 1.0  # segundos que o traco fica visivel depois de soltar o mouse
LASER_FADE = 0.6  # segundos que ele leva para sumir

# estilo Windows 11 (tema escuro)
PANEL = "#202020"
PANEL_BTN = "#2d2d2d"
PANEL_HOVER = "#3a3a3a"
PANEL_ACTIVE = "#0078d4"  # azul de destaque do Windows
PANEL_BORDER = "#454545"
PANEL_FG = "#ffffff"
PANEL_MUTED = "#a0a0a0"
HELP_URL = f"https://github.com/{REPO}#readme"
LOUPE_PIXELS = 15  # lado (em pixels da tela) da area ampliada pelo conta-gotas; use numero impar
LOUPE_ZOOM = 10    # aumento: o circulo tem LOUPE_PIXELS * LOUPE_ZOOM px de diametro


# ----------------------------------------------------------------- monitor
def active_monitor_rect():
    """Retorna (x0, y0, x1, y1) do monitor onde o mouse esta."""
    return _monitor_win()


def _monitor_win():
    from ctypes import wintypes
    user32 = ctypes.windll.user32

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    pt = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    user32.MonitorFromPoint.restype = wintypes.HANDLE
    user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
    hmon = user32.MonitorFromPoint(pt, 2)  # MONITOR_DEFAULTTONEAREST
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    user32.GetMonitorInfoW(hmon, ctypes.byref(info))
    r = info.rcMonitor
    return r.left, r.top, r.right, r.bottom


# ----------------------------------------------------------------- embacar
def blur_region(img, block):
    """Mosaico estilo TV: blocos quadrados de `block` px, cada um com a cor media da area."""
    from PIL import Image
    w, h = img.size
    block = max(2, min(int(block), max(2, min(w, h) // 2)))
    small = img.convert("RGB").resize((max(1, round(w / block)), max(1, round(h / block))),
                                      Image.Resampling.BOX)
    return ImageTk.PhotoImage(small.resize((w, h), Image.Resampling.NEAREST))


# ----------------------------------------------------------------- erros
def log_exception():
    """Grava o traceback atual em %LOCALAPPDATA%\\Overdraw\\erro.log. Nunca levanta erro."""
    try:
        import traceback
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        os.makedirs(os.path.join(base, "Overdraw"), exist_ok=True)
        with open(os.path.join(base, "Overdraw", "erro.log"), "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n" + traceback.format_exc() + "\n")
    except Exception:
        pass


def notify_error(msg):
    """Mostra o erro na bandeja, para nao falhar em silencio."""
    if _tray is not None:
        try:
            _tray.notify(msg, "Overdraw")
        except Exception:
            pass


# ----------------------------------------------------------------- hotkey
def parse_hotkey(text):
    mods = {"alt": 0x1, "ctrl": 0x2, "shift": 0x4, "win": 0x8}
    mod, vk = 0x4000, None  # 0x4000 = MOD_NOREPEAT
    for part in text.lower().replace(" ", "").split("+"):
        if part in mods:
            mod |= mods[part]
        elif part.startswith("f") and part[1:].isdigit():
            vk = 0x6F + int(part[1:])
        elif len(part) == 1:
            vk = ord(part.upper())
        else:
            raise ValueError(f"Tecla desconhecida: {part}")
    if vk is None:
        raise ValueError("Atalho sem tecla principal")
    return mod, vk


def start_hotkey_thread(q, ok_event, result):
    def run():
        user32 = ctypes.windll.user32
        mod, vk = parse_hotkey(HOTKEY)
        result["ok"] = bool(user32.RegisterHotKey(None, 1, mod, vk))
        ok_event.set()
        if not result["ok"]:
            return
        msg = ctypes.wintypes.MSG()
        while True:
            r = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if r == 0:  # WM_QUIT
                break
            if r == -1:  # erro: nao gira em falso, registra e tenta de novo
                log_exception()
                time.sleep(0.5)
                continue
            if msg.message == 0x0312:  # WM_HOTKEY
                q.put("toggle")

    threading.Thread(target=run, daemon=True).start()


# ------------------------------------------------------- area de transferencia
def clipboard_copy(img, hwnd=None):
    """Copia a imagem para a area de transferencia, sem salvar arquivo."""
    import io
    from ctypes import wintypes
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "BMP")
    data = buf.getvalue()[14:]  # CF_DIB = BMP sem o cabecalho de arquivo
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    k32.GlobalAlloc.restype = wintypes.HGLOBAL
    k32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    k32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    k32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    u32.OpenClipboard.argtypes = [wintypes.HWND]
    u32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    u32.SetClipboardData.restype = wintypes.HANDLE
    for _ in range(10):  # outro programa pode estar com a area de transferencia aberta
        if u32.OpenClipboard(hwnd):
            break
        time.sleep(0.05)
    else:
        return False
    try:
        u32.EmptyClipboard()
        h = k32.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
        if not h:
            return False
        ctypes.memmove(k32.GlobalLock(h), data, len(data))
        k32.GlobalUnlock(h)
        if not u32.SetClipboardData(8, h):  # CF_DIB
            k32.GlobalFree(h)
            return False
        return True
    finally:
        u32.CloseClipboard()


# ----------------------------------------------------------------- app
class Overdraw:
    def __init__(self, root):
        self.root = root
        self.q = queue.Queue()

        self.tool = "pen"
        self.color = COLORS[0]
        self.sizes = {t: DEFAULT_SIZE for t, _, _ in TOOLS}
        self.sizes.update(TOOL_SIZES)
        self.size_job = None
        self.preview_job = None
        self.fill = False
        self.bg_color = None  # None = captura da tela

        self.meta = {}  # id -> (tipo, opcoes)
        self.history = [[]]
        self.hidx = 0
        self.cur = None
        self.start = (0, 0)
        self.pts = []
        self.selected = None
        self.moved = False
        self.last = (0, 0)
        self.rot = None  # giro em andamento
        self.snip_item = None  # retangulo do print de area
        self.popup = None  # miniatura do ultimo print
        self.elem_clip = None  # forma copiada (Ctrl+C / Ctrl+X)
        self.laser_strokes = []  # tracos da caneta que some
        self.laser_cur = None
        self.laser_job = None
        self.rot_handle = None  # posicao da alca de giro
        self.res_handles = []  # alcas de redimensionar: (lado, x, y)
        self.resz = None  # redimensionamento em andamento
        self.text_widget = None
        self.text_pos = None
        self.shot = None
        self.shot_img = None  # captura original (PIL), usada pelo embacador
        self.blur_item = None  # retangulo tracejado enquanto arrasta
        self.prev_tool = "pen"  # ferramenta de antes do conta-gotas
        self.sidebar_visible = True
        self.last_shape = "rect"  # ultima forma usada (aparece no botao Formas)
        self.timer_win = None  # janelinha do cronometro (None = escondido)
        self.timer_lbl = None
        self.timer_job = None
        self.timer_running = False
        self.timer_t0 = 0.0  # instante em que a contagem atual comecou
        self.timer_acc = 0.0  # segundos acumulados antes da pausa
        self.timer_mode = "up"  # "up" = cronometro, "down" = temporizador regressivo
        self.timer_total = 300.0  # duracao do temporizador, em segundos
        self.timer_done = False
        self.timer_blink = 0
        self.timer_drag_from = (0, 0)
        self.timer_moved = False
        self.loupe_job = None
        self.loupe_pos = (0, 0)
        self.loupe_photo = None

        root.withdraw()
        root.configure(bg="black")
        self.canvas = tk.Canvas(root, highlightthickness=0, bg="black", cursor="crosshair")
        self.canvas.pack(fill="both", expand=True)
        self.bg_item = self.canvas.create_image(0, 0, anchor="nw", tags="bg")

        self.build_sidebar()
        self.bind_events()
        self.set_tool("pen")
        self.poll()

    # ------------------------------------------------------------ sidebar
    def icon(self, name):
        """Icone PNG da barra (assets/ui/png). Devolve None se o arquivo nao existir."""
        if name not in self.icons:
            try:
                self.icons[name] = tk.PhotoImage(file=resource_path(os.path.join("assets", "ui", "png", f"{name}.png")))
            except tk.TclError:
                self.icons[name] = None
        return self.icons[name]

    def build_sidebar(self):
        self.side = tk.Frame(self.canvas, bg=PANEL, padx=10, pady=10,
                             highlightthickness=1, highlightbackground=PANEL_BORDER)
        self.side.place(x=12, y=12, anchor="nw")
        self.icons = {}
        self.blank = tk.PhotoImage(width=1, height=1)
        self.tip_job = None
        self.tip_lbl = None
        info = {t: (self.tool_label(n), k) for t, n, k in TOOLS}

        def hover(b):
            b.bind("<Enter>", lambda e: b.cget("bg") == PANEL_BTN and b.configure(bg=PANEL_HOVER))
            b.bind("<Leave>", lambda e: b.cget("bg") == PANEL_HOVER and b.configure(bg=PANEL_BTN))

        def tip_hide(e=None):
            if self.tip_job:
                self.root.after_cancel(self.tip_job)
                self.tip_job = None
            if self.tip_lbl is not None:
                self.tip_lbl.destroy()
                self.tip_lbl = None

        def tip(b, text):
            def show():
                tip_hide()
                lb = tk.Label(self.canvas, text=text, bg=PANEL_BTN, fg=PANEL_FG, font=(UI_FONT, 9),
                              padx=8, pady=3, highlightthickness=1, highlightbackground=PANEL_BORDER)
                lb.place(x=self.side.winfo_x() + self.side.winfo_width() + 6,
                         y=b.winfo_rooty() - self.canvas.winfo_rooty() + 2)
                self.tip_lbl = lb
            b.bind("<Enter>", lambda e: (tip_hide(), setattr(self, "tip_job", self.root.after(400, show))), add="+")
            b.bind("<Leave>", tip_hide, add="+")
            b.bind("<ButtonPress-1>", tip_hide, add="+")

        def ibtn(parent, name, cmd, text, w=34, h=30):
            img = self.icon(name)
            b = tk.Button(parent, image=img, command=cmd, width=w, height=h, bg=PANEL_BTN,
                          activebackground=PANEL_ACTIVE, relief="flat", bd=0, highlightthickness=0,
                          cursor="hand2", takefocus=0)
            if img is None:  # sem icone: mostra as iniciais
                b.configure(image=self.blank, text=text[:2], compound="center", fg=PANEL_FG)
            hover(b)
            tip(b, text)
            return b

        def sep():
            tk.Frame(self.side, bg=PANEL_BORDER, height=1).pack(fill="x", pady=8)

        # ferramentas: grade de 4 colunas, so icones
        grid = tk.Frame(self.side, bg=PANEL)
        grid.pack()
        self.tool_btns = {}
        for i, tid in enumerate(GRID_ORDER):
            if tid == "shape":
                text = "Formas   R · D · O · G"
                b = ibtn(grid, ICON["rect"], lambda: self.set_tool(self.last_shape), text)
            else:
                name, key = info[tid]
                num = f" · {TOOL_NUM[tid]}" if tid in TOOL_NUM else ""
                b = ibtn(grid, ICON[tid], lambda t=tid: self.set_tool(t), f"{name}   {key.upper()}{num}")
            b.grid(row=i // 4, column=i % 4, padx=3, pady=2)
            self.tool_btns[tid] = b

        sep()
        # cores: uma fileira
        row = tk.Frame(self.side, bg=PANEL)
        row.pack()
        self.color_btns = {}
        for c in COLORS:
            b = tk.Button(row, image=self.blank, width=12, height=12, bg=c, activebackground=c,
                          relief="flat", bd=0, highlightthickness=2, highlightbackground=c,
                          highlightcolor=c, cursor="hand2", takefocus=0,
                          command=lambda c=c: self.set_color(c))
            b.pack(side="left", padx=1)
            self.color_btns[c] = b
        more = tk.Button(row, image=self.blank, text="+", compound="center", width=12, height=12,
                         bg=PANEL_BTN, fg=PANEL_FG, activebackground=PANEL_ACTIVE, relief="flat", bd=0,
                         highlightthickness=2, highlightbackground=PANEL_BTN, cursor="hand2",
                         takefocus=0, font=(UI_FONT, 9, "bold"), command=self.pick_color)
        more.pack(side="left", padx=1)
        tip(more, "Outra cor…")

        # opcoes que dependem da ferramenta (refresh_ui mostra ou esconde)
        self.opts = tk.Frame(self.side, bg=PANEL)
        self.opts.pack(fill="x")
        self.shape_row = tk.Frame(self.opts, bg=PANEL)
        self.shape_btns = {}
        for t in SHAPES:
            name, key = info[t]
            b = ibtn(self.shape_row, ICON[t], lambda t=t: self.set_tool(t), f"{name}   {key.upper()}", 28, 28)
            b.pack(side="left", padx=2)
            self.shape_btns[t] = b
        self.fill_btn = ibtn(self.shape_row, "preencher", self.toggle_fill, "Preencher formas", 28, 28)
        self.fill_btn.pack(side="left", padx=2)
        self.size_lbl = tk.Label(self.opts, text="", bg=PANEL, fg=PANEL_MUTED,
                                 font=(UI_FONT, 8, "bold"), anchor="w")

        sep()
        # acoes: uma fileira
        row = tk.Frame(self.side, bg=PANEL)
        row.pack()
        acts = [("desfazer", self.undo, "Desfazer   Ctrl+Z"), ("refazer", self.redo, "Refazer   Ctrl+Y"),
                ("cronometro", self.toggle_timer, "Cronômetro   Ctrl+T"),
                ("temporizador", None, "Temporizador"),
                ("quadro-verde", None, "Fundo"), ("ajuda", self.open_help, "Ajuda e atalhos")]
        for name, cmd, text in acts:
            b = ibtn(row, name, cmd, text, 26, 28)
            b.pack(side="left", padx=1)
            if name == "quadro-verde":
                b.configure(command=lambda b=b: self.bg_menu(b))
            elif name == "temporizador":
                b.configure(command=lambda b=b: self.countdown_menu(b))
        self.refresh_ui()

    def tool_label(self, rotulo):
        """Tira o simbolo do inicio do rotulo (ex.: '✎  Caneta' -> 'Caneta')."""
        return rotulo.strip().split("  ")[-1].strip()

    def bg_menu(self, b):
        m = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=PANEL_FG, activebackground=PANEL_ACTIVE,
                    activeforeground="white", bd=0, font=(UI_FONT, 10))
        m.add_command(label="Tela capturada", command=lambda: self.set_bg(None))
        for name, c in BG_PRESETS:
            m.add_command(label=name, command=lambda c=c: self.set_bg(c))
        m.add_separator()
        m.add_command(label="Outra cor…", command=self.pick_bg)
        m.tk_popup(b.winfo_rootx() + b.winfo_width() + 6, b.winfo_rooty())
    def open_help(self):
        """Abre o repositorio (README com atalhos e instrucoes) e fecha o desenho."""
        self.hide()
        webbrowser.open(HELP_URL)

    def refresh_ui(self):
        if self.tool in SHAPES:
            self.last_shape = self.tool
        for t, b in self.tool_btns.items():
            on = self.tool in SHAPES if t == "shape" else t == self.tool
            b.configure(bg=PANEL_ACTIVE if on else PANEL_BTN)
        img = self.icon(ICON[self.last_shape])
        if img is not None:
            self.tool_btns["shape"].configure(image=img)
        for t, b in self.shape_btns.items():
            b.configure(bg=PANEL_ACTIVE if t == self.tool else PANEL_BTN)
        self.fill_btn.configure(bg=PANEL_ACTIVE if self.fill else PANEL_BTN)
        for c, b in self.color_btns.items():
            edge = "white" if c == self.color else PANEL_BORDER if c == "#1e1e1e" else c  # preto some no painel
            b.configure(highlightbackground=edge, highlightcolor=edge)
        kind = "TAMANHO DO TEXTO" if self.tool == "text" else \
               "TAMANHO DA BORRACHA" if self.tool == "eraser" else \
               "TAMANHO DO BLOCO" if self.tool == "blur" else "ESPESSURA"
        self.size_lbl.configure(text=f"{kind}  ·  {self.width}")
        # so mostra o que a ferramenta atual usa
        self.shape_row.pack_forget()
        self.size_lbl.pack_forget()
        if self.tool in SHAPES:
            self.shape_row.pack(pady=(8, 0))
        if self.tool not in NO_SIZE:
            self.size_lbl.pack(fill="x", pady=(8, 0))
        # frame sem filhos nao encolhe sozinho: fixa altura minima quando vazio
        vazio = self.tool not in SHAPES and self.tool in NO_SIZE
        self.opts.pack_propagate(not vazio)
        if vazio:
            self.opts.configure(height=1)
    # ------------------------------------------------------------ settings
    def set_tool(self, t):
        self.commit_text()
        self.loupe_hide()
        if t == "picker" and self.tool != "picker":
            self.prev_tool = self.tool
        self.tool = t
        self.selected = None
        self.canvas.configure(cursor="arrow" if t == "select" else
                              "xterm" if t == "text" else
                              "target" if t == "picker" else "crosshair")
        if t == "picker":
            c = self.canvas
            self.loupe_pos = (c.winfo_pointerx() - c.winfo_rootx(), c.winfo_pointery() - c.winfo_rooty())
            self.root.after_idle(self.loupe_draw)
        self.refresh_ui()

    def set_color(self, c):
        self.color = c
        self.refresh_ui()
        i = self.selected
        if self.tool == "select" and i and self.canvas.type(i):
            self.recolor(i, c)

    def recolor(self, i, c):
        kind, opts = self.meta[i]
        if kind in ("line", "text"):
            new = {"fill": c}
        else:  # retangulo, elipse, poligono: contorno (e preenchimento, se tiver)
            new = {"outline": c}
            if opts.get("fill"):
                new["fill"] = c
        opts.update(new)
        self.canvas.itemconfigure(i, **new)
        self.checkpoint()

    @property
    def width(self):
        return self.sizes[self.tool]

    @width.setter
    def width(self, value):
        self.sizes[self.tool] = value

    def presets(self):
        return PRESETS.get(self.tool, ())

    def set_width(self, w):
        self.width = w
        if self.text_widget is not None and self.tool == "text":
            self.resize_text_widget(w)
        self.refresh_ui()

    # ------------------------------------------------------------ ctrl+scroll
    def on_ctrl_wheel(self, e):
        return self.on_ctrl_wheel_steps(1 if e.delta > 0 else -1)

    def on_ctrl_wheel_steps(self, steps):
        if self.tool in ("snip", "picker"):
            return "break"
        if self.tool == "select":
            if self.selected and self.canvas.type(self.selected):
                self.resize_selected(steps)
            return "break"
        lo, hi, step = SIZE_LIMITS.get(self.tool, DEFAULT_LIMITS)
        new = max(lo, min(hi, self.width + steps * step))
        if new != self.width:
            self.set_width(new)
        self.show_size_preview()
        return "break"

    def on_shift_wheel_steps(self, steps):
        if self.tool == "select" and self.selected and self.canvas.type(self.selected):
            self.rotate_selected(steps * ROT_STEP)
        return "break"

    def resize_text_widget(self, size):
        x, y, _, color = self.text_pos
        self.text_pos = (x, y, size, color)
        self.canvas.itemconfigure(self.text_widget, font=(UI_FONT, size))

    def resize_selected(self, steps):
        i = self.selected
        kind, opts = self.meta[i]
        if kind == "text":
            fam, size = opts["font"][0], opts["font"][1]
            lo, hi, step = SIZE_LIMITS["text"]
            opts["font"] = (fam, max(lo, min(hi, size + steps * step)))
            self.canvas.itemconfigure(i, font=opts["font"])
            msg = f"Texto: {opts['font'][1]}"
        else:
            lo, hi, step = DEFAULT_LIMITS
            if opts.get("stipple"):  # marca-texto
                lo, hi, step = SIZE_LIMITS["marker"]
            w = max(lo, min(hi, float(opts.get("width", 1)) + steps * step))
            opts["width"] = w
            upd = {"width": w}
            if opts.get("arrow"):
                opts["arrowshape"] = upd["arrowshape"] = (6 + 3 * w, 8 + 3 * w, 3 + 1.5 * w)
            self.canvas.itemconfigure(i, **upd)
            msg = f"Espessura: {w:g}"
        self.canvas.delete("selbox")
        self.show_selection()
        self.flash_label(msg)
        self.schedule_checkpoint()

    def schedule_checkpoint(self):
        # agrupa varios passos do scroll em um unico desfazer
        if self.size_job:
            self.root.after_cancel(self.size_job)
        self.size_job = self.root.after(500, self.end_resize)

    def end_resize(self):
        self.size_job = None
        self.checkpoint()

    def show_size_preview(self):
        c = self.canvas
        c.delete("preview")
        px = c.winfo_pointerx() - c.winfo_rootx()
        py = c.winfo_pointery() - c.winfo_rooty()
        w = self.width
        if self.tool == "text":
            c.create_text(px + 14, py, text="Aa", fill=self.color, anchor="w",
                          font=(UI_FONT, w), tags="preview")
        elif self.tool == "blur":
            c.create_rectangle(px - w, py - w, px + w, py + w, outline="#e03131", width=2,
                               tags="preview")
        else:
            r = max(w / 2, 1)
            c.create_oval(px - r, py - r, px + r, py + r, tags="preview",
                          outline="#888888" if self.tool == "eraser" else self.color,
                          fill="" if self.tool == "eraser" else self.color,
                          stipple=MARKER_STIPPLE if self.tool == "marker" else "")
        self.flash_label(f"{self.size_lbl.cget('text').split('  ·  ')[0].capitalize()}: {w}",
                         px, py)
        if self.preview_job:
            self.root.after_cancel(self.preview_job)
        self.preview_job = self.root.after(700, lambda: c.delete("preview"))

    def flash_label(self, msg, px=None, py=None):
        c = self.canvas
        c.delete("sizelbl")
        if px is None:
            px = c.winfo_pointerx() - c.winfo_rootx()
            py = c.winfo_pointery() - c.winfo_rooty()
        c.create_text(px + 16, py + 22, text=msg, anchor="nw", fill="white",
                      font=(UI_FONT, 10, "bold"), tags=("sizelbl", "sizelbl_t"))
        bx = c.bbox("sizelbl_t")
        c.create_rectangle(bx[0] - 6, bx[1] - 3, bx[2] + 6, bx[3] + 3, fill="#232329",
                           outline="", tags="sizelbl")
        c.tag_raise("sizelbl_t")
        if getattr(self, "lbl_job", None):
            self.root.after_cancel(self.lbl_job)
        self.lbl_job = self.root.after(900, lambda: c.delete("sizelbl"))

    def toggle_fill(self):
        self.fill = not self.fill
        self.refresh_ui()

    def with_dialog(self, fn):
        self.root.attributes("-topmost", False)
        try:
            return fn()
        finally:
            self.root.attributes("-topmost", True)
            self.root.focus_force()

    def pick_color(self):
        c = self.with_dialog(lambda: colorchooser.askcolor(color=self.color, parent=self.root)[1])
        if c:
            self.set_color(c)

    def pick_bg(self):
        c = self.with_dialog(lambda: colorchooser.askcolor(parent=self.root)[1])
        if c:
            self.set_bg(c)

    def set_bg(self, color):
        self.bg_color = color
        if color is None and self.shot is not None:
            self.canvas.itemconfigure(self.bg_item, image=self.shot, state="normal")
            self.canvas.configure(bg="black")
        else:
            self.canvas.itemconfigure(self.bg_item, state="hidden")
            self.canvas.configure(bg=color or "#ffffff")

    # ------------------------------------------------------------ show/hide
    def poll(self):
        try:
            while True:
                msg = self.q.get_nowait()
                if msg == "quit":
                    self.quit()
                    return
                try:
                    if msg == "snip":
                        self.start_snip()
                    elif msg == "timer":
                        self.toggle_timer()
                    elif msg == "countdown":
                        self.open_timer("down")
                    else:
                        self.toggle()
                except Exception:
                    # nao deixa um erro derrubar o loop do atalho
                    self.log_error()
                    notify_error("Não consegui abrir o desenho. Detalhes em %LOCALAPPDATA%\\Overdraw\\erro.log")
                    try:
                        self.root.withdraw()
                    except Exception:
                        pass
        except queue.Empty:
            pass
        except Exception:
            log_exception()
        finally:
            # sempre reagenda: se o loop parar, o app fica vivo mas surdo ao atalho
            self.root.after(40, self.poll)

    def log_error(self):
        log_exception()

    def toggle(self):
        if self.root.state() == "withdrawn":
            self.show()
        else:
            self.hide()

    def show(self):
        x0, y0, x1, y1 = active_monitor_rect()
        img = ImageGrab.grab(bbox=(x0, y0, x1, y1), all_screens=True)
        self.shot = ImageTk.PhotoImage(img)
        self.shot_img = img
        self.canvas.itemconfigure(self.bg_item, image=self.shot)  # a captura antiga ja foi descartada
        self.clear(record=False)
        self.history, self.hidx = [[]], 0
        self.set_bg(self.bg_color)
        w, h = x1 - x0, y1 - y0
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.geometry(f"{w}x{h}{x0:+d}{y0:+d}")
        self.root.deiconify()
        self.root.update_idletasks()
        # garante a posicao exata em pixels fisicos (multi-monitor / DPI)
        hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
        ctypes.windll.user32.SetWindowPos(hwnd, -1, x0, y0, w, h, 0x0040)  # HWND_TOPMOST, SHOWWINDOW
        self.root.update()
        if self.timer_win is not None:  # o desenho cobre a tela toda; traz o cronometro para cima
            self.timer_win.lift()
            self.timer_win.attributes("-topmost", True)
        self.root.focus_force()
        self.canvas.focus_set()

    def hide(self):
        self.commit_text()
        self.laser_clear()
        self.root.withdraw()

    def quit(self):
        stop_tray()
        self.root.destroy()
        os._exit(0)

    # ------------------------------------------------------------ timer
    def timer_elapsed(self):
        return self.timer_acc + (time.monotonic() - self.timer_t0 if self.timer_running else 0.0)

    def toggle_timer(self):
        """Ctrl+T: mostra ou esconde o cronometro."""
        if self.timer_win is not None:
            self.close_timer()
        else:
            self.open_timer("up")

    def close_timer(self):
        if self.timer_job:
            self.root.after_cancel(self.timer_job)
        self.timer_job = None
        self.timer_win.destroy()
        self.timer_win = self.timer_lbl = None

    def open_timer(self, mode, total=None):
        """Abre (ou reinicia) a janelinha como cronometro ("up") ou temporizador ("down").
        Ela e uma janela propria, sempre no topo, visivel mesmo com o desenho fechado."""
        if total is not None:
            self.timer_total = float(total)
        self.timer_mode = mode
        self.timer_acc, self.timer_t0, self.timer_running = 0.0, time.monotonic(), True
        self.timer_done, self.timer_blink = False, 0
        if self.timer_win is not None:
            self.timer_lbl.configure(bg=PANEL)
            self.timer_tick()
            return
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=PANEL_BORDER)
        lb = tk.Label(win, text="00:00", bg=PANEL, fg=PANEL_FG, font=(UI_FONT, 28, "bold"),
                      padx=18, pady=6, cursor="fleur")
        lb.pack(padx=1, pady=1)
        lb.bind("<ButtonPress-1>", self.timer_press)
        lb.bind("<B1-Motion>", self.timer_drag)
        lb.bind("<ButtonRelease-1>", self.timer_release)
        lb.bind("<ButtonPress-3>", self.timer_menu)
        win.update_idletasks()
        x0, y0, x1, _ = active_monitor_rect()
        win.geometry(f"+{x1 - win.winfo_reqwidth() - 24}+{y0 + 24}")
        self.timer_win, self.timer_lbl = win, lb
        self.timer_tick()

    def timer_menu(self, e):
        m = tk.Menu(self.timer_win, tearoff=0)
        m.add_command(label="Zerar", command=self.timer_reset)
        m.add_separator()
        m.add_command(label="Cronômetro", command=lambda: self.open_timer("up"))
        sub = tk.Menu(m, tearoff=0)
        for mins in TIMER_PRESETS:
            sub.add_command(label=f"{mins} min" if mins < 60 else "1 hora",
                            command=lambda s=mins * 60: self.open_timer("down", s))
        m.add_cascade(label="Temporizador", menu=sub)
        if self.timer_mode == "down":
            m.add_command(label="+1 min", command=lambda: self.timer_adjust(60))
            m.add_command(label="−1 min", command=lambda: self.timer_adjust(-60))
        m.add_separator()
        m.add_command(label="Fechar", command=self.close_timer)
        m.tk_popup(e.x_root, e.y_root)

    def countdown_menu(self, b):
        """Menu do botao Temporizador da barra: escolhe a duracao e comeca."""
        m = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=PANEL_FG, activebackground=PANEL_ACTIVE,
                    activeforeground="white", bd=0, font=(UI_FONT, 10))
        for mins in TIMER_PRESETS:
            m.add_command(label=f"{mins} min" if mins < 60 else "1 hora",
                          command=lambda s=mins * 60: self.open_timer("down", s))
        m.tk_popup(b.winfo_rootx() + b.winfo_width() + 6, b.winfo_rooty())

    def timer_adjust(self, delta):
        self.timer_total = max(60.0, self.timer_total + delta)
        if self.timer_done and self.timer_total > self.timer_elapsed():  # ganhou tempo: volta a contar
            self.timer_done, self.timer_blink = False, 0
            self.timer_t0, self.timer_running = time.monotonic(), True
            self.timer_lbl.configure(bg=PANEL)
        self.timer_tick()

    def timer_finish(self):
        self.timer_done, self.timer_running = True, False
        self.timer_acc = self.timer_total
        self.timer_blink = 30  # ~6 s piscando
        try:
            ctypes.windll.user32.MessageBeep(0x40)
        except Exception:
            pass

    def timer_tick(self):
        lb = self.timer_lbl
        if lb is None:
            return
        if self.timer_job:  # evita duas contagens em paralelo
            self.root.after_cancel(self.timer_job)
        el = self.timer_elapsed()
        if self.timer_mode == "down":
            if not self.timer_done and el >= self.timer_total:
                self.timer_finish()
            s = 0 if self.timer_done else math.ceil(self.timer_total - el)
        else:
            s = int(el)
        h, m, sec = s // 3600, s % 3600 // 60, s % 60
        fg = PANEL_FG if self.timer_running else PANEL_MUTED
        bg = PANEL
        if self.timer_done:
            fg = "#ff6b6b"
            if self.timer_blink > 0:
                self.timer_blink -= 1
                bg = "#e03131" if self.timer_blink % 2 else PANEL
                fg = "white" if self.timer_blink % 2 else fg
        lb.configure(text=f"{h}:{m:02d}:{sec:02d}" if h else f"{m:02d}:{sec:02d}", fg=fg, bg=bg)
        self.timer_job = self.root.after(200, self.timer_tick)

    def timer_press(self, e):
        self.timer_drag_from = (e.x_root, e.y_root)
        self.timer_moved = False

    def timer_drag(self, e):
        win = self.timer_win
        dx, dy = e.x_root - self.timer_drag_from[0], e.y_root - self.timer_drag_from[1]
        if not self.timer_moved and abs(dx) + abs(dy) < 4:
            return
        self.timer_moved = True
        self.timer_drag_from = (e.x_root, e.y_root)
        win.geometry(f"+{win.winfo_x() + dx}+{win.winfo_y() + dy}")

    def timer_release(self, e):
        if self.timer_moved:  # foi arrastar, nao clicar
            return
        if self.timer_done:  # temporizador acabou: clique recomeca
            self.open_timer("down")
            return
        if self.timer_running:
            self.timer_acc = self.timer_elapsed()
            self.timer_running = False
        else:
            self.timer_t0, self.timer_running = time.monotonic(), True
        self.timer_tick()

    def timer_reset(self):
        self.timer_acc, self.timer_t0 = 0.0, time.monotonic()
        self.timer_done, self.timer_blink = False, 0
        self.timer_lbl.configure(bg=PANEL)
        self.timer_tick()
    def toast(self, msg):
        lb = tk.Label(self.canvas, text=msg, bg="#2f9e44", fg="white",
                      font=(UI_FONT, 11, "bold"), padx=14, pady=8)
        lb.place(relx=0.5, y=24, anchor="n")
        self.root.after(2500, lb.destroy)

    # ------------------------------------------------------------ events
    def bind_events(self):
        c = self.canvas
        c.bind("<ButtonPress-1>", self.on_press)
        c.bind("<B1-Motion>", self.on_drag)
        c.bind("<ButtonRelease-1>", self.on_release)
        c.bind("<Motion>", self.on_motion)
        c.bind("<Leave>", lambda e: self.loupe_hide())
        c.bind("<Key>", self.on_text_key)
        r = self.root
        r.bind("<Escape>", lambda e: self.on_escape())
        for k in ("z", "Z"):  # Z maiusculo: Caps Lock ligado ou Shift
            r.bind(f"<Control-{k}>", self.undo_key)
        for k in ("y", "Y"):
            r.bind(f"<Control-{k}>", lambda e: self.redo() or "break")
        r.bind("<Control-s>", lambda e: self.save())
        for k in ("t", "T"):
            r.bind(f"<Control-{k}>", lambda e: self.toggle_timer() or "break")
        r.bind("<Control-c>", lambda e: self.on_copy())
        r.bind("<Control-C>", lambda e: self.copy_all())  # Ctrl+Shift+C: copiar print
        r.bind("<Control-x>", lambda e: self.on_cut())
        r.bind("<Control-v>", lambda e: self.on_paste())
        r.bind("<Control-d>", lambda e: self.duplicate_selected() or "break")
        r.bind("<Control-l>", lambda e: self.clear() if self.text_widget is None else None)
        r.bind("<Control-Delete>", lambda e: self.clear() if self.text_widget is None else None)
        for key, dx, dy in (("Left", -1, 0), ("Right", 1, 0), ("Up", 0, -1), ("Down", 0, 1)):
            r.bind(f"<{key}>", lambda e, dx=dx, dy=dy: self.nudge(e, dx, dy))
        r.bind("<Control-q>", lambda e: self.quit())
        r.bind("<Delete>", lambda e: self.delete_selected())
        r.bind("<BackSpace>", lambda e: self.delete_selected())
        r.bind("<Tab>", lambda e: self.toggle_sidebar() or "break")
        r.bind("<Key>", self.on_key)
        r.bind("<Control-MouseWheel>", self.on_ctrl_wheel)
        r.bind("<Shift-MouseWheel>", lambda e: self.on_shift_wheel_steps(1 if e.delta > 0 else -1))

    def on_key(self, e):
        if self.text_widget is not None or e.state & 0x4 or e.state & 0x20000:
            return
        k = e.keysym.lower()
        if k in TOOL_ALT:
            self.set_tool(TOOL_ALT[k])
            return
        for tid, _, key in TOOLS:
            if k == key:
                self.set_tool(tid)
                return

    def on_escape(self):
        if self.text_widget is not None:
            return
        if self.selected and self.canvas.type(self.selected):  # 1o Esc: tira a selecao
            self.selected = None
            self.canvas.delete("selbox")
            self.rot_handle, self.res_handles = None, []
            return
        self.hide()

    def toggle_sidebar(self):
        if self.sidebar_visible:
            self.side.place_forget()
        else:
            self.side.place(x=12, y=12, anchor="nw")
        self.sidebar_visible = not self.sidebar_visible

    # ------------------------------------------------------------ drawing
    def add(self, kind, coords, **opts):
        fn = {"line": self.canvas.create_line, "rect": self.canvas.create_rectangle,
              "oval": self.canvas.create_oval, "poly": self.canvas.create_polygon,
              "text": self.canvas.create_text, "blur": self.canvas.create_image}[kind]
        iid = fn(*coords, **opts, tags="obj")
        self.meta[iid] = (kind, opts)
        return iid

    def shape_coords(self, x0, y0, x1, y1, shift, center=False):
        if shift and self.tool in ("rect", "ellipse", "triangle", "diamond"):
            s = max(abs(x1 - x0), abs(y1 - y0))
            x1 = x0 + (s if x1 >= x0 else -s)
            y1 = y0 + (s if y1 >= y0 else -s)
        if shift and self.tool in ("line", "arrow"):
            dx, dy = x1 - x0, y1 - y0
            if abs(dx) > 2 * abs(dy):
                y1 = y0
            elif abs(dy) > 2 * abs(dx):
                x1 = x0
            else:
                s = max(abs(dx), abs(dy))
                x1 = x0 + (s if dx >= 0 else -s)
                y1 = y0 + (s if dy >= 0 else -s)
        if center:  # Alt: o ponto inicial vira o centro da forma
            x0, y0 = 2 * x0 - x1, 2 * y0 - y1
        t = self.tool
        if t in ("line", "arrow"):
            return [x0, y0, x1, y1]
        if t == "triangle":
            return [(x0 + x1) / 2, y0, x1, y1, x0, y1]
        if t == "diamond":
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            return [mx, y0, x1, my, mx, y1, x0, my]
        return [x0, y0, x1, y1]

    def shape_opts(self):
        t = self.tool
        if t in ("line", "arrow"):
            o = dict(fill=self.color, width=self.width, capstyle="round")
            if t == "arrow":
                o.update(arrow="last", arrowshape=(6 + 3 * self.width, 8 + 3 * self.width, 3 + 1.5 * self.width))
            return o
        o = dict(outline=self.color, width=self.width, fill=self.color if self.fill else "")
        if t in ("triangle", "diamond"):
            o["joinstyle"] = "round"
        return o

    def on_press(self, e):
        self.commit_text()
        self.canvas.focus_set()
        x, y = e.x, e.y
        self.start = self.last = (x, y)
        self.moved = False
        t = self.tool
        if t == "pen":
            self.pts = [x, y, x + 0.01, y + 0.01]
            self.cur = self.add("line", self.pts, fill=self.color, width=self.width,
                                capstyle="round", joinstyle="round", smooth=True)
        elif t == "marker":
            self.pts = [x, y, x + 0.01, y + 0.01]
            self.cur = self.add("line", self.pts, fill=self.color, width=self.width,
                                capstyle="butt", joinstyle="round", smooth=True, stipple=MARKER_STIPPLE)
        elif t in ("line", "arrow", "rect", "ellipse", "triangle", "diamond"):
            kind = {"line": "line", "arrow": "line", "rect": "rect",
                    "ellipse": "oval", "triangle": "poly", "diamond": "poly"}[t]
            coords = self.shape_coords(x, y, x, y, False)
            self.cur = self.add(kind, coords, **self.shape_opts())
        elif t == "select":
            side = self.hit_resize_handle(x, y)
            if side:
                self.begin_resize(side, x, y)
                return
            if self.hit_rot_handle(x, y):
                self.begin_rotate(x, y)
                return
            self.selected = self.item_at(x, y)
            self.canvas.delete("selbox")
            self.show_selection()
        elif t == "laser":
            self.laser_begin(x, y)
        elif t == "snip":
            self.snip_item = self.canvas.create_rectangle(x, y, x, y, outline="#5b5bd6", width=2,
                                                          dash=(5, 3), tags="snip")
        elif t == "picker":
            self.pick_pixel(x, y)
        elif t == "blur":
            self.blur_item = self.canvas.create_rectangle(x, y, x, y, outline="#e03131", width=2,
                                                          dash=(5, 3), tags="blurbox")
        elif t == "eraser":
            self.erase_at(x, y)
        elif t == "text":
            self.start_text(x, y)

    def on_drag(self, e):
        x, y = e.x, e.y
        t = self.tool
        shift = bool(e.state & 0x1)
        alt = bool(e.state & 0x20000)
        if t in ("pen", "marker") and self.cur:
            self.pts += [x, y]
            self.canvas.coords(self.cur, *self.pts)
        elif self.cur and t in ("line", "arrow", "rect", "ellipse", "triangle", "diamond"):
            self.canvas.coords(self.cur, *self.shape_coords(*self.start, x, y, shift, alt))
        elif t == "select" and self.resz:
            self.drag_resize(x, y)
        elif t == "select" and self.rot:
            self.drag_rotate(x, y, shift)
        elif t == "select" and self.selected:
            dx, dy = x - self.last[0], y - self.last[1]
            self.canvas.move(self.selected, dx, dy)
            self.canvas.delete("selbox")
            self.show_selection()
            self.moved = self.moved or abs(x - self.start[0]) + abs(y - self.start[1]) > 2
        elif t == "laser":
            self.laser_extend(x, y)
        elif t == "snip" and self.snip_item:
            self.canvas.coords(self.snip_item, *self.start, x, y)
        elif t == "blur" and self.blur_item:
            self.canvas.coords(self.blur_item, *self.start, x, y)
        elif t == "eraser":
            self.erase_at(x, y)
        self.last = (x, y)

    def on_release(self, e):
        t = self.tool
        if t == "laser":
            self.laser_end()
            return
        if t == "snip" and self.snip_item:
            self.finish_snip(e.x, e.y)
            return
        if t == "blur" and self.blur_item:
            self.finish_blur(e.x, e.y)
            return
        if self.cur:
            x0, y0 = self.start
            small = abs(e.x - x0) < 3 and abs(e.y - y0) < 3
            if small and t not in ("pen", "marker"):
                self.canvas.delete(self.cur)
                self.meta.pop(self.cur, None)
            else:
                self.checkpoint()
            self.cur = None
        elif t == "select" and self.moved:
            self.checkpoint()
        elif t == "eraser" and self.erased:
            self.checkpoint()
        self.erased = False
        self.moved = False
        self.rot = None
        self.resz = None

    erased = False

    def finish_blur(self, x, y):
        """Cola, por cima da regiao arrastada, a captura original pixelizada. Nao da para
        mover depois (o conteudo e da posicao original); desfaz com Ctrl+Z ou a borracha."""
        x0, y0 = self.start
        self.canvas.delete(self.blur_item)
        self.blur_item = None
        if self.bg_color is not None or self.shot_img is None:
            self.toast("Embaçar só funciona sobre a tela capturada (Fundo: Tela)")
            return
        W, H = self.shot_img.size
        left, top = max(0, int(min(x0, x))), max(0, int(min(y0, y)))
        right, bottom = min(W, int(max(x0, x))), min(H, int(max(y0, y)))
        if right - left < 6 or bottom - top < 6:
            return
        foto = blur_region(self.shot_img.crop((left, top, right, bottom)), self.width)
        self.add("blur", [left, top], image=foto, anchor="nw")
        self.checkpoint()

    # ------------------------------------------------------------ lupa do conta-gotas
    def on_motion(self, e):
        if self.tool != "picker":
            return
        self.loupe_pos = (e.x, e.y)
        if self.loupe_job is None:  # limita a ~60 quadros por segundo
            self.loupe_job = self.root.after(16, self.loupe_draw)

    def loupe_hide(self):
        if self.loupe_job is not None:
            self.root.after_cancel(self.loupe_job)
            self.loupe_job = None
        self.canvas.delete("loupe")
        self.loupe_photo = None

    def loupe_draw(self):
        """Circulo com zoom ao lado do mouse, mostrando os pixels em volta e a cor do central."""
        self.loupe_job = None
        if self.tool != "picker":
            return
        from PIL import Image, ImageDraw
        c = self.canvas
        x, y = self.loupe_pos
        n, z = LOUPE_PIXELS, LOUPE_ZOOM
        h, d = n // 2, n * z
        rx, ry = c.winfo_rootx() + x, c.winfo_rooty() + y
        # a lupa fica afastada do mouse, entao nao aparece na propria captura
        img = ImageGrab.grab(bbox=(rx - h, ry - h, rx + h + 1, ry + h + 1), all_screens=True).convert("RGB")
        cor = "#%02x%02x%02x" % img.getpixel((h, h))
        big = img.resize((d, d), Image.Resampling.NEAREST).convert("RGBA")
        dr = ImageDraw.Draw(big)
        dr.rectangle((h * z, h * z, (h + 1) * z - 1, (h + 1) * z - 1), outline="#000000", width=2)
        dr.rectangle((h * z + 2, h * z + 2, (h + 1) * z - 3, (h + 1) * z - 3), outline="#ffffff", width=1)
        mask = Image.new("L", (d * 4, d * 4), 0)  # circulo com borda suave
        ImageDraw.Draw(mask).ellipse((0, 0, d * 4 - 1, d * 4 - 1), fill=255)
        big.putalpha(mask.resize((d, d), Image.Resampling.LANCZOS))
        self.loupe_photo = ImageTk.PhotoImage(big)
        gap, label_h = 26, 30
        ox = x + gap if x + gap + d < c.winfo_width() - 4 else x - gap - d
        oy = y + gap if y + gap + d + label_h < c.winfo_height() - 4 else y - gap - d - label_h
        c.delete("loupe")
        c.create_image(ox, oy, image=self.loupe_photo, anchor="nw", tags="loupe")
        c.create_oval(ox, oy, ox + d, oy + d, outline="#ffffff", width=3, tags="loupe")
        c.create_oval(ox - 2, oy - 2, ox + d + 2, oy + d + 2, outline="#202020", width=1, tags="loupe")
        c.create_rectangle(ox + d / 2 - 52, oy + d + 6, ox + d / 2 + 52, oy + d + 28, fill=PANEL,
                           outline=PANEL_BORDER, tags="loupe")
        c.create_rectangle(ox + d / 2 - 46, oy + d + 11, ox + d / 2 - 32, oy + d + 23, fill=cor,
                           outline="#ffffff", tags="loupe")
        c.create_text(ox + d / 2 - 26, oy + d + 17, text=cor.upper(), anchor="w", fill=PANEL_FG,
                      font=(UI_FONT, 10, "bold"), tags="loupe")
        c.tag_raise("loupe")

    def pick_pixel(self, x, y):
        """Conta-gotas: a cor do pixel clicado (como aparece na tela, com os desenhos) vira a
        cor ativa, e a ferramenta volta para a que estava em uso antes."""
        rx, ry = self.canvas.winfo_rootx() + x, self.canvas.winfo_rooty() + y
        px = ImageGrab.grab(bbox=(rx, ry, rx + 1, ry + 1), all_screens=True).convert("RGB").getpixel((0, 0))
        cor = "#%02x%02x%02x" % px
        self.set_tool(self.prev_tool)
        self.set_color(cor)
        self.root.clipboard_clear()
        self.root.clipboard_append(cor.upper())
        self.root.update()  # entrega o texto ao Windows agora
        self.toast(f"Cor {cor.upper()} copiada")

    def item_at(self, x, y):
        hits = [i for i in self.canvas.find_overlapping(x - 5, y - 5, x + 5, y + 5)
                if "obj" in self.canvas.gettags(i) and self.meta.get(i, ("",))[0] != "blur"]
        return hits[-1] if hits else None

    def show_selection(self):
        self.rot_handle = None
        self.res_handles = []
        if self.selected and self.canvas.type(self.selected):
            x0, y0, x1, y1 = self.canvas.bbox(self.selected)
            self.canvas.create_rectangle(x0 - 4, y0 - 4, x1 + 4, y1 + 4, outline="#5b5bd6",
                                         dash=(4, 3), width=1, tags="selbox")
            # alca de giro: bolinha acima da caixa (abaixo dela se faltar espaco no topo)
            cx = (x0 + x1) / 2
            if y0 - 34 >= 8:
                ey, hy = y0 - 4, y0 - 30
            else:
                ey, hy = y1 + 4, y1 + 30
            self.canvas.create_line(cx, ey, cx, hy, fill="#5b5bd6", tags="selbox")
            self.canvas.create_oval(cx - 7, hy - 7, cx + 7, hy + 7, fill="#5b5bd6",
                                    outline="white", width=2, tags="selbox")
            self.rot_handle = (cx, hy)
            # alcas de largura/altura (texto muda de tamanho com Ctrl+scroll)
            self.res_handles = []
            if self.meta[self.selected][0] != "text":
                bx0, by0, bx1, by1 = x0 - 4, y0 - 4, x1 + 4, y1 + 4
                mx, my = (bx0 + bx1) / 2, (by0 + by1) / 2
                for side, hx, hy_ in (("nw", bx0, by0), ("n", mx, by0), ("ne", bx1, by0),
                                      ("e", bx1, my), ("se", bx1, by1), ("s", mx, by1),
                                      ("sw", bx0, by1), ("w", bx0, my)):
                    self.res_handles.append((side, hx, hy_))
                    self.canvas.create_rectangle(hx - 5, hy_ - 5, hx + 5, hy_ + 5, fill="white",
                                                 outline="#5b5bd6", width=2, tags="selbox")

    # ------------------------------------------------------------ caneta que some
    def laser_begin(self, x, y):
        pts = [x, y, x + 0.01, y + 0.01]
        item = self.canvas.create_line(*pts, fill=self.color, width=self.width, capstyle="round",
                                       joinstyle="round", smooth=True, tags="laser")
        self.laser_cur = {"item": item, "pts": pts, "end": None}
        self.laser_strokes.append(self.laser_cur)

    def laser_extend(self, x, y):
        st = self.laser_cur  # cada clique e um traco novo: nada liga um traco ao outro
        if st:
            st["pts"] += [x, y]
            self.canvas.coords(st["item"], *st["pts"])

    def laser_end(self):
        if self.laser_cur:
            self.laser_cur["end"] = time.time()
            self.laser_cur = None
            if self.laser_job is None:
                self.laser_tick()

    def laser_tick(self):
        now = time.time()
        keep = []
        for st in self.laser_strokes:
            if st["end"] is not None:
                age = now - st["end"] - LASER_HOLD
                if age >= LASER_FADE:
                    self.canvas.delete(st["item"])
                    continue
                if age > 0:  # some em passos, ficando mais "vazado"
                    step = min(2, int(age / LASER_FADE * 3))
                    self.canvas.itemconfigure(st["item"], stipple=("gray75", "gray50", "gray25")[step])
            keep.append(st)
        self.laser_strokes = keep
        pending = any(st["end"] is not None for st in keep)
        self.laser_job = self.root.after(40, self.laser_tick) if pending else None

    def laser_clear(self):
        if self.laser_job is not None:
            self.root.after_cancel(self.laser_job)
            self.laser_job = None
        self.laser_strokes, self.laser_cur = [], None
        self.canvas.delete("laser")

    # ------------------------------------------------------------ copiar / colar / mover
    def has_selection(self):
        return bool(self.selected and self.canvas.type(self.selected))

    def copy_selected(self):
        kind, opts = self.meta[self.selected]
        self.elem_clip = (kind, list(self.canvas.coords(self.selected)), dict(opts))

    def on_copy(self):
        if self.text_widget is not None:
            return
        if self.has_selection():
            self.copy_selected()
            self.toast("Forma copiada. Cole com Ctrl+V")
        else:
            self.copy_all()  # sem selecao: copia o print da tela

    def on_cut(self):
        if self.text_widget is not None or not self.has_selection():
            return
        self.copy_selected()
        self.delete_selected()

    def on_paste(self):
        if self.text_widget is not None or not self.elem_clip:
            return
        kind, coords, opts = self.elem_clip
        coords = [v + 12 for v in coords]  # cada colagem desce e vai um pouco para a direita
        self.elem_clip = (kind, coords, opts)
        self.set_tool("select")
        self.selected = self.add(kind, coords, **dict(opts))
        self.canvas.delete("selbox")
        self.show_selection()
        self.checkpoint()

    def duplicate_selected(self):
        if self.text_widget is not None or not self.has_selection():
            return
        self.copy_selected()
        self.on_paste()

    def nudge(self, e, dx, dy):
        if self.text_widget is not None or not self.has_selection():
            return
        step = 10 if e.state & 0x1 else 1
        self.canvas.move(self.selected, dx * step, dy * step)
        self.canvas.delete("selbox")
        self.show_selection()
        self.schedule_checkpoint()
        return "break"

    # ------------------------------------------------------------ rotation
    @staticmethod
    def rotate_points(pts, cx, cy, deg):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        out = []
        for x, y in zip(pts[0::2], pts[1::2]):
            dx, dy = x - cx, y - cy
            out += [cx + dx * ca - dy * sa, cy + dx * sa + dy * ca]
        return out

    def to_poly(self, i):
        """Retangulo e elipse nao giram no Tk: viram poligono no primeiro giro."""
        kind, opts = self.meta[i]
        if kind not in ("rect", "oval"):
            return i
        x0, y0, x1, y1 = self.canvas.coords(i)
        if kind == "rect":
            pts, join = [x0, y0, x1, y0, x1, y1, x0, y1], "miter"
        else:
            cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, abs(x1 - x0) / 2, abs(y1 - y0) / 2
            pts, join = [], "round"
            for k in range(96):
                t = 2 * math.pi * k / 96
                pts += [cx + rx * math.cos(t), cy + ry * math.sin(t)]
        new = self.add("poly", pts, **dict(opts, joinstyle=join))
        self.canvas.tag_raise(new, i)  # mantem a ordem de empilhamento
        self.canvas.delete(i)
        self.meta.pop(i, None)
        if self.selected == i:
            self.selected = new
        return new

    def prepare_rotation(self, i):
        """Devolve (item, pivo, coordenadas originais, angulo original)."""
        i = self.to_poly(i)
        kind, opts = self.meta[i]
        c = self.canvas
        if kind == "text":
            if opts.get("anchor") != "center":  # texto gira em torno do centro
                x0, y0, x1, y1 = c.bbox(i)
                opts["anchor"] = "center"
                c.itemconfigure(i, anchor="center")
                c.coords(i, (x0 + x1) / 2, (y0 + y1) / 2)
            cx, cy = c.coords(i)
            return i, (cx, cy), [cx, cy], float(opts.get("angle", 0))
        pts = list(c.coords(i))
        n = len(pts) // 2
        # media dos vertices: nao muda quando a forma gira em torno dela
        return i, (sum(pts[0::2]) / n, sum(pts[1::2]) / n), pts, 0.0

    def set_rotation(self, i, pivot, orig, ang, deg):
        kind, opts = self.meta[i]
        if kind == "text":
            opts["angle"] = ang - deg  # o Tk gira o texto no sentido anti-horario
            self.canvas.itemconfigure(i, angle=opts["angle"])
        else:
            self.canvas.coords(i, *self.rotate_points(orig, pivot[0], pivot[1], deg))

    def hit_resize_handle(self, x, y):
        if not (self.selected and self.canvas.type(self.selected)):
            return None
        for side, hx, hy in self.res_handles:
            if abs(x - hx) <= 8 and abs(y - hy) <= 8:
                return side
        return None

    def begin_resize(self, side, x, y):
        pts = list(self.canvas.coords(self.selected))
        xs, ys = pts[0::2], pts[1::2]
        self.resz = dict(item=self.selected, side=side, orig=pts, press=(x, y),
                         box=(min(xs), min(ys), max(xs), max(ys)))

    def drag_resize(self, x, y):
        r = self.resz
        bx0, by0, bx1, by1 = r["box"]
        dx, dy = x - r["press"][0], y - r["press"][1]
        nx0, ny0, nx1, ny1 = bx0, by0, bx1, by1
        side = r["side"]
        if "w" in side:
            nx0 = bx0 + dx
        if "e" in side:
            nx1 = bx1 + dx
        if "n" in side:
            ny0 = by0 + dy
        if "s" in side:
            ny1 = by1 + dy

        def scale(old0, old1, new0, new1):
            if old1 - old0 < 1e-6:  # sem extensao nesse eixo (ex.: linha horizontal)
                return 1.0
            ext = new1 - new0
            if abs(ext) < 4:
                ext = 4 if ext >= 0 else -4
            return ext / (old1 - old0)

        sx, sy = scale(bx0, bx1, nx0, nx1), scale(by0, by1, ny0, ny1)
        ax, ay = nx0, ny0
        out = []
        for px, py in zip(r["orig"][0::2], r["orig"][1::2]):
            out += [ax + (px - bx0) * sx, ay + (py - by0) * sy]
        self.canvas.coords(r["item"], *out)
        self.moved = self.moved or abs(dx) + abs(dy) > 2
        self.canvas.delete("selbox")
        self.show_selection()

    def hit_rot_handle(self, x, y):
        if not (self.rot_handle and self.selected and self.canvas.type(self.selected)):
            return False
        hx, hy = self.rot_handle
        return (x - hx) ** 2 + (y - hy) ** 2 <= 12 ** 2

    def begin_rotate(self, x, y):
        i, pivot, orig, ang = self.prepare_rotation(self.selected)
        self.selected = i
        self.rot = dict(item=i, pivot=pivot, orig=orig, ang=ang,
                        a0=math.atan2(y - pivot[1], x - pivot[0]))

    def drag_rotate(self, x, y, shift):
        r = self.rot
        deg = math.degrees(math.atan2(y - r["pivot"][1], x - r["pivot"][0]) - r["a0"])
        if shift:
            deg = round(deg / ROT_STEP) * ROT_STEP
        self.set_rotation(r["item"], r["pivot"], r["orig"], r["ang"], deg)
        self.moved = self.moved or abs(deg) > 0.5
        self.canvas.delete("selbox")
        self.show_selection()

    def rotate_selected(self, deg):
        i, pivot, orig, ang = self.prepare_rotation(self.selected)
        self.selected = i
        self.set_rotation(i, pivot, orig, ang, deg)
        self.canvas.delete("selbox")
        self.show_selection()
        self.schedule_checkpoint()

    def delete_selected(self):
        if self.text_widget is not None:
            return
        if self.selected and self.canvas.type(self.selected):
            self.canvas.delete(self.selected)
            self.meta.pop(self.selected, None)
            self.selected = None
            self.canvas.delete("selbox")
            self.checkpoint()

    def erase_at(self, x, y):
        r = max(self.width / 2, 3)
        for i in self.canvas.find_overlapping(x - r, y - r, x + r, y + r):
            if "obj" in self.canvas.gettags(i):
                self.canvas.delete(i)
                self.meta.pop(i, None)
                self.erased = True

    # ------------------------------------------------------------ text
    def start_text(self, x, y):
        """Texto direto na tela: sem caixa, so o cursor piscando."""
        size = self.width
        c = self.canvas
        item = c.create_text(x + 4, y + 2, text="", fill=self.color, anchor="nw",
                             font=(UI_FONT, size), tags="textedit")
        self.text_widget = item  # id do item que esta sendo editado
        self.text_pos = (x, y, size, self.color)
        c.configure(insertbackground=self.color, insertwidth=2,
                    insertontime=550, insertofftime=350)
        c.focus_set()
        c.focus(item)
        c.icursor(item, 0)

    def on_text_key(self, e):
        item = self.text_widget
        if item is None:
            return
        c = self.canvas
        ks = e.keysym
        ctrl = bool(e.state & 0x4)
        txt = c.itemcget(item, "text")
        idx = c.index(item, "insert")
        before = txt[:idx]
        line = before.count("\n")
        col = idx - (before.rfind("\n") + 1)
        lines = txt.split("\n")

        def at(ln, cl):
            ln = max(0, min(ln, len(lines) - 1))
            return sum(len(l) + 1 for l in lines[:ln]) + min(cl, len(lines[ln]))

        if ks == "Escape":
            self.commit_text()
        elif ks in ("Return", "KP_Enter"):
            if ctrl:
                self.commit_text()
            else:
                c.insert(item, "insert", "\n")
        elif ctrl and ks in ("v", "V"):
            try:
                c.insert(item, "insert", self.root.clipboard_get().replace("\r\n", "\n"))
            except tk.TclError:
                pass
        elif ks == "BackSpace":
            if idx > 0:
                c.dchars(item, idx - 1)
        elif ks == "Delete":
            if idx < len(txt):
                c.dchars(item, idx)
        elif ks == "Left":
            c.icursor(item, max(0, idx - 1))
        elif ks == "Right":
            c.icursor(item, min(len(txt), idx + 1))
        elif ks == "Home":
            c.icursor(item, at(line, 0))
        elif ks == "End":
            c.icursor(item, at(line, len(lines[line])))
        elif ks == "Up":
            c.icursor(item, at(line - 1, col))
        elif ks == "Down":
            c.icursor(item, at(line + 1, col))
        elif e.char and e.char >= " " and e.char != "\x7f":  # tambem cobre AltGr e acentos
            c.insert(item, "insert", e.char)
        else:
            return  # outros atalhos (Ctrl+S, Tab...) seguem o fluxo normal
        return "break"

    def commit_text(self):
        item = self.text_widget
        if item is None:
            return
        txt = self.canvas.itemcget(item, "text").rstrip()
        x, y, size, color = self.text_pos
        self.text_widget = None
        self.canvas.focus("")
        self.canvas.delete(item)
        if txt:
            self.add("text", [x + 4, y + 2], text=txt, fill=color, anchor="nw",
                     font=(UI_FONT, size))
            self.checkpoint()
        self.canvas.focus_set()

    # ------------------------------------------------------------ history
    def snapshot(self):
        out = []
        for i in self.canvas.find_withtag("obj"):
            kind, opts = self.meta[i]
            out.append((kind, list(self.canvas.coords(i)), dict(opts)))
        return out

    def restore(self, snap):
        self.canvas.delete("obj")
        self.canvas.delete("selbox")
        self.meta.clear()
        self.selected = None
        for kind, coords, opts in snap:
            self.add(kind, coords, **opts)

    def checkpoint(self):
        self.history = self.history[: self.hidx + 1]
        self.history.append(self.snapshot())
        self.hidx += 1

    def undo(self):
        self.commit_text()
        if self.hidx > 0:
            self.hidx -= 1
            self.restore(self.history[self.hidx])

    def undo_key(self, e):
        # Ctrl+Shift+Z refaz, Ctrl+Z desfaz (Caps Lock nao muda o resultado)
        if e.state & 0x1:
            self.redo()
        else:
            self.undo()
        return "break"

    def redo(self):
        if self.hidx < len(self.history) - 1:
            self.hidx += 1
            self.restore(self.history[self.hidx])

    def clear(self, record=True):
        self.commit_text()
        self.restore([])
        if record and (self.history[self.hidx] != []):
            self.checkpoint()

    # ------------------------------------------------------------ save
    def grab_canvas(self, box=None):
        """Captura a tela congelada com os desenhos (sem a barra lateral)."""
        self.commit_text()
        self.canvas.delete("selbox")
        self.canvas.delete("snip")
        was_visible = self.sidebar_visible
        if was_visible:
            self.side.place_forget()
        self.root.update()
        time.sleep(0.05)
        x, y = self.canvas.winfo_rootx(), self.canvas.winfo_rooty()
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if box:
            x0, y0, x1, y1 = box
            bbox = (x + max(0, x0), y + max(0, y0), x + min(w, x1), y + min(h, y1))
        else:
            bbox = (x, y, x + w, y + h)
        img = ImageGrab.grab(bbox=bbox, all_screens=True)
        if was_visible:
            self.side.place(x=12, y=12, anchor="nw")
        return img

    def save_image(self, img):
        os.makedirs(SAVE_DIR, exist_ok=True)
        path = os.path.join(SAVE_DIR, time.strftime("overdraw_%Y%m%d_%H%M%S.png"))
        img.save(path)
        return path

    def save(self):
        path = self.save_image(self.grab_canvas())
        self.toast(f"Salvo em {path}")

    def copy_image(self, img):
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            return clipboard_copy(img, hwnd)
        except Exception:
            self.log_error()
            return False

    def copy_all(self):
        """Ctrl+C: copia a tela inteira com os desenhos e continua aberto."""
        if self.text_widget is not None:
            return
        ok = self.copy_image(self.grab_canvas())
        self.toast("Print copiado. Cole com Ctrl+V" if ok else "Nao consegui copiar o print")

    def start_snip(self):
        if self.root.state() == "withdrawn":
            self.show()
        self.set_tool("snip")

    def finish_snip(self, x, y):
        x0, y0 = self.start
        self.canvas.delete(self.snip_item)
        self.snip_item = None
        if abs(x - x0) < 5 or abs(y - y0) < 5:
            return
        img = self.grab_canvas((min(x0, x), min(y0, y), max(x0, x), max(y0, y)))
        ok = self.copy_image(img)
        self.hide()
        self.show_popup(img, ok)

    def show_popup(self, img, ok):
        """Miniatura no canto da tela, como a do Windows: copiar de novo, salvar ou fechar."""
        if self.popup is not None:
            self.popup.destroy()
        pop = self.popup = tk.Toplevel(self.root)
        pop.overrideredirect(True)
        pop.attributes("-topmost", True)
        pop.configure(bg=PANEL, padx=10, pady=10)
        thumb = img.copy()
        thumb.thumbnail((320, 200))
        pop.photo = ImageTk.PhotoImage(thumb)
        tk.Label(pop, image=pop.photo, bg=PANEL, bd=0).pack()
        status = tk.Label(pop, text="Print copiado. Cole com Ctrl+V" if ok else "Nao consegui copiar o print",
                          bg=PANEL, fg=PANEL_FG, font=(UI_FONT, 10, "bold"), wraplength=320)
        status.pack(pady=(8, 6))

        def close(_=None):
            if self.popup is pop:
                self.popup = None
            pop.destroy()

        def again():
            status.configure(text="Copiado" if self.copy_image(img) else "Nao consegui copiar o print")

        def save():
            status.configure(text=f"Salvo em {self.save_image(img)}")

        row = tk.Frame(pop, bg=PANEL)
        row.pack(fill="x")
        for text, cmd in (("Copiar", again), ("Salvar PNG", save), ("Fechar", close)):
            tk.Button(row, text=text, command=cmd, bg=PANEL_BTN, fg=PANEL_FG, relief="flat", bd=0,
                      activebackground=PANEL_ACTIVE, activeforeground="white", padx=8, pady=4,
                      font=(UI_FONT, 10), cursor="hand2", takefocus=0
                      ).pack(side="left", expand=True, fill="x", padx=1)
        pop.update_idletasks()
        mx0, my0, mx1, my1 = active_monitor_rect()
        pop.geometry(f"+{mx1 - pop.winfo_reqwidth() - 20}+{my1 - pop.winfo_reqheight() - 70}")
        job = [pop.after(10000, close)]
        pop.bind("<Enter>", lambda e: job and pop.after_cancel(job[0]))
        pop.bind("<Leave>", lambda e: job.__setitem__(0, pop.after(4000, close)))


# --------------------------------------------------------------- bandeja
_tray = None
_update = {"tag": None, "url": None, "asset": None}  # preenchido quando ha release mais nova
SETUP_NAME = "Overdraw-Setup.exe"
CHECK_EVERY = 24 * 3600  # segundos entre checagens com o app aberto


def _ver(tag):
    return tuple(int(x) for x in tag.lstrip("v").split("."))


def _seen_path():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "Overdraw", "ultimo_aviso.txt")


def _find_setup(release):
    """Instalador anexado na release: {"url", "sha256"} ou None. So aceita https do GitHub."""
    from urllib.parse import urlparse
    for a in release.get("assets", []):
        if a.get("name") != SETUP_NAME:
            continue
        u = urlparse(a.get("browser_download_url", ""))
        if u.scheme == "https" and u.hostname and (
                u.hostname == "github.com" or u.hostname.endswith(".githubusercontent.com")):
            digest = a.get("digest") or ""
            sha = digest[7:].lower() if digest.startswith("sha256:") else None
            return {"url": a["browser_download_url"], "sha256": sha}
    return None


def check_update():
    """Consulta a ultima release no GitHub. Se for mais nova que VERSION, guarda em
    _update e avisa pela bandeja (uma vez por versao). Erros de rede sao ignorados."""
    import json
    import urllib.request
    try:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{REPO}/releases/latest",
            headers={"User-Agent": "Overdraw"})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.load(r)
        tag, url = data["tag_name"], data["html_url"]
        if _ver(tag) <= _ver(VERSION):
            return
        _update["tag"], _update["url"], _update["asset"] = tag, url, _find_setup(data)
        if _tray is None:
            return
        _tray.update_menu()
        try:
            with open(_seen_path(), encoding="utf-8") as f:
                if f.read().strip() == tag:
                    return
        except OSError:
            pass
        _tray.notify(f"Versão {tag} disponível. Clique no ícone > Atualizar.", "Overdraw")
        os.makedirs(os.path.dirname(_seen_path()), exist_ok=True)
        with open(_seen_path(), "w", encoding="utf-8") as f:
            f.write(tag)
    except Exception:
        pass


def apply_update():
    """Baixa o instalador da release e roda em modo silencioso: o Inno Setup fecha o
    Overdraw, instala por cima e abre a versao nova. Se algo falhar (ou se estiver
    rodando pelo .py, sem instalacao), abre a pagina da release."""
    import hashlib
    import subprocess
    import tempfile
    import urllib.request
    asset = _update["asset"]
    if not asset or not getattr(sys, "frozen", False):
        webbrowser.open(_update["url"])
        return
    try:
        if _tray is not None:
            _tray.notify(f"Baixando a versão {_update['tag']}…", "Overdraw")
        dest = os.path.join(tempfile.mkdtemp(prefix="overdraw-"), SETUP_NAME)
        req = urllib.request.Request(asset["url"], headers={"User-Agent": "Overdraw"})
        sha = hashlib.sha256()
        with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                sha.update(chunk)
        if asset["sha256"] and sha.hexdigest() != asset["sha256"]:
            raise ValueError("hash do instalador nao confere")
        # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP: o instalador segue vivo quando fechar o app
        subprocess.Popen([dest, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"],
                         creationflags=0x00000008 | 0x00000200, close_fds=True)
    except Exception:
        if _tray is not None:
            _tray.notify("Não consegui atualizar sozinho. Abrindo a página da release.", "Overdraw")
        webbrowser.open(_update["url"])


def _update_loop():
    for _ in range(50):  # espera o icone aparecer na bandeja
        if _tray is not None and _tray.visible:
            break
        time.sleep(0.2)
    while True:
        check_update()
        time.sleep(CHECK_EVERY)



def resource_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def start_tray(q):
    """Icone na area de notificacao (ao lado do relogio). Clique abre/fecha o
    desenho; o menu tem Sair. Se pystray nao estiver disponivel, o Overdraw
    segue funcionando so pelo atalho."""
    global _tray
    try:
        import pystray
        from PIL import Image
        img = Image.open(resource_path(os.path.join("assets", "app", "overdraw.png")))
        menu = pystray.Menu(
            pystray.MenuItem(f"Abrir/fechar desenho ({HOTKEY})", lambda *_: q.put("toggle"), default=True),
            pystray.MenuItem("Tirar print da área", lambda *_: q.put("snip")),
            pystray.MenuItem("Cronômetro", lambda *_: q.put("timer")),
            pystray.MenuItem("Temporizador", lambda *_: q.put("countdown")),
            pystray.MenuItem(lambda item: f"Atualizar para {_update['tag']}",
                             lambda *_: threading.Thread(target=apply_update, daemon=True).start(),
                             visible=lambda item: _update["url"] is not None),
            pystray.MenuItem("Sair", lambda *_: q.put("quit")),
        )
        _tray = pystray.Icon("Overdraw", img, "Overdraw", menu)
        _tray.run_detached()
        threading.Thread(target=_update_loop, daemon=True).start()
    except Exception:
        _tray = None


def stop_tray():
    if _tray is not None:
        try:
            _tray.stop()
        except Exception:
            pass


def main():
    if sys.platform != "win32":
        sys.exit("O Overdraw funciona somente no Windows.")
    ctypes.wintypes = __import__("ctypes.wintypes").wintypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        ctypes.windll.user32.SetProcessDPIAware()

    root = tk.Tk()
    root.title("Overdraw")
    app = Overdraw(root)

    ok_event, result = threading.Event(), {}
    try:
        start_hotkey_thread(app.q, ok_event, result)
    except ValueError as err:
        messagebox.showerror("Overdraw", f"Atalho inválido: {err}")
        return
    ok_event.wait(2)
    if not result.get("ok"):
        aviso = f"Não consegui registrar o atalho {HOTKEY}."
        if result.get("erro"):
            aviso += f"\n{result['erro']}"
        else:
            aviso += "\nEle já está em uso (talvez o Overdraw já esteja aberto)."
        messagebox.showerror("Overdraw", aviso)
        return
    start_tray(app.q)
    if "--show" in sys.argv:
        app.show()
    root.mainloop()


if __name__ == "__main__":
    main()
