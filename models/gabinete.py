"""Gabinete archivador desplegable fijo al borde inferior de la pantalla."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import pygame

from config import ALTO, COLOR_CARPETA, TEXT_COLOR
from fonts import fuente, recortar_texto
from models.base import ContextoDibujo, Punto
from models.carpeta_amarilla import CarpetaAmarilla

MAX_CARPETAS = 60
FILA_H = 24


class GabineteArchivos:
    """Vive en coordenadas de *pantalla* (no se desplaza con la mesa)."""

    def __init__(self, x: int) -> None:
        self.x = x
        self.ancho = 260
        self.alto_desplegado = 440
        self.desplegado = False
        self.carpetas_guardadas: List[CarpetaAmarilla] = []
        self.scroll_filas = 0
        self.resaltado = False      # se ilumina cuando se arrastra una carpeta encima

    # ---------------------------------------------------------------- geometría
    def rect_gabinete(self) -> pygame.Rect:
        return pygame.Rect(self.x, ALTO - self.alto_desplegado, self.ancho, self.alto_desplegado)

    def rect_asa(self) -> pygame.Rect:
        if self.desplegado:
            return pygame.Rect(self.x + 70, ALTO - self.alto_desplegado - 14, 120, 18)
        return pygame.Rect(self.x + 70, ALTO - 22, 120, 20)

    def rect_interior(self) -> pygame.Rect:
        g = self.rect_gabinete()
        return pygame.Rect(g.x + 12, g.y + 40, g.w - 24, g.h - 40 - 16)

    def _filas_visibles(self) -> int:
        return max(1, (self.rect_interior().h - 12) // FILA_H)

    def _rects_filas(self) -> List[Tuple[int, pygame.Rect]]:
        inter = self.rect_interior()
        self.scroll_filas = max(0, min(self.scroll_filas, max(0, len(self.carpetas_guardadas) - self._filas_visibles())))
        out: List[Tuple[int, pygame.Rect]] = []
        for slot in range(self._filas_visibles()):
            idx = self.scroll_filas + slot
            if idx >= len(self.carpetas_guardadas):
                break
            out.append((idx, pygame.Rect(inter.x + 8, inter.y + 8 + slot * FILA_H, inter.w - 16, FILA_H - 4)))
        return out

    def contiene(self, pos: Punto) -> bool:
        return self.rect_asa().collidepoint(pos) or (self.desplegado and self.rect_gabinete().collidepoint(pos))

    def puede_recibir(self) -> bool:
        return self.desplegado and len(self.carpetas_guardadas) < MAX_CARPETAS

    # -------------------------------------------------------------- interacción
    def al_presionar(self, pos: Punto) -> Tuple[bool, Optional[CarpetaAmarilla]]:
        """Devuelve (consumido, carpeta_que_se_saca)."""
        if self.rect_asa().collidepoint(pos):
            self.desplegado = not self.desplegado
            return True, None
        if self.desplegado and self.rect_gabinete().collidepoint(pos):
            for idx, rect in self._rects_filas():
                if rect.collidepoint(pos):
                    return True, self.carpetas_guardadas.pop(idx)
            return True, None
        return False, None

    def al_rueda(self, pos: Punto, dy: int) -> bool:
        if self.desplegado and self.rect_gabinete().collidepoint(pos):
            self.scroll_filas = max(0, self.scroll_filas - dy)
            return True
        return False

    # -------------------------------------------------------------------- dibujo
    def dibujar(self, surface: pygame.Surface, ctx: ContextoDibujo) -> None:
        f_t = fuente(10, True)
        if self.desplegado:
            g = self.rect_gabinete()
            pygame.draw.rect(surface, (15, 20, 18), g.move(-4, -4))
            pygame.draw.rect(surface, (55, 50, 48), g)
            borde = (190, 160, 70) if self.resaltado else (85, 80, 75)
            pygame.draw.rect(surface, borde, g, 3)

            top = pygame.Rect(g.x + 6, g.y + 6, g.w - 12, 26)
            pygame.draw.rect(surface, (75, 70, 68), top)
            pygame.draw.rect(surface, (40, 38, 36), top, 1)
            surface.blit(f_t.render("DOCUMENTOS DECOMISADOS", True, (170, 165, 160)), (top.x + 8, top.y + 8))
            for rx in (top.x + 4, top.right - 5):
                pygame.draw.circle(surface, (120, 115, 108), (rx, top.centery), 2)

            inter = self.rect_interior()
            pygame.draw.rect(surface, (38, 34, 32), inter)
            pygame.draw.rect(surface, (70, 65, 60), inter, 2)

            if not self.carpetas_guardadas:
                t = f_t.render("(CAJON VACIO)", True, (90, 84, 78))
                surface.blit(t, t.get_rect(center=inter.center))
            for idx, rect in self._rects_filas():
                carp = self.carpetas_guardadas[idx]
                pygame.draw.rect(surface, COLOR_CARPETA, rect, border_radius=2)
                pygame.draw.rect(surface, (140, 110, 50), rect, 1, border_radius=2)
                txt = recortar_texto(f"{carp.titulo} ({len(carp.elementos_internos)})", 10, rect.w - 12, True)
                surface.blit(f_t.render(txt, True, TEXT_COLOR), (rect.x + 6, rect.y + 5))
            n = len(self.carpetas_guardadas)
            if n > self._filas_visibles():
                t = fuente(9).render(f"{self.scroll_filas + 1}-{self.scroll_filas + len(self._rects_filas())}/{n}",
                                     True, (150, 145, 138))
                surface.blit(t, (inter.right - t.get_width() - 6, inter.bottom + 1))

        a = self.rect_asa()
        pygame.draw.rect(surface, (15, 20, 18), a.move(2, 2))
        pygame.draw.rect(surface, (130, 125, 115), a, border_radius=2)
        pygame.draw.rect(surface, (190, 185, 175), a, 2, border_radius=2)
        pygame.draw.line(surface, (90, 85, 80), (a.centerx, a.y + 2), (a.centerx, a.bottom - 3), 2)

    # ------------------------------------------------------------ serialización
    def to_dict(self) -> Dict[str, Any]:
        return {"desplegado": self.desplegado,
                "carpetas_guardadas": [c.to_dict() for c in self.carpetas_guardadas]}

    def from_dict(self, d: Any) -> None:
        if not isinstance(d, dict):
            return
        self.desplegado = bool(d.get("desplegado", False))
        self.carpetas_guardadas.clear()
        for cd in d.get("carpetas_guardadas", []):
            try:
                self.carpetas_guardadas.append(CarpetaAmarilla.from_dict(cd))
            except Exception:
                continue
