"""Constantes globales: ventana, rutas, tiempos y paleta "Papers, Please"."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Final, List, Tuple, Union

Color = Tuple[int, int, int]

# ---------------------------------------------------------------- rutas
if getattr(sys, "frozen", False):
    DIR_BASE: Final[Path] = Path(sys.executable).resolve().parent
else:
    DIR_BASE: Final[Path] = Path(__file__).resolve().parent
ARCHIVO_ESTADO: Final[Path] = DIR_BASE / "estado_mesa.json"
ARCHIVO_RESPALDO: Final[Path] = DIR_BASE / "estado_mesa.json.bak"
DIR_IMAGENES: Final[Path] = DIR_BASE / "imagenes_mesa"
# Copia las imágenes arrastradas a una carpeta local para que no se pierdan
# si el archivo original se mueve o se borra.
COPIAR_IMAGENES_A_LOCAL: Final[bool] = True

# -------------------------------------------------------------- ventana
ANCHO: Final[int] = 1100
ALTO: Final[int] = 720
FPS: Final[int] = 60
ALTO_CABECERA: Final[int] = 56

# El escritorio es el doble de alto que la zona visible.
ALTO_ESCRITORIO_VISIBLE: Final[int] = ALTO - ALTO_CABECERA
FACTOR_ESCRITORIO: Final[int] = 2
MUNDO_TOPE: Final[int] = ALTO_CABECERA
MUNDO_FONDO: Final[int] = ALTO_CABECERA + ALTO_ESCRITORIO_VISIBLE * FACTOR_ESCRITORIO
SCROLL_MAX: Final[int] = MUNDO_FONDO - ALTO
PASO_RUEDA: Final[int] = 70

# --------------------------------------------------------------- tiempos
UMBRAL_DOBLE_CLIC_MS: Final[int] = 350
UMBRAL_DOBLE_CLIC_PX: Final[int] = 6
UMBRAL_ARRASTRE_PX: Final[int] = 4
AUTOGUARDADO_MS: Final[int] = 3000
RESPALDO_CADA_MS: Final[int] = 60_000

# ---------------------------------------------------------------- paleta
BG_DESK: Color = (28, 24, 24)
DOT_COLOR: Color = (45, 40, 40)
WOOD_PANEL: Color = (35, 28, 23)
WOOD_PANEL_CLARO: Color = (50, 40, 32)
METAL_HEADER: Color = (60, 68, 62)
METAL_CLARO: Color = (110, 120, 112)
LATON: Color = (150, 125, 70)
TEXT_COLOR: Color = (30, 30, 30)
SELECTION_COLOR: Color = (170, 200, 230)
HIGHLIGHT_COLOR: Color = (240, 215, 80)
STRIKE_COLOR: Color = (180, 40, 40)
SOMBRA_BASE: Color = (8, 10, 9)
TINTA_UI: Color = (240, 235, 220)

COLOR_AMARILLO: Color = (238, 228, 192)
COLOR_ROSA: Color = (220, 185, 185)
COLOR_VERDE: Color = (185, 205, 185)
COLOR_BLANCO: Color = (245, 245, 240)
COLOR_CARPETA: Color = (220, 180, 80)
COLOR_MINI: Color = (210, 195, 140)

COLOR_EXCEL: Color = (40, 110, 65)
COLOR_POWERPOINT: Color = (180, 85, 40)
COLOR_WORD: Color = (45, 95, 140)
COLOR_PDF: Color = (170, 40, 40)
COLOR_GENERICO: Color = (100, 100, 100)

COLORES_NOTA: Final[List[Tuple[str, Color]]] = [
    ("AMARILLO", COLOR_AMARILLO),
    ("ROSADO", COLOR_ROSA),
    ("VERDE", COLOR_VERDE),
    ("BLANCO", COLOR_BLANCO),
]

CIRCLES_MAP: Final[List[Union[Color, str]]] = [
    (41, 128, 185),
    (192, 57, 43),
    (241, 196, 15),
    (39, 174, 96),
    "X",
]

EXT_TICKETS: Final[Tuple[str, ...]] = (
    ".xlsx", ".xls", ".pptx", ".ppt", ".docx", ".doc", ".pdf",
)
EXT_IMAGENES: Final[Tuple[str, ...]] = (
    ".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp",
)
