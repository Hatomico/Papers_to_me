"""Nota post-it editable (normal o chica) con formato carácter a carácter."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import pygame

import clipboard
from config import (COLOR_AMARILLO, HIGHLIGHT_COLOR, SELECTION_COLOR,
                    STRIKE_COLOR, TEXT_COLOR, Color)
from fonts import ancho_char, fuente, glifo
from models.base import AccionClic, ContextoDibujo, Documento, Punto
from models.layout_texto import LineaVisual, PosTexto, calcular_layout
from models.segmento_texto import SegmentoTexto
from ui.efectos import dibujar_sombra

MARGEN_X = 8
TITULO_MAX_CHARS = 28
TITULO_MAX_LINEAS = 3
LIMITE_PEGADO = 60_000
Parrafos = List[List[SegmentoTexto]]


def normalizar_texto(texto: str) -> str:
    texto = texto.replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ")
    return "".join(c for c in texto if c == "\n" or c.isprintable())


class DocumentoEditable(Documento):
    tipo = "Editable"

    def __init__(self, x: int, y: int, width: int = 280, height: int = 300,
                 titulo: str = "", color_fondo: Color = COLOR_AMARILLO,
                 es_mininota: bool = False, uid: Optional[str] = None) -> None:
        if es_mininota:
            width, height = 190, 160
        super().__init__(x, y, width, height, uid)
        self.es_mininota = es_mininota
        self.color_fondo: Color = color_fondo
        self.titulo_lineas: List[str] = [titulo] if titulo else [""]
        self.parrafos: Parrafos = [[]]
        self.pagina_actual = 0

        self.editando_titulo = False
        self.linea_titulo_idx = 0

        self.cursor: PosTexto = (0, 0)
        self.ancla: Optional[PosTexto] = None
        self.afin_fin = False          # el cursor se dibuja al final de la línea previa
        self.seleccionando = False
        self.formato_escritura: Dict[str, bool] = {"negrita": False, "resaltado": False, "tachado": False}
        self._t_input = 0

        self.tam = 11 if es_mininota else 12
        self.paso_y = 17 if es_mininota else 19

        self._lineas: List[LineaVisual] = []
        self._primera: List[int] = []
        self._layout_ok = False

    # ================================================================ geometría
    def _titulo_visible(self) -> bool:
        if self.es_mininota:
            return False
        return any(self.titulo_lineas) or (self.en_edicion and self.editando_titulo)

    def _y_inicio_cuerpo(self) -> int:
        """Única fuente de verdad para dibujar Y para hacer clic."""
        if self.es_mininota:
            return 12
        if self._titulo_visible():
            return 8 + 16 * len(self.titulo_lineas) + 8
        return 15

    def lineas_por_pagina(self) -> int:
        return max(1, (self.rect.h - self._y_inicio_cuerpo() - 26) // self.paso_y)

    def _ancho_texto(self) -> int:
        return self.rect.w - 2 * MARGEN_X - 6

    def _rects_nav(self) -> Tuple[pygame.Rect, pygame.Rect]:
        y = self.rect.bottom - 20
        return (pygame.Rect(self.rect.x + 8, y, 16, 15),
                pygame.Rect(self.rect.right - 24, y, 16, 15))

    # ================================================================== layout
    def _invalidar(self) -> None:
        self._layout_ok = False

    def lineas(self) -> List[LineaVisual]:
        if not self._layout_ok:
            self._lineas = calcular_layout(self.parrafos, self._ancho_texto(), self.tam)
            self._primera = []
            ultimo = -1
            for i, ln in enumerate(self._lineas):
                if ln.par != ultimo:
                    self._primera.append(i)
                    ultimo = ln.par
            self._layout_ok = True
        return self._lineas

    def num_paginas(self) -> int:
        return max(1, math.ceil(len(self.lineas()) / self.lineas_por_pagina()))

    def _linea_idx_de(self, pos: PosTexto, afin: bool = False) -> int:
        lineas = self.lineas()
        par = max(0, min(pos[0], len(self.parrafos) - 1))
        k = self._primera[par]
        while True:
            ln = lineas[k]
            if ln.ultima_del_par or pos[1] < ln.fin or (afin and pos[1] == ln.fin):
                return k
            k += 1

    def _x_en_linea(self, ln: LineaVisual, off: int) -> int:
        segs = self.parrafos[ln.par]
        return sum(ancho_char(s.char, self.tam, s.negrita) for s in segs[ln.ini:max(ln.ini, off)])

    def _off_en_x(self, ln: LineaVisual, x_rel: float) -> Tuple[int, bool]:
        """Offset más cercano a ``x_rel`` y si debe pegarse al final de línea."""
        segs = self.parrafos[ln.par]
        acum = 0.0
        for off in range(ln.ini, ln.fin):
            w = ancho_char(segs[off].char, self.tam, segs[off].negrita)
            if acum + w / 2 >= x_rel:
                return off, False
            acum += w
        return ln.fin, (not ln.ultima_del_par)

    def _seguir_cursor(self) -> None:
        self.pagina_actual = self._linea_idx_de(self.cursor, self.afin_fin) // self.lineas_por_pagina()

    def _normalizar_pagina(self) -> None:
        self.pagina_actual = max(0, min(self.pagina_actual, self.num_paginas() - 1))

    def _pos_desde_punto(self, pos: Punto) -> Tuple[PosTexto, bool]:
        lineas = self.lineas()
        lpp = self.lineas_por_pagina()
        rel = int((pos[1] - (self.rect.y + self._y_inicio_cuerpo())) // self.paso_y)
        rel = max(0, min(rel, lpp - 1))
        k = max(0, min(self.pagina_actual * lpp + rel, len(lineas) - 1))
        ln = lineas[k]
        off, afin = self._off_en_x(ln, pos[0] - (self.rect.x + MARGEN_X))
        return (ln.par, off), afin

    # ============================================================== selección
    def rango_seleccion(self) -> Optional[Tuple[PosTexto, PosTexto]]:
        if self.ancla is None or self.ancla == self.cursor:
            return None
        a, b = self.ancla, self.cursor
        return (a, b) if a <= b else (b, a)

    def seleccionar_todo(self) -> None:
        ultimo = len(self.parrafos) - 1
        self.ancla = (0, 0)
        self.cursor = (ultimo, len(self.parrafos[ultimo]))
        self.afin_fin = False

    def borrar_seleccion(self) -> bool:
        r = self.rango_seleccion()
        if not r:
            self.ancla = None
            return False
        (p1, o1), (p2, o2) = r
        if p1 == p2:
            del self.parrafos[p1][o1:o2]
        else:
            self.parrafos[p1] = self.parrafos[p1][:o1] + self.parrafos[p2][o2:]
            del self.parrafos[p1 + 1:p2 + 1]
        self.cursor, self.ancla, self.afin_fin = (p1, o1), None, False
        self._invalidar()
        return True

    def segmentos_seleccionados(self) -> Parrafos:
        r = self.rango_seleccion()
        if not r:
            return []
        (p1, o1), (p2, o2) = r
        if p1 == p2:
            return [[s.copia() for s in self.parrafos[p1][o1:o2]]]
        out: Parrafos = [[s.copia() for s in self.parrafos[p1][o1:]]]
        for p in range(p1 + 1, p2):
            out.append([s.copia() for s in self.parrafos[p]])
        out.append([s.copia() for s in self.parrafos[p2][:o2]])
        return out

    def texto_seleccionado(self) -> str:
        return "\n".join("".join(s.char for s in par) for par in self.segmentos_seleccionados())

    def aplicar_formato_seleccion(self, atributo: str) -> None:
        r = self.rango_seleccion()
        if not r:
            self.formato_escritura[atributo] = not self.formato_escritura[atributo]
            return
        (p1, o1), (p2, o2) = r
        objetivo: List[SegmentoTexto] = []
        for p in range(p1, p2 + 1):
            a = o1 if p == p1 else 0
            b = o2 if p == p2 else len(self.parrafos[p])
            objetivo.extend(self.parrafos[p][a:b])
        if not objetivo:
            return
        nuevo = not all(getattr(s, atributo) for s in objetivo)   # toggle coherente
        for s in objetivo:
            setattr(s, atributo, nuevo)

    # =================================================================== edición
    def _insertar_parrafos(self, nuevos: Parrafos) -> None:
        self.borrar_seleccion()
        par, off = self.cursor
        cola = self.parrafos[par][off:]
        del self.parrafos[par][off:]
        for k, segs in enumerate(nuevos):
            if k == 0:
                self.parrafos[par].extend(segs)
            else:
                par += 1
                self.parrafos.insert(par, segs)
        off_final = len(self.parrafos[par])
        self.parrafos[par].extend(cola)
        self.cursor, self.afin_fin = (par, off_final), False
        self._invalidar()

    def insertar_texto(self, texto: str, con_formato: Optional[Parrafos] = None) -> None:
        if con_formato:
            nuevos = [[s.copia() for s in p] for p in con_formato]
        else:
            f = self.formato_escritura
            nuevos = [[SegmentoTexto(ch, f["negrita"], f["resaltado"], f["tachado"]) for ch in linea]
                      for linea in normalizar_texto(texto).split("\n")]
        self._insertar_parrafos(nuevos)

    def borrar_caracter(self, atras: bool = True) -> None:
        if self.borrar_seleccion():
            return
        par, off = self.cursor
        if atras:
            if off > 0:
                del self.parrafos[par][off - 1]
                self.cursor = (par, off - 1)
            elif par > 0:
                previo = len(self.parrafos[par - 1])
                self.parrafos[par - 1].extend(self.parrafos[par])
                del self.parrafos[par]
                self.cursor = (par - 1, previo)
        else:
            if off < len(self.parrafos[par]):
                del self.parrafos[par][off]
            elif par < len(self.parrafos) - 1:
                self.parrafos[par].extend(self.parrafos[par + 1])
                del self.parrafos[par + 1]
        self.afin_fin = False
        self._invalidar()

    def copiar(self) -> None:
        texto = self.texto_seleccionado()
        if texto:
            clipboard.copiar(texto, self.segmentos_seleccionados())

    def cortar(self) -> None:
        self.copiar()
        self.borrar_seleccion()

    def pegar(self) -> None:
        texto, extra = clipboard.pegar()
        if not texto:
            return
        if self.editando_titulo:
            self._insertar_titulo(texto)
        else:
            self.insertar_texto(texto[:LIMITE_PEGADO], extra if extra else None)

    # --- movimiento del cursor
    def _mover(self, nuevo: PosTexto, extender: bool, afin: bool = False) -> None:
        if extender:
            if self.ancla is None:
                self.ancla = self.cursor
        else:
            self.ancla = None
        self.cursor, self.afin_fin = nuevo, afin

    def _mover_teclado(self, key: int, extender: bool) -> None:
        par, off = self.cursor
        r = self.rango_seleccion()
        if key == pygame.K_LEFT:
            if r and not extender:
                return self._mover(r[0], False)
            if off > 0:
                self._mover((par, off - 1), extender)
            elif par > 0:
                self._mover((par - 1, len(self.parrafos[par - 1])), extender)
        elif key == pygame.K_RIGHT:
            if r and not extender:
                return self._mover(r[1], False)
            if off < len(self.parrafos[par]):
                self._mover((par, off + 1), extender)
            elif par < len(self.parrafos) - 1:
                self._mover((par + 1, 0), extender)
        elif key in (pygame.K_UP, pygame.K_DOWN):
            lineas = self.lineas()
            k = self._linea_idx_de(self.cursor, self.afin_fin)
            x = self._x_en_linea(lineas[k], off)
            k2 = k + (-1 if key == pygame.K_UP else 1)
            if 0 <= k2 < len(lineas):
                nuevo_off, afin = self._off_en_x(lineas[k2], x)
                self._mover((lineas[k2].par, nuevo_off), extender, afin)
            else:
                ln = lineas[k]
                self._mover((ln.par, ln.ini if key == pygame.K_UP else ln.fin), extender)
        elif key in (pygame.K_HOME, pygame.K_END):
            lineas = self.lineas()
            ln = lineas[self._linea_idx_de(self.cursor, self.afin_fin)]
            if key == pygame.K_HOME:
                self._mover((ln.par, ln.ini), extender)
            else:
                self._mover((ln.par, ln.fin), extender, afin=not ln.ultima_del_par)

    def cambiar_pagina(self, delta: int) -> None:
        nueva = max(0, min(self.pagina_actual + delta, self.num_paginas() - 1))
        if nueva == self.pagina_actual:
            return
        self.pagina_actual = nueva
        if self.en_edicion and not self.editando_titulo:
            ln = self.lineas()[min(nueva * self.lineas_por_pagina(), len(self.lineas()) - 1)]
            self._mover((ln.par, ln.ini), False)

    # --- título
    def _normalizar_titulo(self) -> None:
        while len(self.titulo_lineas) > 1 and not self.titulo_lineas[-1]:
            self.titulo_lineas.pop()
        self.linea_titulo_idx = min(self.linea_titulo_idx, len(self.titulo_lineas) - 1)

    def _insertar_titulo(self, texto: str) -> None:
        linea = "".join(c for c in texto.replace("\r", "").split("\n")[0] if c.isprintable())
        i = self.linea_titulo_idx
        libre = TITULO_MAX_CHARS - len(self.titulo_lineas[i])
        if libre > 0:
            self.titulo_lineas[i] += linea[:libre]

    def _tecla_titulo(self, key: int) -> None:
        i = self.linea_titulo_idx
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if len(self.titulo_lineas) < TITULO_MAX_LINEAS:
                self.titulo_lineas.insert(i + 1, "")
                self.linea_titulo_idx += 1
            else:
                self._salir_de_titulo()
        elif key == pygame.K_BACKSPACE:
            if self.titulo_lineas[i]:
                self.titulo_lineas[i] = self.titulo_lineas[i][:-1]
            elif len(self.titulo_lineas) > 1:
                self.titulo_lineas.pop(i)
                self.linea_titulo_idx = max(0, i - 1)
        elif key == pygame.K_UP:
            self.linea_titulo_idx = max(0, i - 1)
        elif key == pygame.K_DOWN:
            self.linea_titulo_idx = min(len(self.titulo_lineas) - 1, i + 1)
        elif key == pygame.K_TAB:
            self._salir_de_titulo()

    def _salir_de_titulo(self) -> None:
        self.editando_titulo = False
        self._normalizar_titulo()
        self.cursor, self.ancla = (0, 0), None

    # ================================================================ interacción
    def iniciar_edicion(self, pos: Punto) -> None:
        self.en_edicion = True
        self._t_input = pygame.time.get_ticks()
        if not self.es_mininota and (pos[1] - self.rect.y) < 35:
            self.editando_titulo = True
            self.linea_titulo_idx = max(0, min((pos[1] - self.rect.y - 8) // 16, len(self.titulo_lineas) - 1))
        else:
            self.editando_titulo = False
            self.cursor, self.afin_fin = self._pos_desde_punto(pos)
            self.ancla = None

    def terminar_edicion(self) -> None:
        super().terminar_edicion()
        self.editando_titulo = False
        self.seleccionando = False
        self.ancla = None
        self._normalizar_titulo()

    @property
    def captura_raton(self) -> bool:
        return self.seleccionando

    def al_presionar(self, pos: Punto, doble: bool, mesa: Any) -> AccionClic:
        prev, nxt = self._rects_nav()
        if prev.collidepoint(pos):
            self.cambiar_pagina(-1)
            return AccionClic.CONSUMIDO
        if nxt.collidepoint(pos):
            self.cambiar_pagina(1)
            return AccionClic.CONSUMIDO

        if self.en_edicion:
            self._t_input = pygame.time.get_ticks()
            if self._titulo_visible() and (pos[1] - self.rect.y) < self._y_inicio_cuerpo() - 4:
                self.editando_titulo = True
                self.linea_titulo_idx = max(0, min((pos[1] - self.rect.y - 8) // 16, len(self.titulo_lineas) - 1))
                self.ancla = None
            else:
                if self.editando_titulo:
                    self._salir_de_titulo()
                self.cursor, self.afin_fin = self._pos_desde_punto(pos)
                self.ancla = self.cursor
                self.seleccionando = True
            return AccionClic.CONSUMIDO

        if doble:
            self.iniciar_edicion(pos)
            return AccionClic.CONSUMIDO
        return AccionClic.ARRASTRAR

    def al_mover_raton(self, pos: Punto) -> None:
        if self.seleccionando:
            self.cursor, self.afin_fin = self._pos_desde_punto(pos)

    def al_soltar_raton(self) -> None:
        self.seleccionando = False
        if self.ancla == self.cursor:
            self.ancla = None

    def al_texto(self, texto: str) -> bool:
        if not self.en_edicion:
            return False
        if self.editando_titulo:
            self._insertar_titulo(texto)
        else:
            self.insertar_texto(texto)
            self._seguir_cursor()
        self._t_input = pygame.time.get_ticks()
        return True

    def al_tecla(self, event: pygame.event.Event) -> bool:
        if not self.en_edicion:
            return False
        key, mod = event.key, event.mod
        ctrl = bool(mod & pygame.KMOD_CTRL) and not (mod & pygame.KMOD_ALT)   # AltGr != atajo
        shift = bool(mod & pygame.KMOD_SHIFT)
        self._t_input = pygame.time.get_ticks()

        if key == pygame.K_ESCAPE:
            self.terminar_edicion()
            return True

        if ctrl:
            if key == pygame.K_v:
                self.pegar()
            elif key == pygame.K_c and not self.editando_titulo:
                self.copiar()
            elif key == pygame.K_x and not self.editando_titulo:
                self.cortar()
            elif key == pygame.K_a and not self.editando_titulo:
                self.seleccionar_todo()
            elif not self.editando_titulo:
                atributo = {pygame.K_b: "negrita", pygame.K_h: "resaltado", pygame.K_t: "tachado"}.get(key)
                if atributo:
                    self.aplicar_formato_seleccion(atributo)
            if not self.editando_titulo:
                self._seguir_cursor()
            return True

        if self.editando_titulo:
            self._tecla_titulo(key)
            return True

        if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.insertar_texto("\n")
        elif key == pygame.K_BACKSPACE:
            self.borrar_caracter(True)
        elif key == pygame.K_DELETE:
            self.borrar_caracter(False)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN,
                     pygame.K_HOME, pygame.K_END):
            self._mover_teclado(key, shift)
        elif key == pygame.K_PAGEUP:
            self.cambiar_pagina(-1)
            return True
        elif key == pygame.K_PAGEDOWN:
            self.cambiar_pagina(1)
            return True
        else:
            return True
        self._seguir_cursor()
        return True

    # ================================================================= etiqueta
    def etiqueta(self) -> str:
        titulo = " ".join(t for t in self.titulo_lineas if t).strip()
        if titulo:
            return titulo
        for par in self.parrafos:
            texto = "".join(s.char for s in par).strip()
            if texto:
                return texto[:24]
        return "NOTA CHICA" if self.es_mininota else "(SIN TITULO)"

    # ================================================================== dibujo
    def _sel_en_linea(self, sel: Optional[Tuple[PosTexto, PosTexto]],
                      ln: LineaVisual) -> Optional[Tuple[int, int]]:
        if not sel:
            return None
        (p1, o1), (p2, o2) = sel
        if ln.par < p1 or ln.par > p2:
            return None
        a = max(o1 if ln.par == p1 else 0, ln.ini)
        b = min(o2 if ln.par == p2 else 10 ** 9, ln.fin)
        return (a, b) if a < b else None

    def dibujar(self, surface: pygame.Surface, ctx: ContextoDibujo) -> None:
        r = self.rect.move(0, -ctx.cam_y)
        dibujar_sombra(surface, r, self.elevacion)
        pygame.draw.rect(surface, self.color_fondo, r)
        borde = (80, 120, 150) if self.en_edicion else (140, 130, 110)
        pygame.draw.rect(surface, borde, r, 3 if self.en_edicion else 2)

        y_cuerpo = self._y_inicio_cuerpo()

        if self._titulo_visible():
            f_t = fuente(12, True)
            y_t = r.y + 8
            for idx, texto in enumerate(self.titulo_lineas):
                cur = "|" if (self.en_edicion and self.editando_titulo and idx == self.linea_titulo_idx) else ""
                surface.blit(f_t.render(texto + cur, True, (40, 80, 120) if self.editando_titulo else TEXT_COLOR),
                             (r.x + 10, y_t))
                y_t += 16
            pygame.draw.line(surface, (160, 150, 130), (r.x + 10, y_t + 2), (r.right - 10, y_t + 2), 2)

        for y_l in range(r.y + y_cuerpo + self.paso_y - 3, r.bottom - 25, self.paso_y):
            pygame.draw.line(surface, (215, 205, 180), (r.x + 8, y_l), (r.right - 8, y_l), 1)

        self._normalizar_pagina()
        lineas = self.lineas()
        lpp = self.lineas_por_pagina()
        ini_l = self.pagina_actual * lpp
        sel = self.rango_seleccion()
        k_cursor = self._linea_idx_de(self.cursor, self.afin_fin)
        parpadeo = ((ctx.ahora_ms - self._t_input) // 530) % 2 == 0

        for k in range(ini_l, min(len(lineas), ini_l + lpp)):
            ln = lineas[k]
            y = r.y + y_cuerpo + (k - ini_l) * self.paso_y
            segs = self.parrafos[ln.par]
            s_rango = self._sel_en_linea(sel, ln)
            x = r.x + MARGEN_X
            for off in range(ln.ini, ln.fin):
                seg = segs[off]
                w = ancho_char(seg.char, self.tam, seg.negrita)
                if seg.resaltado:
                    pygame.draw.rect(surface, HIGHLIGHT_COLOR, (x, y, w, self.paso_y - 2))
                if s_rango and s_rango[0] <= off < s_rango[1]:
                    pygame.draw.rect(surface, SELECTION_COLOR, (x, y, w, self.paso_y - 2))
                if seg.char != " ":
                    surface.blit(glifo(seg.char, self.tam, seg.negrita, TEXT_COLOR), (x, y))
                if seg.tachado:
                    yc = y + self.paso_y // 2 - 1
                    pygame.draw.line(surface, STRIKE_COLOR, (x, yc), (x + w, yc), 2)
                x += w
            if ln.guion:
                surface.blit(glifo("-", self.tam, False, TEXT_COLOR), (x, y))
            if self.en_edicion and not self.editando_titulo and k == k_cursor and parpadeo:
                cx = r.x + MARGEN_X + self._x_en_linea(ln, self.cursor[1])
                pygame.draw.line(surface, TEXT_COLOR, (cx, y), (cx, y + self.paso_y - 3), 2)

        f_ui = fuente(10, True)
        prev, nxt = self._rects_nav()
        prev, nxt = prev.move(0, -ctx.cam_y), nxt.move(0, -ctx.cam_y)
        for rb, simbolo in ((prev, "<"), (nxt, ">")):
            pygame.draw.rect(surface, (200, 190, 170), rb, border_radius=2)
            t = f_ui.render(simbolo, True, TEXT_COLOR)
            surface.blit(t, t.get_rect(center=rb.center))
        pag = f_ui.render(f"{self.pagina_actual + 1}/{self.num_paginas()}", True, (120, 110, 100))
        surface.blit(pag, pag.get_rect(midbottom=(r.centerx, r.bottom - 4)))

    # ============================================================= serialización
    def to_dict(self) -> Dict[str, Any]:
        parrafos: List[List[Dict[str, Any]]] = []
        for segs in self.parrafos:
            runs: List[Dict[str, Any]] = []
            for s in segs:
                if runs and (runs[-1]["_f"] == (s.negrita, s.resaltado, s.tachado)):
                    runs[-1]["texto"] += s.char
                else:
                    runs.append({"texto": s.char, "_f": (s.negrita, s.resaltado, s.tachado)})
            parrafos.append([{"texto": r["texto"],
                              **{k: True for k, v in zip(("negrita", "resaltado", "tachado"), r["_f"]) if v}}
                             for r in runs])
        return {
            "tipo": self.tipo, "uid": self.uid,
            "x": self.rect.x, "y": self.rect.y,
            "width": self.rect.w, "height": self.rect.h,
            "color_fondo": list(self.color_fondo),
            "es_mininota": self.es_mininota,
            "titulo_lineas": list(self.titulo_lineas),
            "parrafos": parrafos,
            "pagina_actual": self.pagina_actual,
        }

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "DocumentoEditable":
        color = tuple(d.get("color_fondo", COLOR_AMARILLO))
        nota = DocumentoEditable(
            x=int(d.get("x", 100)), y=int(d.get("y", 100)),
            width=int(d.get("width", 280)), height=int(d.get("height", 300)),
            color_fondo=(int(color[0]), int(color[1]), int(color[2])),
            es_mininota=bool(d.get("es_mininota", False)), uid=d.get("uid"),
        )
        titulo = d.get("titulo_lineas") or [""]
        nota.titulo_lineas = [str(t) for t in titulo][:TITULO_MAX_LINEAS] or [""]

        parrafos: Parrafos = []
        if "parrafos" in d:                                  # formato v2 (runs)
            for par in d["parrafos"]:
                segs: List[SegmentoTexto] = []
                for run in par:
                    for ch in str(run.get("texto", "")):
                        segs.append(SegmentoTexto(ch, bool(run.get("negrita")),
                                                  bool(run.get("resaltado")), bool(run.get("tachado"))))
                parrafos.append(segs)
        else:                                                # formato v1: páginas -> líneas -> chars
            for pag in d.get("paginas", []):
                for lin in pag:
                    parrafos.append([s for s in (SegmentoTexto.from_dict(x) for x in lin) if s])
        nota.parrafos = parrafos or [[]]
        nota.pagina_actual = int(d.get("pagina_actual", 0))
        return nota

    @classmethod
    def desde_texto(cls, texto: str, x: int, y: int, titulo: str = "",
                    color: Color = COLOR_AMARILLO) -> "DocumentoEditable":
        nota = cls(x, y, titulo=titulo, color_fondo=color)
        nota.insertar_texto(texto[:100_000])
        nota.cursor, nota.ancla, nota.pagina_actual = (0, 0), None, 0
        return nota
