"""
config_dialog.py
Ventana de configuración (Toplevel) para modificar el intervalo de trabajo
y otros parámetros sin editar config.json manualmente.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Callable

from app.config_manager import ConfigManager

BG    = "#1a1a2e"
CARD  = "#16213e"
ACCENT= "#4ecca3"
TEXT  = "#e2e8f0"
MUTED = "#64748b"
FONT  = ("Segoe UI", 12)
FONT_B= ("Segoe UI", 12, "bold")
FONT_T= ("Segoe UI", 18, "bold")


class ConfigDialog:
    def __init__(self, parent: tk.Tk, config: ConfigManager, on_save: Callable | None = None):
        self.config = config
        self.on_save = on_save

        win = self.win = tk.Toplevel(parent)
        win.title("Configuración — Pausas Activas")
        win.configure(bg=BG)
        win.resizable(False, False)
        win.grab_set()  # Modal

        # Centrar en pantalla
        win.update_idletasks()
        w, h = 460, 440
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        win.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

        self._build(win)

    def _build(self, win: tk.Toplevel) -> None:
        tk.Label(win, text="⚙  Configuración", font=FONT_T,
                 bg=BG, fg=ACCENT).pack(pady=(20, 16))

        frm = tk.Frame(win, bg=BG)
        frm.pack(padx=30, fill=tk.X)

        # ── Intervalo de trabajo ──────────────────────────────────────────
        self._add_section(frm, "Intervalo de trabajo")

        row1 = tk.Frame(frm, bg=BG)
        row1.pack(fill=tk.X, pady=4)
        tk.Label(row1, text="Minutos de trabajo antes de pausa:",
                 font=FONT, bg=BG, fg=TEXT, anchor="w").pack(side=tk.LEFT)

        self._interval_var = tk.IntVar(value=self.config.get("work_interval_minutes", 45))
        spinbox = tk.Spinbox(
            row1, from_=1, to=120, width=5,
            textvariable=self._interval_var,
            font=FONT, bg=CARD, fg=TEXT,
            buttonbackground=CARD, insertbackground=TEXT,
        )
        spinbox.pack(side=tk.RIGHT)

        # ── Duración de cada ejercicio ────────────────────────────────────
        self._add_section(frm, "Duración de cada ejercicio (segundos)")

        hold_cfg = self.config.get("hold_seconds", {})
        self._hold_vars: dict[str, tk.DoubleVar] = {}

        labels = {
            "arms_up":      "Brazos Arriba",
            "stretch_left": "Estiramiento Izquierdo",
            "stretch_right":"Estiramiento Derecho",
            "neck_left":    "Giro Cuello Izquierda",
            "neck_right":   "Giro Cuello Derecha",
        }
        for ex_id, ex_label in labels.items():
            row = tk.Frame(frm, bg=BG)
            row.pack(fill=tk.X, pady=3)
            tk.Label(row, text=ex_label, font=FONT, bg=BG, fg=TEXT, anchor="w").pack(side=tk.LEFT)
            var = tk.DoubleVar(value=hold_cfg.get(ex_id, 2.0))
            self._hold_vars[ex_id] = var
            tk.Spinbox(
                row, from_=1, to=10, increment=0.5, width=5,
                textvariable=var, format="%.1f",
                font=FONT, bg=CARD, fg=TEXT,
                buttonbackground=CARD, insertbackground=TEXT,
            ).pack(side=tk.RIGHT)

        # ── Esqueleto ─────────────────────────────────────────────────────
        self._add_section(frm, "Opciones")

        row_sk = tk.Frame(frm, bg=BG)
        row_sk.pack(fill=tk.X, pady=4)
        tk.Label(row_sk, text="Mostrar esqueleto de pose:",
                 font=FONT, bg=BG, fg=TEXT, anchor="w").pack(side=tk.LEFT)
        self._skeleton_var = tk.BooleanVar(value=self.config.get("show_skeleton", True))
        tk.Checkbutton(
            row_sk, variable=self._skeleton_var,
            bg=BG, activebackground=BG, selectcolor=CARD,
        ).pack(side=tk.RIGHT)

        # ── Botones ───────────────────────────────────────────────────────
        btn_frame = tk.Frame(win, bg=BG)
        btn_frame.pack(pady=20)

        tk.Button(
            btn_frame, text="  Guardar  ", font=FONT_B,
            bg=ACCENT, fg="#000000", relief="flat",
            command=self._save, cursor="hand2",
        ).pack(side=tk.LEFT, padx=10)

        tk.Button(
            btn_frame, text="  Cancelar  ", font=FONT,
            bg=CARD, fg=TEXT, relief="flat",
            command=self.win.destroy, cursor="hand2",
        ).pack(side=tk.LEFT)

    def _add_section(self, parent: tk.Frame, title: str) -> None:
        tk.Label(parent, text=title, font=FONT_B, bg=BG, fg=ACCENT,
                 anchor="w").pack(fill=tk.X, pady=(12, 2))
        tk.Frame(parent, bg=MUTED, height=1).pack(fill=tk.X, pady=(0, 4))

    def _save(self) -> None:
        interval = self._interval_var.get()
        if interval < 1:
            messagebox.showerror("Error", "El intervalo mínimo es 1 minuto.", parent=self.win)
            return

        self.config.set("work_interval_minutes", interval)

        hold_dict = {ex_id: var.get() for ex_id, var in self._hold_vars.items()}
        self.config.set("hold_seconds", hold_dict)
        self.config.set("show_skeleton", self._skeleton_var.get())

        if self.on_save:
            self.on_save()

        self.win.destroy()
        messagebox.showinfo("Configuración guardada",
                            f"El nuevo intervalo de trabajo es {interval} minutos.\n"
                            "Se aplicará en el próximo ciclo.")
