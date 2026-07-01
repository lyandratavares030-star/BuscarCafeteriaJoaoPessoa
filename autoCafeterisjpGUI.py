import tkinter as tk
from tkinter import ttk, font
import csv
import os
import subprocess
import threading
import re
from datetime import datetime
import json
import webbrowser

# ─────────────────────────────────────────────
#  PALETA MINIMALISTA (estilo dashboard claro)
# ─────────────────────────────────────────────
BG_ROOT       = "#f0f2f5"
BG_SIDEBAR    = "#ffffff"
BG_CARD       = "#ffffff"
BG_CONTENT    = "#f0f2f5"
BG_TABLE_HEAD = "#f8f9fb"
BG_ROW_ALT    = "#fafbfd"
BG_ROW_SEL    = "#e8f8f4"
BG_ROW_HOVER  = "#f4fdf9"

BORDER_COLOR  = "#e4e8ef"
BORDER_CARD   = "#e8ecf2"

ACCENT        = "#10b981"   # teal/green
ACCENT_HOVER  = "#059669"
ACCENT_LIGHT  = "#d1fae5"
ACCENT_TEXT   = "#065f46"

BTN_BLUE      = "#6366f1"
BTN_BLUE_H    = "#4f52d4"
BTN_BLUE_LIGHT= "#eef2ff"

SIDEBAR_ACTIVE_BG  = "#ecfdf5"
SIDEBAR_ACTIVE_FG  = ACCENT
SIDEBAR_ACTIVE_BAR = ACCENT

TEXT_H1       = "#111827"
TEXT_H2       = "#1f2937"
TEXT_BODY     = "#374151"
TEXT_SECONDARY= "#6b7280"
TEXT_MUTED    = "#9ca3af"
STAR_COLOR    = "#f59e0b"
DANGER        = "#ef4444"
SUCCESS       = "#10b981"

# ─────────────────────────────────────────────
#  CAMINHOS E ARQUIVOS
# ─────────────────────────────────────────────
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
CSV_PATH     = os.path.join(SCRIPT_DIR, "cafeterias_joao_pessoa.csv")
SCRIPT_PATH  = os.path.join(SCRIPT_DIR, "buscarCafeteriaAuto.py")
VISITED_PATH = os.path.join(SCRIPT_DIR, "visited_cafeterias.json")

BAIRROS = [
    "Todos os Bairros", "Tambaú", "Cabo Branco", "Manaíra", "Bessa",
    "Altiplano", "Bancários", "Torre", "Centro", "Miramar",
    "Bairro dos Estados", "Tambiá", "Mangabeira"
]

# ─────────────────────────────────────────────
#  PERSISTÊNCIA DE VISITADOS
# ─────────────────────────────────────────────
def load_visited() -> set:
    if os.path.exists(VISITED_PATH):
        try:
            with open(VISITED_PATH, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            return set()
    return set()

def save_visited(visited_set: set):
    try:
        with open(VISITED_PATH, "w", encoding="utf-8") as f:
            json.dump(list(visited_set), f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Erro ao salvar visitados: {e}")

# ─────────────────────────────────────────────
#  UTILITÁRIOS
# ─────────────────────────────────────────────
def parse_rating(raw: str) -> float:
    if not raw or raw.strip() in ("N/A", ""):
        return -1.0
    m = re.search(r"(\d+)[,.](\d+)", raw)
    if m:
        return float(f"{m.group(1)}.{m.group(2)}")
    m2 = re.search(r"(\d+)", raw)
    if m2:
        return float(m2.group(1))
    return -1.0

def stars_str(rating: float) -> str:
    if rating < 0:
        return "—"
    full  = int(rating)
    half  = 1 if (rating - full) >= 0.4 else 0
    empty = 5 - full - half
    stars = "★" * full + ("½" if half else "") + "☆" * empty
    return f"{stars}  {rating:.1f}"

def load_data(bairro_filter: str = "Todos os Bairros", sort_desc: bool = True) -> list:
    rows = []
    if not os.path.exists(CSV_PATH):
        return rows
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            b = row.get("Bairro", "").strip()
            if bairro_filter != "Todos os Bairros" and b != bairro_filter:
                continue
            rows.append({**row, "_rating": parse_rating(row.get("Avaliação", ""))})
    rows.sort(key=lambda r: r["_rating"], reverse=sort_desc)
    return rows

def get_last_modified() -> str:
    if not os.path.exists(CSV_PATH):
        return "Nunca atualizado"
    ts = os.path.getmtime(CSV_PATH)
    return datetime.fromtimestamp(ts).strftime("%d/%m/%Y  %H:%M")

def get_stats():
    rows = load_data("Todos os Bairros")
    total = len(rows)
    rated = [r["_rating"] for r in rows if r["_rating"] > 0]
    top   = max(rated) if rated else 0.0
    avg   = (sum(rated) / len(rated)) if rated else 0.0
    return total, top, avg

# ─────────────────────────────────────────────
#  DESENHO DE CANTOS ARREDONDADOS E WIDGETS
# ─────────────────────────────────────────────
def draw_rounded_rect(canvas, x1, y1, x2, y2, radius, **kwargs):
    points = [
        x1 + radius, y1,
        x2 - radius, y1,
        x2, y1,
        x2, y1 + radius,
        x2, y2 - radius,
        x2, y2,
        x2 - radius, y2,
        x1 + radius, y2,
        x1, y2,
        x1, y2 - radius,
        x1, y1 + radius,
        x1, y1
    ]
    return canvas.create_polygon(points, **kwargs, smooth=True)

def card(parent, padx=0, pady=0, radius=24, **kwargs):
    """Cria um Card com cantos super arredondados modernos usando Canvas."""
    canvas = tk.Canvas(parent, bg=parent.cget("bg"), highlightthickness=0, bd=0)
    inner = tk.Frame(canvas, bg=BG_CARD, padx=padx, pady=pady)
    
    def _redraw(event=None):
        canvas.delete("all")
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w > 4 and h > 4:
            draw_rounded_rect(canvas, 0, 0, w, h, radius, fill=BORDER_CARD, outline="")
            draw_rounded_rect(canvas, 1, 1, w - 1, h - 1, radius - 1, fill=BG_CARD, outline="")
            
    canvas.bind("<Configure>", _redraw)
    inner.place(x=3, y=3, width=-6, height=-6, relwidth=1.0, relheight=1.0)
    return canvas, inner


class ModernButton(tk.Canvas):
    """Botão arredondado premium (Estilo Pílula)."""
    def __init__(self, parent, text, bg, fg, hover_bg, cmd, radius=18, font=None, height=38, width=None, **kwargs):
        super().__init__(parent, bg=parent.cget("bg"), highlightthickness=0, bd=0, cursor="hand2", height=height, **kwargs)
        if width:
            self.config(width=width)
        self.text = text
        self.bg = bg
        self.fg = fg
        self.hover_bg = hover_bg
        self.cmd = cmd
        self.radius = radius
        self.font = font or font.Font(family="Segoe UI", size=10, weight="bold")
        self.height = height
        self.width_val = width
        self.enabled = True
        
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Enter>", lambda e: self.on_enter())
        self.bind("<Leave>", lambda e: self.on_leave())
        self.bind("<Button-1>", lambda e: self.on_click())

    def draw(self, color=None):
        if color is None:
            color = self.bg if self.enabled else "#e5e7eb"
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 10: w = self.width_val or 130
        if h < 10: h = self.height
        fg_color = self.fg if self.enabled else "#9ca3af"
        draw_rounded_rect(self, 0, 0, w, h, self.radius, fill=color, outline="")
        self.create_text(w/2, h/2, text=self.text, fill=fg_color, font=self.font, justify="center")

    def set_text(self, new_text):
        self.text = new_text
        self.draw()
        
    def set_state(self, enabled):
        self.enabled = enabled
        self.draw()

    def on_enter(self):
        if self.enabled:
            self.draw(self.hover_bg)

    def on_leave(self):
        if self.enabled:
            self.draw(self.bg)

    def on_click(self):
        if self.enabled and self.cmd:
            self.cmd()


class ModernNavItem(tk.Canvas):
    """Item de menu/filtro da sidebar no estilo pílula arredondada."""
    def __init__(self, parent, text, is_active, cmd, radius=14, font=None, height=36, **kwargs):
        super().__init__(parent, bg=BG_SIDEBAR, highlightthickness=0, bd=0, cursor="hand2", height=height, **kwargs)
        self.text = text
        self.is_active = is_active
        self.cmd = cmd
        self.radius = radius
        self.font = font or font.Font(family="Segoe UI", size=10)
        self.height = height
        
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Enter>", lambda e: self.on_enter())
        self.bind("<Leave>", lambda e: self.on_leave())
        self.bind("<Button-1>", lambda e: self.on_click())

    def draw(self, is_hover=False):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 10: w = 200
        if h < 10: h = self.height
        
        if self.is_active:
            bg_color = SIDEBAR_ACTIVE_BG
            fg_color = SIDEBAR_ACTIVE_FG
            font_to_use = font.Font(family="Segoe UI", size=10, weight="bold")
        else:
            bg_color = BG_ROW_ALT if is_hover else BG_SIDEBAR
            fg_color = TEXT_BODY
            font_to_use = self.font
            
        # Fundo pílula arredondada
        draw_rounded_rect(self, 8, 2, w - 8, h - 2, self.radius, fill=bg_color, outline="")
        
        # Barra lateral colorida arredondada
        if self.is_active:
            draw_rounded_rect(self, 8, 6, 12, h - 6, 2, fill=ACCENT, outline="")
            
        # Texto
        self.create_text(26 if self.is_active else 20, h/2, text=self.text, fill=fg_color, font=font_to_use, anchor="w")

    def set_active(self, is_active):
        self.is_active = is_active
        self.draw()

    def on_enter(self):
        if not self.is_active:
            self.draw(is_hover=True)

    def on_leave(self):
        if not self.is_active:
            self.draw(is_hover=False)

    def on_click(self):
        if self.cmd:
            self.cmd()


# ─────────────────────────────────────────────
#  APLICAÇÃO PRINCIPAL
# ─────────────────────────────────────────────
class CafeteriaApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Cafeterias JP")
        self.geometry("1280x800")
        self.minsize(1020, 680)
        self.configure(bg=BG_ROOT)

        # Estados
        self._selected_bairro = tk.StringVar(value="Todos os Bairros")
        self._active_tab      = tk.StringVar(value="discover")
        self._sort_desc       = True
        self._updating        = False
        
        self._visited         = load_visited()
        self._sidebar_btns: dict[str, ModernNavItem] = {}
        self._menu_btns: dict[str, ModernNavItem] = {}
        
        # Auto-complete widgets flutuantes
        self._autocomplete_frame = None
        self._listbox = None

        # Fontes
        self._f_logo    = font.Font(family="Segoe UI", size=13, weight="bold")
        self._f_h1      = font.Font(family="Segoe UI", size=20, weight="bold")
        self._f_h2      = font.Font(family="Segoe UI", size=13, weight="bold")
        self._f_stat    = font.Font(family="Segoe UI", size=26, weight="bold")
        self._f_label   = font.Font(family="Segoe UI", size=9)
        self._f_body    = font.Font(family="Segoe UI", size=10)
        self._f_btn     = font.Font(family="Segoe UI", size=10, weight="bold")
        self._f_tag     = font.Font(family="Segoe UI", size=9, weight="bold")
        self._f_nav     = font.Font(family="Segoe UI", size=10)
        self._f_nav_act = font.Font(family="Segoe UI", size=10, weight="bold")

        self._build_layout()
        self._refresh_table()
        
        # Binder global para esconder autocomplete ao clicar fora
        self.bind("<Button-1>", self._check_click_outside)

    # ── Layout principal ──────────────────────
    def _build_layout(self):
        self._sidebar = tk.Frame(self, bg=BG_SIDEBAR, width=230)
        self._sidebar.pack(side="left", fill="y")
        self._sidebar.pack_propagate(False)

        # Separador vertical
        tk.Frame(self, bg=BORDER_COLOR, width=1).pack(side="left", fill="y")

        self._content = tk.Frame(self, bg=BG_CONTENT)
        self._content.pack(side="left", fill="both", expand=True)

        self._build_sidebar()
        self._build_content()

    # ── Sidebar ───────────────────────────────
    def _build_sidebar(self):
        s = self._sidebar

        # Logo
        logo_frame = tk.Frame(s, bg=BG_SIDEBAR, pady=22)
        logo_frame.pack(fill="x", padx=18)
        tk.Label(logo_frame, text="☕", font=font.Font(size=16),
                 bg=BG_SIDEBAR, fg=ACCENT).pack(side="left")
        tk.Label(logo_frame, text=" Cafeterias JP", font=self._f_logo,
                 bg=BG_SIDEBAR, fg=TEXT_H1).pack(side="left")

        tk.Frame(s, bg=BORDER_COLOR, height=1).pack(fill="x", padx=0, pady=0)

        # Menu Principal
        tk.Label(s, text="MENU", font=self._f_tag,
                 bg=BG_SIDEBAR, fg=TEXT_MUTED).pack(anchor="w", padx=18, pady=(18, 6))

        self._menu_frame = tk.Frame(s, bg=BG_SIDEBAR)
        self._menu_frame.pack(fill="x")
        self._add_menu_item("🔍  Descobrir Cafeterias", "discover")
        self._add_menu_item("✅  Minhas Visitas", "visited")

        tk.Frame(s, bg=BORDER_COLOR, height=1).pack(fill="x", padx=0, pady=10)

        # Seção Bairros
        tk.Label(s, text="FILTRO POR BAIRRO", font=self._f_tag,
                 bg=BG_SIDEBAR, fg=TEXT_MUTED).pack(anchor="w", padx=18, pady=(8, 6))

        # Painel rolável para Bairros
        container = tk.Frame(s, bg=BG_SIDEBAR)
        container.pack(fill="both", expand=True)
        
        canvas_scroll = tk.Canvas(container, bg=BG_SIDEBAR, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas_scroll.yview)
        self._nav_frame = tk.Frame(canvas_scroll, bg=BG_SIDEBAR)
        
        self._nav_frame.bind(
            "<Configure>",
            lambda e: canvas_scroll.configure(scrollregion=canvas_scroll.bbox("all"))
        )
        canvas_scroll.create_window((0, 0), window=self._nav_frame, anchor="nw", width=212)
        canvas_scroll.configure(yscrollcommand=scrollbar.set)
        
        canvas_scroll.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for bairro in BAIRROS:
            self._add_nav_item(bairro)

        # Separador + info versão
        tk.Frame(s, bg=BORDER_COLOR, height=1).pack(fill="x", padx=0, pady=16)
        tk.Label(s, text="v3.2  ·  João Pessoa, PB", font=self._f_label,
                 bg=BG_SIDEBAR, fg=TEXT_MUTED).pack(anchor="w", padx=18, pady=(0, 10))

    def _add_menu_item(self, text: str, tab_id: str):
        is_active = tab_id == self._active_tab.get()
        
        btn = ModernNavItem(self._menu_frame, text=text, is_active=is_active,
                            cmd=lambda: self._select_tab(tab_id), font=self._f_nav)
        btn.pack(fill="x", pady=2)
        self._menu_btns[tab_id] = btn

    def _select_tab(self, tab_id: str):
        prev = self._active_tab.get()
        if prev in self._menu_btns:
            self._menu_btns[prev].set_active(False)

        self._active_tab.set(tab_id)
        if tab_id in self._menu_btns:
            self._menu_btns[tab_id].set_active(True)

        self._refresh_table()
        self._update_header()

    def _add_nav_item(self, bairro: str):
        is_active = bairro == self._selected_bairro.get()
        
        btn = ModernNavItem(self._nav_frame, text=bairro, is_active=is_active,
                            cmd=lambda: self._select_bairro(bairro), font=self._f_nav)
        btn.pack(fill="x", pady=1)
        self._sidebar_btns[bairro] = btn

    def _select_bairro(self, bairro: str):
        prev = self._selected_bairro.get()
        if prev in self._sidebar_btns:
            self._sidebar_btns[prev].set_active(False)

        self._selected_bairro.set(bairro)
        if bairro in self._sidebar_btns:
            self._sidebar_btns[bairro].set_active(True)

        self._refresh_table()
        self._update_header()

    # ── Conteúdo ──────────────────────────────
    def _build_content(self):
        c = self._content
        c.columnconfigure(0, weight=1)
        c.rowconfigure(2, weight=1)

        self._build_topbar(c)
        self._build_stat_cards(c)
        self._build_table_section(c)
        self._build_bottombar(c)

    def _build_topbar(self, parent):
        bar = tk.Frame(parent, bg=BG_CONTENT)
        bar.grid(row=0, column=0, sticky="ew", padx=28, pady=(24, 0))

        left = tk.Frame(bar, bg=BG_CONTENT)
        left.pack(side="left")

        self._lbl_h1 = tk.Label(left, text="Boas-vindas!", font=self._f_h1,
                                  bg=BG_CONTENT, fg=TEXT_H1)
        self._lbl_h1.pack(anchor="w")

        self._lbl_sub = tk.Label(left, text="Explore as melhores cafeterias de João Pessoa · PB",
                                  font=self._f_body, bg=BG_CONTENT, fg=TEXT_SECONDARY)
        self._lbl_sub.pack(anchor="w")

        # Chip de atualização
        right = tk.Frame(bar, bg=BG_CONTENT)
        right.pack(side="right", anchor="s")

        chip = tk.Frame(right, bg=ACCENT_LIGHT, padx=10, pady=5)
        chip.pack()
        tk.Label(chip, text="⟳  Última atualização:", font=self._f_tag,
                 bg=ACCENT_LIGHT, fg=ACCENT_TEXT).pack(side="left")
        self._lbl_updated = tk.Label(chip, text=get_last_modified(),
                                      font=self._f_tag, bg=ACCENT_LIGHT, fg=ACCENT_TEXT)
        self._lbl_updated.pack(side="left", padx=(4, 0))

    def _build_stat_cards(self, parent):
        row = tk.Frame(parent, bg=BG_CONTENT)
        row.grid(row=1, column=0, sticky="ew", padx=28, pady=18)
        row.columnconfigure((0, 1, 2), weight=1)

        total, top, avg = get_stats()
        self._stat_cards_frame = row

        self._s_total_lbl = self._make_stat_card(row, 0, "☕", str(total), "Cafeterias encontradas")
        self._s_visited_lbl = self._make_stat_card(row, 1, "✅", str(len(self._visited)), "Cafeterias visitadas")
        self._s_top_lbl = self._make_stat_card(row, 2, "★", f"{top:.1f}", "Melhor avaliação")

    def _make_stat_card(self, parent, col, icon, value, label):
        outer, inner = card(parent, padx=20, pady=16, radius=24)
        outer.grid(row=0, column=col, sticky="ew",
                   padx=(0 if col == 0 else 10, 10 if col < 2 else 0))

        top_row = tk.Frame(inner, bg=BG_CARD)
        top_row.pack(anchor="w", fill="x")

        icon_box = tk.Frame(top_row, bg=ACCENT_LIGHT, width=36, height=36)
        icon_box.pack(side="left")
        icon_box.pack_propagate(False)
        tk.Label(icon_box, text=icon, font=font.Font(size=14),
                 bg=ACCENT_LIGHT, fg=ACCENT).place(relx=0.5, rely=0.5, anchor="center")

        val_lbl = tk.Label(inner, text=value, font=self._f_stat,
                           bg=BG_CARD, fg=TEXT_H1)
        val_lbl.pack(anchor="w", pady=(8, 2))

        tk.Label(inner, text=label, font=self._f_label,
                 bg=BG_CARD, fg=TEXT_SECONDARY).pack(anchor="w")

        return val_lbl

    def _build_table_section(self, parent):
        wrapper = tk.Frame(parent, bg=BG_CONTENT)
        wrapper.grid(row=2, column=0, sticky="nsew", padx=28, pady=(0, 4))
        wrapper.rowconfigure(1, weight=1)
        wrapper.columnconfigure(0, weight=1)

        # Cabeçalho da tabela
        thead = tk.Frame(wrapper, bg=BG_CONTENT)
        thead.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        self._lbl_table_title = tk.Label(thead, text="Lista de Cafeterias",
                                          font=self._f_h2, bg=BG_CONTENT, fg=TEXT_H2)
        self._lbl_table_title.pack(side="left")

        self._lbl_count = tk.Label(thead, text="",
                                    font=self._f_label, bg=BG_CONTENT, fg=TEXT_MUTED)
        self._lbl_count.pack(side="left", padx=8, anchor="s", pady=2)

        # 🔍 Lupa de Pesquisa com visual arredondado moderno
        search_outer, search_inner = card(thead, padx=6, pady=2, radius=12)
        search_outer.pack(side="left", padx=(18, 0), anchor="center")
        search_outer.config(width=200, height=28)
        search_outer.pack_propagate(False)
        search_inner.pack_propagate(False)

        tk.Label(search_inner, text="🔍", bg=BG_CARD, fg=TEXT_MUTED, font=self._f_label).pack(side="left", padx=(2, 0))

        self._search_var = tk.StringVar()
        self._search_entry = tk.Entry(
            search_inner, textvariable=self._search_var, bg=BG_CARD, fg=TEXT_BODY,
            bd=0, highlightthickness=0, insertbackground=TEXT_BODY, font=self._f_body
        )
        self._search_entry.pack(side="left", fill="both", expand=True, padx=(4, 0))
        self._search_var.trace_add("write", self._on_search_change)

        # Botão de ordenação
        self._sort_btn = ModernButton(
            thead, "↓ Melhor nota", BTN_BLUE_LIGHT, BTN_BLUE, "#dde3ff",
            self._toggle_sort, radius=14, font=self._f_tag, height=28, width=125
        )
        self._sort_btn.pack(side="right")

        # Card da tabela
        outer, inner = card(wrapper, radius=24)
        outer.grid(row=1, column=0, sticky="nsew")
        inner.rowconfigure(0, weight=1)
        inner.columnconfigure(0, weight=1)

        self._build_treeview(inner)

    def _build_treeview(self, parent):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("Clean.Treeview",
                         background=BG_CARD,
                         foreground=TEXT_BODY,
                         fieldbackground=BG_CARD,
                         rowheight=44,
                         font=("Segoe UI", 10),
                         borderwidth=0,
                         relief="flat")
        style.configure("Clean.Treeview.Heading",
                         background=BG_TABLE_HEAD,
                         foreground=TEXT_SECONDARY,
                         font=("Segoe UI", 9, "bold"),
                         relief="flat",
                         borderwidth=0,
                         padding=(8, 10))
        style.map("Clean.Treeview",
                  background=[("selected", BG_ROW_SEL)],
                  foreground=[("selected", ACCENT_TEXT)])
        style.map("Clean.Treeview.Heading",
                  background=[("active", BG_TABLE_HEAD)])

        cols = ("#", "Visitada", "Nome", "Bairro", "Avaliação", "Categoria", "Endereço", "Link")
        self._tree = ttk.Treeview(parent, columns=cols, show="headings",
                                   style="Clean.Treeview", selectmode="browse")

        self._tree.heading("#",         text="#",             anchor="center")
        self._tree.heading("Visitada",  text="Visitada",      anchor="center")
        self._tree.heading("Nome",      text="Nome",          anchor="w")
        self._tree.heading("Bairro",    text="Bairro",        anchor="w")
        self._tree.heading("Avaliação", text="★ Avaliação",   anchor="center")
        self._tree.heading("Categoria", text="Categoria",     anchor="w")
        self._tree.heading("Endereço",  text="Endereço",      anchor="w")
        self._tree.heading("Link",      text="Link Maps",     anchor="center")

        self._tree.column("#",         width=42,  stretch=False, anchor="center")
        self._tree.column("Visitada",  width=70,  stretch=False, anchor="center")
        self._tree.column("Nome",      width=200, minwidth=130)
        self._tree.column("Bairro",    width=110, minwidth=80)
        self._tree.column("Avaliação", width=140, minwidth=100, anchor="center")
        self._tree.column("Categoria", width=110, minwidth=80)
        self._tree.column("Endereço",  width=280, minwidth=120)
        self._tree.column("Link",      width=90,  stretch=False, anchor="center")

        self._tree.tag_configure("odd",  background=BG_CARD)
        self._tree.tag_configure("even", background=BG_ROW_ALT)
        self._tree.tag_configure("top",  foreground=ACCENT_TEXT)
        self._tree.tag_configure("visited", foreground=TEXT_SECONDARY)

        style.configure("Light.Vertical.TScrollbar",
                         troughcolor=BG_CONTENT, background=BORDER_COLOR, relief="flat")
        style.configure("Light.Horizontal.TScrollbar",
                         troughcolor=BG_CONTENT, background=BORDER_COLOR, relief="flat")

        vsb = ttk.Scrollbar(parent, orient="vertical",   command=self._tree.yview,
                             style="Light.Vertical.TScrollbar")
        hsb = ttk.Scrollbar(parent, orient="horizontal", command=self._tree.xview,
                             style="Light.Horizontal.TScrollbar")
        self._tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        self._tree.bind("<ButtonRelease-1>", self._on_table_click)

    def _on_table_click(self, event):
        region = self._tree.identify_region(event.x, event.y)
        if region != "cell":
            return
        
        column = self._tree.identify_column(event.x)
        item = self._tree.identify_row(event.y)
        if not item:
            return
            
        values = self._tree.item(item, "values")
        name = values[2]
        bairro = values[3]
        
        all_cafeterias = load_data("Todos os Bairros")
        matching = [c for c in all_cafeterias if c.get("Nome") == name and c.get("Bairro") == bairro]
        if not matching:
            return
        cafeteria = matching[0]
        maps_url = cafeteria.get("Link Google Maps", "")
        
        if column == "#2":
            unique_key = f"{name}::{bairro}"
            if unique_key in self._visited:
                self._visited.remove(unique_key)
            else:
                self._visited.add(unique_key)
            save_visited(self._visited)
            self._refresh_table()
            self._s_visited_lbl.config(text=str(len(self._visited)))
            
        elif column == "#8":
            if maps_url and maps_url.startswith("http"):
                webbrowser.open(maps_url)

    def _build_bottombar(self, parent):
        bar = tk.Frame(parent, bg=BG_CONTENT, pady=12)
        bar.grid(row=3, column=0, sticky="ew", padx=28)

        self._status_lbl = tk.Label(bar, text="", font=self._f_body,
                                     bg=BG_CONTENT, fg=TEXT_SECONDARY)
        self._status_lbl.pack(side="left")

        # Barra de progresso
        style = ttk.Style(self)
        style.configure("Green.Horizontal.TProgressbar",
                         troughcolor=BORDER_COLOR, background=ACCENT,
                         thickness=4, borderwidth=0)
        self._progress = ttk.Progressbar(bar, mode="indeterminate", length=160,
                                          style="Green.Horizontal.TProgressbar")

        # Botão Buscar Todos os Bairros
        self._btn_all = ModernButton(
            bar, "🔍  Buscar Todos os Bairros",
            BTN_BLUE_LIGHT, BTN_BLUE, "#dde3ff",
            lambda: self._run_scraper(all_bairros=True),
            radius=18, font=self._f_btn, height=36, width=220
        )
        self._btn_all.pack(side="right", padx=(8, 0))

        # Botão Atualizar Dados
        self._btn_update = ModernButton(
            bar, "⟳  Atualizar Dados",
            ACCENT, "#ffffff", ACCENT_HOVER,
            lambda: self._run_scraper(all_bairros=False),
            radius=18, font=self._f_btn, height=36, width=160
        )
        self._btn_update.pack(side="right")

    # ── Auto-complete & Pesquisa ────────────────
    def _on_search_change(self, *args):
        self._refresh_table()
        query = self._search_var.get().strip().lower()
        if not query:
            self._hide_autocomplete()
            return
            
        all_cafeterias = load_data("Todos os Bairros")
        suggestions = sorted(list(set(
            c.get("Nome") for c in all_cafeterias if query in c.get("Nome", "").lower()
        )))[:7]
        
        if suggestions:
            self._show_autocomplete(suggestions)
        else:
            self._hide_autocomplete()

    def _show_autocomplete(self, suggestions):
        if not self._autocomplete_frame:
            self._autocomplete_frame = tk.Frame(self, bg=BORDER_COLOR, bd=1)
            self._listbox = tk.Listbox(
                self._autocomplete_frame, bg=BG_CARD, fg=TEXT_BODY,
                font=self._f_body, bd=0, highlightthickness=0,
                selectbackground=SIDEBAR_ACTIVE_BG, selectforeground=SIDEBAR_ACTIVE_FG,
                activestyle="none"
            )
            self._listbox.pack(fill="both", expand=True, padx=1, pady=1)
            self._listbox.bind("<ButtonRelease-1>", self._on_autocomplete_select)
            self._listbox.bind("<Return>", self._on_autocomplete_select)
            
        self._listbox.delete(0, tk.END)
        for s in suggestions:
            self._listbox.insert(tk.END, s)
            
        self._listbox.config(height=len(suggestions))
        
        # Posiciona logo abaixo da entrada de busca
        x = self._search_entry.winfo_rootx() - self.winfo_rootx()
        y = self._search_entry.winfo_rooty() - self.winfo_rooty() + self._search_entry.winfo_height() + 6
        w = self._search_entry.winfo_width() + 16
        
        self._autocomplete_frame.place(x=x, y=y, width=w, height=len(suggestions) * 22 + 4)
        self._autocomplete_frame.lift()

    def _hide_autocomplete(self):
        if self._autocomplete_frame and self._autocomplete_frame.winfo_exists():
            self._autocomplete_frame.place_forget()

    def _on_autocomplete_select(self, event=None):
        if self._listbox.curselection():
            idx = self._listbox.curselection()[0]
            val = self._listbox.get(idx)
            self._search_var.set(val)
            self._hide_autocomplete()
            self._refresh_table()

    def _check_click_outside(self, event):
        if self._autocomplete_frame and self._autocomplete_frame.winfo_exists():
            if event.widget != self._search_entry and event.widget != self._listbox:
                self._hide_autocomplete()

    # ── Outras Lógicas ────────────────────────
    def _update_header(self):
        bairro = self._selected_bairro.get()
        tab = self._active_tab.get()
        
        if tab == "discover":
            self._lbl_table_title.config(text="Lista de Cafeterias")
            if bairro == "Todos os Bairros":
                self._lbl_h1.config(text="Descobrir Cafeterias")
                self._lbl_sub.config(text="Explore todas as melhores cafeterias de João Pessoa · PB")
            else:
                self._lbl_h1.config(text=f"{bairro}")
                self._lbl_sub.config(text=f"Explore cafeterias no bairro {bairro}  ·  João Pessoa, PB")
        else:
            self._lbl_table_title.config(text="Cafeterias Visitadas")
            if bairro == "Todos os Bairros":
                self._lbl_h1.config(text="Minhas Visitas")
                self._lbl_sub.config(text="Todas as cafeterias que você já visitou em João Pessoa")
            else:
                self._lbl_h1.config(text=f"Visitas em {bairro}")
                self._lbl_sub.config(text=f"Cafeterias visitadas no bairro {bairro}")

    def _toggle_sort(self):
        self._sort_desc = not self._sort_desc
        arrow = "↓" if self._sort_desc else "↑"
        label = "Melhor nota" if self._sort_desc else "Menor nota"
        self._sort_btn.set_text(f"{arrow} {label}")
        self._refresh_table()

    def _refresh_table(self):
        bairro = self._selected_bairro.get()
        tab = self._active_tab.get()
        
        all_rows = load_data(bairro, sort_desc=self._sort_desc)
        
        rows = []
        for r in all_rows:
            key = f"{r.get('Nome')}::{r.get('Bairro')}"
            is_visited = key in self._visited
            
            if tab == "discover":
                rows.append((r, is_visited))
            elif tab == "visited" and is_visited:
                rows.append((r, is_visited))

        # Filtro de pesquisa em tempo real (Lupa)
        query = self._search_var.get().strip().lower()
        if query:
            rows = [(r, is_v) for (r, is_v) in rows if query in r.get("Nome", "").lower()]

        for item in self._tree.get_children():
            self._tree.delete(item)

        for i, (row, is_visited) in enumerate(rows, 1):
            rv   = row["_rating"]
            stars = stars_str(rv) if rv >= 0 else "  —"
            
            if i == 1:   rank = "🥇"
            elif i == 2: rank = "🥈"
            elif i == 3: rank = "🥉"
            else:        rank = str(i)
            
            chk_icon = "☑" if is_visited else "☐"
            tag = "visited" if is_visited else ("top" if i <= 3 else ("odd" if i % 2 == 1 else "even"))
            has_link = "🔗 Abrir" if row.get("Link Google Maps", "").startswith("http") else "—"
            
            self._tree.insert("", "end", values=(
                rank,
                chk_icon,
                row.get("Nome", ""),
                row.get("Bairro", ""),
                stars,
                row.get("Categoria", ""),
                row.get("Endereço", ""),
                has_link
            ), tags=(tag,))

        total = len(rows)
        self._lbl_count.config(text=f"{total} resultado{'s' if total != 1 else ''}")

        if hasattr(self, "_s_total_lbl"):
            discover_rows = load_data("Todos os Bairros")
            self._s_total_lbl.config(text=str(len(discover_rows)))
            self._s_visited_lbl.config(text=str(len(self._visited)))

    # ── Scraper ───────────────────────────────
    def _run_scraper(self, all_bairros: bool = False):
        if self._updating:
            return
        self._updating = True
        self._set_buttons_state(False)
        
        bairro_selecionado = self._selected_bairro.get()
        if all_bairros or bairro_selecionado == "Todos os Bairros":
            msg = "⟳  Buscando todos os bairros…"
            args = []
        else:
            msg = f"⟳  Buscando bairro {bairro_selecionado}…"
            args = [bairro_selecionado]
            
        self._status_lbl.config(text=msg, fg=BTN_BLUE)
        self._progress.pack(side="left", padx=(10, 0))
        self._progress.start(12)
        threading.Thread(target=self._scraper_thread, args=(args,), daemon=True).start()

    def _scraper_thread(self, args):
        try:
            import sys
            cmd = [sys.executable, SCRIPT_PATH] + args
            result = subprocess.run(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            success = result.returncode == 0
        except Exception:
            success = False
        self.after(0, lambda: self._on_scraper_done(success))

    def _on_scraper_done(self, success: bool):
        self._progress.stop()
        self._progress.pack_forget()
        self._updating = False
        self._set_buttons_state(True)

        if success:
            self._lbl_updated.config(text=get_last_modified())
            self._status_lbl.config(text="✔  Dados atualizados com sucesso!", fg=SUCCESS)
        else:
            self._status_lbl.config(text="✘  Erro ao executar o script.", fg=DANGER)

        self._refresh_table()
        self.after(5000, lambda: self._status_lbl.config(text=""))

    def _set_buttons_state(self, enabled: bool):
        self._btn_update.set_state(enabled)
        self._btn_all.set_state(enabled)


if __name__ == "__main__":
    app = CafeteriaApp()
    app.mainloop()
