"""
timer_manager.py
Gestiona el ciclo de trabajo: espera el intervalo configurado y dispara
el callback que mostrará la pantalla de bloqueo.
"""
import threading
import time
from app.config_manager import ConfigManager


class TimerManager:
    def __init__(self, config: ConfigManager, on_trigger):
        self.config = config
        self._on_trigger = on_trigger
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._next_trigger_time: float | None = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def start_cycle(self) -> None:
        """Inicia (o reinicia) el contador de trabajo."""
        interval_secs = self.config.get("work_interval_minutes", 45) * 60
        self._next_trigger_time = time.time() + interval_secs

        if self._thread is None or not self._thread.is_alive():
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._run, daemon=True, name="PausasTimer")
            self._thread.start()

    def stop(self) -> None:
        """Detiene el timer definitivamente."""
        self._stop_event.set()

    def get_remaining_seconds(self) -> float:
        """Segundos restantes hasta la próxima pausa (0 si ya pasó)."""
        if self._next_trigger_time is None:
            return 0.0
        return max(0.0, self._next_trigger_time - time.time())

    def get_remaining_str(self) -> str:
        """Cadena legible con el tiempo restante, p.ej. '44:59'."""
        secs = int(self.get_remaining_seconds())
        m, s = divmod(secs, 60)
        return f"{m:02d}:{s:02d}"

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------
    def _run(self) -> None:
        while not self._stop_event.is_set():
            if self._next_trigger_time is None:
                self._stop_event.wait(1.0)
                continue

            remaining = self._next_trigger_time - time.time()
            if remaining <= 0:
                # Dispara el bloqueo
                self._next_trigger_time = None
                self._on_trigger()
                # Espera a que se llame start_cycle() de nuevo
                while self._next_trigger_time is None and not self._stop_event.is_set():
                    self._stop_event.wait(1.0)
            else:
                self._stop_event.wait(min(1.0, remaining))
