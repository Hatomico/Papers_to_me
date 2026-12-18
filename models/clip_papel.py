"""Clip: agrupa los papeles que tiene debajo para moverlos juntos."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import pygame

from models.base import ContextoDibujo, Documento, nuevo_uid

CLIP_W, CLIP_H = 24, 56

_sprite: Optional[pygame.Surface] = None
_sombra: Optional[pygame.Surface] = None


def _arco(cx: float, cy: float, r: float, a0: float, a1: float, n: int = 28,
          signo_y: float = -1.0) -> List[Tuple[float, float]]:
    import math
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n),
             cy + signo_y * r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def _trazar(surf: pygame.Surface, pts: List[Tuple[float, float]], color: Tuple[int, int, int], ancho: int,
            desp: Tuple[float, float] = (0, 0)) -> None:
    p = [(x + desp[0], y + desp[1]) for x, y in pts]
    for a, b in zip(p, p[1:]):
        pygame.draw.line(surf, color, a, b, ancho)
    for q in p:
        pygame.draw.circle(surf, color, q, ancho / 2)


def _crear_sprites() -> None:
    """Clip clásico de alambre en 3 curvas (contorno negro, relleno gris y
    brillo blanco), inspirado en el icono pixelado de Windows. Se dibuja a
    4x y se reduce con suavizado."""
    global _sprite, _sombra
    import math
    S = 4
    pts: List[Tuple[float, float]] = [(16, 36), (16, 16)]
    pts += _arco(11, 16, 5, 0, math.pi)                       # curva interior superior
    pts += [(6, 46)]
    pts += [(14 - 8 * math.cos(math.pi * i / 28), 46 + 8 * math.sin(math.pi * i / 28))
            for i in range(29)]                               # curva inferior
    pts += [(22, 12)]
    pts += _arco(12, 12, 10, 0, math.pi)                      # curva exterior superior
    pts += [(2, 40)]
    pts = [(x * S, y * S) for x, y in pts]

    grande = pygame.Surface((24 * S, 56 * S), pygame.SRCALPHA)
    _trazar(grande, pts, (15, 15, 15), int(3.3 * S))
    _trazar(grande, pts, (165, 168, 172), int(1.6 * S))
    _trazar(grande, pts, (238, 240, 242), max(2, int(0.6 * S)), desp=(-0.45 * S, -0.45 * S))
    _sprite = pygame.transform.smoothscale(grande, (CLIP_W, CLIP_H))

    mask = pygame.mask.from_surface(_sprite, 40)
    _sombra = mask.to_surface(setcolor=(8, 10, 9, 110), unsetcolor=(0, 0, 0, 0))


@dataclass
class ClipPapel:
    x: float
    y: float
    uid: str = field(default_factory=nuevo_uid)
    docs: List[Documento] = field(default_factory=list, repr=False, compare=False)
    ancla: Optional[Documento] = field(default=None, repr=False, compare=False)
    rel_x: float = 0.0
    rel_y: float = 0.0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x) - CLIP_W // 2 - 2, int(self.y) - CLIP_H // 2 - 2, CLIP_W + 4, CLIP_H + 4)

    def actualizar_posicion(self) -> None:
        if self.ancla is not None:
            self.x = self.ancla.rect.x + self.rel_x
            self.y = self.ancla.rect.y + self.rel_y

    def dibujar(self, surface: pygame.Surface, ctx: ContextoDibujo) -> None:
        if _sprite is None:
            _crear_sprites()
        assert _sprite is not None and _sombra is not None
        x, y = int(self.x) - CLIP_W // 2, int(self.y) - CLIP_H // 2 - ctx.cam_y
        surface.blit(_sombra, (x + 3, y + 4))
        surface.blit(_sprite, (x, y))

    def to_dict(self) -> Dict[str, Any]:
        return {"uid": self.uid, "x": round(self.x), "y": round(self.y),
                "docs": [d.uid for d in self.docs],
                "ancla": self.ancla.uid if self.ancla else None,
                "rel_x": round(self.rel_x), "rel_y": round(self.rel_y)}
