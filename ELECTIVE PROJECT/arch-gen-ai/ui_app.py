
import tkinter as tk
from tkinter import ttk, colorchooser, messagebox, filedialog
from datetime import datetime
import threading
import queue

from config import PATTERN_TYPES, COMPATIBLE_DESIGNS, LOAD_SCENARIOS
from llm_service import GemmaArchitectService
from geometry_engine import PatternRenderer

BG = "#0B1020"
PANEL = "#151B35"
CARD = "#1B2445"
CARD_ALT = "#252F55"
BORDER = "#39466F"
VIEW_BG = "#080D1C"

CYAN = "#35E0F2"
BLUE = "#438BFF"
PURPLE = "#A78BFA"
GREEN = "#38E6B0"
YELLOW = "#FFD166"
RED = "#FF6685"
ORANGE = "#FF9F68"
PINK = "#F472D0"

WHITE = "#F8FAFF"
MUTED = "#B0BAD4"
DIM = "#7885A5"

FONT = "Segoe UI"

PARAM_LIMITS = {
    "iterations": (8, 56),
    "angle": (20, 150),
    "size": (50, 150),
    "step": (2, 12),
    "sides": (3, 10),
    "layers": (1, 4)
}

ACCENT_COLORS = {
    "Cyan": CYAN,
    "Blue": BLUE,
    "Purple": PURPLE,
    "Green": GREEN,
    "Pink": PINK,
    "Orange": ORANGE,
    "Gold": YELLOW
}

BTN_PRIMARY = "#BDEBFF"
BTN_SECONDARY = "#DCCBFF"
BTN_SUCCESS = "#BFF2D0"
BTN_WARNING = "#FFE6A8"
BTN_DANGER = "#FFC6D5"
BTN_DARK = "#C8DFFF"
BTN_HOVER = "#FFFFFF"
BTN_TEXT = "#17243B"
BTN_HOVER_TEXT = "#263957"
BTN_PRESSED = "#E8F4FF"
BTN_DISABLED = "#263149"


class ArchGenApp:

    def __init__(self, root):

        self.root = root
        self.root.title("ARCH-GEN AI | Nexus Studio")
        self.root.geometry("1600x950")
        self.root.minsize(1250, 760)
        self.root.configure(bg=BG)

        self.llm = GemmaArchitectService()
        self.results = queue.Queue()

        self.is_busy = False
        self.closing = False

        self.parameter_scales = {}
        self.parameter_labels = {}
        self.metric_labels = {}
        self.palette_buttons = {}

        self._updating_controls = False
        self._redraw_job = None

        default = PATTERN_TYPES[0]

        self.selected_pattern = tk.StringVar(value=default)
        self.design_intent = tk.StringVar(
            value=COMPATIBLE_DESIGNS[default][0]
        )
        self.selected_load = tk.StringVar(
            value=list(LOAD_SCENARIOS)[1]
        )

        self.grid_var = tk.BooleanVar(value=True)
        self.bldg_var = tk.BooleanVar(value=True)

        self.selected_color = CYAN

        self.last_params = None
        self.last_report = None
        self.last_pattern = None
        self.last_intent = None

        self._last_mouse_x = 0
        self._last_mouse_y = 0

        self._build_styles()
        self._build_interface()
        self._init_renderer()

        self.root.after(100, self._process_results)
        self.root.protocol("WM_DELETE_WINDOW", self._close_app)

    def _build_styles(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Nexus.TCombobox",
            fieldbackground=CARD_ALT,
            background=CARD_ALT,
            foreground=WHITE,
            arrowcolor=CYAN,
            bordercolor=BORDER,
            lightcolor=BORDER,
            darkcolor=BORDER,
            padding=10,
            font=(FONT, 10)
        )

        style.map(
            "Nexus.TCombobox",
            fieldbackground=[
                ("readonly", CARD_ALT),
                ("focus", CARD_ALT)
            ],
            foreground=[("readonly", WHITE)],
            selectbackground=[("readonly", BLUE)],
            selectforeground=[("readonly", WHITE)]
        )

        style.configure(
            "Nexus.Horizontal.TProgressbar",
            background=CYAN,
            troughcolor=CARD_ALT,
            bordercolor=CARD_ALT,
            thickness=8
        )

        style.configure(
            "Nexus.Vertical.TScrollbar",
            background=CARD_ALT,
            troughcolor=BG,
            bordercolor=BG,
            arrowcolor=CYAN
        )

    def _label(
        self,
        parent,
        text,
        color=WHITE,
        size=10,
        bold=False,
        **kwargs
    ):

        return tk.Label(
            parent,
            text=text,
            bg=kwargs.pop("bg", PANEL),
            fg=color,
            font=(
                FONT,
                size,
                "bold" if bold else "normal"
            ),
            **kwargs
        )

    def _button(
        self,
        parent,
        text,
        command,
        color=CARD_ALT,
        fg=BTN_TEXT,
        hover=BTN_HOVER
    ):

        button = tk.Frame(
            parent,
            bg=color,
            highlightbackground=color,
            highlightthickness=1,
            cursor="hand2",
            bd=0
        )

        label = tk.Label(
            button,
            text=text,
            bg=color,
            fg=fg,
            font=(FONT, 10, "bold"),
            padx=18,
            pady=13,
            cursor="hand2"
        )

        label.pack(fill=tk.BOTH, expand=True)

        button.default_color = color
        button.default_fg = fg
        button.hover_color = hover
        button.disabled = False

        def on_enter(event):
            if button.disabled:
                return

            button.config(
                bg=hover,
                highlightbackground=hover,
                highlightthickness=2
            )

            label.config(
                bg=hover,
                fg=BTN_HOVER_TEXT
            )

        def on_leave(event):
            if button.disabled:
                return

            button.config(
                bg=button.default_color,
                highlightbackground=button.default_color,
                highlightthickness=1
            )

            label.config(
                bg=button.default_color,
                fg=button.default_fg
            )

        def on_press(event):
            if button.disabled:
                return "break"

            button.config(
                bg=BTN_PRESSED,
                highlightbackground=BTN_PRESSED,
                highlightthickness=2
            )

            label.config(
                bg=BTN_PRESSED,
                fg=BTN_TEXT
            )

            return "break"

        def on_release(event):
            if button.disabled:
                return "break"

            button.config(
                bg=hover,
                highlightbackground=hover,
                highlightthickness=2
            )

            label.config(
                bg=hover,
                fg=BTN_HOVER_TEXT
            )

            return "break"

        def on_click(event):
            if button.disabled:
                return "break"

            command()
            return "break"

        for widget in (button, label):
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
            widget.bind("<ButtonPress-1>", on_press)
            widget.bind("<ButtonRelease-1>", on_release)
            widget.bind("<Button-1>", on_click)

        button.set_state = (
            lambda enabled:
            self._set_custom_button_state(
                button,
                label,
                enabled
            )
        )

        return button

    def _set_custom_button_state(self, button, label, enabled):

        button.disabled = not enabled

        if enabled:

            button.config(
                bg=button.default_color,
                highlightbackground=button.default_color,
                highlightthickness=1,
                cursor="hand2"
            )

            label.config(
                bg=button.default_color,
                fg=button.default_fg,
                cursor="hand2"
            )

        else:

            button.config(
                bg=BTN_DISABLED,
                highlightbackground=BTN_DISABLED,
                highlightthickness=1,
                cursor="arrow"
            )

            label.config(
                bg=BTN_DISABLED,
                fg="#8793A9",
                cursor="arrow"
            )

    def _card(self, parent, title, subtitle=None):

        frame = tk.Frame(
            parent,
            bg=PANEL,
            highlightbackground="#465681",
            highlightthickness=1,
            padx=15,
            pady=14
        )

        heading = tk.Frame(frame, bg=PANEL)
        heading.pack(fill=tk.X, pady=(0, 13))

        self._label(
            heading,
            title.upper(),
            CYAN,
            10,
            True
        ).pack(side=tk.LEFT)

        if subtitle:
            self._label(
                heading,
                subtitle,
                PURPLE,
                8,
                True
            ).pack(side=tk.RIGHT)

        return frame

    def _section_label(self, parent, text):

        self._label(
            parent,
            text.upper(),
            MUTED,
            8,
            True
        ).pack(anchor="w", pady=(0, 6))

    def _build_interface(self):

        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        self._build_header()

        self.body = tk.Frame(self.root, bg=BG)

        self.body.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=14,
            pady=12
        )

        self.body.grid_rowconfigure(0, weight=1)
        self.body.grid_columnconfigure(0, minsize=290)
        self.body.grid_columnconfigure(1, weight=1)
        self.body.grid_columnconfigure(2, minsize=300)

        self._build_sidebar()
        self._build_viewport()
        self._build_inspector()
        self._build_footer()

    def _build_header(self):

        header = tk.Frame(
            self.root,
            bg=PANEL,
            height=82,
            padx=24,
            highlightbackground=BORDER,
            highlightthickness=1
        )

        header.grid(row=0, column=0, sticky="ew")
        header.pack_propagate(False)

        brand = tk.Frame(header, bg=PANEL)
        brand.pack(side=tk.LEFT, pady=12)

        logo = tk.Frame(
            brand,
            bg=PURPLE,
            width=5,
            height=38
        )

        logo.pack(side=tk.LEFT, padx=(0, 12))
        logo.pack_propagate(False)

        brand_text = tk.Frame(brand, bg=PANEL)
        brand_text.pack(side=tk.LEFT)

        self._label(
            brand_text,
            "ARCH-GEN AI",
            WHITE,
            21,
            True
        ).pack(anchor="w")

        self._label(
            brand_text,
            "NEXUS ARCHITECTURAL STUDIO",
            CYAN,
            8,
            True
        ).pack(anchor="w")

        center = tk.Frame(header, bg=PANEL)
        center.pack(side=tk.LEFT, padx=55)

        self.header_project = self._label(
            center,
            "UNTITLED PROJECT",
            WHITE,
            11,
            True
        )

        self.header_project.pack(anchor="w")

        self._label(
            center,
            "AI GENERATION  /  3D MODELING  /  DESIGN ANALYSIS",
            MUTED,
            8
        ).pack(anchor="w", pady=(4, 0))

        right = tk.Frame(header, bg=PANEL)
        right.pack(side=tk.RIGHT)

        self.engine_badge = tk.Label(
            right,
            text="● LOCAL AI ENGINE",
            bg=CARD_ALT,
            fg=GREEN,
            font=(FONT, 9, "bold"),
            padx=15,
            pady=10
        )

        self.engine_badge.pack(side=tk.RIGHT)

    def _build_sidebar(self):

        sidebar = tk.Frame(self.body, bg=BG)

        sidebar.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 8)
        )

        sidebar.grid_rowconfigure(1, weight=1)
        sidebar.grid_columnconfigure(0, weight=1)

        self._label(
            sidebar,
            "WORKSPACE",
            WHITE,
            13,
            True,
            bg=BG
        ).grid(
            row=0,
            column=0,
            sticky="w",
            pady=(4, 12)
        )

        scroll_area = tk.Frame(sidebar, bg=BG)

        scroll_area.grid(
            row=1,
            column=0,
            sticky="nsew"
        )

        scroll_area.grid_rowconfigure(0, weight=1)
        scroll_area.grid_columnconfigure(0, weight=1)

        self.sidebar_canvas = tk.Canvas(
            scroll_area,
            bg=BG,
            highlightthickness=0,
            bd=0
        )

        self.sidebar_canvas.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        sidebar_scrollbar = ttk.Scrollbar(
            scroll_area,
            orient="vertical",
            command=self.sidebar_canvas.yview,
            style="Nexus.Vertical.TScrollbar"
        )

        sidebar_scrollbar.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        self.sidebar_canvas.configure(
            yscrollcommand=sidebar_scrollbar.set
        )

        self.sidebar_content = tk.Frame(
            self.sidebar_canvas,
            bg=BG
        )

        self.sidebar_window = self.sidebar_canvas.create_window(
            (0, 0),
            window=self.sidebar_content,
            anchor="nw"
        )

        self.sidebar_content.bind(
            "<Configure>",
            lambda event: self.sidebar_canvas.configure(
                scrollregion=self.sidebar_canvas.bbox("all")
            )
        )

        self.sidebar_canvas.bind(
            "<Configure>",
            lambda event: self.sidebar_canvas.itemconfigure(
                self.sidebar_window,
                width=event.width
            )
        )

        self.sidebar_canvas.bind(
            "<Enter>",
            self._bind_sidebar_scroll
        )

        self.sidebar_canvas.bind(
            "<Leave>",
            self._unbind_sidebar_scroll
        )

        self.sidebar_content.bind(
            "<Enter>",
            self._bind_sidebar_scroll
        )

        self.sidebar_content.bind(
            "<Leave>",
            self._unbind_sidebar_scroll
        )

        config = self._card(
            self.sidebar_content,
            "Project Configuration",
            "01"
        )

        config.pack(fill=tk.X, pady=(0, 9))

        self._section_label(config, "Architectural Pattern")

        self.pattern_combo = ttk.Combobox(
            config,
            textvariable=self.selected_pattern,
            values=PATTERN_TYPES,
            state="readonly",
            style="Nexus.TCombobox"
        )

        self.pattern_combo.pack(fill=tk.X)

        self.pattern_combo.bind(
            "<<ComboboxSelected>>",
            self._on_pattern_changed
        )

        self._section_label(config, "Design Application")

        self.intent_combo = ttk.Combobox(
            config,
            textvariable=self.design_intent,
            values=COMPATIBLE_DESIGNS[
                self.selected_pattern.get()
            ],
            state="readonly",
            style="Nexus.TCombobox"
        )

        self.intent_combo.pack(fill=tk.X)

        appearance = self._card(
            self.sidebar_content,
            "Visual Appearance",
            "02"
        )

        appearance.pack(fill=tk.X, pady=9)

        color_row = tk.Frame(appearance, bg=PANEL)
        color_row.pack(fill=tk.X, pady=(0, 10))

        self.color_swatch = tk.Label(
            color_row,
            bg=self.selected_color,
            width=5,
            height=2
        )

        self.color_swatch.pack(side=tk.LEFT)

        self._button(
            color_row,
            "CUSTOM COLOR",
            self._pick_color,
            BTN_DARK,
            BTN_TEXT,
            BTN_SECONDARY
        ).pack(side=tk.LEFT, padx=10)

        palette = tk.Frame(appearance, bg=PANEL)
        palette.pack(fill=tk.X, pady=3)

        for name, color in ACCENT_COLORS.items():

            btn = tk.Button(
                palette,
                bg=color,
                activebackground=color,
                width=3,
                height=1,
                relief="flat",
                bd=0,
                cursor="hand2",
                highlightthickness=2,
                highlightbackground=BG,
                command=lambda c=color:
                    self._set_palette(c)
            )

            btn.pack(side=tk.LEFT, padx=3, pady=5)
            self.palette_buttons[color] = btn

        self._update_palette_selection()

        self._checkbox(
            appearance,
            "Alignment Grid",
            self.grid_var,
            self._toggle_grid
        )

        self._checkbox(
            appearance,
            "Building Context",
            self.bldg_var,
            self._toggle_building
        )

        generation = self._card(
            self.sidebar_content,
            "AI Design Generator",
            "03"
        )

        generation.pack(fill=tk.X, pady=9)

        self.generate_btn = self._button(
            generation,
            "✦   GENERATE DESIGN",
            lambda: self._start_generation(False),
            BTN_PRIMARY,
            BTN_TEXT,
            BTN_HOVER
        )

        self.generate_btn.pack(fill=tk.X, pady=(0, 7))

        self.variation_btn = self._button(
            generation,
            "↻   CREATE VARIATION",
            lambda: self._start_generation(True),
            BTN_SECONDARY,
            BTN_TEXT,
            BTN_HOVER
        )

        self.variation_btn.pack(fill=tk.X)

        self.progress = ttk.Progressbar(
            generation,
            mode="indeterminate",
            style="Nexus.Horizontal.TProgressbar"
        )

        self.progress.pack(fill=tk.X, pady=(14, 8))

        self.generation_status = self._label(
            generation,
            "READY TO GENERATE",
            MUTED,
            8,
            True
        )

        self.generation_status.pack(anchor="w")

        simulation = self._card(
            self.sidebar_content,
            "Load Simulation",
            "04"
        )

        simulation.pack(fill=tk.X, pady=9)

        self._section_label(
            simulation,
            "Applied Load Scenario"
        )

        self.load_combo = ttk.Combobox(
            simulation,
            textvariable=self.selected_load,
            values=list(LOAD_SCENARIOS),
            state="readonly",
            style="Nexus.TCombobox"
        )

        self.load_combo.pack(fill=tk.X)

        self._button(
            simulation,
            "⚡   RUN ANALYSIS",
            self._run_load_simulation,
            BTN_WARNING,
            BTN_TEXT,
            BTN_HOVER
        ).pack(fill=tk.X, pady=(12, 9))

        self.safety_banner = tk.Label(
            simulation,
            text="AWAITING ANALYSIS",
            bg=CARD_ALT,
            fg=MUTED,
            font=(FONT, 9, "bold"),
            pady=11
        )

        self.safety_banner.pack(fill=tk.X)

        export_card = self._card(
            self.sidebar_content,
            "Export Files",
            "05"
        )

        export_card.pack(fill=tk.X, pady=9)

        self._label(
            export_card,
            "Save your generated design and project information.",
            MUTED,
            8,
            bg=PANEL,
            wraplength=220,
            justify="left"
        ).pack(anchor="w", pady=(0, 12))

        self._button(
            export_card,
            "▧   EXPORT BLUEPRINT (SVG)",
            self._export_svg,
            BTN_SUCCESS,
            BTN_TEXT,
            BTN_HOVER
        ).pack(fill=tk.X, pady=(0, 7))

        self._button(
            export_card,
            "▤   EXPORT DESIGN REPORT (TXT)",
            self._export_report,
            BTN_SECONDARY,
            BTN_TEXT,
            BTN_HOVER
        ).pack(fill=tk.X)

        tools = tk.Frame(
            self.sidebar_content,
            bg=BG
        )

        tools.pack(fill=tk.X, pady=(5, 10))

        self._button(
            tools,
            "CLEAR WORKSPACE",
            self._clear_screen,
            BTN_DANGER,
            BTN_TEXT,
            BTN_HOVER
        ).pack(fill=tk.X, pady=4)

    def _bind_sidebar_scroll(self, event=None):

        self.root.bind_all(
            "<MouseWheel>",
            self._on_sidebar_mousewheel
        )

        self.root.bind_all(
            "<Button-4>",
            self._on_sidebar_mousewheel_linux
        )

        self.root.bind_all(
            "<Button-5>",
            self._on_sidebar_mousewheel_linux
        )

    def _unbind_sidebar_scroll(self, event=None):

        self.root.unbind_all("<MouseWheel>")
        self.root.unbind_all("<Button-4>")
        self.root.unbind_all("<Button-5>")

    def _on_sidebar_mousewheel(self, event):

        if event.delta:
            self.sidebar_canvas.yview_scroll(
                int(-1 * (event.delta / 120)),
                "units"
            )

    def _on_sidebar_mousewheel_linux(self, event):

        if event.num == 4:
            self.sidebar_canvas.yview_scroll(-1, "units")

        elif event.num == 5:
            self.sidebar_canvas.yview_scroll(1, "units")

    def _build_viewport(self):

        center = tk.Frame(self.body, bg=BG)

        center.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=8
        )

        center.grid_rowconfigure(2, weight=1)
        center.grid_columnconfigure(0, weight=1)

        heading = tk.Frame(center, bg=BG)

        heading.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(4, 12)
        )

        self._label(
            heading,
            "DESIGN VIEWPORT",
            WHITE,
            14,
            True,
            bg=BG
        ).pack(side=tk.LEFT)

        self._label(
            heading,
            "● LIVE PREVIEW",
            GREEN,
            9,
            True,
            bg=BG
        ).pack(side=tk.RIGHT)

        toolbar = tk.Frame(
            center,
            bg=PANEL,
            padx=10,
            pady=9,
            highlightbackground=BORDER,
            highlightthickness=1
        )

        toolbar.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 9)
        )

        self._button(
            toolbar,
            "2D PLAN",
            lambda: self.renderer.reset_camera(True),
            BTN_DARK,
            BTN_TEXT,
            BTN_HOVER
        ).pack(side=tk.LEFT, padx=4)

        self._button(
            toolbar,
            "3D ORBIT",
            lambda: self.renderer.reset_camera(False),
            BTN_DARK,
            BTN_TEXT,
            BTN_SECONDARY
        ).pack(side=tk.LEFT, padx=4)

        self._button(
            toolbar,
            "＋",
            lambda: self._zoom(1.1),
            BTN_DARK,
            BTN_TEXT,
            BTN_HOVER
        ).pack(side=tk.RIGHT, padx=4)

        self._button(
            toolbar,
            "－",
            lambda: self._zoom(0.9),
            BTN_DARK,
            BTN_TEXT,
            BTN_HOVER
        ).pack(side=tk.RIGHT, padx=4)

        viewport = tk.Frame(
            center,
            bg=VIEW_BG,
            highlightbackground=BLUE,
            highlightthickness=1
        )

        viewport.grid(
            row=2,
            column=0,
            sticky="nsew"
        )

        self.canvas = tk.Canvas(
            viewport,
            bg=VIEW_BG,
            highlightthickness=0,
            cursor="fleur"
        )

        self.canvas.pack(
            fill=tk.BOTH,
            expand=True
        )

        bottom = tk.Frame(
            center,
            bg=PANEL,
            padx=14,
            pady=12,
            highlightbackground=BORDER,
            highlightthickness=1
        )

        bottom.grid(
            row=3,
            column=0,
            sticky="ew",
            pady=(9, 0)
        )

        self._label(
            bottom,
            "INTERACTIVE VIEW",
            CYAN,
            9,
            True
        ).pack(side=tk.LEFT)

        self._label(
            bottom,
            "DRAG TO ORBIT   •   SCROLL TO ZOOM",
            MUTED,
            8,
            True
        ).pack(side=tk.RIGHT)

    def _build_inspector(self):

        inspector = tk.Frame(self.body, bg=BG)

        inspector.grid(
            row=0,
            column=2,
            sticky="nsew",
            padx=(8, 0)
        )

        self._label(
            inspector,
            "PROJECT INSPECTOR",
            WHITE,
            13,
            True,
            bg=BG
        ).pack(anchor="w", pady=(4, 12))

        overview = self._card(
            inspector,
            "Project Overview",
            "01"
        )

        overview.pack(fill=tk.X, pady=(0, 9))

        self._section_label(overview, "Current Pattern")

        self.inspector_pattern = self._label(
            overview,
            "Not generated",
            WHITE,
            10,
            True
        )

        self.inspector_pattern.pack(
            anchor="w",
            pady=(0, 12)
        )

        self._section_label(overview, "Design Application")

        self.inspector_intent = self._label(
            overview,
            "Not selected",
            MUTED,
            9
        )

        self.inspector_intent.pack(anchor="w")

        geometry = self._card(
            inspector,
            "Geometric Parameters",
            "02"
        )

        geometry.pack(fill=tk.X, pady=9)

        parameters = [
            ("iterations", "Iterations"),
            ("angle", "Pitch / Angle"),
            ("size", "Structure Size"),
            ("step", "Step"),
            ("sides", "Polygon Sides"),
            ("layers", "Depth Layers")
        ]

        for key, label in parameters:

            row = tk.Frame(geometry, bg=PANEL)
            row.pack(fill=tk.X, pady=(5, 0))

            self._label(
                row,
                label,
                MUTED,
                9
            ).pack(side=tk.LEFT)

            value_label = self._label(
                row,
                "—",
                CYAN,
                10,
                True
            )

            value_label.pack(side=tk.RIGHT)
            self.parameter_labels[key] = value_label

            low, high = PARAM_LIMITS[key]

            scale = tk.Scale(
                geometry,
                from_=low,
                to=high,
                orient=tk.HORIZONTAL,
                resolution=1,
                showvalue=False,
                bg=PANEL,
                fg=WHITE,
                troughcolor=CARD_ALT,
                activebackground=PINK,
                highlightthickness=0,
                bd=0,
                sliderlength=18,
                length=220,
                state=tk.DISABLED,
                command=lambda value, k=key:
                    self._schedule_parameter_redraw(k, value)
            )

            scale.pack(fill=tk.X, pady=(0, 4))
            self.parameter_scales[key] = scale

        self._label(
            geometry,
            "ADJUST PARAMETERS TO MODIFY THE DESIGN",
            PURPLE,
            8,
            True
        ).pack(anchor="w", pady=(7, 0))

        analysis = self._card(
            inspector,
            "Analysis Results",
            "03"
        )

        analysis.pack(fill=tk.X, pady=9)

        self.inspector_verdict = tk.Label(
            analysis,
            text="NOT TESTED",
            bg=CARD_ALT,
            fg=MUTED,
            font=(FONT, 9, "bold"),
            pady=12
        )

        self.inspector_verdict.pack(
            fill=tk.X,
            pady=(0, 10)
        )

        metrics = [
            ("load", "Applied Load"),
            ("capacity", "Estimated Capacity"),
            ("fos", "Factor of Safety"),
            ("deflection", "Estimated Deflection")
        ]

        for key, label in metrics:

            row = tk.Frame(analysis, bg=PANEL)
            row.pack(fill=tk.X, pady=5)

            self._label(
                row,
                label,
                MUTED,
                9
            ).pack(side=tk.LEFT)

            value = self._label(
                row,
                "—",
                WHITE,
                9,
                True
            )

            value.pack(side=tk.RIGHT)
            self.metric_labels[key] = value

        report = self._card(
            inspector,
            "Design Report",
            "04"
        )

        report.pack(
            fill=tk.BOTH,
            expand=True,
            pady=9
        )

        self.report_text = tk.Text(
            report,
            height=7,
            bg=CARD_ALT,
            fg=WHITE,
            insertbackground=CYAN,
            relief="flat",
            wrap=tk.WORD,
            font=(FONT, 9),
            padx=10,
            pady=10,
            state=tk.DISABLED
        )

        self.report_text.pack(
            fill=tk.BOTH,
            expand=True
        )

    def _build_footer(self):

        footer = tk.Frame(
            self.root,
            bg=PANEL,
            height=38,
            padx=20,
            highlightbackground=BORDER,
            highlightthickness=1
        )

        footer.grid(row=2, column=0, sticky="ew")
        footer.pack_propagate(False)

        self.status_lbl = tk.Label(
            footer,
            text="● SYSTEM READY",
            bg=PANEL,
            fg=GREEN,
            font=(FONT, 9, "bold")
        )

        self.status_lbl.pack(side=tk.LEFT, pady=9)

        self.footer_message = tk.Label(
            footer,
            text="NEXUS STUDIO  |  EDUCATIONAL DESIGN VISUALIZATION",
            bg=PANEL,
            fg=DIM,
            font=(FONT, 8)
        )

        self.footer_message.pack(side=tk.RIGHT, pady=9)

    def _init_renderer(self):

        self.renderer = PatternRenderer(
            self.canvas,
            VIEW_BG
        )

        self.renderer.show_alignment_grid = self.grid_var.get()
        self.renderer.show_building_context = self.bldg_var.get()

        self.canvas.bind(
            "<ButtonPress-1>",
            self._on_mouse_down
        )

        self.canvas.bind(
            "<B1-Motion>",
            self._on_mouse_drag
        )

        self.canvas.bind(
            "<MouseWheel>",
            self._on_mouse_wheel
        )

        self.canvas.bind(
            "<Button-4>",
            lambda e: self._zoom(1.1)
        )

        self.canvas.bind(
            "<Button-5>",
            lambda e: self._zoom(0.9)
        )

        self.canvas.bind(
            "<Configure>",
            lambda e: self.renderer.render_frame()
        )

    def _checkbox(self, parent, text, variable, command):

        tk.Checkbutton(
            parent,
            text=text,
            variable=variable,
            command=command,
            bg=PANEL,
            fg=WHITE,
            selectcolor=CARD_ALT,
            activebackground=PANEL,
            activeforeground=PINK,
            font=(FONT, 9),
            cursor="hand2",
            padx=3,
            pady=3
        ).pack(anchor="w", pady=2)

    def _update_palette_selection(self):

        for color, btn in self.palette_buttons.items():

            selected = color == self.selected_color

            btn.config(
                highlightbackground=WHITE if selected else BG,
                highlightthickness=3 if selected else 1
            )

    def _set_palette(self, color):

        self.selected_color = color
        self.color_swatch.config(bg=color)

        self._update_palette_selection()

        if not hasattr(self, "renderer"):
            return

        self.renderer.last_color = color
        self.renderer.simulation_active = False

        self._reset_simulation()

        if self.last_params:

            self.renderer.draw(
                self.last_pattern,
                self.last_params,
                color,
                self.last_intent
            )

        else:
            self.renderer.render_frame()

    def _pick_color(self):

        chosen = colorchooser.askcolor(
            initialcolor=self.selected_color,
            title="Choose Blueprint Color"
        )

        if chosen[1]:
            self._set_palette(chosen[1])

    def _set_report(self, text):

        self.report_text.config(state=tk.NORMAL)
        self.report_text.delete("1.0", tk.END)
        self.report_text.insert(tk.END, str(text))
        self.report_text.config(state=tk.DISABLED)

    def _on_pattern_changed(self, event=None):

        pattern = self.selected_pattern.get()
        options = COMPATIBLE_DESIGNS.get(pattern, [])

        self.intent_combo["values"] = options

        if options:
            self.design_intent.set(options[0])

        self.inspector_pattern.config(text=pattern)

        self.inspector_intent.config(
            text=self.design_intent.get()
        )

    def _toggle_grid(self):

        self.renderer.show_alignment_grid = self.grid_var.get()
        self.renderer.render_frame()

    def _toggle_building(self):

        self.renderer.show_building_context = self.bldg_var.get()
        self.renderer.render_frame()

    def _schedule_parameter_redraw(self, key, value):

        if self._updating_controls or not self.last_params:
            return

        updated = dict(self.last_params)
        updated[key] = int(float(value))

        self.last_params = updated

        self.parameter_labels[key].config(
            text=str(updated[key])
        )

        if self._redraw_job:
            self.root.after_cancel(self._redraw_job)

        self._redraw_job = self.root.after(
            120,
            self._redraw_adjusted_design
        )

    def _redraw_adjusted_design(self):

        self._redraw_job = None

        if not self.last_params or self.closing:
            return

        try:

            self.renderer.draw(
                self.last_pattern,
                self.last_params,
                self.selected_color,
                self.last_intent
            )

            self._reset_simulation()

            self.status_lbl.config(
                text="● GEOMETRY UPDATED",
                fg=PURPLE
            )

            self._set_report(
                "GEOMETRY MODIFIED\n\n"
                "Your architectural parameters have been updated.\n\n"
                "Run the simplified load estimation again "
                "to view updated estimates."
            )

        except Exception as error:

            self.status_lbl.config(
                text="● UPDATE FAILED",
                fg=RED
            )

            messagebox.showerror(
                "Geometry Error",
                str(error)
            )

    def _sync_parameter_sliders(self, params):

        self._updating_controls = True

        try:

            for key, scale in self.parameter_scales.items():

                if key not in params:
                    continue

                value = int(params[key])
                low, high = PARAM_LIMITS[key]

                scale.config(state=tk.NORMAL)
                scale.set(max(low, min(high, value)))

                self.parameter_labels[key].config(
                    text=str(value)
                )

        finally:
            self._updating_controls = False

    def _zoom(self, factor):

        self.renderer.adjust_zoom(factor)

    def _on_mouse_down(self, event):

        self._last_mouse_x = event.x
        self._last_mouse_y = event.y

    def _on_mouse_drag(self, event):

        dx = event.x - self._last_mouse_x
        dy = event.y - self._last_mouse_y

        self._last_mouse_x = event.x
        self._last_mouse_y = event.y

        self.renderer.orbit(
            dx * 0.008,
            dy * 0.008
        )

    def _on_mouse_wheel(self, event):

        self._zoom(
            1.1 if event.delta > 0 else 0.9
        )

    def _reset_simulation(self):

        self.last_report = None

        self.safety_banner.config(
            text="AWAITING ANALYSIS",
            bg=CARD_ALT,
            fg=MUTED
        )

        self.inspector_verdict.config(
            text="NOT TESTED",
            bg=CARD_ALT,
            fg=MUTED
        )

        for label in self.metric_labels.values():
            label.config(text="—")

    def _run_load_simulation(self):

        if self.is_busy:
            return

        if not self.renderer.segments_3d:

            messagebox.showwarning(
                "No Structure",
                "Generate a design before running the analysis."
            )

            return

        try:

            load = LOAD_SCENARIOS[
                self.selected_load.get()
            ]

            report = self.renderer.inspect_buildability_and_load(
                load
            )

            if not report:
                raise ValueError("Analysis report unavailable.")

            self.last_report = report

            colors = {
                "SAFE": GREEN,
                "WARN": YELLOW,
                "UNSAFE": RED
            }

            level = report["status_level"]
            color = colors.get(level, MUTED)

            self.safety_banner.config(
                text=report["verdict"],
                bg=color,
                fg=BG
            )

            self.inspector_verdict.config(
                text=report["verdict"],
                bg=color,
                fg=BG
            )

            self.metric_labels["load"].config(
                text=f"{report['applied_kn']} kN"
            )

            self.metric_labels["capacity"].config(
                text=f"{report['capacity_kn']} kN"
            )

            self.metric_labels["fos"].config(
                text=str(report["fos"])
            )

            self.metric_labels["deflection"].config(
                text=f"{report['deflection_mm']} mm"
            )

            flaws = report.get("flaws", [])

            flaw_text = (
                "\n".join(f"- {item}" for item in flaws)
                if flaws else
                "No issues detected by simplified model."
            )

            self._set_report(
                f"STRUCTURAL ESTIMATION\n\n"
                f"Applied Load: {report['applied_kn']} kN\n"
                f"Estimated Capacity: {report['capacity_kn']} kN\n"
                f"Factor of Safety: {report['fos']}\n"
                f"Estimated Deflection: {report['deflection_mm']} mm\n\n"
                f"GEOMETRIC ISSUES\n{flaw_text}\n\n"
                f"RESULT\n{report['summary']}\n\n"
                f"Educational estimate only. Not certified "
                f"structural verification."
            )

            self.status_lbl.config(
                text=f"● ANALYSIS: {level}",
                fg=color
            )

        except (KeyError, ValueError, TypeError) as error:

            messagebox.showerror(
                "Analysis Error",
                str(error)
            )

    def _clear_screen(self):

        if self.is_busy:
            return

        if not self.renderer.segments_3d:
            return

        if not messagebox.askyesno(
            "Clear Workspace",
            "Are you sure you want to remove the current design?"
        ):
            return

        if self._redraw_job:
            self.root.after_cancel(self._redraw_job)
            self._redraw_job = None

        self.renderer.clear()
        self._reset_simulation()

        self.last_params = None
        self.last_pattern = None
        self.last_intent = None

        for scale in self.parameter_scales.values():
            scale.config(state=tk.DISABLED)

        for label in self.parameter_labels.values():
            label.config(text="—")

        self.header_project.config(
            text="UNTITLED PROJECT"
        )

        self.inspector_pattern.config(
            text="Not generated"
        )

        self.inspector_intent.config(
            text="Not selected"
        )

        self._set_report(
            "Workspace cleared.\n\n"
            "Generate a new architectural design to begin."
        )

        self.status_lbl.config(
            text="● WORKSPACE CLEARED",
            fg=MUTED
        )

    def _export_svg(self):

        try:

            if not self.renderer.segments_3d:

                messagebox.showwarning(
                    "Empty Viewport",
                    "Generate a design before exporting."
                )

                return

            path = self.renderer.export_svg(
                self.last_pattern or self.selected_pattern.get()
            )

            if path:

                messagebox.showinfo(
                    "Export Complete",
                    f"Blueprint saved successfully:\n{path}"
                )

                self.status_lbl.config(
                    text="● SVG BLUEPRINT EXPORTED",
                    fg=GREEN
                )

            else:

                messagebox.showwarning(
                    "Empty Viewport",
                    "Generate a design before exporting."
                )

        except (OSError, ValueError, TypeError) as error:

            messagebox.showerror(
                "Export Error",
                str(error)
            )

    def _export_report(self):

        if not self.last_params or not self.last_pattern:

            messagebox.showwarning(
                "No Design Available",
                "Generate a design before exporting the report."
            )

            return

        default_name = (
            self.last_pattern.lower()
            .replace(" ", "_")
            .replace("-", "_")
            + "_design_report.txt"
        )

        path = filedialog.asksaveasfilename(
            title="Export Design Report",
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=[
                ("Text Report", "*.txt"),
                ("All Files", "*.*")
            ]
        )

        if not path:
            return

        try:

            params = self.last_params

            architectural_note = params.get(
                "architectural_note",
                "No architectural brief available."
            )

            source = params.get(
                "source",
                "Not specified"
            )

            parameter_lines = []

            for key, value in params.items():

                if key in (
                    "architectural_note",
                    "source"
                ):
                    continue

                parameter_lines.append(
                    f"{key.replace('_', ' ').title()}: {value}"
                )

            parameter_text = (
                "\n".join(parameter_lines)
                if parameter_lines else
                "No parameter information available."
            )

            simulation_text = "No load simulation has been performed."

            if self.last_report:

                report = self.last_report

                flaws = report.get("flaws", [])

                flaw_text = (
                    "\n".join(f"- {item}" for item in flaws)
                    if flaws else
                    "No issues reported by the simplified model."
                )

                simulation_text = (
                    f"Verdict: {report.get('verdict', 'Not available')}\n"
                    f"Status: {report.get('status_level', 'Not available')}\n"
                    f"Applied Load: {report.get('applied_kn', 'N/A')} kN\n"
                    f"Estimated Capacity: {report.get('capacity_kn', 'N/A')} kN\n"
                    f"Factor of Safety: {report.get('fos', 'N/A')}\n"
                    f"Estimated Deflection: {report.get('deflection_mm', 'N/A')} mm\n\n"
                    f"GEOMETRIC ISSUES\n{flaw_text}\n\n"
                    f"RESULT\n{report.get('summary', 'No summary available.')}"
                )

            report_content = (
                "==================================================\n"
                "                 ARCH-GEN AI\n"
                "             NEXUS ARCHITECTURAL STUDIO\n"
                "==================================================\n\n"
                f"PROJECT: {self.last_pattern}\n"
                f"DESIGN APPLICATION: {self.last_intent}\n"
                f"GENERATED: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"BLUEPRINT COLOR: {self.selected_color}\n\n"
                "--------------------------------------------------\n"
                "ARCHITECTURAL BRIEF\n"
                "--------------------------------------------------\n\n"
                f"{architectural_note}\n\n"
                "--------------------------------------------------\n"
                "DESIGN SOURCE\n"
                "--------------------------------------------------\n\n"
                f"{source}\n\n"
                "--------------------------------------------------\n"
                "GEOMETRIC PARAMETERS\n"
                "--------------------------------------------------\n\n"
                f"{parameter_text}\n\n"
                "--------------------------------------------------\n"
                "LOAD SIMULATION\n"
                "--------------------------------------------------\n\n"
                f"{simulation_text}\n\n"
                "--------------------------------------------------\n"
                "INTERACTION GUIDE\n"
                "--------------------------------------------------\n\n"
                "Drag the viewport to orbit the design.\n"
                "Use the mouse wheel to zoom.\n"
                "Use the parameter sliders to adjust the geometry.\n"
                "Use the load simulation to view simplified estimates.\n\n"
                "--------------------------------------------------\n"
                "DISCLAIMER\n"
                "--------------------------------------------------\n\n"
                "This report is generated for educational design "
                "visualization purposes only. The displayed load "
                "simulation and structural estimates are simplified "
                "and are not certified engineering calculations. "
                "This report must not be used as a substitute for "
                "professional structural analysis, building-code "
                "verification, or review by a licensed structural "
                "engineer.\n\n"
                "==================================================\n"
                "              END OF DESIGN REPORT\n"
                "==================================================\n"
            )

            with open(
                path,
                "w",
                encoding="utf-8"
            ) as file:

                file.write(report_content)

            self.status_lbl.config(
                text="● DESIGN REPORT EXPORTED",
                fg=GREEN
            )

            messagebox.showinfo(
                "Export Complete",
                f"Design report saved successfully:\n{path}"
            )

        except OSError as error:

            messagebox.showerror(
                "Report Export Error",
                str(error)
            )

    def _start_generation(self, is_variation):

        if self.is_busy:
            return

        pattern = self.selected_pattern.get()
        intent = self.design_intent.get()

        if pattern not in COMPATIBLE_DESIGNS:
            return

        if intent not in COMPATIBLE_DESIGNS[pattern]:

            messagebox.showwarning(
                "Invalid Selection",
                "Choose a compatible design application."
            )

            return

        self.is_busy = True

        self.generate_btn.set_state(False)
        self.variation_btn.set_state(False)

        self.progress.start(10)

        self.generation_status.config(
            text="GENERATING DESIGN...",
            fg=YELLOW
        )

        self.status_lbl.config(
            text="● AI GENERATING GEOMETRY",
            fg=YELLOW
        )

        self.engine_badge.config(
            text="● GENERATING",
            fg=YELLOW
        )

        self._reset_simulation()

        self._set_worker(
            pattern,
            intent,
            is_variation
        )

    def _set_worker(self, pattern, intent, is_variation):

        def worker():

            try:

                params = self.llm.generate_parameters(
                    pattern,
                    intent,
                    is_variation
                )

                self.results.put(
                    ("success", pattern, intent, params)
                )

            except Exception as error:

                self.results.put(
                    ("error", str(error))
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def _process_results(self):

        if self.closing:
            return

        try:

            while True:

                result = self.results.get_nowait()

                if result[0] == "success":

                    _, pattern, intent, params = result

                    self._finish_render(
                        pattern,
                        intent,
                        params
                    )

                elif result[0] == "error":

                    self._finish_error(result[1])

        except queue.Empty:
            pass

        if not self.closing:

            self.root.after(
                100,
                self._process_results
            )

    def _finish_render(self, pattern, intent, params):

        try:

            self.renderer.draw(
                pattern,
                params,
                self.selected_color,
                intent
            )

            self.last_params = dict(params)
            self.last_pattern = pattern
            self.last_intent = intent

            self._sync_parameter_sliders(params)

            self.header_project.config(
                text=pattern.upper()
            )

            self.inspector_pattern.config(
                text=pattern
            )

            self.inspector_intent.config(
                text=intent
            )

            self._set_report(
                f"ARCHITECTURAL BRIEF\n\n"
                f"{params['architectural_note']}\n\n"
                f"DESIGN SOURCE\n{params['source']}\n\n"
                f"INTERACTION\n"
                f"Drag to orbit. Scroll to zoom.\n"
                f"Use the sliders to adjust the geometry.\n"
                f"Run an analysis to view estimates.\n\n"
                f"Educational design visualization only."
            )

            self.status_lbl.config(
                text=f"● DESIGN READY | {params['source']}",
                fg=GREEN
            )

            self.engine_badge.config(
                text="● DESIGN READY",
                fg=GREEN
            )

            self.generation_status.config(
                text="GENERATION COMPLETE",
                fg=GREEN
            )

        except Exception as error:

            self._finish_error(str(error))
            return

        self._set_idle()

    def _finish_error(self, error):

        self.status_lbl.config(
            text="● GENERATION FAILED",
            fg=RED
        )

        self.engine_badge.config(
            text="● GENERATION ERROR",
            fg=RED
        )

        self.generation_status.config(
            text="GENERATION FAILED",
            fg=RED
        )

        messagebox.showerror(
            "Generation Error",
            f"Unable to generate design:\n{error}"
        )

        self._set_idle()

    def _set_idle(self):

        self.is_busy = False
        self.progress.stop()

        self.generate_btn.set_state(True)
        self.variation_btn.set_state(True)

    def _close_app(self):

        self.closing = True

        if self._redraw_job:
            self.root.after_cancel(self._redraw_job)

        self.root.destroy()


if __name__ == "__main__":

    root = tk.Tk()
    app = ArchGenApp(root)
    root.mainloop()