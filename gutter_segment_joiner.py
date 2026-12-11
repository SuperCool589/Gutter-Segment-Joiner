"""
Gutter Segment Joiner
=====================
A standalone Tkinter app for planning gutter segment joins along a roof edge.
"""

import tkinter as tk
from tkinter import ttk, font as tkfont
import math


# ── Palette ──────────────────────────────────────────────────────────────────
BG          = "#f0f4f8"
PANEL_BG    = "#ffffff"
CANVAS_BG   = "#1e2a3a"
SEG_FILL    = "#4a9eff"
SEG_OUTLINE = "#2d7dd2"
CUT_FILL    = "#f0a500"
CUT_OUTLINE = "#c47f00"
JOINT_FILL  = "#e74c3c"
JOINT_OUT   = "#a93226"
EDGE_COLOR  = "#aabbcc"
TEXT_LIGHT  = "#d0e4f7"
TEXT_DARK   = "#1a2b3c"
LABEL_COLOR = "#57738a"
ACCENT      = "#2d7dd2"

# ── Constants ─────────────────────────────────────────────────────────────────
CANVAS_PAD_X   = 40   # px padding left/right inside canvas
CANVAS_PAD_Y   = 60   # px padding top
GUTTER_HEIGHT  = 44   # px height of gutter bar
JOINT_W        = 10   # px width of joint connector band
ARROW_H        = 14   # px dimension annotation arrow size
MIN_SEGMENT_PX = 4    # minimum px width before label is suppressed


def compute(total_length: float, segment_length: float):
    """Return (full_segments, cut_length, joint_count)."""
    if segment_length <= 0 or total_length <= 0:
        return 0, 0.0, 0
    full_segments = int(total_length // segment_length)
    cut_length    = round(total_length - full_segments * segment_length, 6)
    # joints sit between every adjacent pair of pieces
    total_pieces  = full_segments + (1 if cut_length > 0.001 else 0)
    joint_count   = max(0, total_pieces - 1)
    return full_segments, cut_length, joint_count


class GutterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Gutter Segment Joiner")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.minsize(780, 460)

        self._build_ui()
        self.after(50, self._draw)   # initial draw after layout settles

    # ── UI layout ─────────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── top header ──
        hdr = tk.Frame(self, bg=ACCENT, pady=8)
        hdr.pack(fill="x")
        tk.Label(hdr, text="Gutter Segment Joiner",
                 bg=ACCENT, fg="#ffffff",
                 font=("Segoe UI", 16, "bold")).pack()
        tk.Label(hdr, text="Plan your gutter run — see every segment and joint at a glance",
                 bg=ACCENT, fg="#c9dff5",
                 font=("Segoe UI", 9)).pack()

        # ── main body ──
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=12, pady=10)

        # left: control panel
        panel = tk.Frame(body, bg=PANEL_BG, bd=1, relief="solid", width=240)
        panel.pack(side="left", fill="y", padx=(0, 10))
        panel.pack_propagate(False)
        self._build_panel(panel)

        # right: canvas
        canvas_frame = tk.Frame(body, bg=CANVAS_BG, bd=1, relief="solid")
        canvas_frame.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(canvas_frame, bg=CANVAS_BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self._draw())

    def _build_panel(self, parent):
        pad = {"padx": 16, "pady": 4}

        tk.Label(parent, text="Inputs", bg=PANEL_BG, fg=TEXT_DARK,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=16, pady=(14, 2))

        # Total roof edge length
        tk.Label(parent, text="Total Roof Edge Length (m):",
                 bg=PANEL_BG, fg=LABEL_COLOR,
                 font=("Segoe UI", 9)).pack(anchor="w", **pad)
        self.var_total = tk.StringVar(value="12.0")
        entry_total = ttk.Entry(parent, textvariable=self.var_total, width=18)
        entry_total.pack(anchor="w", padx=16, pady=(0, 6))

        # Standard segment length
        tk.Label(parent, text="Standard Segment Length (m):",
                 bg=PANEL_BG, fg=LABEL_COLOR,
                 font=("Segoe UI", 9)).pack(anchor="w", **pad)
        self.var_seg = tk.StringVar(value="3.0")

        seg_frame = tk.Frame(parent, bg=PANEL_BG)
        seg_frame.pack(anchor="w", padx=16, pady=(0, 6))
        for val in ("2.0", "3.0", "4.0"):
            ttk.Radiobutton(seg_frame, text=f"{val} m", value=val,
                            variable=self.var_seg).pack(side="left", padx=(0, 6))

        tk.Label(parent, text="or custom:", bg=PANEL_BG, fg=LABEL_COLOR,
                 font=("Segoe UI", 9)).pack(anchor="w", padx=16)
        self.var_seg_custom = tk.StringVar(value="")
        entry_seg = ttk.Entry(parent, textvariable=self.var_seg_custom, width=18)
        entry_seg.pack(anchor="w", padx=16, pady=(0, 8))

        ttk.Separator(parent, orient="horizontal").pack(fill="x", padx=16, pady=6)

        # Calculate button
        btn = tk.Button(parent, text="Calculate & Draw",
                        bg=ACCENT, fg="#ffffff",
                        font=("Segoe UI", 10, "bold"),
                        relief="flat", cursor="hand2",
                        activebackground="#1a5fa8", activeforeground="#ffffff",
                        command=self._on_calculate, pady=7)
        btn.pack(fill="x", padx=16, pady=(0, 10))

        ttk.Separator(parent, orient="horizontal").pack(fill="x", padx=16, pady=6)

        # Results
        tk.Label(parent, text="Results", bg=PANEL_BG, fg=TEXT_DARK,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=16, pady=(4, 6))

        self.lbl_full   = self._result_row(parent, "Full Segments:")
        self.lbl_cut    = self._result_row(parent, "End Cut Length:")
        self.lbl_joints = self._result_row(parent, "Joint Connectors:")

        ttk.Separator(parent, orient="horizontal").pack(fill="x", padx=16, pady=10)

        # Legend
        tk.Label(parent, text="Legend", bg=PANEL_BG, fg=TEXT_DARK,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 4))
        self._legend_row(parent, SEG_FILL,   "Full segment")
        self._legend_row(parent, CUT_FILL,   "Cut piece")
        self._legend_row(parent, JOINT_FILL, "Joint connector")

        # Error label
        self.lbl_error = tk.Label(parent, text="", bg=PANEL_BG, fg="#c0392b",
                                  font=("Segoe UI", 8), wraplength=200)
        self.lbl_error.pack(anchor="w", padx=16, pady=(6, 0))

    def _result_row(self, parent, label_text):
        row = tk.Frame(parent, bg=PANEL_BG)
        row.pack(fill="x", padx=16, pady=2)
        tk.Label(row, text=label_text, bg=PANEL_BG, fg=LABEL_COLOR,
                 font=("Segoe UI", 9), width=16, anchor="w").pack(side="left")
        val = tk.Label(row, text="—", bg=PANEL_BG, fg=TEXT_DARK,
                       font=("Segoe UI", 9, "bold"), anchor="w")
        val.pack(side="left")
        return val

    def _legend_row(self, parent, color, text):
        row = tk.Frame(parent, bg=PANEL_BG)
        row.pack(anchor="w", padx=16, pady=2)
        swatch = tk.Canvas(row, width=18, height=14, bg=PANEL_BG,
                           highlightthickness=0)
        swatch.pack(side="left", padx=(0, 6))
        swatch.create_rectangle(1, 1, 17, 13, fill=color, outline="")
        tk.Label(row, text=text, bg=PANEL_BG, fg=LABEL_COLOR,
                 font=("Segoe UI", 9)).pack(side="left")

    # ── Logic ─────────────────────────────────────────────────────────────────
    def _on_calculate(self):
        self.lbl_error.config(text="")
        try:
            total = float(self.var_total.get().strip())
            custom = self.var_seg_custom.get().strip()
            seg = float(custom) if custom else float(self.var_seg.get())
            if total <= 0 or seg <= 0:
                raise ValueError("Values must be greater than 0.")
        except ValueError as exc:
            self.lbl_error.config(text=f"⚠ {exc}")
            return

        full, cut, joints = compute(total, seg)
        self.lbl_full.config(text=str(full))
        self.lbl_cut.config(text=f"{cut:.3f} m" if cut > 0.001 else "None")
        self.lbl_joints.config(text=str(joints))
        self._draw(total=total, seg=seg)

    def _draw(self, total=None, seg=None):
        """Render the roof edge diagram onto the canvas."""
        c = self.canvas
        c.delete("all")
        W = c.winfo_width()
        H = c.winfo_height()
        if W < 10 or H < 10:
            return

        # ── parse inputs quietly ──
        if total is None or seg is None:
            try:
                total = float(self.var_total.get().strip())
                custom = self.var_seg_custom.get().strip()
                seg = float(custom) if custom else float(self.var_seg.get())
                if total <= 0 or seg <= 0:
                    return
            except ValueError:
                self._draw_placeholder(c, W, H)
                return

        full, cut, joints = compute(total, seg)
        total_pieces = full + (1 if cut > 0.001 else 0)

        # ── geometry ──
        draw_w   = W - 2 * CANVAS_PAD_X
        px_per_m = draw_w / total
        gy       = CANVAS_PAD_Y + 30           # top of gutter bar
        gx_start = CANVAS_PAD_X
        gutter_total_px = draw_w

        # ── roof edge line (above gutter) ──
        roof_y = gy - 18
        c.create_line(gx_start - 6, roof_y, gx_start + gutter_total_px + 6, roof_y,
                      fill=EDGE_COLOR, width=3)
        c.create_text(gx_start + gutter_total_px // 2, roof_y - 12,
                      text=f"Roof Edge  {total:.2f} m",
                      fill=EDGE_COLOR, font=("Segoe UI", 10, "bold"))

        # ── draw segments ──
        x_cursor = gx_start
        pieces = [seg] * full
        if cut > 0.001:
            pieces.append(cut)

        for i, piece_m in enumerate(pieces):
            piece_px = piece_m * px_per_m
            is_cut   = (i == len(pieces) - 1 and cut > 0.001)
            fill     = CUT_FILL    if is_cut else SEG_FILL
            outline  = CUT_OUTLINE if is_cut else SEG_OUTLINE

            # segment bar
            c.create_rectangle(x_cursor, gy,
                                x_cursor + piece_px, gy + GUTTER_HEIGHT,
                                fill=fill, outline=outline, width=2)

            # segment label
            label = f"{piece_m:.2f} m"
            if piece_px > MIN_SEGMENT_PX + 30:
                c.create_text(x_cursor + piece_px / 2, gy + GUTTER_HEIGHT / 2,
                              text=label, fill="#ffffff",
                              font=("Segoe UI", 8, "bold"))

            # piece index (small, top)
            if piece_px > 20:
                prefix = "Cut" if is_cut else f"#{i + 1}"
                c.create_text(x_cursor + piece_px / 2, gy - 8,
                              text=prefix, fill=TEXT_LIGHT,
                              font=("Segoe UI", 7))

            # joint connector (between pieces)
            if i < len(pieces) - 1:
                jx = x_cursor + piece_px - JOINT_W / 2
                c.create_rectangle(jx, gy - 4,
                                   jx + JOINT_W, gy + GUTTER_HEIGHT + 4,
                                   fill=JOINT_FILL, outline=JOINT_OUT, width=1)
                # joint label above
                c.create_text(jx + JOINT_W / 2, gy - 16,
                              text="J", fill=JOINT_FILL,
                              font=("Segoe UI", 7, "bold"))

            x_cursor += piece_px

        # ── dimension line below gutter ──
        dim_y = gy + GUTTER_HEIGHT + 20
        c.create_line(gx_start, dim_y, gx_start + gutter_total_px, dim_y,
                      fill=TEXT_LIGHT, width=1, arrow="both",
                      arrowshape=(ARROW_H, ARROW_H, 4))
        c.create_text(gx_start + gutter_total_px / 2, dim_y + 14,
                      text=f"Total: {total:.2f} m  |  Segment: {seg:.2f} m",
                      fill=TEXT_LIGHT, font=("Segoe UI", 8))

        # ── summary box (bottom-right) ──
        bx, by = W - 14, H - 14
        lines = [
            f"Full segments : {full}",
            f"End cut        : {cut:.3f} m" if cut > 0.001 else "End cut        : none",
            f"Joint connectors: {joints}",
        ]
        box_w, box_h = 210, len(lines) * 18 + 16
        c.create_rectangle(bx - box_w, by - box_h, bx, by,
                            fill="#0d1b2a", outline="#2d7dd2", width=1)
        for idx, line in enumerate(lines):
            c.create_text(bx - box_w + 10, by - box_h + 10 + idx * 18,
                          text=line, fill=TEXT_LIGHT,
                          font=("Courier New", 8), anchor="nw")

    def _draw_placeholder(self, c, W, H):
        c.create_text(W // 2, H // 2,
                      text="Enter valid values and click\n'Calculate & Draw'",
                      fill=TEXT_LIGHT, font=("Segoe UI", 12),
                      justify="center")


if __name__ == "__main__":
    app = GutterApp()
    app.mainloop()
