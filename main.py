"""
main.py — Pausas Activas
========================
Punto de entrada de la aplicación.

Uso normal:
    python main.py

Modo de prueba (pausa en 5 segundos):
    python main.py --test
"""
from __future__ import annotations

import sys
import threading
import tkinter as tk

# ── Verificación de dependencias ─────────────────────────────────────────────
try:
    import cv2
    import mediapipe  # noqa: F401
    import pystray    # noqa: F401
    from PIL import Image  # noqa: F401
except ImportError as exc:
    root = tk.Tk()
    root.withdraw()
    from tkinter import messagebox
    messagebox.showerror(
        "Dependencias faltantes",
        f"Ejecuta setup.bat para instalar las dependencias.\n\nError: {exc}",
    )
    root.destroy()
    sys.exit(1)

from app.config_manager import ConfigManager
from app.timer_manager import TimerManager
from app.lock_screen import LockScreen
from app.tray_icon import TrayIcon


def main() -> None:
    config = ConfigManager()

    # ── Root Tkinter oculta (mantiene el event loop vivo) ────────────────────
    root = tk.Tk()
    root.withdraw()
    root.title("Pausas Activas")
    # Evitar que el cierre de ventanas secundarias cierre la app
    root.protocol("WM_DELETE_WINDOW", lambda: None)

    lock_active = [False]

    # ── Callback: pausa completada ────────────────────────────────────────────
    def on_lock_complete() -> None:
        lock_active[0] = False
        timer.start_cycle()   # Reinicia el contador de trabajo
        tray.update_tooltip()

    # ── Mostrar pantalla de bloqueo ───────────────────────────────────────────
    def show_lock_screen() -> None:
        if lock_active[0]:
            return
        lock_active[0] = True
        lock = LockScreen(config, root, on_complete_callback=on_lock_complete)
        lock.start()

    # ── Timer dispara → programa show_lock_screen en hilo principal ──────────
    def on_timer_fire() -> None:
        root.after(0, show_lock_screen)

    # ── Inicializar componentes ───────────────────────────────────────────────
    timer = TimerManager(config, on_trigger=on_timer_fire)
    tray  = TrayIcon(config, timer, root, quit_callback=root.quit)

    # ── Actualizar tooltip del tray cada 30 s ─────────────────────────────────
    def update_tray_loop() -> None:
        tray.update_tooltip()
        root.after(30_000, update_tray_loop)

    # ── Arrancar ──────────────────────────────────────────────────────────────
    tray_thread = threading.Thread(target=tray.run, daemon=True, name="TrayIcon")
    tray_thread.start()

    if "--test" in sys.argv:
        print("🧪  Modo de prueba: la pausa activa aparecerá en 5 segundos…")
        root.after(5_000, show_lock_screen)
    else:
        timer.start_cycle()
        root.after(30_000, update_tray_loop)

    print("✅  Pausas Activas iniciado.")
    print(f"   Intervalo de trabajo: {config.get('work_interval_minutes')} minutos")
    print("   Minimizado en la bandeja del sistema.")

    try:
        root.mainloop()
    except KeyboardInterrupt:
        pass
    finally:
        timer.stop()
        tray.stop()
        print("👋  Pausas Activas cerrado.")


if __name__ == "__main__":
    main()
