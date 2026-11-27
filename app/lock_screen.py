"""
lock_screen.py
Pantalla de bloqueo de pantalla completa con guía de ejercicios de pausa activa.

- Cubre toda la pantalla (topmost, overrideredirect, fullscreen).
- Muestra el feed de la cámara con el esqueleto de MediaPipe.
- Guía al usuario a través de 5 ejercicios en secuencia.
- Al completar todos los ejercicios, se destruye y llama on_complete_callback.
- No hay ningún botón ni atajo de teclado para salir.

Requiere mediapipe >= 1.0 (Tasks API) y el modelo:
  models/pose_landmarker_lite.task  (descargado automáticamente al primer uso)
"""
from __future__ import annotations

import os
import threading
import time
import tkinter as tk
import urllib.request
from tkinter import ttk
from typing import Callable

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    PoseLandmarker,
    PoseLandmarkerOptions,
    RunningMode,
    drawing_utils as mp_drawing,
    drawing_styles as mp_styles,
)
from mediapipe.tasks.python.vision import PoseLandmarksConnections
from PIL import Image, ImageTk

from app.config_manager import ConfigManager
from app.exercises import (
    ExerciseProgress,
    ExerciseState,
    build_session,
    detect_exercise,
)

# Ruta local del modelo de pose (se descarga automáticamente)
_MODEL_DIR  = os.path.join(os.path.dirname(__file__), "..", "models")
_MODEL_PATH = os.path.join(_MODEL_DIR, "pose_landmarker_lite.task")
_MODEL_URL  = (
    "https://storage.googleapis.com/mediapipe-models/"
    "pose_landmarker/pose_landmarker_lite/float16/latest/"
    "pose_landmarker_lite.task"
)


def _ensure_model() -> str:
    """Descarga el modelo si no existe. Retorna la ruta al archivo."""
    os.makedirs(_MODEL_DIR, exist_ok=True)
    if not os.path.exists(_MODEL_PATH):
        urllib.request.urlretrieve(_MODEL_URL, _MODEL_PATH)
    return _MODEL_PATH

# ─── Paleta de colores ──────────────────────────────────────────────────────
BG        = "#0f0f1a"
CARD      = "#1a1a2e"
PANEL     = "#16213e"
ACCENT    = "#4ecca3"
GOLD      = "#ffd700"
SUCCESS   = "#22c55e"
DANGER    = "#ef4444"
TEXT      = "#e2e8f0"
MUTED     = "#64748b"

# Fuentes
FONT_TITLE   = ("Segoe UI", 26, "bold")
FONT_SUB     = ("Segoe UI", 15)
FONT_BODY    = ("Segoe UI", 13)
FONT_SMALL   = ("Segoe UI", 11)
FONT_MONO    = ("Consolas", 13)
FONT_ICON    = ("Segoe UI Emoji", 22)


class LockScreen:
    """
    Ventana de bloqueo Tkinter (Toplevel sobre root oculto).
    Llama a on_complete_callback() cuando todos los ejercicios se completan.
    """

    def __init__(
        self,
        config: ConfigManager,
        root: tk.Tk,
        on_complete_callback: Callable | None = None,
    ):
        self.config = config
        self._root = root
        self.on_complete_callback = on_complete_callback

        # Estado
        self.exercises: list[ExerciseProgress] = build_session(config)
        self.current_idx: int = 0
        self._running: bool = False
        self._completed: bool = False

        # Cámara
        self._cap: cv2.VideoCapture | None = None
        self._pose = None
        self._current_frame = None
        self._frame_lock = threading.Lock()
        self._camera_status: str = "Iniciando cámara…"
        self._pose_detected: bool = False

        # Referencia al Toplevel (se crea en start())
        self.window: tk.Toplevel | None = None
        self._ex_widgets: list[dict] = []
        self._photo_ref = None  # Evitar que el GC elimine la imagen

    # ═══════════════════════════════════════════════════════════════════════
    # API pública
    # ═══════════════════════════════════════════════════════════════════════

    def start(self) -> None:
        """Construye la UI y arranca el hilo de la cámara."""
        self._running = True
        self._build_ui()

        cam_thread = threading.Thread(
            target=self._camera_loop, daemon=True, name="PausasCam"
        )
        cam_thread.start()

        # Inicia el ciclo de actualización de la UI (≈30 fps)
        self._root.after(100, self._ui_tick)
        # Mantiene el foco cada segundo
        self._root.after(1000, self._keep_focus)

    # ═══════════════════════════════════════════════════════════════════════
    # Construcción de la UI
    # ═══════════════════════════════════════════════════════════════════════

    def _build_ui(self) -> None:
        w = self.window = tk.Toplevel(self._root)
        w.title("Pausa Activa")
        w.configure(bg=BG)
        w.attributes("-fullscreen", True)
        w.attributes("-topmost", True)
        w.overrideredirect(True)

        # Bloquear todos los atajos de cierre
        w.protocol("WM_DELETE_WINDOW", lambda: None)
        for seq in ("<Alt-F4>", "<Control-w>", "<Control-q>", "<Escape>",
                    "<Super_L>", "<Super_R>"):
            w.bind(seq, lambda e: "break")
        w.bind("<FocusOut>", lambda e: self._force_focus())

        sw = w.winfo_screenwidth()
        sh = w.winfo_screenheight()
        w.geometry(f"{sw}x{sh}+0+0")

        # ── Layout principal: izquierda (cámara) | derecha (ejercicios) ──
        left = tk.Frame(w, bg=BG)
        left.place(relx=0, rely=0, relwidth=0.55, relheight=1.0)

        right = tk.Frame(w, bg=CARD)
        right.place(relx=0.55, rely=0, relwidth=0.45, relheight=1.0)

        self._build_left(left)
        self._build_right(right)

    def _build_left(self, parent: tk.Frame) -> None:
        # Título
        tk.Label(
            parent, text="⏸  PAUSA ACTIVA", font=FONT_TITLE,
            bg=BG, fg=ACCENT
        ).pack(pady=(30, 8))

        tk.Label(
            parent,
            text="Realiza los ejercicios para continuar trabajando",
            font=FONT_SMALL, bg=BG, fg=MUTED,
        ).pack(pady=(0, 12))

        # Frame de la cámara
        cam_frame = tk.Frame(parent, bg="#000000", bd=2, relief="solid")
        cam_frame.pack(padx=30, fill=tk.BOTH, expand=True)

        self._cam_label = tk.Label(cam_frame, bg="#000000")
        self._cam_label.pack(fill=tk.BOTH, expand=True)

        # Indicador de estado de la cámara / pose
        self._status_label = tk.Label(
            parent, text="Iniciando cámara…",
            font=FONT_BODY, bg=BG, fg=MUTED,
        )
        self._status_label.pack(pady=6)

        # Barra de progreso del ejercicio actual
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "PA.Horizontal.TProgressbar",
            background=ACCENT,
            troughcolor=PANEL,
            bordercolor=PANEL,
            darkcolor=ACCENT,
            lightcolor=ACCENT,
        )
        self._progress_bar = ttk.Progressbar(
            parent, style="PA.Horizontal.TProgressbar",
            length=400, mode="determinate",
        )
        self._progress_bar.pack(pady=(4, 20))

    def _build_right(self, parent: tk.Frame) -> None:
        tk.Label(
            parent, text="Ejercicios", font=FONT_TITLE,
            bg=CARD, fg=ACCENT,
        ).pack(pady=(30, 4))

        # Instrucción del ejercicio actual
        self._instr_label = tk.Label(
            parent, text="", font=FONT_SUB,
            bg=CARD, fg=TEXT,
            wraplength=340, justify=tk.CENTER,
        )
        self._instr_label.pack(pady=(0, 20))

        # Lista de ejercicios
        list_frame = tk.Frame(parent, bg=CARD)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=25)

        self._ex_widgets.clear()
        for ex in self.exercises:
            row = tk.Frame(list_frame, bg=PANEL, pady=10, padx=14)
            row.pack(fill=tk.X, pady=5)

            icon = tk.Label(row, text=ex.definition.icon, font=FONT_ICON,
                            bg=PANEL, fg=TEXT)
            icon.pack(side=tk.LEFT, padx=(0, 10))

            name = tk.Label(row, text=ex.definition.name,
                            font=FONT_BODY, bg=PANEL, fg=TEXT, anchor="w")
            name.pack(side=tk.LEFT, fill=tk.X, expand=True)

            check = tk.Label(row, text="○", font=FONT_ICON, bg=PANEL, fg=MUTED)
            check.pack(side=tk.RIGHT)

            self._ex_widgets.append({"row": row, "icon": icon, "name": name, "check": check})

        # Contador total al fondo
        tk.Label(
            parent,
            text="✅ Completa los ejercicios para desbloquear",
            font=FONT_SMALL, bg=CARD, fg=MUTED,
        ).pack(pady=20)

    # ═══════════════════════════════════════════════════════════════════════
    # Hilo de cámara + detección de pose
    # ═══════════════════════════════════════════════════════════════════════

    def _camera_loop(self) -> None:
        cam_idx = self.config.get("camera_index", 0)
        show_skeleton = self.config.get("show_skeleton", True)
        confidence = float(self.config.get("detection_confidence", 0.6))

        # Intentar abrir la cámara
        cap = cv2.VideoCapture(cam_idx, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(cam_idx)

        if not cap.isOpened():
            self._camera_status = "⚠ Cámara no encontrada. Conecta una cámara."
            return

        self._cap = cap

        # ── Cargar modelo y crear PoseLandmarker ────────────────────────
        self._camera_status = "Cargando modelo de IA…"
        try:
            model_path = _ensure_model()
        except Exception as e:
            self._camera_status = f"⚠ Error descargando modelo: {e}"
            cap.release()
            return

        confidence = float(self.config.get("detection_confidence", 0.6))
        show_skeleton = self.config.get("show_skeleton", True)

        options = PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=model_path),
            running_mode=RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=confidence,
            min_pose_presence_confidence=confidence,
            min_tracking_confidence=0.5,
        )
        landmarker = PoseLandmarker.create_from_options(options)
        self._pose = landmarker

        hold_start: float | None = None
        frame_idx: int = 0

        while self._running and not self._completed:
            ret, frame = cap.read()
            if not ret:
                self._camera_status = "⚠ Sin señal de cámara…"
                time.sleep(0.1)
                continue

            # Voltear (vista espejo) ANTES de pasarlo a MediaPipe
            frame = cv2.flip(frame, 1)

            # Convertir a mp.Image para la Tasks API
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

            # Detectar pose (timestamp en ms)
            timestamp_ms = int(time.time() * 1000)
            result = landmarker.detect_for_video(mp_image, timestamp_ms)

            cur_ex = (
                self.exercises[self.current_idx]
                if self.current_idx < len(self.exercises)
                else None
            )

            has_pose = bool(result.pose_landmarks)
            self._pose_detected = has_pose

            if has_pose:
                pose_lms = result.pose_landmarks[0]  # primer cuerpo detectado

                # Dibujar esqueleto manualmente sobre el frame BGR
                if show_skeleton:
                    h, w = frame.shape[:2]
                    for connection in PoseLandmarksConnections.POSE_LANDMARKS:
                        start_idx = connection.start
                        end_idx   = connection.end
                        if start_idx < len(pose_lms) and end_idx < len(pose_lms):
                            s = pose_lms[start_idx]
                            e = pose_lms[end_idx]
                            if s.visibility > 0.4 and e.visibility > 0.4:
                                sx, sy = int(s.x * w), int(s.y * h)
                                ex_, ey = int(e.x * w), int(e.y * h)
                                cv2.line(frame, (sx, sy), (ex_, ey), (0, 255, 128), 2)
                    for lm in pose_lms:
                        if lm.visibility > 0.4:
                            cx, cy = int(lm.x * w), int(lm.y * h)
                            cv2.circle(frame, (cx, cy), 4, (255, 128, 0), -1)

                # Adaptar landmarks al formato que espera detect_exercise
                # (objeto con atributos .x, .y, .z, .visibility)
                adapted = _AdaptedLandmarks(pose_lms)

                if cur_ex and not cur_ex.is_complete:
                    doing_it = detect_exercise(cur_ex.definition.id, adapted)

                    if doing_it:
                        if hold_start is None:
                            hold_start = time.time()
                        elapsed = time.time() - hold_start
                        cur_ex.hold_elapsed = elapsed
                        cur_ex.state = ExerciseState.ACTIVE

                        if elapsed >= cur_ex.definition.hold_seconds:
                            cur_ex.state = ExerciseState.COMPLETED
                            cur_ex.hold_elapsed = cur_ex.definition.hold_seconds
                            self.current_idx += 1
                            hold_start = None

                            if self.current_idx >= len(self.exercises):
                                self._completed = True
                                self._running = False
                                self._root.after(600, self._unlock)
                    else:
                        hold_start = None
                        cur_ex.hold_elapsed = 0.0
                        cur_ex.state = ExerciseState.PENDING

                self._camera_status = "Pose detectada ✓"
            else:
                hold_start = None
                if cur_ex and not cur_ex.is_complete:
                    cur_ex.hold_elapsed = 0.0
                    cur_ex.state = ExerciseState.PENDING
                self._camera_status = "⚠ No se detecta tu cuerpo — aléjate un poco"

            # Barra de color en el tope del frame (verde = detectado, azul = no)
            color = (0, 255, 128) if self._pose_detected else (0, 100, 220)
            cv2.rectangle(frame, (0, 0), (frame.shape[1], 4), color, -1)

            with self._frame_lock:
                self._current_frame = frame.copy()


        cap.release()
        pose.close()

    # ═══════════════════════════════════════════════════════════════════════
    # Ciclo de actualización de UI (hilo principal)
    # ═══════════════════════════════════════════════════════════════════════

    def _ui_tick(self) -> None:
        if not self._running or self.window is None:
            return

        # — Actualizar frame de cámara —
        with self._frame_lock:
            frame = self._current_frame.copy() if self._current_frame is not None else None

        if frame is not None:
            try:
                h, w = frame.shape[:2]
                lbl_w = self._cam_label.winfo_width() or 600
                lbl_h = self._cam_label.winfo_height() or 450
                if lbl_w > 4 and lbl_h > 4:
                    scale = min(lbl_w / w, lbl_h / h)
                    new_w, new_h = int(w * scale), int(h * scale)
                    resized = cv2.resize(frame, (new_w, new_h))
                    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(rgb)
                    photo = ImageTk.PhotoImage(image=img)
                    self._cam_label.configure(image=photo)
                    self._photo_ref = photo  # evitar GC
            except Exception:
                pass

        # — Estado de la cámara —
        self._status_label.configure(text=self._camera_status)

        # — Ejercicio actual —
        cur_ex = (
            self.exercises[self.current_idx]
            if self.current_idx < len(self.exercises)
            else None
        )

        if cur_ex:
            pct = cur_ex.progress * 100
            self._progress_bar["value"] = pct

            if cur_ex.state == ExerciseState.ACTIVE:
                remaining = cur_ex.definition.hold_seconds - cur_ex.hold_elapsed
                self._instr_label.configure(
                    text=f"{cur_ex.definition.icon}  {cur_ex.definition.description}\n"
                         f"Mantén… {remaining:.1f}s",
                    fg=GOLD,
                )
            else:
                self._instr_label.configure(
                    text=f"{cur_ex.definition.icon}  {cur_ex.definition.description}",
                    fg=TEXT,
                )
        else:
            self._progress_bar["value"] = 100
            self._instr_label.configure(
                text="✅ ¡Todos los ejercicios completados!\nDesbloqueando…",
                fg=SUCCESS,
            )

        # — Lista de ejercicios —
        for i, (prog, widget) in enumerate(zip(self.exercises, self._ex_widgets)):
            row = widget["row"]
            name = widget["name"]
            check = widget["check"]

            if prog.is_complete:
                row.configure(bg="#1a4d3a")
                name.configure(bg="#1a4d3a", fg=SUCCESS)
                check.configure(bg="#1a4d3a", text="✅", fg=SUCCESS)
                widget["icon"].configure(bg="#1a4d3a")
            elif i == self.current_idx:
                row.configure(bg="#1a3a5c")
                name.configure(bg="#1a3a5c", fg=GOLD)
                check.configure(bg="#1a3a5c", text="▶", fg=GOLD)
                widget["icon"].configure(bg="#1a3a5c")
            else:
                row.configure(bg=PANEL)
                name.configure(bg=PANEL, fg=MUTED)
                check.configure(bg=PANEL, text="○", fg=MUTED)
                widget["icon"].configure(bg=PANEL)

        self._root.after(33, self._ui_tick)  # ~30 fps

    # ═══════════════════════════════════════════════════════════════════════
    # Helpers
    # ═══════════════════════════════════════════════════════════════════════

    def _force_focus(self) -> None:
        if self.window and self._running:
            try:
                self.window.focus_force()
                self.window.lift()
                self.window.attributes("-topmost", True)
            except Exception:
                pass

    def _keep_focus(self) -> None:
        if self._running and self.window:
            self._force_focus()
            self._root.after(800, self._keep_focus)

    def _unlock(self) -> None:
        """Destruye la ventana y notifica al caller."""
        self._running = False
        try:
            if self.window:
                self.window.destroy()
                self.window = None
        except Exception:
            pass
        if self.on_complete_callback:
            self.on_complete_callback()
