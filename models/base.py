"""Clase base de los documentos de la mesa y tipos compartidos."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import Enum, auto
from typing import TYPE_CHECKING, Any, Dict, Optional, Tuple

import pygame

if TYPE_CHECKING:  # pragma: no cover
    from mesa import Mesa

Punto = Tuple[int, int]


def nuevo_uid() -> str:
    return uuid.uuid4().hex[:12]


class AccionClic(Enum):
    """Qué hace el documento con un clic y qué debe hacer el controlador."""
    CONSUMIDO = auto()       # el documento lo manejó (botón interno, edición)
    ARRASTRAR = auto()       # el controlador debe iniciar un arrastre
    REDIMENSIONAR = auto()   # el controlador debe iniciar un redimensionado


@dataclass
class ContextoDibujo:
    cam_y: int = 0
    pos_raton: Punto = (0, 0)
    ahora_ms: int = 0


class Documento:
    """Papel sobre la mesa. Vive en coordenadas de *mundo*; el controlador
    convierte las posiciones de pantalla antes de llamar a los métodos."""

    tipo: str = "Documento"

    def __init__(self, x: int, y: int, ancho: int, alto: int, uid: Optional[str] = None) -> None:
        self.uid: str = uid or nuevo_uid()
        self.rect: pygame.Rect = pygame.Rect(x, y, ancho, alto)
        self.esta_fijada: bool = False   # lo recalcula Mesa a partir de las tachuelas
        self.en_edicion: bool = False
        self.levantado: bool = False     # True mientras se arrastra
        self.elevacion: float = 0.0      # 0..1, animada

    # ------------------------------------------------------------ geometría
    def area_total(self) -> pygame.Rect:
        return self.rect

    def contiene(self, pos: Punto) -> bool:
        return self.rect.collidepoint(pos)

    # ----------------------------------------------------------- interacción
    def al_presionar(self, pos: Punto, doble: bool, mesa: "Mesa") -> AccionClic:
        return AccionClic.ARRASTRAR

    @property
    def captura_raton(self) -> bool:
        return False

    def al_mover_raton(self, pos: Punto) -> None:
        pass

    def al_soltar_raton(self) -> None:
        pass

    def al_tecla(self, event: pygame.event.Event) -> bool:
        return False

    def al_texto(self, texto: str) -> bool:
        return False

    def terminar_edicion(self) -> None:
        self.en_edicion = False

    # --------------------------------------------------------------- estado
    def actualizar(self, dt_ms: float) -> None:
        objetivo = 1.0 if self.levantado else 0.0
        self.elevacion += (objetivo - self.elevacion) * min(1.0, dt_ms / 90.0)
        if abs(objetivo - self.elevacion) < 0.01:
            self.elevacion = objetivo

    def etiqueta(self) -> str:
        return self.tipo.upper()

    def dibujar(self, surface: pygame.Surface, ctx: ContextoDibujo) -> None:  # pragma: no cover
        raise NotImplementedError

    def to_dict(self) -> Dict[str, Any]:  # pragma: no cover
        raise NotImplementedError
