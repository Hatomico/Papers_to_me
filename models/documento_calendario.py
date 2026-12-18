"""Calendario mensual con sellos circulares y tachas."""
from __future__ import annotations

import calendar
from datetime import datetime
from typing import Any, Dict, Iterator, List, Optional, Tuple

import pygame

from config import CIRCLES_MAP, HIGHLIGHT_COLOR, TEXT_COLOR
from fonts import fuente
from models.base import AccionClic, ContextoDibujo, Documento, Punto
from ui.efectos import dibujar_sombra

MESES_ESP: List[str] = ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO",
                        "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"]
Fecha = Tuple[int, int, int]


class DocumentoCalendario(Documento):
    tipo = "Calendario"

    def __init__(self, x: int, y: int, uid: Optional[str] = None) -> None:
        super().__init__(x, y, 220, 230, uid)
        ahora = datetime.now()
        self.anio: int = ahora.year
        self.mes: int = ahora.month
        self.marcas: Dict[Fecha, int] = {}

    # ---------------------------------------------------------------- geometría
    def _rects_nav(self) -> Tuple[pygame.Rect, pygame.Rect]:
        return (pygame.Rect(self.rect.x + 6, self.rect.y + 5, 20, 18),
                pygame.Rect(self.rect.right - 26, self.rect.y + 5, 20, 18))

    def _celdas(self) -> Iterator[Tuple[int, int, int]]:
        """(día, x, y) en coordenadas de mundo."""
        for r, semana in enumerate(calendar.monthcalendar(self.anio, self.mes)):
            for c, dia in enumerate(semana):
                if dia:
                    yield dia, self.rect.x + 12 + c * 29, self.rect.y + 60 + r * 26

    def _cambiar_mes(self, delta: int) -> None:
        self.mes += delta
        if self.mes < 1:
            self.mes, self.anio = 12, self.anio - 1
        elif self.mes > 12:
            self.mes, self.anio = 1, self.anio + 1

    # -------------------------------------------------------------- interacción
    def al_presionar(self, pos: Punto, doble: bool, mesa: Any) -> AccionClic:
        prev, nxt = self._rects_nav()
        if prev.collidepoint(pos):
            self._cambiar_mes(-1)
            return AccionClic.CONSUMIDO
        if nxt.collidepoint(pos):
            self._cambiar_mes(1)
            return AccionClic.CONSUMIDO
        for dia, x, y in self._celdas():
            if pygame.Rect(x - 4, y - 3, 24, 20).collidepoint(pos):
                clave = (self.anio, self.mes, dia)
                if clave not in self.marcas:
                    self.marcas[clave] = 0
                else:
                    self.marcas[clave] += 1
                    if self.marcas[clave] >= len(CIRCLES_MAP):
                        del self.marcas[clave]
                return AccionClic.CONSUMIDO
        return AccionClic.ARRASTRAR

    def etiqueta(self) -> str:
        return f"CALENDARIO {MESES_ESP[self.mes - 1][:3]} {self.anio}"

    # -------------------------------------------------------------------- dibujo
    def dibujar(self, surface: pygame.Surface, ctx: ContextoDibujo) -> None:
        r = self.rect.move(0, -ctx.cam_y)
        dibujar_sombra(surface, r, self.elevacion)
        pygame.draw.rect(surface, (235, 228, 205), r)
        pygame.draw.rect(surface, (140, 130, 110), r, 2)
        pygame.draw.rect(surface, (70, 80, 75), (r.x, r.y, r.w, 28))

        f_h, f_d, f_n, f_x = fuente(11, True), fuente(10, True), fuente(10), fuente(14, True)
        for rb, simbolo in zip(self._rects_nav(), ("<", ">")):
            rb = rb.move(0, -ctx.cam_y)
            pygame.draw.rect(surface, (120, 130, 125), rb, border_radius=2)
            t = f_h.render(simbolo, True, (255, 255, 255))
            surface.blit(t, t.get_rect(center=rb.center))

        t = f_h.render(f"{MESES_ESP[self.mes - 1]} {self.anio}", True, (240, 240, 240))
        surface.blit(t, t.get_rect(center=(r.centerx, r.y + 14)))

        for i, d in enumerate(["LU", "MA", "MI", "JU", "VI", "SA", "DO"]):
            surface.blit(f_d.render(d, True, (100, 90, 80)), (r.x + 12 + i * 29, r.y + 36))
        pygame.draw.line(surface, (180, 170, 150), (r.x + 10, r.y + 52), (r.right - 10, r.y + 52), 1)

        hoy = datetime.now()
        for dia, wx, wy in self._celdas():
            x, y = wx, wy - ctx.cam_y
            if (dia, self.mes, self.anio) == (hoy.day, hoy.month, hoy.year):
                pygame.draw.rect(surface, HIGHLIGHT_COLOR, (x - 3, y - 2, 22, 16))
            surface.blit(f_n.render(f"{dia:2d}", True, TEXT_COLOR), (x, y))
            idx = self.marcas.get((self.anio, self.mes, dia))
            if idx is not None:
                val = CIRCLES_MAP[idx]
                if val == "X":
                    surface.blit(f_x.render("X", True, (180, 40, 40)), (x, y - 2))
                else:
                    pygame.draw.circle(surface, val, (x + 7, y + 6), 11, 2)  # type: ignore[arg-type]

    # ------------------------------------------------------------ serialización
    def to_dict(self) -> Dict[str, Any]:
        return {"tipo": self.tipo, "uid": self.uid, "x": self.rect.x, "y": self.rect.y,
                "anio": self.anio, "mes": self.mes,
                "marcas": {f"{a}-{m}-{d}": v for (a, m, d), v in self.marcas.items()}}

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "DocumentoCalendario":
        cal = DocumentoCalendario(int(d.get("x", 400)), int(d.get("y", 100)), d.get("uid"))
        cal.anio = int(d.get("anio", cal.anio))
        cal.mes = max(1, min(12, int(d.get("mes", cal.mes))))
        for k, v in (d.get("marcas") or {}).items():
            try:
                a, m, dia = (int(p) for p in k.split("-"))
                if 0 <= int(v) < len(CIRCLES_MAP):
                    cal.marcas[(a, m, dia)] = int(v)
            except (ValueError, TypeError):
                continue
        return cal
