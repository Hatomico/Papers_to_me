"""Imagen sobre la mesa, redimensionable arrastrando cualquier esquina."""
from __future__ import annotations

import os
from typing import Any, Dict, Optional, Tuple

import pygame

from models.base import AccionClic, ContextoDibujo, Documento, Punto
from ui.efectos import dibujar_sombra

PADDING = 8                      # marco de papel alrededor de la foto
MAX_NOTA = (280, 300)            # tamaño máximo inicial (igual que una nota)
ANCHO_MIN = 40
ANCHO_MAX = 1600
LADO_MAX_ORIGINAL = 2400
ASA = 14                         # lado de la zona de agarre de cada esquina
ESQUINAS = ("tl", "tr", "bl", "br")


class DocumentoImagen(Documento):
    tipo = "Imagen"

    def __init__(self, x: int, y: int, ruta: str = "",
                 superficie: Optional[pygame.Surface] = None,
                 ancho_img: Optional[int] = None, uid: Optional[str] = None) -> None:
        self.filepath = ruta
        orig = superficie if superficie is not None else pygame.image.load(ruta)
        orig = orig.convert_alpha()
        if max(orig.get_size()) > LADO_MAX_ORIGINAL:
            k = LADO_MAX_ORIGINAL / max(orig.get_size())
            orig = pygame.transform.smoothscale(orig, (int(orig.get_width() * k), int(orig.get_height() * k)))
        self.original = orig
        ow, oh = orig.get_size()
        self.aspecto = ow / float(oh)

        # versión liviana para escalar en vivo mientras se arrastra una esquina
        k = min(1.0, 700 / max(ow, oh))
        self._rapida = orig if k >= 1.0 else pygame.transform.smoothscale(orig, (max(1, int(ow * k)), max(1, int(oh * k))))

        if ancho_img is None:
            lim_w, lim_h = MAX_NOTA[0] - 2 * PADDING, MAX_NOTA[1] - 2 * PADDING
            ancho_img = int(lim_w if ow >= oh else min(lim_w, lim_h * self.aspecto))
        ancho_img = max(ANCHO_MIN, min(ANCHO_MAX, ancho_img))
        alto_img = max(1, round(ancho_img / self.aspecto))
        super().__init__(x, y, ancho_img + 2 * PADDING, alto_img + 2 * PADDING, uid)

        self.escalada = pygame.transform.smoothscale(orig, (ancho_img, alto_img))
        self.redimensionando = False
        self.seleccionada = False
        self._esquina = ""
        self._ancla: Tuple[int, int] = (0, 0)

    # ----------------------------------------------------------- redimensionado
    def rect_asa(self, esquina: str) -> pygame.Rect:
        r = self.rect
        x = r.x if "l" in esquina else r.right - ASA
        y = r.y if esquina[0] == "t" else r.bottom - ASA
        return pygame.Rect(x, y, ASA, ASA)

    def esquina_en(self, pos: Punto) -> str:
        for e in ESQUINAS:
            if self.rect_asa(e).collidepoint(pos):
                return e
        return ""

    def al_presionar(self, pos: Punto, doble: bool, mesa: Any) -> AccionClic:
        self.seleccionada = True
        if not self.esta_fijada:
            e = self.esquina_en(pos)
            if e:
                self._esquina = e
                r = self.rect
                self._ancla = (r.right if "l" in e else r.x, r.bottom if e[0] == "t" else r.y)
                self.redimensionando = True
                return AccionClic.REDIMENSIONAR
        return AccionClic.ARRASTRAR

    def redimensionar(self, pos: Punto) -> None:
        ax, ay = self._ancla
        dx, dy = abs(pos[0] - ax), abs(pos[1] - ay)
        ancho = max(dx - 2 * PADDING, (dy - 2 * PADDING) * self.aspecto)
        ancho = int(max(ANCHO_MIN, min(ANCHO_MAX, ancho)))
        alto = max(1, round(ancho / self.aspecto))
        tw, th = ancho + 2 * PADDING, alto + 2 * PADDING
        x = ax - tw if "l" in self._esquina else ax
        y = ay - th if self._esquina[0] == "t" else ay
        self.rect = pygame.Rect(x, y, tw, th)
        self.escalada = pygame.transform.scale(self._rapida, (ancho, alto))

    def finalizar_redimension(self) -> None:
        self.redimensionando = False
        iw, ih = self.rect.w - 2 * PADDING, self.rect.h - 2 * PADDING
        self.escalada = pygame.transform.smoothscale(self.original, (iw, ih))

    def terminar_edicion(self) -> None:
        super().terminar_edicion()
        self.seleccionada = False

    def etiqueta(self) -> str:
        return os.path.splitext(os.path.basename(self.filepath))[0] or "IMAGEN"

    # -------------------------------------------------------------------- dibujo
    def dibujar(self, surface: pygame.Surface, ctx: ContextoDibujo) -> None:
        r = self.rect.move(0, -ctx.cam_y)
        dibujar_sombra(surface, r, self.elevacion)
        pygame.draw.rect(surface, (225, 220, 205), r)
        pygame.draw.rect(surface, (140, 130, 110), r, 2)
        surface.blit(self.escalada, (r.x + PADDING, r.y + PADDING))

        if (r.collidepoint(ctx.pos_raton) or self.redimensionando or self.seleccionada) and not self.esta_fijada:
            for e in ESQUINAS:
                a = self.rect_asa(e).move(0, -ctx.cam_y)
                activa = a.collidepoint(ctx.pos_raton) or (self.redimensionando and e == self._esquina)
                pygame.draw.rect(surface, (240, 215, 80) if activa else (60, 68, 62), a)
                pygame.draw.rect(surface, (230, 222, 200), a, 2)

    # ------------------------------------------------------------ serialización
    def to_dict(self) -> Dict[str, Any]:
        return {"tipo": self.tipo, "uid": self.uid, "x": self.rect.x, "y": self.rect.y,
                "w": self.rect.w, "h": self.rect.h, "filepath": self.filepath}

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> Optional["DocumentoImagen"]:
        ruta = str(d.get("filepath", ""))
        if not ruta or not os.path.exists(ruta):
            return None
        ancho = int(d["w"]) - 2 * PADDING if "w" in d else None
        try:
            return DocumentoImagen(int(d.get("x", 200)), int(d.get("y", 200)), ruta,
                                   ancho_img=ancho, uid=d.get("uid"))
        except pygame.error:
            return None
