"""Cabecera de la garita: botones de creación, incinerador y estado."""
from __future__ import annotations

import random
from typing import Tuple, Union

import pygame

from config import (ALTO_CABECERA, ANCHO, COLORES_NOTA,
                    LATON, METAL_HEADER, WOOD_PANEL, WOOD_PANEL_CLARO)
from fonts import fuente
from models.base import Punto
from ui.botones import BotonDesplegable, BotonPanel
from ui.papelera import Papelera

Accion = Union[None, str, Tuple[str, int]]   # ("nota", idx_color) | "carpeta" | ...


class BarraSuperior:
    def __init__(self) -> None:
        y, h = 12, 30
        self.btn_nota = BotonDesplegable(10, y, 82, h, "NOTA", (110, 98, 62), COLORES_NOTA)
        self.btn_chica = BotonDesplegable(98, y, 82, h, "CHICA", (96, 88, 58), COLORES_NOTA)
        self.btn_carpeta = BotonPanel(186, y, 84, h, "CARPETA", (150, 120, 50))
        self.btn_calendario = BotonPanel(276, y, 100, h, "CALENDARIO", (70, 95, 110))
        self.btn_tachuela = BotonPanel(382, y, 88, h, "TACHUELA", (160, 50, 50))
        self.btn_clip = BotonPanel(476, y, 60, h, "CLIP", (100, 105, 110))
        # incinerador lejos de los botones de creación
        self.papelera = Papelera(ANCHO - 70 - 26 - 100, y, 100, h)
        self.btn_minimizar = BotonPanel(ANCHO - 70, y - 1, 28, 28, "_", (70, 70, 70))
        self.btn_cerrar = BotonPanel(ANCHO - 36, y - 1, 28, 28, "X", (160, 40, 40))
        self._creadores = [self.btn_carpeta, self.btn_calendario, self.btn_tachuela, self.btn_clip]
        self._desplegables = [self.btn_nota, self.btn_chica]
        rng = random.Random(7)
        self._vetas = [(rng.randint(0, ANCHO), rng.randint(3, ALTO_CABECERA - 6), rng.randint(40, 160)) for _ in range(34)]

    # ---------------------------------------------------------------- eventos
    def hay_menu_abierto(self) -> bool:
        return any(b.abierto for b in self._desplegables)

    def cerrar_menus(self) -> None:
        for b in self._desplegables:
            b.abierto = False

    def manejar_clic(self, pos: Punto) -> Tuple[bool, Accion]:
        """Devuelve (consumido, acción). La barra consume todo clic sobre ella
        y el clic que cierra un menú abierto."""
        for b in self._desplegables:
            if b.abierto:
                idx = b.opcion_en(pos)
                b.abierto = False
                if idx is not None:
                    return True, ("nota" if b is self.btn_nota else "chica", idx)
                return True, None            # el clic de cierre no actúa sobre la mesa

        if pos[1] >= ALTO_CABECERA:
            return False, None

        for b in self._desplegables:
            if b.fue_clic(pos):
                b.abierto = True
                return True, None
        for nombre, b in (("carpeta", self.btn_carpeta), ("calendario", self.btn_calendario),
                          ("tachuela", self.btn_tachuela), ("clip", self.btn_clip),
                          ("minimizar", self.btn_minimizar), ("cerrar", self.btn_cerrar)):
            if b.fue_clic(pos):
                return True, nombre
        return True, None

    # ----------------------------------------------------------------- dibujo
    def dibujar(self, surface: pygame.Surface, pos_raton: Punto, arrastrando: bool, estado_guardado: str,
                guardado_reciente: bool) -> None:
        # panel de madera con vetas
        pygame.draw.rect(surface, WOOD_PANEL, (0, 0, ANCHO, ALTO_CABECERA))
        for x, y, w in self._vetas:
            pygame.draw.line(surface, WOOD_PANEL_CLARO, (x, y), (x + w, y), 1)
        pygame.draw.line(surface, (66, 54, 44), (0, 0), (ANCHO, 0), 2)
        # tira metálica inferior con remaches y sombra proyectada
        pygame.draw.rect(surface, METAL_HEADER, (0, ALTO_CABECERA - 4, ANCHO, 4))
        pygame.draw.line(surface, (120, 130, 122), (0, ALTO_CABECERA - 4), (ANCHO, ALTO_CABECERA - 4), 1)
        for x in range(14, ANCHO, 64):
            pygame.draw.circle(surface, (30, 34, 31), (x + 1, ALTO_CABECERA - 1), 2)
            pygame.draw.circle(surface, (150, 158, 150), (x, ALTO_CABECERA - 2), 2)
        sombra = pygame.Surface((ANCHO, 7), pygame.SRCALPHA)
        for i in range(7):
            pygame.draw.line(sombra, (0, 0, 0, 90 - i * 13), (0, i), (ANCHO, i))
        surface.blit(sombra, (0, ALTO_CABECERA))

        for b in self._creadores + self._desplegables:
            b.dibujar(surface, pos_raton)

        # placa de latón central con indicador de autoguardado
        placa = pygame.Rect(560, 8, 300, 38)
        pygame.draw.rect(surface, (20, 16, 12), placa.move(2, 3), border_radius=3)
        pygame.draw.rect(surface, (120, 100, 55), placa, border_radius=3)
        pygame.draw.rect(surface, LATON, placa.inflate(-4, -4), 1, border_radius=2)
        t1 = fuente(10, True).render("MINISTERIO DE ADMISION", True, (45, 34, 14))
        surface.blit(t1, t1.get_rect(center=(placa.centerx, placa.y + 12)))
        lamp = (90, 200, 90) if guardado_reciente else (190, 150, 50)
        pygame.draw.circle(surface, (30, 25, 15), (placa.x + 14, placa.y + 27), 4)
        pygame.draw.circle(surface, lamp, (placa.x + 14, placa.y + 27), 3)
        t2 = fuente(9, True).render(estado_guardado, True, (60, 46, 20))
        surface.blit(t2, (placa.x + 24, placa.y + 22))

        self.papelera.dibujar(surface, pos_raton, arrastrando)
        self.btn_minimizar.dibujar(surface, pos_raton)
        self.btn_cerrar.dibujar(surface, pos_raton)
        # separador entre incinerador y controles de ventana
        pygame.draw.line(surface, (20, 16, 12), (ANCHO - 82, 10), (ANCHO - 82, 46), 2)
        pygame.draw.line(surface, (80, 66, 52), (ANCHO - 81, 10), (ANCHO - 81, 46), 1)

        for b in self._desplegables:
            b.dibujar_menu(surface, pos_raton)
