"""
tray_icon.py
Ícono en la bandeja del sistema con menú para configurar y salir.
Usa pystray + Pillow. Se ejecuta en un hilo separado.
"""
from __future__ import annotations

import threading
import tkinter as tk
from typing import Callable

import pystray
from PIL import Image, ImageDraw, ImageFont

from app.config_manager import ConfigManager
from app.timer_manager import TimerManager


def _create_icon_image() -> Image.Image:
    """Crea un ícono simple: círculo teal con letra P."""
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Círculo de fondo
    draw.ellipse([2, 2, size - 2, size - 2], fill=(78, 204, 163, 255))

    # Letra P
    try:
        font = ImageFont.truetype("arial.ttf", 32)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), "P", font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(
        ((size - tw) // 2, (size - th) // 2 - 2),
        "P", fill=(15, 15, 26, 255), font=font,
    )
    return img


class TrayIcon:
    def __init__(
        self,
        config: ConfigManager,
        timer: TimerManager,
        root: tk.Tk,
        quit_callback: Callable | None = None,
    ):
        self.config = config
        self.timer = timer
        self._root = root
        self._quit_callback = quit_callback
        self._icon: pystray.Icon | None = None

    # ── API pública ────────────────────────────────────────────────────────

    def run(self) -> None:
        """Bloquea hasta que se llame icon.stop(). Ejecutar en hilo separado."""
        self._icon = pystray.Icon(
            name="pausas_activas",
            icon=_create_icon_image(),
            title="Pausas Activas",
            menu=self._build_menu(),
        )
        self._icon.run()

    def stop(self) -> None:
        if self._icon:
            self._icon.stop()

    def update_tooltip(self) -> None:
        """Actualiza el tiempo restante mostrado en el tray."""
        if self._icon:
            remaining = self.timer.get_remaining_str()
            self._icon.title = f"Pausas Activas — próxima pausa en {remaining}"
            self._icon.menu = self._build_menu()

    # ── Menú ───────────────────────────────────────────────────────────────

    def _build_menu(self) -> pystray.Menu:
        remaining = self.timer.get_remaining_str()
        return pystray.Menu(
            pystray.MenuItem(
                f"Próxima pausa en {remaining}",
                action=None,
                enabled=False,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("⚙  Configurar…", self._on_configure),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("✖  Salir", self._on_quit),
        )

    # ── Callbacks ──────────────────────────────────────────────────────────

    def _on_configure(self, icon, item) -> None:
        self._root.after(0, self._open_config_dialog)

    def _open_config_dialog(self) -> None:
        from app.config_dialog import ConfigDialog
        ConfigDialog(self._root, self.config, on_save=self._on_config_saved)

    def _on_config_saved(self) -> None:
        # El nuevo intervalo se aplicará en el próximo ciclo (no reinicia el actual)
        pass

    def _on_quit(self, icon, item) -> None:
        icon.stop()
        if self._quit_callback:
            self._root.after(0, self._quit_callback)
