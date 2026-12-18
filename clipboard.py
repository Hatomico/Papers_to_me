"""Portapapeles ligero, sin tkinter y sin congelar el hilo principal.

Orden de intentos: API nativa de Windows (ctypes) -> pyperclip (si está
instalado) -> utilidades del sistema (pbcopy/wl-copy/xclip/xsel) -> memoria
interna. Todas las llamadas externas tienen timeout.

Además guarda una copia con formato (negrita, resaltado...) para que pegar
dentro de la propia aplicación conserve el estilo.
"""
from __future__ import annotations

import ctypes
import shutil
import subprocess
import sys
import time
from typing import Any, List, Optional, Tuple

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

_interno: Optional[Tuple[str, Any]] = None


def _norm(texto: str) -> str:
    return texto.replace("\r\n", "\n").replace("\r", "\n")


# ----------------------------------------------------------------- Windows
def _win_abrir(user32: Any) -> bool:
    for _ in range(15):
        if user32.OpenClipboard(None):
            return True
        time.sleep(0.01)
    return False


def _win_libs() -> Tuple[Any, Any]:
    user32 = ctypes.WinDLL("user32", use_last_error=True)  # type: ignore[attr-defined]
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]
    kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    user32.GetClipboardData.argtypes = [ctypes.c_uint]
    user32.GetClipboardData.restype = ctypes.c_void_p
    user32.IsClipboardFormatAvailable.argtypes = [ctypes.c_uint]
    return user32, kernel32


def _win_copiar(texto: str) -> bool:
    if sys.platform != "win32":
        return False
    try:
        user32, kernel32 = _win_libs()
        datos = (texto.replace("\n", "\r\n") + "\0").encode("utf-16-le")
        if not _win_abrir(user32):
            return False
        try:
            user32.EmptyClipboard()
            h = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(datos))
            if not h:
                return False
            p = kernel32.GlobalLock(h)
            if not p:
                kernel32.GlobalFree(h)
                return False
            ctypes.memmove(p, datos, len(datos))
            kernel32.GlobalUnlock(h)
            if not user32.SetClipboardData(CF_UNICODETEXT, h):
                kernel32.GlobalFree(h)
                return False
            return True
        finally:
            user32.CloseClipboard()
    except Exception:
        return False


def _win_pegar() -> Optional[str]:
    if sys.platform != "win32":
        return None
    try:
        user32, kernel32 = _win_libs()
        if not user32.IsClipboardFormatAvailable(CF_UNICODETEXT):
            return ""
        if not _win_abrir(user32):
            return None
        try:
            h = user32.GetClipboardData(CF_UNICODETEXT)
            if not h:
                return ""
            p = kernel32.GlobalLock(h)
            if not p:
                return ""
            try:
                return ctypes.wstring_at(p)
            finally:
                kernel32.GlobalUnlock(h)
        finally:
            user32.CloseClipboard()
    except Exception:
        return None


# ------------------------------------------------------------- otras vías
def _pyperclip() -> Any:
    try:
        import pyperclip  # type: ignore
        return pyperclip
    except Exception:
        return None


_CMDS_COPIAR: List[List[str]] = [
    ["pbcopy"], ["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-b", "-i"],
]
_CMDS_PEGAR: List[List[str]] = [
    ["pbpaste"], ["wl-paste", "-n"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "-b", "-o"],
]


def _cmd_copiar(texto: str) -> bool:
    for cmd in _CMDS_COPIAR:
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, input=texto.encode("utf-8"), timeout=2,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                return True
            except Exception:
                continue
    return False


def _cmd_pegar() -> Optional[str]:
    for cmd in _CMDS_PEGAR:
        if shutil.which(cmd[0]):
            try:
                r = subprocess.run(cmd, capture_output=True, timeout=2, check=True)
                return r.stdout.decode("utf-8", errors="replace")
            except Exception:
                continue
    return None


# --------------------------------------------------------------- API pública
def copiar(texto: str, extra: Any = None) -> None:
    """Copia ``texto`` al portapapeles del sistema. ``extra`` (p. ej. el texto
    con formato) solo vive en memoria y se devuelve en ``pegar`` si el texto
    del sistema sigue siendo el mismo."""
    global _interno
    texto = _norm(texto)
    _interno = (texto, extra)
    if _win_copiar(texto):
        return
    pc = _pyperclip()
    if pc is not None:
        try:
            pc.copy(texto)
            return
        except Exception:
            pass
    _cmd_copiar(texto)


def pegar() -> Tuple[str, Any]:
    """Devuelve ``(texto, extra)``. ``extra`` es None salvo que el texto
    coincida con lo último copiado desde la aplicación."""
    texto = _win_pegar()
    if texto is None:
        pc = _pyperclip()
        if pc is not None:
            try:
                texto = pc.paste()
            except Exception:
                texto = None
    if texto is None:
        texto = _cmd_pegar()
    if texto is None and _interno is not None:
        texto = _interno[0]
    texto = _norm(texto or "")
    if _interno is not None and texto == _interno[0]:
        return texto, _interno[1]
    return texto, None
