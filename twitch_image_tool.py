"""
Twitch Image Tool
=================
Generates the official Twitch sizes from a source image for
emotes (28/56/112) and sub/bit badges (18/36/72).

Usage: double-click start.bat or run `python twitch_image_tool.py`.
Requires: Pillow  (pip install Pillow)
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk


def resource_path(name):
    """Resolve a bundled resource both in dev and in the PyInstaller exe."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)

# --- Twitch standard sizes ------------------------------------------------
SIZES = {
    "Emotes": [28, 56, 112],
    "Badges": [18, 36, 72],
}

# Pillow >= 10: resampling enum
LANCZOS = Image.Resampling.LANCZOS

# Colors (subtle Twitch purple)
BG = "#18181b"
PANEL = "#1f1f23"
ACCENT = "#9147ff"
ACCENT_HOVER = "#772ce8"
TEXT = "#efeff1"
MUTED = "#adadb8"


class TwitchImageTool(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Twitch Image Tool")
        self.configure(bg=BG)
        self.minsize(560, 560)
        self.resizable(False, False)

        # Window / taskbar icon
        try:
            self.iconbitmap(resource_path("app.ico"))
        except Exception:
            pass

        self.source_path = None
        self.source_image = None          # Original (RGBA)
        self.preview_imgtk = None         # Keep a reference, otherwise GC

        # State variables
        self.var_emotes = tk.BooleanVar(value=True)
        self.var_badges = tk.BooleanVar(value=True)
        self.var_mode = tk.StringVar(value="fit")     # fit | crop | stretch
        self.var_outdir = tk.StringVar(value="")

        self._build_styles()
        self._build_ui()

    # ------------------------------------------------------------------ UI
    def _build_styles(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TCheckbutton", background=PANEL, foreground=TEXT,
                        font=("Segoe UI", 10))
        style.map("TCheckbutton", background=[("active", PANEL)])
        style.configure("TRadiobutton", background=PANEL, foreground=TEXT,
                        font=("Segoe UI", 10))
        style.map("TRadiobutton", background=[("active", PANEL)])

    def _label(self, parent, text, **kw):
        return tk.Label(parent, text=text, bg=kw.pop("bg", BG),
                        fg=kw.pop("fg", TEXT), **kw)

    def _build_ui(self):
        pad = {"padx": 16, "pady": 8}

        # Header
        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", **pad)
        self._label(header, "Twitch Image Tool",
                    font=("Segoe UI Semibold", 16)).pack(anchor="w")
        self._label(header, "Resize an image to all emote and badge sizes",
                    fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")

        # Preview
        self.preview = tk.Label(self, bg=PANEL, fg=MUTED, width=44, height=10,
                                text="No image selected", relief="flat",
                                font=("Segoe UI", 10))
        self.preview.pack(fill="x", padx=16, pady=(4, 8))

        btn_select = self._accent_button(self, "Select image…",
                                         self.choose_image)
        btn_select.pack(fill="x", padx=16, pady=(0, 4))
        self.lbl_file = self._label(self, "", fg=MUTED, font=("Segoe UI", 9),
                                    anchor="w", justify="left",
                                    wraplength=520)
        self.lbl_file.pack(fill="x", padx=16)

        # Options panel
        opts = tk.Frame(self, bg=PANEL)
        opts.pack(fill="x", padx=16, pady=12, ipady=8)

        self._label(opts, "Sizes", bg=PANEL, fg=TEXT,
                    font=("Segoe UI Semibold", 10)).grid(
            row=0, column=0, sticky="w", padx=12, pady=(8, 2))
        ttk.Checkbutton(opts, text="Emotes  (28 · 56 · 112)",
                        variable=self.var_emotes).grid(
            row=1, column=0, sticky="w", padx=12)
        ttk.Checkbutton(opts, text="Badges  (18 · 36 · 72)",
                        variable=self.var_badges).grid(
            row=2, column=0, sticky="w", padx=12, pady=(0, 6))

        self._label(opts, "Non-square images", bg=PANEL, fg=TEXT,
                    font=("Segoe UI Semibold", 10)).grid(
            row=0, column=1, sticky="w", padx=12, pady=(8, 2))
        ttk.Radiobutton(opts, text="Fit (pad transparent)",
                        variable=self.var_mode, value="fit").grid(
            row=1, column=1, sticky="w", padx=12)
        ttk.Radiobutton(opts, text="Crop center",
                        variable=self.var_mode, value="crop").grid(
            row=2, column=1, sticky="w", padx=12)
        ttk.Radiobutton(opts, text="Stretch (distort)",
                        variable=self.var_mode, value="stretch").grid(
            row=3, column=1, sticky="w", padx=12, pady=(0, 6))

        # Output folder
        outrow = tk.Frame(self, bg=BG)
        outrow.pack(fill="x", padx=16, pady=(0, 8))
        self._label(outrow, "Output folder:", fg=MUTED,
                    font=("Segoe UI", 9)).pack(anchor="w")
        inner = tk.Frame(outrow, bg=BG)
        inner.pack(fill="x")
        self.entry_out = tk.Entry(inner, textvariable=self.var_outdir,
                                  bg=PANEL, fg=TEXT, insertbackground=TEXT,
                                  relief="flat", font=("Segoe UI", 9))
        self.entry_out.pack(side="left", fill="x", expand=True, ipady=4)
        tk.Button(inner, text="…", command=self.choose_outdir, bg=PANEL,
                  fg=TEXT, relief="flat", width=3,
                  activebackground=ACCENT).pack(side="left", padx=(6, 0))

        # Generate
        self.btn_go = self._accent_button(self, "Create sizes",
                                         self.generate)
        self.btn_go.pack(fill="x", padx=16, pady=(8, 4))

        self.status = self._label(self, "", fg=MUTED, font=("Segoe UI", 9))
        self.status.pack(fill="x", padx=16, pady=(0, 12))

    def _accent_button(self, parent, text, command):
        btn = tk.Button(parent, text=text, command=command, bg=ACCENT,
                        fg="white", relief="flat", font=("Segoe UI Semibold", 11),
                        activebackground=ACCENT_HOVER, activeforeground="white",
                        cursor="hand2", pady=8)
        btn.bind("<Enter>", lambda e: btn.config(bg=ACCENT_HOVER))
        btn.bind("<Leave>", lambda e: btn.config(bg=ACCENT))
        return btn

    # -------------------------------------------------------------- Actions
    def choose_image(self):
        path = filedialog.askopenfilename(
            title="Select image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
                       ("All files", "*.*")])
        if not path:
            return
        try:
            img = Image.open(path).convert("RGBA")
        except Exception as exc:
            messagebox.showerror("Error", f"Could not load image:\n{exc}")
            return
        self.source_path = path
        self.source_image = img
        self.lbl_file.config(text=path)
        if not self.var_outdir.get():
            self.var_outdir.set(os.path.join(os.path.dirname(path),
                                             "twitch_export"))
        self._show_preview(img)
        self.status.config(text=f"Loaded: {img.width}×{img.height} px", fg=MUTED)

    def _show_preview(self, img):
        thumb = img.copy()
        thumb.thumbnail((220, 160), LANCZOS)
        # Checkerboard background for transparency
        bg = Image.new("RGBA", thumb.size, (35, 35, 40, 255))
        bg.alpha_composite(thumb)
        self.preview_imgtk = ImageTk.PhotoImage(bg)
        self.preview.config(image=self.preview_imgtk, text="", height=170)

    def choose_outdir(self):
        path = filedialog.askdirectory(title="Select output folder")
        if path:
            self.var_outdir.set(path)

    # ---------------------------------------------------------- Resizing
    def _prepare_square(self, img, size, mode):
        """Return a size×size RGBA image according to the mode."""
        if mode == "stretch":
            return img.resize((size, size), LANCZOS)

        if mode == "crop":
            w, h = img.size
            side = min(w, h)
            left = (w - side) // 2
            top = (h - side) // 2
            cropped = img.crop((left, top, left + side, top + side))
            return cropped.resize((size, size), LANCZOS)

        # fit: keep aspect ratio, pad with transparency
        fitted = img.copy()
        fitted.thumbnail((size, size), LANCZOS)
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        x = (size - fitted.width) // 2
        y = (size - fitted.height) // 2
        canvas.alpha_composite(fitted, (x, y))
        return canvas

    def generate(self):
        if self.source_image is None:
            messagebox.showwarning("No image", "Please select an image first.")
            return
        if not (self.var_emotes.get() or self.var_badges.get()):
            messagebox.showwarning("No sizes", "Please select at least one type.")
            return
        outdir = self.var_outdir.get().strip()
        if not outdir:
            messagebox.showwarning("No folder", "Please choose an output folder.")
            return

        self.btn_go.config(state="disabled")
        self.status.config(text="Creating images…", fg=TEXT)
        threading.Thread(target=self._do_generate, args=(outdir,),
                         daemon=True).start()

    def _do_generate(self, outdir):
        mode = self.var_mode.get()
        base = os.path.splitext(os.path.basename(self.source_path))[0]
        jobs = []
        if self.var_emotes.get():
            jobs.append(("Emotes", SIZES["Emotes"]))
        if self.var_badges.get():
            jobs.append(("Badges", SIZES["Badges"]))

        written = []
        try:
            for kind, sizes in jobs:
                target_dir = os.path.join(outdir, kind.lower())
                os.makedirs(target_dir, exist_ok=True)
                for size in sizes:
                    out = self._prepare_square(self.source_image, size, mode)
                    fname = f"{base}_{size}x{size}.png"
                    fpath = os.path.join(target_dir, fname)
                    out.save(fpath, "PNG")
                    written.append(fpath)
        except Exception as exc:
            self.after(0, lambda: self._finish(error=str(exc)))
            return
        self.after(0, lambda: self._finish(written=written, outdir=outdir))

    def _finish(self, written=None, outdir=None, error=None):
        self.btn_go.config(state="normal")
        if error:
            self.status.config(text="Error while saving.", fg="#ff6b6b")
            messagebox.showerror("Error", error)
            return
        self.status.config(text=f"{len(written)} images created ✔", fg="#3fb950")
        if messagebox.askyesno("Done",
                               f"{len(written)} images created.\n\nOpen folder?"):
            try:
                os.startfile(outdir)  # Windows
            except Exception:
                pass


if __name__ == "__main__":
    TwitchImageTool().mainloop()
