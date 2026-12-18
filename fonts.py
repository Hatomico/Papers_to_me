"""Caché de fuentes, anchos y glifos (evita crear SysFont por instancia)."""
from __future__ import annotations

from typing import Dict, Tuple

import pygame

from config import Color

_NOMBRES_MONO = (
    "consolas,lucidaconsole,couriernew,dejavusansmono,"
    "liberationmono,freemono,monospace"
)

_fuentes: Dict[Tuple[int, bool], pygame.font.Font] = {}
_anchos: Dict[Tuple[str, int, bool], int] = {}
_glifos: Dict[Tuple[str, int, bool, Color], pygame.Surface] = {}


def fuente(tam: int, negrita: bool = False) -> pygame.font.Font:
    clave = (tam, negrita)
    f = _fuentes.get(clave)
    if f is None:
        f = pygame.font.SysFont(_NOMBRES_MONO, tam, bold=negrita)
        _fuentes[clave] = f
    return f


def ancho_char(ch: str, tam: int, negrita: bool = False) -> int:
    clave = (ch, tam, negrita)
    w = _anchos.get(clave)
    if w is None:
        w = fuente(tam, negrita).size(ch)[0]
        _anchos[clave] = w
    return w


def glifo(ch: str, tam: int, negrita: bool, color: Color) -> pygame.Surface:
    clave = (ch, tam, negrita, color)
    s = _glifos.get(clave)
    if s is None:
        if len(_glifos) > 4000:
            _glifos.clear()
        s = fuente(tam, negrita).render(ch, True, color)
        _glifos[clave] = s
    return s


def recortar_texto(texto: str, tam: int, ancho_max: int, negrita: bool = False) -> str:
    """Recorta con '..' para que quepa en ``ancho_max`` píxeles."""
    f = fuente(tam, negrita)
    if f.size(texto)[0] <= ancho_max:
        return texto
    while texto and f.size(texto + "..")[0] > ancho_max:
        texto = texto[:-1]
    return texto + ".."
