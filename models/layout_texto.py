"""Maquetación del texto de una nota: reflujo por palabras con guion.

El texto vive como una lista de párrafos (separados por Enter). Aquí se
calcula cómo se reparten en líneas visuales. El MISMO resultado se usa para
dibujar y para convertir un clic en posición de cursor, así que no puede
haber desfase entre ambos.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from fonts import ancho_char
from models.segmento_texto import SegmentoTexto

PosTexto = Tuple[int, int]  # (párrafo, offset dentro del párrafo)


@dataclass(frozen=True)
class LineaVisual:
    par: int
    ini: int
    fin: int
    guion: bool            # la línea termina partiendo una palabra: se dibuja '-'
    ultima_del_par: bool


def calcular_layout(parrafos: List[List[SegmentoTexto]], ancho_max: int, tam: int) -> List[LineaVisual]:
    lineas: List[LineaVisual] = []
    ancho_guion = ancho_char("-", tam, False)

    for p, segs in enumerate(parrafos):
        n = len(segs)
        if n == 0:
            lineas.append(LineaVisual(p, 0, 0, False, True))
            continue

        w = [ancho_char(s.char, tam, s.negrita) for s in segs]
        ini = 0
        x = 0
        hay_contenido = False
        i = 0
        while i < n:
            if segs[i].char == " ":          # los espacios nunca fuerzan salto
                x += w[i]
                i += 1
                continue

            j = i
            while j < n and segs[j].char != " ":
                j += 1
            aw = sum(w[i:j])

            if x + aw <= ancho_max or (not hay_contenido and aw <= ancho_max):
                x += aw
                hay_contenido = True
                i = j
                continue

            if hay_contenido:                # la palabra va entera a la línea siguiente
                lineas.append(LineaVisual(p, ini, i, False, False))
                ini, x, hay_contenido = i, 0, False
                continue

            # palabra más larga que una línea completa: se parte con guion
            k, acum = i, 0
            while k < j - 1 and acum + w[k] + ancho_guion <= ancho_max:
                acum += w[k]
                k += 1
            if k == i:
                k = i + 1
            lineas.append(LineaVisual(p, ini, k, True, False))
            ini, x, hay_contenido = k, 0, False
            i = k

        lineas.append(LineaVisual(p, ini, n, False, True))
    return lineas
