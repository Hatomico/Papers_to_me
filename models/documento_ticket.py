"""Ficha de un archivo externo (.pdf, .xlsx, .docx...). Doble clic = abrir."""
from __future__ import annotations

import os
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

import pygame

from config import (COLOR_EXCEL, COLOR_GENERICO, COLOR_PDF, COLOR_POWERPOINT,
                    COLOR_WORD, TEXT_COLOR, Color)
from fonts import fuente
from models.base import AccionClic, ContextoDibujo, Documento, Punto
from ui.efectos import dibujar_sombra


def abrir_archivo(ruta: str) -> bool:
    """Abre ``ruta`` con el programa asociado del sistema."""
    if not ruta or not os.path.exists(ruta):
        return False
    try:
        if sys.platform == "win32":
            os.startfile(ruta)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", ruta])
        else:
            subprocess.Popen(["xdg-open", ruta])
        return True
    except Exception:
        return False


class DocumentoTicket(Documento):
    tipo = "Ticket"

    COLOR_MAP: Dict[str, Tuple[Color, str]] = {
        ".xlsx": (COLOR_EXCEL, "EXCEL"), ".xls": (COLOR_EXCEL, "EXCEL"),
        ".pptx": (COLOR_POWERPOINT, "POWERPOINT"), ".ppt": (COLOR_POWERPOINT, "POWERPOINT"),
        ".docx": (COLOR_WORD, "WORD"), ".doc": (COLOR_WORD, "WORD"),
        ".pdf": (COLOR_PDF, "DOCUMENTO PDF"),
    }

    def __init__(self, x: int, y: int, filepath: str, ext: str, uid: Optional[str] = None) -> None:
        super().__init__(x, y, 180, 100, uid)
        self.filepath = filepath
        self.ext = ext
        self.color_cabecera, self.tipo_str = self.COLOR_MAP.get(ext, (COLOR_GENERICO, "EXPEDIENTE"))
        self.nombre = os.path.splitext(os.path.basename(filepath))[0]
        self._lineas_nombre = self._partir_nombre(self.nombre)
        self.aviso_hasta = 0

    @staticmethod
    def _partir_nombre(nombre: str, ancho: int = 164, max_lineas: int = 3) -> List[str]:
        f = fuente(10)
        lineas: List[str] = []
        actual = ""
        for ch in nombre:
            if f.size(actual + ch)[0] > ancho:
                lineas.append(actual)
                actual = ch
                if len(lineas) == max_lineas:
                    break
            else:
                actual += ch
        if len(lineas) < max_lineas and actual:
            lineas.append(actual)
        if len(lineas) == max_lineas and "".join(lineas) != nombre:
            lineas[-1] = lineas[-1][:-2] + ".."
        return lineas

    def al_presionar(self, pos: Punto, doble: bool, mesa: Any) -> AccionClic:
        if doble:
            if not abrir_archivo(self.filepath):
                self.aviso_hasta = pygame.time.get_ticks() + 2000
            return AccionClic.CONSUMIDO
        return AccionClic.ARRASTRAR

    def etiqueta(self) -> str:
        return self.nombre

    def dibujar(self, surface: pygame.Surface, ctx: ContextoDibujo) -> None:
        r = self.rect.move(0, -ctx.cam_y)
        dibujar_sombra(surface, r, self.elevacion)
        pygame.draw.rect(surface, (230, 222, 200), r, border_radius=2)
        pygame.draw.rect(surface, self.color_cabecera, (r.x, r.y, r.w, 22),
                         border_top_left_radius=2, border_top_right_radius=2)
        pygame.draw.rect(surface, (100, 90, 80), r, width=2, border_radius=2)
        surface.blit(fuente(10, True).render(self.tipo_str, True, (240, 240, 240)), (r.x + 8, r.y + 5))
        f = fuente(10)
        for i, linea in enumerate(self._lineas_nombre):
            surface.blit(f.render(linea, True, TEXT_COLOR), (r.x + 8, r.y + 30 + i * 13))
        if ctx.ahora_ms < self.aviso_hasta:
            t = fuente(10, True).render("ARCHIVO NO ENCONTRADO", True, (170, 30, 30))
            surface.blit(t, t.get_rect(midbottom=(r.centerx, r.bottom - 10)))
        else:
            for i in range(r.x + 4, r.right - 4, 8):
                pygame.draw.circle(surface, (160, 150, 130), (i, r.bottom - 4), 2)

    def to_dict(self) -> Dict[str, Any]:
        return {"tipo": self.tipo, "uid": self.uid, "x": self.rect.x, "y": self.rect.y,
                "filepath": self.filepath, "ext": self.ext}

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "DocumentoTicket":
        return DocumentoTicket(int(d.get("x", 200)), int(d.get("y", 200)),
                               str(d.get("filepath", "")), str(d.get("ext", ".pdf")), d.get("uid"))
