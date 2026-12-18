"""Botones de la barra superior, incluido el desplegable de colores."""
from __future__ import annotations

from typing import List, Optional, Tuple

import pygame

from config import Color
from fonts import fuente
from models.base import Punto

TINTA = (240, 235, 220)


def aclarar(c: Color, n: int = 25) -> Color:
    return (min(255, c[0] + n), min(255, c[1] + n), min(255, c[2] + n))


class BotonPanel:
    def __init__(self, x: int, y: int, ancho: int, alto: int, texto: str,
                 color: Color = (60, 80, 70), color_texto: Color = TINTA) -> None:
        self.rect = pygame.Rect(x, y, ancho, alto)
        self.texto = texto
        self.color = color
        self.color_texto = color_texto

    def _base(self, surface: pygame.Surface, pos_raton: Punto, activo: bool = False) -> None:
        hover = self.rect.collidepoint(pos_raton)
        col = aclarar(self.color, 25 if hover else (15 if activo else 0))
        pygame.draw.rect(surface, (15, 20, 18), self.rect.move(2, 3), border_radius=2)
        pygame.draw.rect(surface, col, self.rect, border_radius=2)
        pygame.draw.line(surface, aclarar(col, 35), (self.rect.x + 2, self.rect.y + 1), (self.rect.right - 3, self.rect.y + 1))
        pygame.draw.rect(surface, (180, 170, 140), self.rect, 1, border_radius=2)

    def dibujar(self, surface: pygame.Surface, pos_raton: Punto) -> None:
        self._base(surface, pos_raton)
        t = fuente(10, True).render(self.texto, True, self.color_texto)
        surface.blit(t, t.get_rect(center=self.rect.center))

    def fue_clic(self, pos: Punto) -> bool:
        return self.rect.collidepoint(pos)


class BotonDesplegable(BotonPanel):
    """Un solo botón ("NOTA") que al pulsarlo ofrece elegir un color."""

    def __init__(self, x: int, y: int, ancho: int, alto: int, texto: str, color: Color,
                 opciones: List[Tuple[str, Color]]) -> None:
        super().__init__(x, y, ancho, alto, texto, color)
        self.opciones = opciones
        self.abierto = False

    def rects_opciones(self) -> List[pygame.Rect]:
        w = max(self.rect.w, 112)
        return [pygame.Rect(self.rect.x, self.rect.bottom + 4 + i * 28, w, 26) for i in range(len(self.opciones))]

    def area_menu(self) -> pygame.Rect:
        rs = self.rects_opciones()
        return rs[0].unionall(rs[1:]).inflate(8, 8) if rs else self.rect

    def opcion_en(self, pos: Punto) -> Optional[int]:
        for i, r in enumerate(self.rects_opciones()):
            if r.collidepoint(pos):
                return i
        return None

    def dibujar(self, surface: pygame.Surface, pos_raton: Punto) -> None:
        self._base(surface, pos_raton, self.abierto)
        t = fuente(10, True).render(self.texto, True, self.color_texto)
        surface.blit(t, t.get_rect(center=(self.rect.centerx - 6, self.rect.centery)))
        cx, cy = self.rect.right - 11, self.rect.centery
        puntos = [(cx - 4, cy + 2), (cx + 4, cy + 2), (cx, cy - 3)] if self.abierto else [(cx - 4, cy - 2), (cx + 4, cy - 2), (cx, cy + 3)]
        pygame.draw.polygon(surface, self.color_texto, puntos)

    def dibujar_menu(self, surface: pygame.Surface, pos_raton: Punto) -> None:
        if not self.abierto:
            return
        marco = self.area_menu()
        pygame.draw.rect(surface, (10, 12, 11), marco.move(3, 4), border_radius=3)
        pygame.draw.rect(surface, (44, 36, 30), marco, border_radius=3)
        pygame.draw.rect(surface, (150, 125, 70), marco, 2, border_radius=3)
        f = fuente(10, True)
        for (nombre, color), r in zip(self.opciones, self.rects_opciones()):
            hover = r.collidepoint(pos_raton)
            pygame.draw.rect(surface, (72, 60, 48) if hover else (56, 46, 38), r, border_radius=2)
            sw = pygame.Rect(r.x + 5, r.y + 5, 26, 16)
            pygame.draw.rect(surface, color, sw)
            pygame.draw.rect(surface, (120, 110, 90), sw, 1)
            surface.blit(f.render(nombre, True, TINTA), (r.x + 40, r.y + 7))
