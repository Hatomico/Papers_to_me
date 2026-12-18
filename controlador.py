"""Interpreta la entrada (ratón/teclado) y modifica la Mesa."""
from __future__ import annotations

import logging
import math
import os
import shutil
from dataclasses import dataclass, field
from typing import List, Literal, Optional, Tuple

import pygame

from config import (ALTO, ALTO_CABECERA, ANCHO, COPIAR_IMAGENES_A_LOCAL, DIR_IMAGENES,
                    EXT_IMAGENES, MUNDO_FONDO, MUNDO_TOPE, PASO_RUEDA, SCROLL_MAX,
                    UMBRAL_ARRASTRE_PX, UMBRAL_DOBLE_CLIC_MS, UMBRAL_DOBLE_CLIC_PX,
                    COLORES_NOTA)
from mesa import Mesa
from models.base import AccionClic, Documento, Punto, nuevo_uid
from models.carpeta_amarilla import CarpetaAmarilla
from models.clip_papel import ClipPapel
from models.documento_editable import DocumentoEditable
from models.documento_imagen import DocumentoImagen
from models.documento_ticket import DocumentoTicket
from models.tachuela import Tachuela
from ui.barra_superior import Accion, BarraSuperior

log = logging.getLogger("mesa.controlador")
TipoArrastre = Literal["doc", "tachuela", "clip", "redim"]


@dataclass
class Arrastre:
    tipo: TipoArrastre
    objetivo: object
    offset: Tuple[float, float]
    pos_inicial: Punto
    movio: bool = False
    grupo: List[Documento] = field(default_factory=list)


@dataclass
class UltimoClic:
    tiempo: int
    pos: Punto
    objetivo: str
    hubo_arrastre: bool = False


def _dist(a: Punto, b: Punto) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


class Controlador:
    def __init__(self, mesa: Mesa, barra: BarraSuperior) -> None:
        self.mesa = mesa
        self.barra = barra
        self.arrastre: Optional[Arrastre] = None
        self.ultimo_clic: Optional[UltimoClic] = None
        self.origen_hilo: Optional[Tachuela] = None
        self.captura: Optional[Documento] = None
        self.pos_raton: Punto = (0, 0)
        self.solicitar_guardado = lambda: None     # lo asigna App (Ctrl+S)
        self._texto_activo = False

    # ================================================================ helpers
    @property
    def arrastrando(self) -> bool:
        return self.arrastre is not None and self.arrastre.movio

    def _es_doble(self, pos_pant: Punto, objetivo: str) -> bool:
        """Doble clic = 2 pulsaciones rápidas, juntas, sobre lo mismo y sin
        que entre medio haya habido un arrastre."""
        ahora = pygame.time.get_ticks()
        u = self.ultimo_clic
        doble = (u is not None and u.objetivo == objetivo and not u.hubo_arrastre
                 and ahora - u.tiempo <= UMBRAL_DOBLE_CLIC_MS
                 and _dist(pos_pant, u.pos) <= UMBRAL_DOBLE_CLIC_PX)
        self.ultimo_clic = None if doble else UltimoClic(ahora, pos_pant, objetivo)
        return doble

    def _enfocar(self, doc: Optional[Documento]) -> None:
        if self.mesa.foco is not None and self.mesa.foco is not doc:
            self.mesa.foco.terminar_edicion()
        self.mesa.foco = doc

    def _sync_texto(self) -> None:
        f = self.mesa.foco
        activo = bool(f and f.en_edicion)
        if activo != self._texto_activo:
            self._texto_activo = activo
            (pygame.key.start_text_input if activo else pygame.key.stop_text_input)()

    def _sobre_papelera(self, pos_pant: Punto) -> bool:
        return self.barra.papelera.rect.collidepoint(pos_pant)

    # ================================================================ acciones
    def ejecutar_accion(self, accion: Accion) -> bool:
        """Acciones de la barra superior. Devuelve False si hay que salir."""
        if accion is None:
            return True
        m = self.mesa
        if isinstance(accion, tuple):
            tipo, idx = accion
            nota = m.crear_nota(COLORES_NOTA[idx][1], mini=(tipo == "chica"))
            self._enfocar(nota)
            m.traer_al_frente(nota)
        elif accion == "carpeta":
            m.traer_al_frente(m.crear_carpeta())
        elif accion == "calendario":
            m.traer_al_frente(m.crear_calendario())
        elif accion == "tachuela":
            m.crear_tachuela()
        elif accion == "clip":
            m.crear_clip()
        elif accion == "minimizar":
            pygame.display.iconify()
        elif accion == "cerrar":
            return False
        return True

    # ================================================================== ratón
    def al_presionar(self, pos_pant: Punto, shift: bool) -> None:
        m = self.mesa
        if m.gabinete.contiene(pos_pant):
            self._enfocar(None)
            _, carpeta = m.gabinete.al_presionar(pos_pant)
            if carpeta is not None:
                m.sacar_carpeta_de_gabinete(carpeta)
            self._sync_texto()
            return

        pos = m.pantalla_a_mundo(pos_pant)

        for c in reversed(m.clips):                      # clips: capa superior
            if c.get_rect().collidepoint(pos):
                self._enfocar(None)
                m.desprender_clip(c)
                m.clips.remove(c); m.clips.append(c)
                self.arrastre = Arrastre("clip", c, (c.x - pos[0], c.y - pos[1]), pos_pant)
                self._sync_texto()
                return

        for t in reversed(m.tachuelas):
            if t.get_rect().collidepoint(pos):
                self._enfocar(None)
                if shift:
                    self.origen_hilo = t
                else:
                    t.doc = None
                    m.recalcular_fijados()
                    m.tachuelas.remove(t); m.tachuelas.append(t)
                    self.arrastre = Arrastre("tachuela", t, (t.x - pos[0], t.y - pos[1]), pos_pant)
                self._sync_texto()
                return

        doc = m.documento_en(pos)
        if doc is None:
            self._enfocar(None)
            self.ultimo_clic = None
            self._sync_texto()
            return

        doble = self._es_doble(pos_pant, doc.uid)
        self._enfocar(doc)
        accion = doc.al_presionar(pos, doble, m)
        if doc in m.documentos:
            m.traer_al_frente(doc)

        if accion is AccionClic.ARRASTRAR:
            grupo = m.grupo_de(doc)
            if not m.grupo_bloqueado(grupo):
                self.arrastre = Arrastre("doc", doc, (doc.rect.x - pos[0], doc.rect.y - pos[1]),
                                         pos_pant, grupo=grupo)
        elif accion is AccionClic.REDIMENSIONAR:
            self.arrastre = Arrastre("redim", doc, (0, 0), pos_pant, movio=True)
        elif doc.captura_raton:
            self.captura = doc
        self._sync_texto()

    def al_mover(self, pos_pant: Punto) -> None:
        self.pos_raton = pos_pant
        u = self.ultimo_clic
        if u is not None and _dist(pos_pant, u.pos) > UMBRAL_ARRASTRE_PX:
            u.hubo_arrastre = True
        if self.captura is not None:
            self.captura.al_mover_raton(self.mesa.pantalla_a_mundo(pos_pant))
        self._aplicar_arrastre()

    def _aplicar_arrastre(self) -> None:
        a = self.arrastre
        if a is None:
            return
        pos_pant = self.pos_raton
        pos = self.mesa.pantalla_a_mundo(pos_pant)
        if not a.movio:
            if _dist(pos_pant, a.pos_inicial) < UMBRAL_ARRASTRE_PX:
                return                                   # micro-temblor de un clic: no es arrastre
            a.movio = True
            for d in a.grupo:
                d.levantado = True
        if a.tipo == "doc":
            doc = a.objetivo
            assert isinstance(doc, Documento)
            self.mesa.mover_grupo(doc, int(pos[0] + a.offset[0]), int(pos[1] + a.offset[1]), a.grupo)
        elif a.tipo in ("tachuela", "clip"):
            o = a.objetivo
            assert isinstance(o, (Tachuela, ClipPapel))
            o.x = max(0, min(ANCHO, pos[0] + a.offset[0]))
            o.y = max(MUNDO_TOPE, min(MUNDO_FONDO, pos[1] + a.offset[1]))
        elif a.tipo == "redim":
            doc = a.objetivo
            assert isinstance(doc, DocumentoImagen)
            doc.redimensionar(pos)

    def al_soltar(self, pos_pant: Punto) -> None:
        m = self.mesa
        pos = m.pantalla_a_mundo(pos_pant)
        self.pos_raton = pos_pant

        if self.origen_hilo is not None:
            for t in m.tachuelas:
                if t is not self.origen_hilo and t.get_rect().collidepoint(pos):
                    m.conectar(self.origen_hilo, t)
                    break
            self.origen_hilo = None

        if self.captura is not None:
            self.captura.al_soltar_raton()
            self.captura = None

        a, self.arrastre = self.arrastre, None
        m.gabinete.resaltado = False
        if a is None:
            return
        if a.movio and a.tipo != "redim":
            self.ultimo_clic = None                      # un arrastre nunca arma un doble clic

        if a.tipo == "clip":
            c = a.objetivo
            assert isinstance(c, ClipPapel)
            if a.movio and self._sobre_papelera(pos_pant):
                m.eliminar_clip(c)
            else:
                m.soltar_clip(c)
        elif a.tipo == "tachuela":
            t = a.objetivo
            assert isinstance(t, Tachuela)
            if a.movio and self._sobre_papelera(pos_pant):
                m.eliminar_tachuela(t)
            else:
                m.soltar_tachuela(t)
        elif a.tipo == "redim":
            doc = a.objetivo
            assert isinstance(doc, DocumentoImagen)
            doc.finalizar_redimension()
        elif a.tipo == "doc":
            doc = a.objetivo
            assert isinstance(doc, Documento)
            for d in a.grupo:
                d.levantado = False
            if not a.movio:
                return                                    # fue un clic, no un arrastre
            if self._sobre_papelera(pos_pant):
                m.eliminar_documento(doc)
            elif isinstance(doc, CarpetaAmarilla):
                if m.gabinete.puede_recibir() and m.gabinete.rect_gabinete().collidepoint(pos_pant):
                    m.guardar_carpeta_en_gabinete(doc)
            else:
                destino = m.carpeta_en(pos, excluir=doc)
                if destino is not None and destino not in a.grupo:
                    m.meter_en_carpeta(doc, destino)
            m.recalcular_fijados()

    def al_rueda(self, dy: int) -> None:
        m = self.mesa
        if m.gabinete.al_rueda(self.pos_raton, dy):
            return
        pos = m.pantalla_a_mundo(self.pos_raton)
        for d in reversed(m.documentos):
            if isinstance(d, CarpetaAmarilla) and d.contiene(pos):
                if d.lista_desbordada() and d.geometria().panel.collidepoint(pos):
                    d.desplazar_lista(-dy)
                    return
                break
        m.desplazar(-dy * PASO_RUEDA)

    # ================================================================ teclado
    def al_tecla(self, event: pygame.event.Event) -> None:
        ctrl = bool(event.mod & pygame.KMOD_CTRL) and not (event.mod & pygame.KMOD_ALT)
        if ctrl and event.key == pygame.K_s:
            self.solicitar_guardado()
            return
        foco = self.mesa.foco
        if foco is not None and foco.en_edicion:
            foco.al_tecla(event)
            self._sync_texto()
            return
        paso = (ALTO - ALTO_CABECERA) * 0.8
        if event.key == pygame.K_PAGEDOWN:
            self.mesa.desplazar(paso)
        elif event.key == pygame.K_PAGEUP:
            self.mesa.desplazar(-paso)
        elif event.key == pygame.K_HOME:
            self.mesa.desplazar(-SCROLL_MAX)
        elif event.key == pygame.K_END:
            self.mesa.desplazar(SCROLL_MAX)

    def al_texto(self, texto: str) -> None:
        foco = self.mesa.foco
        if foco is not None and foco.en_edicion:
            foco.al_texto(texto)

    # ========================================================= archivos soltados
    def al_soltar_archivo(self, ruta: str) -> None:
        if not os.path.isfile(ruta):
            return
        m = self.mesa
        px, py = m.pantalla_a_mundo(self.pos_raton)
        ext = os.path.splitext(ruta)[1].lower()
        try:
            if ext == ".txt":
                try:
                    with open(ruta, "r", encoding="utf-8-sig") as f:
                        contenido = f.read()
                except UnicodeDecodeError:
                    with open(ruta, "r", encoding="latin-1") as f:
                        contenido = f.read()
                titulo = os.path.splitext(os.path.basename(ruta))[0].upper()[:28]
                doc: Documento = DocumentoEditable.desde_texto(contenido, px, py, titulo, m.color_actual)
            elif ext in EXT_IMAGENES:
                doc = DocumentoImagen(px, py, self._copiar_imagen(ruta))
            else:
                doc = DocumentoTicket(px, py, ruta, ext)
        except Exception as e:
            log.warning("No se pudo cargar %s: %s", ruta, e)
            return
        doc.rect.x, doc.rect.y = m.limitar_posicion(doc, px, py)
        m.documentos.append(doc)

    @staticmethod
    def _copiar_imagen(ruta: str) -> str:
        if not COPIAR_IMAGENES_A_LOCAL:
            return ruta
        try:
            DIR_IMAGENES.mkdir(exist_ok=True)
            destino = DIR_IMAGENES / f"{nuevo_uid()}_{os.path.basename(ruta)}"
            shutil.copy2(ruta, destino)
            return str(destino)
        except OSError:
            return ruta

    # ============================================================== por frame
    def actualizar(self, dt_ms: float) -> None:
        m = self.mesa
        if self.arrastrando and self.arrastre and self.arrastre.tipo != "redim":
            y = self.pos_raton[1]                         # autodesplazamiento en los bordes
            if y > ALTO - 28:
                m.desplazar(0.9 * dt_ms)
            elif y < ALTO_CABECERA + 22:
                m.desplazar(-0.9 * dt_ms)
        m.actualizar(dt_ms)
        self._aplicar_arrastre()                          # el papel sigue al cursor al hacer scroll
        a = self.arrastre
        m.gabinete.resaltado = bool(
            a and a.movio and a.tipo == "doc" and isinstance(a.objetivo, CarpetaAmarilla)
            and m.gabinete.puede_recibir() and m.gabinete.rect_gabinete().collidepoint(self.pos_raton))
        self._sync_texto()
