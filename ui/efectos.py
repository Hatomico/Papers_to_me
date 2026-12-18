"""Efectos visuales compartidos: sombras suaves con elevación dinámica."""
from __future__ import annotations

from typing import Dict, Tuple

import pygame

from config import SOMBRA_BASE

_NIVELES = 6
_cache: Dict[Tuple[int, int, int], pygame.Surface] = {}


def _crear_sombra(w: int, h: int, nivel: int) -> pygame.Surface:
    blur = 2 + nivel * 2
    alpha_max = 120 - nivel * 9
    surf = pygame.Surface((w + blur * 2, h + blur * 2), pygame.SRCALPHA)
    for i in range(blur + 1):
        a = int(alpha_max * (i + 1) / (blur + 1))
        r = pygame.Rect(i, i, w + 2 * (blur - i), h + 2 * (blur - i))
        pygame.draw.rect(surf, (*SOMBRA_BASE, a), r, border_radius=3 + (blur - i))
    return surf


def dibujar_sombra(surface: pygame.Surface, rect: pygame.Rect, elevacion: float = 0.0) -> None:
    """``elevacion`` 0..1: 0 = papel sobre la mesa, 1 = papel levantado."""
    nivel = int(round(max(0.0, min(1.0, elevacion)) * _NIVELES))
    clave = (rect.w, rect.h, nivel)
    spr = _cache.get(clave)
    if spr is None:
        if len(_cache) > 300:
            _cache.clear()
        spr = _crear_sombra(rect.w, rect.h, nivel)
        _cache[clave] = spr
    blur = 2 + nivel * 2
    surface.blit(spr, (rect.x + 4 + nivel * 2 - blur, rect.y + 5 + nivel * 3 - blur))
