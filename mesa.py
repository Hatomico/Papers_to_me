"""Estado de la mesa de trabajo: documentos, tachuelas, clips, hilos, capas."""
from __future__ import annotations

import random
from typing import List, Optional, Set, Tuple


from config import (ALTO, ANCHO, COLOR_AMARILLO, MUNDO_FONDO,
                    MUNDO_TOPE, SCROLL_MAX, Color)
from models.base import Documento, Punto
from models.carpeta_amarilla import CarpetaAmarilla
from models.clip_papel import ClipPapel
from models.documento_calendario import DocumentoCalendario
from models.documento_editable import DocumentoEditable
from models.gabinete import GabineteArchivos
from models.tachuela import Hilo, Tachuela


class Mesa:
    def __init__(self) -> None:
        self.documentos: List[Documento] = []        # el último es el que está más arriba
        self.tachuelas: List[Tachuela] = []
        self.clips: List[ClipPapel] = []
        self.hilos: List[Hilo] = []
        self.gabinete = GabineteArchivos(ANCHO - 280)
        self.color_actual: Color = COLOR_AMARILLO
        self.foco: Optional[Documento] = None

        self.scroll_y: float = 0.0
        self.scroll_objetivo: float = 0.0

    # ================================================================= cámara
    @property
    def cam_y(self) -> int:
        return int(round(self.scroll_y))

    def pantalla_a_mundo(self, pos: Punto) -> Punto:
        return (pos[0], pos[1] + self.cam_y)

    def desplazar(self, dy: float) -> None:
        self.scroll_objetivo = max(0.0, min(float(SCROLL_MAX), self.scroll_objetivo + dy))

    def actualizar(self, dt_ms: float) -> None:
        self.scroll_y += (self.scroll_objetivo - self.scroll_y) * min(1.0, dt_ms / 70.0)
        if abs(self.scroll_objetivo - self.scroll_y) < 0.4:
            self.scroll_y = self.scroll_objetivo
        for d in self.documentos:
            d.actualizar(dt_ms)
        for t in self.tachuelas:
            t.actualizar_posicion()
        for c in self.clips:
            c.actualizar_posicion()

    # ============================================================== consultas
    def documento_en(self, pos: Punto, excluir: Optional[Documento] = None) -> Optional[Documento]:
        for d in reversed(self.documentos):
            if d is not excluir and d.contiene(pos):
                return d
        return None

    def carpeta_en(self, pos: Punto, excluir: Optional[Documento] = None) -> Optional[CarpetaAmarilla]:
        for d in reversed(self.documentos):
            if isinstance(d, CarpetaAmarilla) and d is not excluir and d.contiene(pos):
                return d
        return None

    def por_uid(self, uid: Optional[str]) -> Optional[Documento]:
        if uid is None:
            return None
        return next((d for d in self.documentos if d.uid == uid), None)

    # ============================================================ fijado (pins)
    def recalcular_fijados(self) -> None:
        for d in self.documentos:
            d.esta_fijada = False
        for t in self.tachuelas:
            if t.doc is not None:
                t.doc.esta_fijada = True

    # ================================================================= grupos
    def grupo_de(self, doc: Documento) -> List[Documento]:
        """Documentos conectados a ``doc`` por clips (cierre transitivo),
        ordenados de abajo hacia arriba."""
        vistos: Set[str] = {doc.uid}
        pendientes = [doc]
        while pendientes:
            actual = pendientes.pop()
            for c in self.clips:
                if actual in c.docs:
                    for otro in c.docs:
                        if otro.uid not in vistos:
                            vistos.add(otro.uid)
                            pendientes.append(otro)
        return [d for d in self.documentos if d.uid in vistos]

    def grupo_bloqueado(self, grupo: List[Documento]) -> bool:
        return any(d.esta_fijada for d in grupo)

    def traer_al_frente(self, doc: Documento) -> None:
        """Sube ``doc`` y todo su grupo conservando el orden relativo, con el
        documento tocado arriba del todo. Tachuelas y clips se dibujan encima
        de los papeles, así que ninguna dependencia se rompe."""
        if doc not in self.documentos:
            return
        resto = [d for d in self.grupo_de(doc) if d is not doc]
        for d in resto + [doc]:
            self.documentos.remove(d)
            self.documentos.append(d)

    # ================================================================== clips
    def soltar_clip(self, clip: ClipPapel) -> None:
        """Engancha el clip a todos los papeles que haya bajo él."""
        clip.docs.clear()
        clip.ancla = None
        pos = (int(clip.x), int(clip.y))
        bajo = [d for d in self.documentos if d.area_total().collidepoint(pos)]
        if not bajo:
            return
        clip.docs = bajo
        self._reanclar(clip, bajo[-1], snap_borde=True)

    def _reanclar(self, clip: ClipPapel, ancla: Documento, snap_borde: bool = False) -> None:
        clip.ancla = ancla
        r = ancla.rect
        clip.rel_x = max(14, min(clip.x - r.x, r.w - 14))
        clip.rel_y = 10 if snap_borde else clip.y - r.y
        clip.actualizar_posicion()

    def desprender_clip(self, clip: ClipPapel) -> None:
        clip.docs.clear()
        clip.ancla = None

    def _quitar_de_clips(self, doc: Documento) -> None:
        for c in self.clips:
            if doc in c.docs:
                c.docs.remove(doc)
                if c.ancla is doc:
                    c.ancla = None
                    if c.docs:
                        self._reanclar(c, c.docs[-1])

    # ============================================================ dependencias
    def quitar_dependencias(self, doc: Documento) -> None:
        for t in self.tachuelas:
            if t.doc is doc:
                t.doc = None
        self._quitar_de_clips(doc)
        self.recalcular_fijados()

    def eliminar_documento(self, doc: Documento) -> None:
        self.quitar_dependencias(doc)
        if doc in self.documentos:
            self.documentos.remove(doc)
        if self.foco is doc:
            self.foco = None

    def eliminar_tachuela(self, t: Tachuela) -> None:
        self.hilos = [h for h in self.hilos if h.a is not t and h.b is not t]
        if t in self.tachuelas:
            self.tachuelas.remove(t)
        self.recalcular_fijados()

    def eliminar_clip(self, c: ClipPapel) -> None:
        if c in self.clips:
            self.clips.remove(c)

    def soltar_tachuela(self, t: Tachuela) -> None:
        t.doc = None
        d = self.documento_en((int(t.x), int(t.y)))
        if d is not None:
            t.fijar_a(d)
        self.recalcular_fijados()

    def conectar(self, a: Tachuela, b: Tachuela) -> None:
        if a is b or any({id(h.a), id(h.b)} == {id(a), id(b)} for h in self.hilos):
            return
        self.hilos.append(Hilo(a, b))

    # =============================================================== movimiento
    def limitar_posicion(self, doc: Documento, x: int, y: int) -> Tuple[int, int]:
        w = doc.rect.w
        x = max(-w + 60, min(x, ANCHO - 60))
        y = max(MUNDO_TOPE - 8, min(y, MUNDO_FONDO - 40))
        return x, y

    def mover_grupo(self, doc: Documento, nueva_x: int, nueva_y: int, grupo: List[Documento]) -> None:
        x, y = self.limitar_posicion(doc, nueva_x, nueva_y)
        dx, dy = x - doc.rect.x, y - doc.rect.y
        if dx == 0 and dy == 0:
            return
        for d in grupo:
            d.rect.x += dx
            d.rect.y += dy

    # ================================================================ creación
    def _spawn(self, bx: int, by: int, jitter: int = 20) -> Punto:
        return (bx + random.randint(-jitter, jitter), by + self.cam_y + random.randint(-jitter, jitter))

    def crear_nota(self, color: Color, mini: bool = False) -> DocumentoEditable:
        self.color_actual = color
        x, y = self._spawn(250, 150)
        nota = DocumentoEditable(x, y, titulo="", color_fondo=color, es_mininota=mini)
        self.documentos.append(nota)
        return nota

    def crear_carpeta(self) -> CarpetaAmarilla:
        x, y = self._spawn(300, 200)
        c = CarpetaAmarilla(x, y)
        self.documentos.append(c)
        return c

    def crear_calendario(self) -> DocumentoCalendario:
        x, y = self._spawn(540, 120, 10)
        c = DocumentoCalendario(x, y)
        self.documentos.append(c)
        return c

    def crear_tachuela(self) -> Tachuela:
        x, y = self._spawn(500, 90, 25)
        t = Tachuela(x, y)
        self.tachuelas.append(t)
        return t

    def crear_clip(self) -> ClipPapel:
        x, y = self._spawn(520, 100, 25)
        c = ClipPapel(x, y)
        self.clips.append(c)
        return c

    # ============================================================== carpetas
    def sacar_de_carpeta(self, carpeta: CarpetaAmarilla, items: List[Documento]) -> None:
        for i, item in enumerate(items):
            if item in carpeta.elementos_internos:
                carpeta.elementos_internos.remove(item)
            item.rect.x = carpeta.rect.x + 20 + i * 15
            item.rect.y = min(carpeta.rect.bottom + 15 + i * 15, MUNDO_FONDO - item.rect.h - 10)
            item.esta_fijada = False
            item.levantado = False
            self.documentos.append(item)
        if carpeta.seleccion and all(e.uid != carpeta.seleccion for e in carpeta.elementos_internos):
            carpeta.seleccion = None
        carpeta.desplazar_lista(0)
        if items:
            self.traer_al_frente(items[-1])

    def meter_en_carpeta(self, doc: Documento, carpeta: CarpetaAmarilla) -> None:
        self.quitar_dependencias(doc)
        if doc in self.documentos:
            self.documentos.remove(doc)
        doc.terminar_edicion()
        doc.levantado = False
        carpeta.elementos_internos.append(doc)
        if self.foco is doc:
            self.foco = None

    def guardar_carpeta_en_gabinete(self, carpeta: CarpetaAmarilla) -> None:
        self.quitar_dependencias(carpeta)
        if carpeta in self.documentos:
            self.documentos.remove(carpeta)
        carpeta.levantado = False
        carpeta.terminar_edicion()
        self.gabinete.carpetas_guardadas.append(carpeta)
        if self.foco is carpeta:
            self.foco = None

    def sacar_carpeta_de_gabinete(self, carpeta: CarpetaAmarilla) -> None:
        carpeta.rect.x = self.gabinete.x - 280
        carpeta.rect.y = ALTO - 220 + self.cam_y
        self.documentos.append(carpeta)
        self.traer_al_frente(carpeta)
