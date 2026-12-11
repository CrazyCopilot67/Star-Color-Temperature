"""
Star Color Temperature Strip
============================
An interactive Tkinter application that illustrates approximate star colors
across stellar temperature ranges (~2,000 K to ~40,000 K) with spectral
classification (O, B, A, F, G, K, M) and a dynamic color swatch.

Run:
    python star_color_temperature_strip.py
"""

import tkinter as tk
from tkinter import font as tkfont
import math


# ---------------------------------------------------------------------------
# Physics helpers — Blackbody colour approximation
# ---------------------------------------------------------------------------

def kelvin_to_rgb(temperature_k: float) -> tuple[int, int, int]:
    """
    Convert a colour temperature in Kelvin to an sRGB triplet (0–255).

    Uses Tanner Helland's fast approximation algorithm
    (https://tannerhelland.com/2012/09/18/convert-temperature-rgb-algorithm-code.html)
    which is accurate to within ~5 % for the range 1,000 K – 40,000 K.
    """
    temp = max(1_000.0, min(40_000.0, float(temperature_k))) / 100.0

    # --- Red ---
    if temp <= 66:
        red = 255
    else:
        red = 329.698727446 * math.pow(temp - 60, -0.1332047592)
        red = max(0.0, min(255.0, red))

    # --- Green ---
    if temp <= 66:
        green = 99.4708025861 * math.log(temp) - 161.1195681661
    else:
        green = 288.1221695283 * math.pow(temp - 60, -0.0755148492)
    green = max(0.0, min(255.0, green))

    # --- Blue ---
    if temp >= 66:
        blue = 255
    elif temp <= 19:
        blue = 0
    else:
        blue = 138.5177312231 * math.log(temp - 10) - 305.0447927307
        blue = max(0.0, min(255.0, blue))

    return (int(round(red)), int(round(green)), int(round(blue)))


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """Return a CSS hex string for the given RGB components."""
    return f"#{r:02X}{g:02X}{b:02X}"


def contrasting_text_color(r: int, g: int, b: int) -> str:
    """Return '#ffffff' or '#000000' depending on perceived luminance."""
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "#ffffff" if luminance < 140 else "#1a1a1a"


# ---------------------------------------------------------------------------
# Spectral classification reference data
# ---------------------------------------------------------------------------

# Each entry: (label, min_K, max_K, representative_K, description)
SPECTRAL_CLASSES: list[tuple[str, int, int, int, str]] = [
    ("O", 30_000, 40_000, 35_000, "Hot blue supergiants\n>30,000 K"),
    ("B",  9_700, 30_000, 20_000, "Blue-white stars\n9,700–30,000 K"),
    ("A",  7_600,  9_700,  9_000, "White / blue-white\n7,600–9,700 K"),
    ("F",  6_000,  7_600,  6_800, "Yellow-white stars\n6,000–7,600 K"),
    ("G",  5_200,  6_000,  5_778, "Yellow stars (Sun)\n5,200–6,000 K"),
    ("K",  3_700,  5_200,  4_500, "Orange-red stars\n3,700–5,200 K"),
    ("M",  2_000,  3_700,  3_000, "Cool red dwarfs\n2,000–3,700 K"),
]

SLIDER_MIN = 2_000
SLIDER_MAX = 40_000


# ---------------------------------------------------------------------------
# Main application class
# ---------------------------------------------------------------------------

class StarColorApp(tk.Tk):
    """Root window for the Star Color Temperature Strip application."""

    # Visual constants
    _BG         = "#0d0d1a"   # deep-space dark background
    _PANEL_BG   = "#13132b"   # slightly lighter panel
    _BORDER     = "#2a2a4a"   # subtle border colour
    _FG         = "#e8e8f0"   # primary foreground text
    _MUTED      = "#7878a0"   # muted secondary text
    _ACCENT     = "#4a9eff"   # accent highlight

    def __init__(self) -> None:
        super().__init__()
        self.title("Star Color Temperature Strip")
        self.configure(bg=self._BG)

        # Maximise window on startup
        try:
            self.state("zoomed")          # Windows / some Linux WMs
        except tk.TclError:
            self.attributes("-zoomed", True)  # fallback (X11)

        # Make the root grid cell expand with the window
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        # Current temperature (IntVar so widgets can observe it)
        self._temp_var = tk.IntVar(value=5_778)  # start at the Sun

        self._build_ui()
        self._update_display()            # render initial state

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        """Assemble all frames and widgets."""

        # ── Outer frame ──────────────────────────────────────────────
        outer = tk.Frame(self, bg=self._BG, padx=20, pady=16)
        outer.grid(row=0, column=0, sticky="nsew")
        outer.rowconfigure(0, weight=0)   # title
        outer.rowconfigure(1, weight=0)   # subtitle
        outer.rowconfigure(2, weight=3)   # temperature strip (main canvas)
        outer.rowconfigure(3, weight=0)   # slider row
        outer.rowconfigure(4, weight=2)   # swatch + readout
        outer.rowconfigure(5, weight=1)   # legend
        outer.columnconfigure(0, weight=1)

        # ── Title ─────────────────────────────────────────────────────
        title_font = tkfont.Font(family="Segoe UI", size=22, weight="bold")
        tk.Label(
            outer, text="★  Star Color Temperature Strip",
            font=title_font, bg=self._BG, fg=self._FG,
            pady=4,
        ).grid(row=0, column=0, sticky="ew")

        subtitle_font = tkfont.Font(family="Segoe UI", size=11)
        tk.Label(
            outer,
            text="Drag the slider to explore blackbody colours across the stellar temperature spectrum",
            font=subtitle_font, bg=self._BG, fg=self._MUTED,
        ).grid(row=1, column=0, sticky="ew", pady=(0, 10))

        # ── Temperature Strip Canvas ───────────────────────────────────
        strip_frame = tk.Frame(outer, bg=self._BORDER, bd=1)
        strip_frame.grid(row=2, column=0, sticky="nsew", pady=(0, 4))
        strip_frame.rowconfigure(0, weight=1)
        strip_frame.columnconfigure(0, weight=1)

        self._strip_canvas = tk.Canvas(
            strip_frame, bg=self._BG, highlightthickness=0, cursor="crosshair"
        )
        self._strip_canvas.grid(row=0, column=0, sticky="nsew")
        # Redraw strip whenever the canvas is resized
        self._strip_canvas.bind("<Configure>", self._on_strip_resize)
        # Allow clicking on the strip to jump to that temperature
        self._strip_canvas.bind("<Button-1>", self._on_strip_click)
        self._strip_canvas.bind("<B1-Motion>", self._on_strip_click)

        # ── Slider row ────────────────────────────────────────────────
        slider_frame = tk.Frame(outer, bg=self._BG)
        slider_frame.grid(row=3, column=0, sticky="ew", pady=6)
        slider_frame.columnconfigure(1, weight=1)

        label_font = tkfont.Font(family="Segoe UI", size=9)
        tk.Label(
            slider_frame, text=f"{SLIDER_MIN:,} K", font=label_font,
            bg=self._BG, fg=self._MUTED, width=8, anchor="e",
        ).grid(row=0, column=0, padx=(0, 6))

        self._slider = tk.Scale(
            slider_frame,
            variable=self._temp_var,
            from_=SLIDER_MIN, to=SLIDER_MAX,
            orient=tk.HORIZONTAL,
            showvalue=False,
            resolution=100,
            command=self._on_slider_change,
            bg=self._BG,
            fg=self._FG,
            activebackground=self._ACCENT,
            troughcolor="#1e1e3c",
            highlightthickness=0,
            bd=0,
        )
        self._slider.grid(row=0, column=1, sticky="ew")

        tk.Label(
            slider_frame, text=f"{SLIDER_MAX:,} K", font=label_font,
            bg=self._BG, fg=self._MUTED, width=8, anchor="w",
        ).grid(row=0, column=2, padx=(6, 0))

        # ── Swatch + Readout row ──────────────────────────────────────
        sr_frame = tk.Frame(outer, bg=self._BG)
        sr_frame.grid(row=4, column=0, sticky="nsew", pady=8)
        sr_frame.columnconfigure(0, weight=1)
        sr_frame.columnconfigure(1, weight=2)
        sr_frame.rowconfigure(0, weight=1)

        # Color swatch (dynamic canvas)
        swatch_outer = tk.Frame(sr_frame, bg=self._BORDER, bd=1)
        swatch_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        swatch_outer.rowconfigure(0, weight=1)
        swatch_outer.columnconfigure(0, weight=1)

        self._swatch_canvas = tk.Canvas(
            swatch_outer, bg=self._BG, highlightthickness=0, width=160
        )
        self._swatch_canvas.grid(row=0, column=0, sticky="nsew")
        self._swatch_canvas.bind("<Configure>", self._on_swatch_resize)

        # Readout panel
        readout_frame = tk.Frame(sr_frame, bg=self._PANEL_BG, bd=1,
                                 relief=tk.FLAT)
        readout_frame.grid(row=0, column=1, sticky="nsew")
        readout_frame.columnconfigure(0, weight=1)
        for i in range(6):
            readout_frame.rowconfigure(i, weight=1)

        readout_title_font = tkfont.Font(family="Segoe UI", size=10,
                                         weight="bold")
        tk.Label(
            readout_frame, text="Current Star Properties",
            font=readout_title_font, bg=self._PANEL_BG, fg=self._ACCENT,
            pady=6,
        ).grid(row=0, column=0, sticky="ew")

        value_font   = tkfont.Font(family="Consolas", size=16, weight="bold")
        caption_font = tkfont.Font(family="Segoe UI", size=9)

        # Temperature
        self._lbl_temp = tk.Label(
            readout_frame, text="5,778 K",
            font=value_font, bg=self._PANEL_BG, fg=self._FG,
        )
        self._lbl_temp.grid(row=1, column=0, sticky="ew")
        tk.Label(
            readout_frame, text="Temperature (Kelvin)",
            font=caption_font, bg=self._PANEL_BG, fg=self._MUTED,
        ).grid(row=2, column=0, sticky="ew")

        # Spectral class
        self._lbl_class = tk.Label(
            readout_frame, text="Class G",
            font=value_font, bg=self._PANEL_BG, fg=self._FG,
        )
        self._lbl_class.grid(row=3, column=0, sticky="ew")
        tk.Label(
            readout_frame, text="Spectral Class",
            font=caption_font, bg=self._PANEL_BG, fg=self._MUTED,
        ).grid(row=4, column=0, sticky="ew")

        # RGB hex
        self._lbl_rgb = tk.Label(
            readout_frame, text="#FFF5E0   R 255  G 245  B 224",
            font=caption_font, bg=self._PANEL_BG, fg=self._MUTED, pady=4,
        )
        self._lbl_rgb.grid(row=5, column=0, sticky="ew")

        # ── Legend ────────────────────────────────────────────────────
        legend_frame = tk.Frame(outer, bg=self._BG)
        legend_frame.grid(row=5, column=0, sticky="nsew", pady=(4, 0))
        legend_frame.columnconfigure(tuple(range(len(SPECTRAL_CLASSES))),
                                     weight=1)
        legend_frame.rowconfigure(0, weight=1)

        legend_title_font = tkfont.Font(family="Segoe UI", size=9,
                                         weight="bold")
        tk.Label(
            outer, text="Spectral Classification Reference",
            font=legend_title_font, bg=self._BG, fg=self._MUTED, anchor="w",
        ).grid(row=5, column=0, sticky="nw")

        # Build one tile per spectral class
        self._legend_tiles: list[tk.Canvas] = []
        tile_row_frame = tk.Frame(outer, bg=self._BG)
        tile_row_frame.grid(row=6, column=0, sticky="nsew", pady=(2, 0))
        outer.rowconfigure(6, weight=1)
        tile_row_frame.rowconfigure(0, weight=1)
        for col, (cls, lo, hi, rep_k, desc) in enumerate(SPECTRAL_CLASSES):
            tile_row_frame.columnconfigure(col, weight=1)
            r, g, b   = kelvin_to_rgb(rep_k)
            hex_color = rgb_to_hex(r, g, b)
            txt_color = contrasting_text_color(r, g, b)

            tile = tk.Canvas(
                tile_row_frame, bg=hex_color, highlightthickness=1,
                highlightbackground=self._BORDER, cursor="arrow",
            )
            tile.grid(row=0, column=col, sticky="nsew", padx=2, pady=2)

            tile_label_font = tkfont.Font(family="Segoe UI", size=11,
                                           weight="bold")
            tile_desc_font  = tkfont.Font(family="Segoe UI", size=8)

            # Draw text on the tile canvas (will be refreshed on resize)
            tile.bind(
                "<Configure>",
                lambda e, c=tile, lf=tile_label_font, df=tile_desc_font,
                       label=cls, description=desc, tc=txt_color:
                    self._draw_legend_tile(c, lf, df, label, description, tc),
            )
            self._legend_tiles.append(tile)

    # ------------------------------------------------------------------
    # Drawing helpers
    # ------------------------------------------------------------------

    def _draw_temperature_strip(self) -> None:
        """
        Render the horizontal gradient temperature strip onto _strip_canvas.
        Each pixel column maps to a temperature value and its blackbody colour.
        """
        canvas = self._strip_canvas
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w <= 1 or h <= 1:
            return

        canvas.delete("all")

        # Draw gradient columns
        step = max(1, w // 600)   # sample every 'step' pixels for performance
        for x in range(0, w, step):
            # Map x position (left=cool, right=hot) to temperature
            t = SLIDER_MIN + (x / w) * (SLIDER_MAX - SLIDER_MIN)
            r, g, b = kelvin_to_rgb(t)
            color   = rgb_to_hex(r, g, b)
            canvas.create_rectangle(
                x, 0, x + step, h,
                fill=color, outline="",
            )

        # Draw spectral class boundary labels along the top
        label_font = tkfont.Font(family="Segoe UI", size=8)
        for cls, lo, hi, rep_k, _ in SPECTRAL_CLASSES:
            # Pixel position of the class boundary (low edge)
            x_lo = int((lo - SLIDER_MIN) / (SLIDER_MAX - SLIDER_MIN) * w)
            canvas.create_line(x_lo, 0, x_lo, h, fill="#888888", width=1, dash=(4, 3))
            # Centre the label within the class band
            x_mid = int(((lo + hi) / 2 - SLIDER_MIN) / (SLIDER_MAX - SLIDER_MIN) * w)
            r, g, b   = kelvin_to_rgb((lo + hi) // 2)
            label_color = contrasting_text_color(r, g, b)
            canvas.create_text(
                x_mid, h // 2,
                text=cls, fill=label_color,
                font=label_font, anchor="center",
            )

        # Draw the current temperature indicator line
        self._draw_strip_indicator()

    def _draw_strip_indicator(self) -> None:
        """Draw/redraw the vertical needle showing the current temperature."""
        canvas = self._strip_canvas
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w <= 1:
            return

        canvas.delete("indicator")

        temp  = self._temp_var.get()
        x_pos = int((temp - SLIDER_MIN) / (SLIDER_MAX - SLIDER_MIN) * w)

        # White needle with small triangle notch at top
        canvas.create_line(
            x_pos, 0, x_pos, h,
            fill="white", width=2, tags="indicator",
        )
        canvas.create_polygon(
            x_pos - 6, 0, x_pos + 6, 0, x_pos, 10,
            fill="white", outline="", tags="indicator",
        )

    def _draw_swatch(self) -> None:
        """Fill the swatch canvas with the current blackbody colour."""
        canvas = self._swatch_canvas
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w <= 1 or h <= 1:
            return

        canvas.delete("all")
        temp      = self._temp_var.get()
        r, g, b   = kelvin_to_rgb(temp)
        hex_color = rgb_to_hex(r, g, b)
        txt_color = contrasting_text_color(r, g, b)

        canvas.create_rectangle(0, 0, w, h, fill=hex_color, outline="")

        # Draw a small star glyph in the centre
        star_font = tkfont.Font(family="Segoe UI", size=36)
        canvas.create_text(
            w // 2, h // 2,
            text="★", fill=txt_color,
            font=star_font, anchor="center",
        )

    def _draw_legend_tile(
        self, canvas: tk.Canvas,
        label_font: tkfont.Font, desc_font: tkfont.Font,
        label: str, description: str, text_color: str,
    ) -> None:
        """Redraw text on a legend tile after a resize event."""
        canvas.delete("all")
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w <= 1 or h <= 1:
            return
        canvas.create_text(
            w // 2, h // 3,
            text=label, fill=text_color,
            font=label_font, anchor="center",
        )
        canvas.create_text(
            w // 2, h * 2 // 3,
            text=description, fill=text_color,
            font=desc_font, anchor="center", justify="center",
        )

    # ------------------------------------------------------------------
    # State update
    # ------------------------------------------------------------------

    def _get_spectral_class(self, temp_k: int) -> str:
        """Return the spectral class letter for a given temperature."""
        for cls, lo, hi, _, _ in SPECTRAL_CLASSES:
            if lo <= temp_k <= hi:
                return cls
        # Out-of-range guard (shouldn't occur within slider bounds)
        return "O" if temp_k > 30_000 else "M"

    def _update_display(self) -> None:
        """Refresh all dynamic widgets to reflect the current temperature."""
        temp      = self._temp_var.get()
        r, g, b   = kelvin_to_rgb(temp)
        hex_color = rgb_to_hex(r, g, b)
        spec_cls  = self._get_spectral_class(temp)

        # Readout labels
        self._lbl_temp.configure(text=f"{temp:,} K")
        self._lbl_class.configure(text=f"Class {spec_cls}")
        self._lbl_rgb.configure(
            text=f"{hex_color}   R {r:03d}  G {g:03d}  B {b:03d}"
        )

        # Swatch
        self._draw_swatch()

        # Strip indicator needle (full redraw only on resize; needle moves here)
        self._draw_strip_indicator()

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _on_slider_change(self, _value: str) -> None:
        """Called whenever the slider moves."""
        self._update_display()

    def _on_strip_resize(self, _event: tk.Event) -> None:
        """Redraw the full strip gradient after a canvas resize."""
        self._draw_temperature_strip()

    def _on_swatch_resize(self, _event: tk.Event) -> None:
        """Redraw the swatch after a canvas resize."""
        self._draw_swatch()

    def _on_strip_click(self, event: tk.Event) -> None:
        """
        Jump the slider to the temperature corresponding to the click position
        on the strip canvas.
        """
        canvas = self._strip_canvas
        w = canvas.winfo_width()
        if w <= 0:
            return
        ratio = max(0.0, min(1.0, event.x / w))
        new_temp = int(SLIDER_MIN + ratio * (SLIDER_MAX - SLIDER_MIN))
        # Round to nearest 100 to match slider resolution
        new_temp = round(new_temp / 100) * 100
        self._temp_var.set(new_temp)
        self._update_display()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    app = StarColorApp()
    app.mainloop()


if __name__ == "__main__":
    main()
