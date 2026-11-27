# 🧘 Pausas Activas

Aplicación de escritorio para Windows que te obliga a tomar pausas activas periódicas.
Cada **45 minutos** (configurable) bloquea la pantalla, enciende la cámara y te guía a través de **5 ejercicios** que detecta automáticamente con inteligencia artificial (MediaPipe Pose). Al completarlos todos, la pantalla se desbloquea sola.

---

## ⚡ Instalación rápida

### 1. Instalar dependencias

Doble clic en `setup.bat` o ejecuta:

```bash
pip install -r requirements.txt
```

### 2. Iniciar la aplicación

```bash
python main.py
```

O doble clic en `start.bat` (sin ventana de terminal).

### 3. Probar la pausa activa (pausa en 5 segundos)

```bash
python main.py --test
```

---

## 🏃 Ejercicios detectados

La aplicación guía al usuario a través de **5 ejercicios en secuencia**. La pantalla no se desbloquea hasta completarlos todos:

| # | Ejercicio | Cómo hacerlo | Tiempo |
|---|-----------|-------------|--------|
| 1 | **Brazos Arriba** 🙌 | Levanta ambos brazos por encima de la cabeza | 3 seg |
| 2 | **Estiramiento Izquierdo** 🤸 | Sube el brazo izquierdo sobre la cabeza, baja el derecho | 2 seg |
| 3 | **Estiramiento Derecho** 🤸 | Sube el brazo derecho sobre la cabeza, baja el izquierdo | 2 seg |
| 4 | **Giro Cuello ← Izquierda** ↩️ | Gira la cabeza hacia tu izquierda | 2 seg |
| 5 | **Giro Cuello → Derecha** ↪️ | Gira la cabeza hacia tu derecha | 2 seg |

---

## ⚙️ Configuración

### Desde la bandeja del sistema

1. Clic derecho en el ícono **P** (verde) en la bandeja del sistema
2. Selecciona **⚙ Configurar…**
3. Cambia el intervalo de trabajo y los tiempos de los ejercicios
4. Haz clic en **Guardar**

### Editando `config.json` directamente

```json
{
  "work_interval_minutes": 45,
  "camera_index": 0,
  "exercises": ["arms_up", "stretch_left", "stretch_right", "neck_left", "neck_right"],
  "hold_seconds": {
    "arms_up": 3,
    "stretch_left": 2,
    "stretch_right": 2,
    "neck_left": 2,
    "neck_right": 2
  },
  "detection_confidence": 0.6,
  "show_skeleton": true
}
```

| Parámetro | Descripción |
|-----------|-------------|
| `work_interval_minutes` | Minutos de trabajo antes de cada pausa (default: 45) |
| `camera_index` | Índice de la cámara (0 = primera cámara) |
| `exercises` | Lista y orden de los ejercicios |
| `hold_seconds` | Segundos que se debe mantener cada ejercicio |
| `detection_confidence` | Confianza mínima de MediaPipe (0.0 – 1.0) |
| `show_skeleton` | Mostrar el esqueleto de pose sobre la imagen |

---

## 🛠️ Requisitos

- Windows 10 / 11
- Python 3.10 o superior
- Cámara web (integrada o USB)
- Conexión a internet solo para la instalación inicial de dependencias

### Dependencias Python

```
opencv-python >= 4.8
mediapipe >= 0.10
pystray >= 0.19
Pillow >= 10.0
```

---

## ❓ Preguntas frecuentes

**¿Puedo saltar la pausa?**
No. La pantalla solo se desbloquea al completar todos los ejercicios.

**La cámara dice "no encontrada"**
Asegúrate de que ninguna otra aplicación esté usando la cámara. Prueba cambiando `camera_index` a `1` en `config.json`.

**La detección no funciona bien**
- Asegúrate de estar frente a la cámara con buena iluminación.
- Mantén al menos medio cuerpo visible (de la cadera hacia arriba para los estiramientos).
- Reduce `detection_confidence` a `0.4` en `config.json` si la detección es inestable.

**¿Cómo inicio automáticamente con Windows?**
Crea un acceso directo de `start.bat` y colócalo en:
`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup`

---

## 📄 Licencia

Uso personal y educativo.
