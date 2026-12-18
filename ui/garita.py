"""Renderizado de la mesa (garita): fondo, papeles, hilos, accesorios y bordes."""
from __future__ import annotations

from typing import Optional

import pygame

from config import (ALTO, ALTO_CABECERA, ANCHO, BG_DESK, DOT_COLOR, MUNDO_FONDO,
                    SCROLL_MAX)
from fonts import fuente
from mesa import Mesa
from models.base import ContextoDibujo, Punto
from models.tachuela import Tachuela

TILE = 16


def dibujar_hilo(surface: pygame.Surface, p1: Punto, p2: Punto, cam_y: int,
                 color=(180, 35, 35), n: int = 20) -> None:
    """Hilo con caída (curva de Bézier cuadrática), en coordenadas de mundo."""
    x1, y1 = p1[0], p1[1] - cam_y
    x2, y2 = p2[0], p2[1] - cam_y
    dist = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    cx, cy = (x1 + x2) / 2, max(y1, y2) + max(15, dist * 0.15)
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append(((1 - t) ** 2 * x1 + 2 * (1 - t) * t * cx + t ** 2 * x2,
                    (1 - t) ** 2 * y1 + 2 * (1 - t) * t * cy + t ** 2 * y2))
    pygame.draw.lines(surface, (15, 20, 18), False, [(x + 2, y + 3) for x, y in pts], 2)
    pygame.draw.lines(surface, color, False, pts, 2)


class Garita:
    def __init__(self) -> None:
        self._fondo = self._crear_fondo()
        self._vineta = self._crear_vineta()

    # ----------------------------------------------------------- recursos
    @staticmethod
    def _crear_fondo() -> pygame.Surface:
        tile = pygame.Surface((TILE, TILE))
        tile.fill(BG_DESK)
        pygame.draw.rect(tile, DOT_COLOR, (TILE - 2, TILE - 2, 2, 2))
        fondo = pygame.Surface((ANCHO, ALTO + TILE))
        for x in range(0, ANCHO, TILE):
            for y in range(0, ALTO + TILE, TILE):
                fondo.blit(tile, (x, y))
        return fondo

    @staticmethod
    def _crear_vineta() -> pygame.Surface:
        """Sombra interior en los bordes: da profundidad de borde de escritorio."""
        v = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        for i in range(46):
            a = int(120 * (1 - i / 46) ** 2)
            pygame.draw.line(v, (0, 0, 0, a), (i, 0), (i, ALTO))
            pygame.draw.line(v, (0, 0, 0, a), (ANCHO - 1 - i, 0), (ANCHO - 1 - i, ALTO))
            pygame.draw.line(v, (0, 0, 0, a), (0, ALTO - 1 - i), (ANCHO, ALTO - 1 - i))
        return v

    # -------------------------------------------------------------- dibujo
    def dibujar(self, surface: pygame.Surface, mesa: Mesa, ctx: ContextoDibujo,
                hilo_en_curso: Optional[Tachuela] = None) -> None:
        cam = ctx.cam_y
        surface.blit(self._fondo, (0, -(cam % TILE)))

        # rótulo y borde inferior de la mesa
        y_rot = ALTO - 30 - cam
        if -20 < y_rot < ALTO:
            surface.blit(fuente(14, True).render("ARRASTRE AQUI LOS DOCUMENTOS", True, (50, 42, 42)), (20, y_rot))
        y_borde = MUNDO_FONDO - cam
        if y_borde < ALTO + 10:
            pygame.draw.rect(surface, (42, 32, 25), (0, y_borde - 10, ANCHO, 30))
            pygame.draw.line(surface, (90, 72, 52), (0, y_borde - 10), (ANCHO, y_borde - 10), 3)
            t = fuente(11, True).render("- BORDE DE LA MESA -", True, (80, 64, 46))
            surface.blit(t, t.get_rect(center=(ANCHO // 2, y_borde - 26)))

        vista = pygame.Rect(-300, cam - 300, ANCHO + 600, ALTO + 600)
        for d in mesa.documentos:
            if d.area_total().colliderect(vista):
                d.dibujar(surface, ctx)

        for h in mesa.hilos:
            dibujar_hilo(surface, (h.a.x, h.a.y), (h.b.x, h.b.y), cam)
        if hilo_en_curso is not None:
            dibujar_hilo(surface, (hilo_en_curso.x, hilo_en_curso.y),
                         (ctx.pos_raton[0], ctx.pos_raton[1] + cam), cam)

        for c in mesa.clips:
            c.dibujar(surface, ctx)
        for t in mesa.tachuelas:
            t.dibujar(surface, ctx)

        mesa.gabinete.dibujar(surface, ctx)
        surface.blit(self._vineta, (0, 0))
        self._barra_scroll(surface, cam)

    @staticmethod
    def _barra_scroll(surface: pygame.Surface, cam: int) -> None:
        if SCROLL_MAX <= 0:
            return
        alto_pista = ALTO - ALTO_CABECERA - 12
        alto_pulgar = max(30, int(alto_pista * (ALTO - ALTO_CABECERA) / (MUNDO_FONDO - ALTO_CABECERA)))
        y = ALTO_CABECERA + 6 + int((alto_pista - alto_pulgar) * cam / SCROLL_MAX)
        pygame.draw.rect(surface, (22, 19, 19), (ANCHO - 9, ALTO_CABECERA + 6, 5, alto_pista), border_radius=2)
        pygame.draw.rect(surface, (110, 100, 86), (ANCHO - 9, y, 5, alto_pulgar), border_radius=2)
