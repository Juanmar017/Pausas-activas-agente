"""
exercises.py
Definición de los 5 ejercicios de pausa activa y sus funciones de detección
usando landmarks de MediaPipe Pose.

Sistema de coordenadas:
  - El frame SE VOLTEA horizontalmente antes de pasarse a MediaPipe
    (vista de espejo/selfie).
  - Y crece hacia abajo: y=0 es la parte superior de la imagen.
  - X crece hacia la derecha: x=0 es la parte izquierda del frame.
  - Con el frame volteado, el hombro IZQUIERDO (lm[11]) queda a la
    IZQUIERDA (x pequeño) y el hombro DERECHO (lm[12]) a la DERECHA.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# ---------------------------------------------------------------------------
# Estado de cada ejercicio
# ---------------------------------------------------------------------------
class ExerciseState(Enum):
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"


# ---------------------------------------------------------------------------
# Definición estática de un ejercicio
# ---------------------------------------------------------------------------
@dataclass
class ExerciseDefinition:
    id: str
    name: str
    description: str
    icon: str
    hold_seconds: float


# ---------------------------------------------------------------------------
# Progreso dinámico en una sesión
# ---------------------------------------------------------------------------
@dataclass
class ExerciseProgress:
    definition: ExerciseDefinition
    state: ExerciseState = ExerciseState.PENDING
    hold_elapsed: float = 0.0

    @property
    def progress(self) -> float:
        if self.state == ExerciseState.COMPLETED:
            return 1.0
        return min(self.hold_elapsed / self.definition.hold_seconds, 1.0)

    @property
    def is_complete(self) -> bool:
        return self.state == ExerciseState.COMPLETED


# ---------------------------------------------------------------------------
# Catálogo de ejercicios
# ---------------------------------------------------------------------------
EXERCISE_CATALOG: dict[str, ExerciseDefinition] = {
    "arms_up": ExerciseDefinition(
        id="arms_up",
        name="Brazos Arriba",
        description="Levanta AMBOS brazos por encima de tu cabeza y mantén",
        icon="🙌",
        hold_seconds=3.0,
    ),
    "stretch_left": ExerciseDefinition(
        id="stretch_left",
        name="Estiramiento Izquierdo",
        description="Sube el brazo IZQUIERDO sobre tu cabeza. El derecho baja.",
        icon="🤸",
        hold_seconds=2.0,
    ),
    "stretch_right": ExerciseDefinition(
        id="stretch_right",
        name="Estiramiento Derecho",
        description="Sube el brazo DERECHO sobre tu cabeza. El izquierdo baja.",
        icon="🤸",
        hold_seconds=2.0,
    ),
    "neck_left": ExerciseDefinition(
        id="neck_left",
        name="Giro de Cuello → Izquierda",
        description="Gira la cabeza lentamente hacia tu IZQUIERDA y mantén",
        icon="↩️",
        hold_seconds=2.0,
    ),
    "neck_right": ExerciseDefinition(
        id="neck_right",
        name="Giro de Cuello → Derecha",
        description="Gira la cabeza lentamente hacia tu DERECHA y mantén",
        icon="↪️",
        hold_seconds=2.0,
    ),
}


# ---------------------------------------------------------------------------
# Función pública de detección
# ---------------------------------------------------------------------------
def detect_exercise(exercise_id: str, pose_landmarks) -> bool:
    """
    Dado el ID del ejercicio y los landmarks de MediaPipe (frame volteado),
    retorna True si el usuario está realizando el ejercicio en este momento.
    """
    if pose_landmarks is None:
        return False
    lm = pose_landmarks.landmark
    try:
        match exercise_id:
            case "arms_up":
                return _arms_up(lm)
            case "stretch_left":
                return _stretch_left(lm)
            case "stretch_right":
                return _stretch_right(lm)
            case "neck_left":
                return _neck_left(lm)
            case "neck_right":
                return _neck_right(lm)
    except Exception:
        return False
    return False


# ---------------------------------------------------------------------------
# Funciones de detección por ejercicio
# ---------------------------------------------------------------------------

def _arms_up(lm) -> bool:
    """Ambas muñecas claramente por encima de la nariz."""
    lw = lm[15]   # muñeca izquierda
    rw = lm[16]   # muñeca derecha
    nose = lm[0]

    if lw.visibility < 0.5 or rw.visibility < 0.5:
        return False

    # Y más pequeño = más arriba en la imagen
    left_up = lw.y < nose.y - 0.08
    right_up = rw.y < nose.y - 0.08
    return left_up and right_up


def _stretch_left(lm) -> bool:
    """Muñeca izquierda arriba de la nariz, muñeca derecha por debajo del hombro derecho."""
    lw = lm[15]   # muñeca izquierda
    rw = lm[16]   # muñeca derecha
    nose = lm[0]
    rs = lm[12]   # hombro derecho

    if lw.visibility < 0.5:
        return False

    left_up = lw.y < nose.y - 0.10
    # La muñeca derecha debe estar igual o debajo del hombro derecho
    right_down = rw.y > rs.y - 0.05
    return left_up and right_down


def _stretch_right(lm) -> bool:
    """Muñeca derecha arriba de la nariz, muñeca izquierda por debajo del hombro izquierdo."""
    lw = lm[15]   # muñeca izquierda
    rw = lm[16]   # muñeca derecha
    nose = lm[0]
    ls = lm[11]   # hombro izquierdo

    if rw.visibility < 0.5:
        return False

    right_up = rw.y < nose.y - 0.10
    left_down = lw.y > ls.y - 0.05
    return right_up and left_down


def _neck_left(lm) -> bool:
    """
    Cabeza girada a la izquierda: la nariz se desplaza hacia el hombro izquierdo.
    En el frame espejo el hombro izquierdo (lm[11]) está a la izquierda (x pequeño).
    """
    nose = lm[0]
    ls = lm[11]   # hombro izquierdo (x pequeño en frame espejo)
    rs = lm[12]   # hombro derecho  (x grande  en frame espejo)

    shoulder_w = abs(rs.x - ls.x)
    if shoulder_w < 0.05:
        return False  # hombros demasiado cerca, no confiable

    center_x = (ls.x + rs.x) / 2
    # La nariz debe cruzar el 30 % del ancho hacia la izquierda del centro
    return nose.x < center_x - shoulder_w * 0.30


def _neck_right(lm) -> bool:
    """
    Cabeza girada a la derecha: la nariz se desplaza hacia el hombro derecho.
    """
    nose = lm[0]
    ls = lm[11]
    rs = lm[12]

    shoulder_w = abs(rs.x - ls.x)
    if shoulder_w < 0.05:
        return False

    center_x = (ls.x + rs.x) / 2
    return nose.x > center_x + shoulder_w * 0.30


# ---------------------------------------------------------------------------
# Helper para construir la sesión a partir de la configuración
# ---------------------------------------------------------------------------
def build_session(config) -> list[ExerciseProgress]:
    """Construye la lista ordenada de ejercicios para una sesión."""
    exercise_ids: list[str] = config.get("exercises", list(EXERCISE_CATALOG.keys()))
    hold_cfg: dict = config.get("hold_seconds", {})

    session: list[ExerciseProgress] = []
    for ex_id in exercise_ids:
        if ex_id not in EXERCISE_CATALOG:
            continue
        defn = ExerciseDefinition(
            id=EXERCISE_CATALOG[ex_id].id,
            name=EXERCISE_CATALOG[ex_id].name,
            description=EXERCISE_CATALOG[ex_id].description,
            icon=EXERCISE_CATALOG[ex_id].icon,
            hold_seconds=hold_cfg.get(ex_id, EXERCISE_CATALOG[ex_id].hold_seconds),
        )
        session.append(ExerciseProgress(definition=defn))
    return session
