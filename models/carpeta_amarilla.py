"""Carpeta organizadora: muestra el título de lo que contiene."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import pygame

import clipboard
from config import COLOR_CARPETA, TEXT_COLOR
from fonts import fuente, recortar_texto
from models.base import AccionClic, ContextoDibujo, Documento, Punto
from ui.efectos import dibujar_sombra

TITULO_MAX = 18
BORDE = (140, 110, 50)
FILA_CERRADA = 15
FILA_ABIERTA = 18
MAX_FILAS_CERRADA = 8


@dataclass
class GeometriaCarpeta:
    pestana: pygame.Rect
    panel: pygame.Rect
    btn_sacar: pygame.Rect
    btn_todo: pygame.Rect
    filas: List[Tuple[int, pygame.Rect]]


class CarpetaAmarilla(Documento):
    tipo = "CarpetaAmarilla"

    def __init__(self, x: int, y: int, titulo: str = "EXPEDIENTE", uid: Optional[str] = None) -> None:
        super().__init__(x, y, 260, 190, uid)
        self.titulo = titulo or "EXPEDIENTE"
        self.elementos_internos: List[Documento] = []
        self.abierta = False
        self.seleccion: Optional[str] = None     # uid del elemento marcado
        self.scroll_lista = 0

    # ---------------------------------------------------------------- geometría
    def rect_pestana(self) -> pygame.Rect:
        return pygame.Rect(self.rect.x + 10, self.rect.y - 20, 130, 22)

    def area_total(self) -> pygame.Rect:
        return self.rect.union(self.rect_pestana())

    def contiene(self, pos: Punto) -> bool:
        return self.rect.collidepoint(pos) or self.rect_pestana().collidepoint(pos)

    def _filas_visibles(self) -> int:
        return max(1, self._panel_abierto().h // FILA_ABIERTA)

    def _panel_abierto(self) -> pygame.Rect:
        return pygame.Rect(self.rect.x + 10, self.rect.y + 36, self.rect.w - 20, self.rect.h - 78)

    def geometria(self) -> GeometriaCarpeta:
        panel = self._panel_abierto()
        self.scroll_lista = max(0, min(self.scroll_lista, max(0, len(self.elementos_internos) - self._filas_visibles())))
        filas: List[Tuple[int, pygame.Rect]] = []
        if self.abierta:
            for slot in range(self._filas_visibles()):
                idx = self.scroll_lista + slot
                if idx >= len(self.elementos_internos):
                    break
                filas.append((idx, pygame.Rect(panel.x + 3, panel.y + 3 + slot * FILA_ABIERTA, panel.w - 6, FILA_ABIERTA - 1)))
        return GeometriaCarpeta(
            self.rect_pestana(), panel,
            pygame.Rect(self.rect.x + 10, self.rect.bottom - 32, 100, 22),
            pygame.Rect(self.rect.right - 110, self.rect.bottom - 32, 100, 22),
            filas)

    def lista_desbordada(self) -> bool:
        return self.abierta and len(self.elementos_internos) > self._filas_visibles()

    def desplazar_lista(self, delta: int) -> None:
        self.scroll_lista = max(0, min(self.scroll_lista + delta,
                                       max(0, len(self.elementos_internos) - self._filas_visibles())))

    # -------------------------------------------------------------- interacción
    def al_presionar(self, pos: Punto, doble: bool, mesa: Any) -> AccionClic:
        g = self.geometria()
        if g.pestana.collidepoint(pos):
            if doble:
                self.en_edicion = True
                return AccionClic.CONSUMIDO
            return AccionClic.CONSUMIDO if self.en_edicion else AccionClic.ARRASTRAR

        if self.abierta:
            if g.btn_todo.collidepoint(pos):
                if self.elementos_internos:
                    mesa.sacar_de_carpeta(self, list(self.elementos_internos))
                return AccionClic.CONSUMIDO
            if g.btn_sacar.collidepoint(pos):
                item = next((e for e in self.elementos_internos if e.uid == self.seleccion), None)
                if item:
                    mesa.sacar_de_carpeta(self, [item])
                return AccionClic.CONSUMIDO
            for idx, rect in g.filas:
                if rect.collidepoint(pos):
                    item = self.elementos_internos[idx]
                    if doble:
                        mesa.sacar_de_carpeta(self, [item])
                    else:
                        self.seleccion = item.uid
                    return AccionClic.CONSUMIDO

        if self.rect.collidepoint(pos) and doble:
            self.abierta = not self.abierta
            self.seleccion = None
            self.scroll_lista = 0
            return AccionClic.CONSUMIDO
        return AccionClic.ARRASTRAR

    def al_tecla(self, event: pygame.event.Event) -> bool:
        if not self.en_edicion:
            return False
        ctrl = bool(event.mod & pygame.KMOD_CTRL) and not (event.mod & pygame.KMOD_ALT)
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
            self.en_edicion = False
        elif event.key == pygame.K_BACKSPACE:
            self.titulo = self.titulo[:-1]
        elif ctrl and event.key == pygame.K_v:
            texto, _ = clipboard.pegar()
            self.al_texto(texto.split("\n")[0])
        return True

    def al_texto(self, texto: str) -> bool:
        if not self.en_edicion:
            return False
        limpio = "".join(c for c in texto if c.isprintable())
        self.titulo += limpio[:max(0, TITULO_MAX - len(self.titulo))]
        return True

    def etiqueta(self) -> str:
        return self.titulo

    # -------------------------------------------------------------------- dibujo
    def dibujar(self, surface: pygame.Surface, ctx: ContextoDibujo) -> None:
        off = (0, -ctx.cam_y)
        r = self.rect.move(off)
        dibujar_sombra(surface, r.union(self.rect_pestana().move(off)), self.elevacion)
        g = self.geometria()
        pest = g.pestana.move(off)
        f_t, f_b = fuente(11, True), fuente(9, True)

        col_p = (80, 130, 180) if self.en_edicion else COLOR_CARPETA
        pygame.draw.rect(surface, col_p, pest, border_top_left_radius=4, border_top_right_radius=4)
        pygame.draw.rect(surface, BORDE, pest, 2, border_top_left_radius=4, border_top_right_radius=4)
        pygame.draw.rect(surface, COLOR_CARPETA, r, border_radius=3)
        pygame.draw.rect(surface, BORDE, r, 2, border_radius=3)
        txt = self.titulo + ("|" if self.en_edicion else "")
        surface.blit(f_t.render(txt, True, (255, 255, 255) if self.en_edicion else TEXT_COLOR),
                     (pest.x + 6, pest.y + 3), (0, 0, 118, 16))

        n = len(self.elementos_internos)
        if self.abierta:
            panel = g.panel.move(off)
            pygame.draw.rect(surface, (200, 160, 60), panel, border_radius=2)
            surface.blit(f_t.render(f"[ ABIERTA: {n} DOCS ]", True, (60, 50, 20)), (r.x + 15, r.y + 12))
            for idx, rect in g.filas:
                rr = rect.move(off)
                sel = self.elementos_internos[idx].uid == self.seleccion
                if sel:
                    pygame.draw.rect(surface, (70, 90, 120), rr, border_radius=2)
                txt = recortar_texto(f"{idx + 1:02d} {self.elementos_internos[idx].etiqueta()}", 10, rr.w - 8)
                surface.blit(fuente(10, sel).render(txt, True, (255, 255, 255) if sel else (50, 40, 15)),
                             (rr.x + 4, rr.y + 2))
            if n > self._filas_visibles():
                surface.blit(fuente(9).render(f"{self.scroll_lista + 1}-{self.scroll_lista + len(g.filas)}/{n}",
                                              True, (90, 70, 20)), (panel.right - 52, r.y + 14))
            for rect, texto, activo in ((g.btn_sacar, "SACAR", self.seleccion is not None),
                                        (g.btn_todo, "SACAR TODO", n > 0)):
                rr = rect.move(off)
                pygame.draw.rect(surface, (150, 50, 50) if activo else (120, 100, 90), rr, border_radius=2)
                pygame.draw.rect(surface, (80, 30, 30), rr, 1, border_radius=2)
                t = f_b.render(texto, True, (255, 255, 255) if activo else (190, 180, 170))
                surface.blit(t, t.get_rect(center=rr.center))
        else:
            surface.blit(f_t.render(f"CONTENIDO: {n} ARCHIVOS", True, (80, 65, 30)), (r.x + 15, r.y + 10))
            pygame.draw.line(surface, BORDE, (r.x + 12, r.y + 28), (r.right - 12, r.y + 28), 1)
            if n == 0:
                surface.blit(fuente(10).render("(VACIA)", True, (120, 95, 45)), (r.x + 15, r.y + 36))
            f_i = fuente(10)
            for i, elem in enumerate(self.elementos_internos[:MAX_FILAS_CERRADA]):
                txt = recortar_texto(f"- {elem.etiqueta()}", 10, r.w - 30)
                surface.blit(f_i.render(txt, True, (60, 48, 15)), (r.x + 15, r.y + 34 + i * FILA_CERRADA))
            if n > MAX_FILAS_CERRADA:
                surface.blit(f_i.render(f"+ {n - MAX_FILAS_CERRADA} MAS...", True, (120, 60, 30)),
                             (r.x + 15, r.y + 34 + MAX_FILAS_CERRADA * FILA_CERRADA))

    # ------------------------------------------------------------ serialización
    def to_dict(self) -> Dict[str, Any]:
        return {"tipo": self.tipo, "uid": self.uid, "x": self.rect.x, "y": self.rect.y,
                "titulo": self.titulo, "abierta": self.abierta,
                "elementos_internos": [e.to_dict() for e in self.elementos_internos]}

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "CarpetaAmarilla":
        from models.registro import dict_a_doc   # import perezoso: evita ciclo
        c = CarpetaAmarilla(int(d.get("x", 300)), int(d.get("y", 200)),
                            str(d.get("titulo", "EXPEDIENTE")), d.get("uid"))
        c.abierta = bool(d.get("abierta", False))
        for ed in d.get("elementos_internos", []):
            obj = dict_a_doc(ed)
            if obj:
                c.elementos_internos.append(obj)
        return c
