"""
Quadro - ferramenta de desenho sobre a tela, estilo Excalidraw.

Aperte o atalho global (padrao F8) para abrir/fechar o quadro.
Ao abrir, a tela atual e capturada e voce desenha por cima dela.
Pela barra lateral voce pode trocar o fundo por uma cor lisa.
"""
import ctypes
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import colorchooser, font as tkfont, messagebox

from PIL import ImageGrab, ImageTk

# ----------------------------------------------------------------- config
HOTKEY = "F8"  # exemplos: "F8", "ctrl+shift+d", "ctrl+alt+q"
SAVE_DIR = os.path.join(os.path.expanduser("~"), "Pictures", "Quadro")

COLORS = ["#e03131", "#f08c00", "#fcc419", "#2f9e44",
          "#1971c2", "#9c36b5", "#ffffff", "#1e1e1e"]
WIDTH_NAMES = ["Fino", "Médio", "Grosso"]
# tamanhos iniciais e presets (Fino/Medio/Grosso) por ferramenta
DEFAULT_SIZE = 4
TOOL_SIZES = {"marker": 16, "text": 24, "eraser": 12}
PRESETS = {"marker": (8, 16, 32), "text": (16, 24, 36), "eraser": (6, 12, 24)}
DEFAULT_PRESETS = (2, 4, 8)
# limites e passo do Ctrl+scroll: (min, max, passo)
SIZE_LIMITS = {"text": (8, 200, 2), "marker": (2, 120, 2), "eraser": (2, 200, 2)}
DEFAULT_LIMITS = (1, 80, 1)
BG_PRESETS = [("Branco", "#ffffff"), ("Escuro", "#1e1e1e"), ("Verde", "#0b8f3c")]

TOOLS = [  # (id, rotulo, tecla)
    ("select", "↖  Selecionar / mover", "v"),
    ("pen", "✎  Caneta", "p"),
    ("marker", "▬  Marca-texto", "h"),
    ("line", "╱  Linha", "l"),
    ("arrow", "→  Seta", "a"),
    ("rect", "▭  Retângulo", "r"),
    ("ellipse", "◯  Elipse", "o"),
    ("triangle", "△  Triângulo", "g"),
    ("diamond", "◇  Losango", "d"),
    ("text", "T  Texto", "t"),
    ("eraser", "⌫  Borracha", "e"),
]

PANEL = "#232329"
PANEL_BTN = "#34343c"
PANEL_ACTIVE = "#5b5bd6"
PANEL_FG = "#f1f1f4"


# ----------------------------------------------------------------- monitor
def active_monitor_rect():
    """Retorna (x0, y0, x1, y1) do monitor onde o mouse esta."""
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
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == 0x0312:  # WM_HOTKEY
                q.put("toggle")

    threading.Thread(target=run, daemon=True).start()


# ----------------------------------------------------------------- app
class Quadro:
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
        self.text_widget = None
        self.text_pos = None
        self.shot = None
        self.sidebar_visible = True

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
    def build_sidebar(self):
        self.side = tk.Frame(self.canvas, bg=PANEL, padx=8, pady=8)
        self.side.place(x=12, rely=0.5, anchor="w")

        def btn(parent, text, cmd, **kw):
            b = tk.Button(parent, text=text, command=cmd, bg=PANEL_BTN, fg=PANEL_FG,
                          activebackground=PANEL_ACTIVE, activeforeground="white",
                          relief="flat", bd=0, padx=6, pady=4, anchor="w",
                          font=("Segoe UI", 10), cursor="hand2", takefocus=0, **kw)
            return b

        def label(text):
            tk.Label(self.side, text=text, bg=PANEL, fg="#9a9aa8",
                     font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x", pady=(8, 2))

        self.tool_btns = {}
        for tid, name, key in TOOLS:
            b = btn(self.side, f"{name}   {key.upper()}", lambda t=tid: self.set_tool(t), width=24)
            b.pack(fill="x", pady=1)
            self.tool_btns[tid] = b

        label("COR")
        row = tk.Frame(self.side, bg=PANEL)
        row.pack(fill="x")
        self.color_btns = {}
        for i, c in enumerate(COLORS):
            b = tk.Button(row, bg=c, width=2, relief="flat", bd=2, cursor="hand2",
                          activebackground=c, takefocus=0, highlightthickness=0,
                          command=lambda c=c: self.set_color(c))
            b.grid(row=i // 4, column=i % 4, padx=2, pady=2)
            self.color_btns[c] = b
        more = btn(row, "+", self.pick_color, width=2)
        more.grid(row=0, column=4, rowspan=2, padx=2)

        self.size_lbl = tk.Label(self.side, text="", bg=PANEL, fg="#9a9aa8",
                                 font=("Segoe UI", 8, "bold"), anchor="w")
        self.size_lbl.pack(fill="x", pady=(8, 2))
        row = tk.Frame(self.side, bg=PANEL)
        row.pack(fill="x")
        self.width_btns = []
        for i, name in enumerate(WIDTH_NAMES):
            b = btn(row, name, lambda i=i: self.set_width(self.presets()[i]))
            b.pack(side="left", expand=True, fill="x", padx=1)
            self.width_btns.append(b)

        self.fill_btn = btn(self.side, "", self.toggle_fill)
        self.fill_btn.pack(fill="x", pady=(6, 0))

        label("FUNDO")
        row = tk.Frame(self.side, bg=PANEL)
        row.pack(fill="x")
        btn(row, "Tela", lambda: self.set_bg(None)).pack(side="left", expand=True, fill="x", padx=1)
        for name, c in BG_PRESETS:
            btn(row, name, lambda c=c: self.set_bg(c)).pack(side="left", expand=True, fill="x", padx=1)
        btn(self.side, "Outra cor de fundo…", self.pick_bg).pack(fill="x", pady=(2, 0))

        label("AÇÕES")
        row = tk.Frame(self.side, bg=PANEL)
        row.pack(fill="x")
        btn(row, "↶ Desfazer", self.undo).pack(side="left", expand=True, fill="x", padx=1)
        btn(row, "↷ Refazer", self.redo).pack(side="left", expand=True, fill="x", padx=1)
        row = tk.Frame(self.side, bg=PANEL)
        row.pack(fill="x", pady=(2, 0))
        btn(row, "Limpar", self.clear).pack(side="left", expand=True, fill="x", padx=1)
        btn(row, "Salvar PNG", self.save).pack(side="left", expand=True, fill="x", padx=1)
        row = tk.Frame(self.side, bg=PANEL)
        row.pack(fill="x", pady=(2, 0))
        btn(row, "Fechar (Esc)", self.hide).pack(side="left", expand=True, fill="x", padx=1)
        btn(row, "Sair do app", self.quit).pack(side="left", expand=True, fill="x", padx=1)

        tk.Label(self.side, text="Tab: esconder barra   Ctrl+Z/Y: desfazer/refazer\n"
                                 "Shift: proporção perfeita   Del: apagar seleção\n"
                                 "Ctrl+scroll: tamanho da ferramenta / seleção",
                 bg=PANEL, fg="#7d7d8c", font=("Segoe UI", 8), justify="left"
                 ).pack(fill="x", pady=(8, 0))
        self.refresh_ui()

    def refresh_ui(self):
        for t, b in self.tool_btns.items():
            b.configure(bg=PANEL_ACTIVE if t == self.tool else PANEL_BTN)
        for c, b in self.color_btns.items():
            b.configure(relief="solid" if c == self.color else "flat",
                        bd=3 if c == self.color else 2,
                        highlightbackground="white")
        for w, b in zip(self.presets(), self.width_btns):
            b.configure(bg=PANEL_ACTIVE if w == self.width else PANEL_BTN)
        kind = "TAMANHO DO TEXTO" if self.tool == "text" else \
               "TAMANHO DA BORRACHA" if self.tool == "eraser" else "ESPESSURA"
        self.size_lbl.configure(text=f"{kind}  ·  {self.width}")
        self.fill_btn.configure(text=("☑ Preencher formas" if self.fill else "☐ Preencher formas"))

    # ------------------------------------------------------------ settings
    def set_tool(self, t):
        self.commit_text()
        self.tool = t
        self.selected = None
        self.canvas.configure(cursor="arrow" if t == "select" else
                              "xterm" if t == "text" else "crosshair")
        self.refresh_ui()

    def set_color(self, c):
        self.color = c
        self.refresh_ui()

    @property
    def width(self):
        return self.sizes[self.tool]

    @width.setter
    def width(self, value):
        self.sizes[self.tool] = value

    def presets(self):
        return PRESETS.get(self.tool, DEFAULT_PRESETS)

    def set_width(self, w):
        self.width = w
        if self.text_widget is not None and self.tool == "text":
            self.resize_text_widget(w)
        self.refresh_ui()

    # ------------------------------------------------------------ ctrl+scroll
    def on_ctrl_wheel(self, e):
        steps = 1 if e.delta > 0 else -1
        if self.tool == "select" and self.selected and self.canvas.type(self.selected):
            self.resize_selected(steps)
            return "break"
        lo, hi, step = SIZE_LIMITS.get(self.tool, DEFAULT_LIMITS)
        new = max(lo, min(hi, self.width + steps * step))
        if new != self.width:
            self.set_width(new)
        self.show_size_preview()
        return "break"

    def resize_text_widget(self, size):
        x, y, _, color = self.text_pos
        self.text_pos = (x, y, size, color)
        self.text_widget.configure(font=("Segoe UI", size))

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
                          font=("Segoe UI", w), tags="preview")
        else:
            r = max(w / 2, 1)
            c.create_oval(px - r, py - r, px + r, py + r, tags="preview",
                          outline="#888888" if self.tool == "eraser" else self.color,
                          fill="" if self.tool == "eraser" else self.color,
                          stipple="gray50" if self.tool == "marker" else "")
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
                      font=("Segoe UI", 10, "bold"), tags=("sizelbl", "sizelbl_t"))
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
            self.color = c
            self.refresh_ui()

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
                self.q.get_nowait()
                try:
                    self.toggle()
                except Exception:
                    # nao deixa um erro derrubar o loop do atalho
                    self.log_error()
                    try:
                        self.root.withdraw()
                    except Exception:
                        pass
        except queue.Empty:
            pass
        self.root.after(40, self.poll)

    def log_error(self):
        import traceback
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "erro.log")
        with open(path, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n" + traceback.format_exc() + "\n")

    def toggle(self):
        if self.root.state() == "withdrawn":
            self.show()
        else:
            self.hide()

    def show(self):
        x0, y0, x1, y1 = active_monitor_rect()
        img = ImageGrab.grab(bbox=(x0, y0, x1, y1), all_screens=True)
        self.shot = ImageTk.PhotoImage(img)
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
        self.root.focus_force()
        self.canvas.focus_set()

    def hide(self):
        self.commit_text()
        self.root.withdraw()

    def quit(self):
        self.root.destroy()
        os._exit(0)

    def toast(self, msg):
        lb = tk.Label(self.canvas, text=msg, bg="#2f9e44", fg="white",
                      font=("Segoe UI", 11, "bold"), padx=14, pady=8)
        lb.place(relx=0.5, y=24, anchor="n")
        self.root.after(2500, lb.destroy)

    # ------------------------------------------------------------ events
    def bind_events(self):
        c = self.canvas
        c.bind("<ButtonPress-1>", self.on_press)
        c.bind("<B1-Motion>", self.on_drag)
        c.bind("<ButtonRelease-1>", self.on_release)
        r = self.root
        r.bind("<Escape>", lambda e: self.hide())
        r.bind("<Control-z>", lambda e: self.undo())
        r.bind("<Control-y>", lambda e: self.redo())
        r.bind("<Control-Z>", lambda e: self.redo())
        r.bind("<Control-s>", lambda e: self.save())
        r.bind("<Delete>", lambda e: self.delete_selected())
        r.bind("<BackSpace>", lambda e: self.delete_selected())
        r.bind("<Tab>", lambda e: self.toggle_sidebar() or "break")
        r.bind("<Key>", self.on_key)
        r.bind("<Control-MouseWheel>", self.on_ctrl_wheel)

    def on_key(self, e):
        if self.text_widget is not None or e.state & 0x4 or e.state & 0x20000:
            return
        for tid, _, key in TOOLS:
            if e.keysym.lower() == key:
                self.set_tool(tid)
                return

    def toggle_sidebar(self):
        if self.sidebar_visible:
            self.side.place_forget()
        else:
            self.side.place(x=12, rely=0.5, anchor="w")
        self.sidebar_visible = not self.sidebar_visible

    # ------------------------------------------------------------ drawing
    def add(self, kind, coords, **opts):
        fn = {"line": self.canvas.create_line, "rect": self.canvas.create_rectangle,
              "oval": self.canvas.create_oval, "poly": self.canvas.create_polygon,
              "text": self.canvas.create_text}[kind]
        iid = fn(*coords, **opts, tags="obj")
        self.meta[iid] = (kind, opts)
        return iid

    def shape_coords(self, x0, y0, x1, y1, shift):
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
                                capstyle="butt", joinstyle="round", smooth=True, stipple="gray50")
        elif t in ("line", "arrow", "rect", "ellipse", "triangle", "diamond"):
            kind = {"line": "line", "arrow": "line", "rect": "rect",
                    "ellipse": "oval", "triangle": "poly", "diamond": "poly"}[t]
            coords = self.shape_coords(x, y, x, y, False)
            self.cur = self.add(kind, coords, **self.shape_opts())
        elif t == "select":
            self.selected = self.item_at(x, y)
            self.canvas.delete("selbox")
            self.show_selection()
        elif t == "eraser":
            self.erase_at(x, y)
        elif t == "text":
            self.start_text(x, y)

    def on_drag(self, e):
        x, y = e.x, e.y
        t = self.tool
        shift = bool(e.state & 0x1)
        if t in ("pen", "marker") and self.cur:
            self.pts += [x, y]
            self.canvas.coords(self.cur, *self.pts)
        elif self.cur and t in ("line", "arrow", "rect", "ellipse", "triangle", "diamond"):
            self.canvas.coords(self.cur, *self.shape_coords(*self.start, x, y, shift))
        elif t == "select" and self.selected:
            dx, dy = x - self.last[0], y - self.last[1]
            self.canvas.move(self.selected, dx, dy)
            self.canvas.delete("selbox")
            self.show_selection()
            self.moved = self.moved or abs(x - self.start[0]) + abs(y - self.start[1]) > 2
        elif t == "eraser":
            self.erase_at(x, y)
        self.last = (x, y)

    def on_release(self, e):
        t = self.tool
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

    erased = False

    def item_at(self, x, y):
        hits = [i for i in self.canvas.find_overlapping(x - 5, y - 5, x + 5, y + 5)
                if "obj" in self.canvas.gettags(i)]
        return hits[-1] if hits else None

    def show_selection(self):
        if self.selected and self.canvas.type(self.selected):
            x0, y0, x1, y1 = self.canvas.bbox(self.selected)
            self.canvas.create_rectangle(x0 - 4, y0 - 4, x1 + 4, y1 + 4, outline="#5b5bd6",
                                         dash=(4, 3), width=1, tags="selbox")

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
        size = self.width
        dark = self.color.lower() in ("#ffffff", "#fcc419")
        w = tk.Text(self.canvas, width=14, height=1, font=("Segoe UI", size), wrap="none",
                    fg=self.color, bg="#1e1e1e" if dark else "#ffffff",
                    insertbackground=self.color, relief="solid", bd=1, undo=True)
        self.text_widget = w
        self.text_pos = (x, y, size, self.color)
        self.canvas.create_window(x, y, window=w, anchor="nw", tags="textwin")
        w.bind("<Control-Return>", lambda e: self.commit_text() or "break")
        w.bind("<Escape>", lambda e: self.commit_text() or "break")
        w.bind("<KeyRelease>", self.fit_text)
        w.focus_set()

    def fit_text(self, _=None):
        w = self.text_widget
        if not w:
            return
        lines = w.get("1.0", "end-1c").split("\n")
        w.configure(height=len(lines), width=max(14, max(len(l) for l in lines) + 2))

    def commit_text(self):
        w = self.text_widget
        if not w:
            return
        txt = w.get("1.0", "end-1c").rstrip()
        x, y, size, color = self.text_pos
        self.text_widget = None
        self.canvas.delete("textwin")
        w.destroy()
        if txt:
            self.add("text", [x + 4, y + 2], text=txt, fill=color, anchor="nw",
                     font=("Segoe UI", size))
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
    def save(self):
        self.commit_text()
        self.canvas.delete("selbox")
        was_visible = self.sidebar_visible
        if was_visible:
            self.side.place_forget()
        self.root.update()
        time.sleep(0.05)
        x, y = self.canvas.winfo_rootx(), self.canvas.winfo_rooty()
        img = ImageGrab.grab(bbox=(x, y, x + self.canvas.winfo_width(), y + self.canvas.winfo_height()),
                             all_screens=True)
        if was_visible:
            self.side.place(x=12, rely=0.5, anchor="w")
        os.makedirs(SAVE_DIR, exist_ok=True)
        path = os.path.join(SAVE_DIR, time.strftime("quadro_%Y%m%d_%H%M%S.png"))
        img.save(path)
        self.toast(f"Salvo em {path}")


def main():
    ctypes.wintypes = __import__("ctypes.wintypes").wintypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        ctypes.windll.user32.SetProcessDPIAware()

    root = tk.Tk()
    root.title("Quadro")
    app = Quadro(root)

    ok_event, result = threading.Event(), {}
    try:
        start_hotkey_thread(app.q, ok_event, result)
    except ValueError as err:
        messagebox.showerror("Quadro", f"Atalho inválido: {err}")
        return
    ok_event.wait(2)
    if not result.get("ok"):
        messagebox.showerror("Quadro", f"Não consegui registrar o atalho {HOTKEY}.\n"
                                       "Ele já está em uso (talvez o Quadro já esteja aberto).")
        return
    if "--show" in sys.argv:
        app.show()
    root.mainloop()


if __name__ == "__main__":
    main()
