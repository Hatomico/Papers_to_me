"""Incinerador: destruye lo que se suelta encima."""
from __future__ import annotations

import pygame

from fonts import fuente
from models.base import Punto


class Papelera:
    def __init__(self, x: int, y: int, ancho: int = 100, alto: int = 30) -> None:
        self.rect = pygame.Rect(x, y, ancho, alto)

    def dibujar(self, surface: pygame.Surface, pos_raton: Punto, arrastrando: bool) -> None:
        hover = self.rect.collidepoint(pos_raton)
        activa = hover and arrastrando
        base = (190, 45, 35) if activa else ((160, 40, 40) if hover else (110, 35, 35))
        pygame.draw.rect(surface, (15, 20, 18), self.rect.move(2, 3), border_radius=2)
        pygame.draw.rect(surface, base, self.rect, border_radius=2)
        # franjas de peligro en los extremos
        for lado in (self.rect.x + 2, self.rect.right - 12):
            for k in range(0, self.rect.h - 4, 6):
                pygame.draw.line(surface, (225, 190, 50), (lado, self.rect.y + 2 + k), (lado + 9, self.rect.y + 2 + k + 6), 2)
        pygame.draw.rect(surface, (180, 170, 150), self.rect, 1, border_radius=2)
        t = fuente(10, True).render("INCINERAR", True, (240, 235, 220))
        surface.blit(t, t.get_rect(center=self.rect.center))
