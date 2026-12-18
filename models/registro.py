"""Fábrica: diccionario -> documento (tolerante a datos corruptos)."""
from __future__ import annotations

import logging
from typing import Any, Optional

from models.base import Documento
from models.carpeta_amarilla import CarpetaAmarilla
from models.documento_calendario import DocumentoCalendario
from models.documento_editable import DocumentoEditable
from models.documento_imagen import DocumentoImagen
from models.documento_ticket import DocumentoTicket

log = logging.getLogger("mesa.registro")

_FABRICAS = {
    "Editable": DocumentoEditable.from_dict,
    "Calendario": DocumentoCalendario.from_dict,
    "Ticket": DocumentoTicket.from_dict,
    "Imagen": DocumentoImagen.from_dict,
    "CarpetaAmarilla": CarpetaAmarilla.from_dict,
}


def dict_a_doc(d: Any) -> Optional[Documento]:
    if not isinstance(d, dict):
        return None
    fabrica = _FABRICAS.get(d.get("tipo"))
    if fabrica is None:
        return None
    try:
        return fabrica(d)
    except Exception as e:   # un documento roto no debe tumbar el estado completo
        log.warning("Documento descartado (%s): %s", d.get("tipo"), e)
        return None
