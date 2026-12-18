"""Persistencia JSON robusta: guardado atómico, respaldo y autoguardado."""
from __future__ import annotations

import json
import logging
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import (ARCHIVO_ESTADO, ARCHIVO_RESPALDO, AUTOGUARDADO_MS, COLOR_AMARILLO,
                    RESPALDO_CADA_MS, SCROLL_MAX)
from mesa import Mesa
from models.base import Documento
from models.clip_papel import ClipPapel
from models.registro import dict_a_doc
from models.tachuela import Hilo, Tachuela

log = logging.getLogger("mesa.storage")
VERSION_ESTADO = 2


# ============================================================== serialización
def serializar(mesa: Mesa) -> Dict[str, Any]:
    return {
        "version": VERSION_ESTADO,
        "documentos": [d.to_dict() for d in mesa.documentos],
        "tachuelas": [t.to_dict() for t in mesa.tachuelas],
        "clips": [c.to_dict() for c in mesa.clips],
        "hilos": [[h.a.uid, h.b.uid] for h in mesa.hilos],
        "gabinete": mesa.gabinete.to_dict(),
        "scroll_y": int(mesa.scroll_objetivo),
        "color_actual": list(mesa.color_actual),
    }


def a_texto(estado: Dict[str, Any]) -> str:
    return json.dumps(estado, indent=1, ensure_ascii=False)


def escribir_atomico(ruta: Path, texto: str, hacer_respaldo: bool = False) -> None:
    """Escribe en un temporal, fuerza a disco y reemplaza. Un corte de luz a
    mitad de escritura nunca deja el archivo principal a medias."""
    tmp = ruta.with_name(ruta.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(texto)
        f.flush()
        os.fsync(f.fileno())
    if hacer_respaldo and ruta.exists():
        try:
            shutil.copy2(ruta, ARCHIVO_RESPALDO)
        except OSError as e:
            log.warning("No se pudo actualizar el respaldo: %s", e)
    os.replace(tmp, ruta)


# =============================================================== deserialización
def _cargar_v2(mesa: Mesa, estado: Dict[str, Any]) -> None:
    for dd in estado.get("documentos", []):
        obj = dict_a_doc(dd)
        if obj:
            mesa.documentos.append(obj)
    por_uid = {d.uid: d for d in mesa.documentos}

    por_uid_t: Dict[str, Tachuela] = {}
    for td in estado.get("tachuelas", []):
        if not isinstance(td, dict):
            continue
        t = Tachuela(float(td.get("x", 0)), float(td.get("y", 0)), uid=td.get("uid") or Tachuela(0, 0).uid)
        doc = por_uid.get(td.get("doc"))
        if doc is not None:
            t.doc, t.rel_x, t.rel_y = doc, float(td.get("rel_x", 0)), float(td.get("rel_y", 0))
        mesa.tachuelas.append(t)
        por_uid_t[t.uid] = t

    for cd in estado.get("clips", []):
        if not isinstance(cd, dict):
            continue
        c = ClipPapel(float(cd.get("x", 0)), float(cd.get("y", 0)), uid=cd.get("uid") or ClipPapel(0, 0).uid)
        c.docs = [por_uid[u] for u in cd.get("docs", []) if u in por_uid]
        c.ancla = por_uid.get(cd.get("ancla"))
        if c.ancla is None and c.docs:
            c.ancla = c.docs[-1]
        c.rel_x, c.rel_y = float(cd.get("rel_x", 0)), float(cd.get("rel_y", 0))
        mesa.clips.append(c)

    for par in estado.get("hilos", []):
        if isinstance(par, (list, tuple)) and len(par) == 2 and par[0] in por_uid_t and par[1] in por_uid_t:
            mesa.hilos.append(Hilo(por_uid_t[par[0]], por_uid_t[par[1]]))


def _cargar_v1(mesa: Mesa, estado: Dict[str, Any]) -> None:
    """Formato anterior: referencias por índice en lugar de uid."""
    indice: List[Optional[Documento]] = []
    for dd in estado.get("documentos", []):
        obj = dict_a_doc(dd)
        indice.append(obj)
        if obj:
            mesa.documentos.append(obj)

    def doc_idx(i: Any) -> Optional[Documento]:
        return indice[i] if isinstance(i, int) and 0 <= i < len(indice) else None

    for td in estado.get("tachuelas", []):
        if not isinstance(td, dict):
            continue
        t = Tachuela(float(td.get("x", 0)), float(td.get("y", 0)))
        doc = doc_idx(td.get("idx_doc", -1))
        if doc is not None:
            t.doc, t.rel_x, t.rel_y = doc, float(td.get("rel_x", 0)), float(td.get("rel_y", 0))
        mesa.tachuelas.append(t)

    for cd in estado.get("clips", []):
        if not isinstance(cd, dict):
            continue
        c = ClipPapel(float(cd.get("x", 0)), float(cd.get("y", 0)))
        padre = doc_idx(cd.get("idx_padre", -1))
        if padre is not None:
            c.docs, c.ancla = [padre], padre
            c.rel_x, c.rel_y = c.x - padre.rect.x, c.y - padre.rect.y
        mesa.clips.append(c)

    for par in estado.get("hilos", []):
        if isinstance(par, (list, tuple)) and len(par) == 2:
            i, j = par
            if all(isinstance(k, int) and 0 <= k < len(mesa.tachuelas) for k in (i, j)):
                mesa.hilos.append(Hilo(mesa.tachuelas[i], mesa.tachuelas[j]))


def cargar_en_mesa(mesa: Mesa, estado: Any) -> bool:
    if not isinstance(estado, dict):
        return False
    if int(estado.get("version", 1)) >= 2:
        _cargar_v2(mesa, estado)
    else:
        _cargar_v1(mesa, estado)
    mesa.gabinete.from_dict(estado.get("gabinete"))
    mesa.scroll_objetivo = mesa.scroll_y = float(max(0, min(SCROLL_MAX, int(estado.get("scroll_y", 0) or 0))))
    col = estado.get("color_actual")
    if isinstance(col, (list, tuple)) and len(col) == 3:
        mesa.color_actual = (int(col[0]), int(col[1]), int(col[2]))
    else:
        mesa.color_actual = COLOR_AMARILLO
    mesa.recalcular_fijados()
    return True


def _leer_json(ruta: Path) -> Optional[Dict[str, Any]]:
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            datos = json.load(f)
        return datos if isinstance(datos, dict) else None
    except (OSError, ValueError) as e:
        log.warning("No se pudo leer %s: %s", ruta.name, e)
        return None


def cargar_estado(mesa: Mesa, ruta: Path = ARCHIVO_ESTADO) -> bool:
    """Carga el estado. Si el principal está corrupto, prueba el respaldo."""
    for candidato in (ruta, ARCHIVO_RESPALDO if ruta == ARCHIVO_ESTADO else ruta.with_suffix(".bak")):
        if not candidato.exists():
            continue
        estado = _leer_json(candidato)
        if estado is None:
            continue
        try:
            if cargar_en_mesa(mesa, estado):
                if candidato != ruta:
                    log.warning("Estado recuperado desde el respaldo %s", candidato.name)
                return True
        except Exception as e:   # datos con forma inesperada: partir de cero antes que fallar
            log.error("Estado inválido en %s: %s", candidato.name, e)
            mesa.documentos.clear(); mesa.tachuelas.clear(); mesa.clips.clear(); mesa.hilos.clear()
    return False


# ================================================================ autoguardado
class AutoGuardado:
    """Guarda cuando el estado cambia (comprobación cada pocos segundos), al
    perder el foco y al salir. Compara contra el último texto guardado, así
    que no hace falta marcar "sucio" en cada edición."""

    def __init__(self, mesa: Mesa, ruta: Path = ARCHIVO_ESTADO,
                 intervalo_ms: int = AUTOGUARDADO_MS) -> None:
        self.mesa = mesa
        self.ruta = ruta
        self.intervalo_ms = intervalo_ms
        self._ultimo_texto = ""
        self._t_chequeo = 0
        self._t_respaldo = 0
        self.ultimo_guardado: Optional[datetime] = None
        self.error: Optional[str] = None
        self._t_ultimo_ms = -10 ** 9

    def actualizar(self, ahora_ms: int) -> None:
        if ahora_ms - self._t_chequeo >= self.intervalo_ms:
            self._t_chequeo = ahora_ms
            self.guardar(ahora_ms)

    def guardar(self, ahora_ms: int = 0, forzar: bool = False) -> bool:
        try:
            texto = a_texto(serializar(self.mesa))
        except Exception as e:
            self.error = f"serialización: {e}"
            log.error("No se pudo serializar el estado: %s", e)
            return False
        if texto == self._ultimo_texto and not forzar:
            return True
        try:
            respaldo = ahora_ms - self._t_respaldo >= RESPALDO_CADA_MS
            escribir_atomico(self.ruta, texto, hacer_respaldo=respaldo)
            if respaldo:
                self._t_respaldo = ahora_ms
        except OSError as e:
            self.error = str(e)
            log.error("Error al guardar el estado: %s", e)
            return False
        self._ultimo_texto = texto
        self.ultimo_guardado = datetime.now()
        self._t_ultimo_ms = ahora_ms
        self.error = None
        return True

    def reciente(self, ahora_ms: int) -> bool:
        return self.error is None and ahora_ms - self._t_ultimo_ms < 2500

    def texto_estado(self) -> str:
        if self.error:
            return "ERROR AL GUARDAR"
        if self.ultimo_guardado is None:
            return "AUTOGUARDADO ACTIVO"
        return "GUARDADO " + self.ultimo_guardado.strftime("%H:%M:%S")
