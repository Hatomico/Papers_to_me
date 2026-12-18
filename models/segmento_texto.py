"""Un carácter con su formato."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class SegmentoTexto:
    char: str
    negrita: bool = False
    resaltado: bool = False
    tachado: bool = False

    def copia(self) -> "SegmentoTexto":
        return SegmentoTexto(self.char, self.negrita, self.resaltado, self.tachado)

    def mismo_formato(self, otro: "SegmentoTexto") -> bool:
        return (self.negrita, self.resaltado, self.tachado) == (otro.negrita, otro.resaltado, otro.tachado)

    def to_dict(self) -> Dict[str, Any]:
        return {"char": self.char, "negrita": self.negrita,
                "resaltado": self.resaltado, "tachado": self.tachado}

    @staticmethod
    def from_dict(d: Any) -> Optional["SegmentoTexto"]:
        if not isinstance(d, dict) or not d.get("char"):
            return None
        return SegmentoTexto(str(d["char"])[0], bool(d.get("negrita", False)),
                             bool(d.get("resaltado", False)), bool(d.get("tachado", False)))
