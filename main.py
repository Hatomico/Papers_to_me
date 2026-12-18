"""Mesa de Inspección Burocrática (estilo Papers, Please). Ejecutar: python main.py"""
from __future__ import annotations

import atexit
import logging
import signal
import sys

import pygame

from config import ALTO, ANCHO, FPS, COLOR_AMARILLO
from controlador import Controlador
from mesa import Mesa
from models.documento_calendario import DocumentoCalendario
from models.documento_editable import DocumentoEditable
from storage import AutoGuardado, cargar_estado
from ui.barra_superior import BarraSuperior
from ui.garita import Garita
from models.base import ContextoDibujo

logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")

TEXTO_MANUAL = [
    "COMANDOS:",
    "- Doble clic: editar",
    "- Enter en titulo: filas",
    "- Doble clic pestana: editar",
    "- Clic dia calendario: X",
    "- Ctrl+C/X/V copiar-pegar",
    "- Ctrl+B/H/T formato",
]


def crear_mesa_inicial(mesa: Mesa) -> None:
    guia = DocumentoEditable(120, 100, titulo="MANUAL DE CABINA", color_fondo=COLOR_AMARILLO)
    guia.insertar_texto("\n".join(TEXTO_MANUAL))
    guia.cursor, guia.ancla = (0, 0), None
    mesa.documentos.append(guia)
    mesa.documentos.append(DocumentoCalendario(430, 100))


class App:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Mesa de Inspección Burocrática - Papers, Please Style")
        self.pantalla = pygame.display.set_mode((ANCHO, ALTO))
        pygame.key.set_repeat(400, 35)
        self.reloj = pygame.time.Clock()

        self.mesa = Mesa()
        if not cargar_estado(self.mesa):
            crear_mesa_inicial(self.mesa)
        self.barra = BarraSuperior()
        self.garita = Garita()
        self.ctrl = Controlador(self.mesa, self.barra)
        self.auto = AutoGuardado(self.mesa)
        self.ctrl.solicitar_guardado = lambda: self.auto.guardar(pygame.time.get_ticks(), forzar=True)
        self.ejecutando = True

        atexit.register(self._guardar_final)               # cierre inesperado del intérprete
        for sig in ("SIGINT", "SIGTERM", "SIGBREAK"):
            if hasattr(signal, sig):
                signal.signal(getattr(signal, sig), lambda *_: setattr(self, "ejecutando", False))

    def _guardar_final(self) -> None:
        self.auto.guardar(pygame.time.get_ticks(), forzar=True)

    # ------------------------------------------------------------- eventos
    def despachar(self, e: pygame.event.Event) -> None:
        t = e.type
        if t == pygame.QUIT:
            self.ejecutando = False
        elif t in (getattr(pygame, "WINDOWFOCUSLOST", -1), getattr(pygame, "WINDOWMINIMIZED", -1),
                   getattr(pygame, "WINDOWHIDDEN", -1)):
            self.auto.guardar(pygame.time.get_ticks())     # al perder el foco: guardar ya
        elif t == pygame.DROPFILE:
            self.ctrl.al_soltar_archivo(e.file)
        elif t == pygame.MOUSEBUTTONDOWN and e.button == 1:
            consumido, accion = self.barra.manejar_clic(e.pos)
            if consumido:
                if not self.ctrl.ejecutar_accion(accion):
                    self.ejecutando = False
            else:
                mods = pygame.key.get_mods()
                self.ctrl.al_presionar(e.pos, bool(mods & pygame.KMOD_SHIFT))
        elif t == pygame.MOUSEBUTTONUP and e.button == 1:
            self.ctrl.al_soltar(e.pos)
        elif t == pygame.MOUSEMOTION:
            self.ctrl.al_mover(e.pos)
        elif t == pygame.MOUSEWHEEL:
            self.ctrl.al_rueda(e.y)
        elif t == pygame.KEYDOWN:
            self.ctrl.al_tecla(e)
        elif t == pygame.TEXTINPUT:
            self.ctrl.al_texto(e.text)

    # ----------------------------------------------------------------- bucle
    def ejecutar(self) -> None:
        while self.ejecutando:
            dt = self.reloj.tick(FPS)
            ahora = pygame.time.get_ticks()
            for e in pygame.event.get():
                self.despachar(e)

            self.ctrl.actualizar(dt)
            self.auto.actualizar(ahora)

            ctx = ContextoDibujo(self.mesa.cam_y, self.ctrl.pos_raton, ahora)
            self.garita.dibujar(self.pantalla, self.mesa, ctx, self.ctrl.origen_hilo)
            self.barra.dibujar(self.pantalla, self.ctrl.pos_raton, self.ctrl.arrastrando,
                               self.auto.texto_estado(), self.auto.reciente(ahora))
            pygame.display.flip()

        self._guardar_final()
        pygame.quit()


def main() -> int:
    App().ejecutar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
