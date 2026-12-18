"""Tachuela: fija un papel a la mesa y sirve de extremo para los hilos."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

import pygame

from models.base import ContextoDibujo, Documento, nuevo_uid


@dataclass
class Tachuela:
    x: float
    y: float
    uid: str = field(default_factory=nuevo_uid)
    radio: int = 7
    doc: Optional[Documento] = field(default=None, repr=False, compare=False)
    rel_x: float = 0.0
    rel_y: float = 0.0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x) - self.radio - 2, int(self.y) - self.radio - 2,
                           (self.radio + 2) * 2, (self.radio + 2) * 2)

    def actualizar_posicion(self) -> None:
        if self.doc is not None:
            self.x = self.doc.rect.x + self.rel_x
            self.y = self.doc.rect.y + self.rel_y

    def fijar_a(self, doc: Documento) -> None:
        self.doc = doc
        self.rel_x = self.x - doc.rect.x
        self.rel_y = self.y - doc.rect.y

    def dibujar(self, surface: pygame.Surface, ctx: ContextoDibujo) -> None:
        x, y = int(self.x), int(self.y) - ctx.cam_y
        r = self.radio
        pygame.draw.circle(surface, (10, 15, 10), (x + 3, y + 4), r)           # sombra
        pygame.draw.circle(surface, (120, 25, 25), (x, y), r)                   # cuerpo
        pygame.draw.circle(surface, (185, 45, 45), (x - 1, y - 1), r - 2)       # cúpula
        pygame.draw.circle(surface, (230, 220, 200), (x, y), r, 2)              # aro
        pygame.draw.circle(surface, (245, 190, 180), (x - 2, y - 3), 2)         # brillo

    def to_dict(self) -> Dict[str, Any]:
        return {"uid": self.uid, "x": round(self.x), "y": round(self.y),
                "doc": self.doc.uid if self.doc else None,
                "rel_x": round(self.rel_x), "rel_y": round(self.rel_y)}


@dataclass
class Hilo:
    """Hilo de conspiración entre dos tachuelas."""
    a: Tachuela
    b: Tachuela
