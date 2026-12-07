"""Saved API connections. Keys are encrypted with Windows DPAPI (CryptProtectData):
only the same Windows user on the same computer can decrypt them."""
from __future__ import annotations

import base64
import ctypes
import json
import sys
import uuid
from ctypes import wintypes

from PySide6.QtCore import QSettings

from humanizer.engine_api import ApiConnection


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _blob(data: bytes) -> _Blob:
    buf = ctypes.create_string_buffer(data, len(data))
    return _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))


def protect(text: str) -> str:
    if sys.platform != "win32" or not text:
        return ""
    src, out = _blob(text.encode("utf-8")), _Blob()
    if not ctypes.windll.crypt32.CryptProtectData(ctypes.byref(src), "GHumanizer", None, None, None, 0x1,
                                                  ctypes.byref(out)):
        raise OSError("CryptProtectData failed")
    try:
        return base64.b64encode(ctypes.string_at(out.pbData, out.cbData)).decode()
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


def unprotect(token: str) -> str:
    if sys.platform != "win32" or not token:
        return ""
    src, out = _blob(base64.b64decode(token)), _Blob()
    if not ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(src), None, None, None, None, 0x1,
                                                    ctypes.byref(out)):
        return ""
    try:
        return ctypes.string_at(out.pbData, out.cbData).decode("utf-8")
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


def _settings() -> QSettings:
    return QSettings("GHumanizer", "GHumanizer")


def load_connections() -> list[ApiConnection]:
    try:
        items = json.loads(_settings().value("api/connections", "[]"))
    except (TypeError, ValueError):
        items = []
    out = []
    for it in items:
        if not isinstance(it, dict) or not it.get("id"):
            continue
        out.append(ApiConnection(id=it["id"], provider=it.get("provider", "custom"), model=it.get("model", ""),
                                 base=it.get("base", ""), key=unprotect(it.get("key", ""))))
    return out


def save_connections(conns: list[ApiConnection]) -> None:
    items = [{"id": c.id, "provider": c.provider, "model": c.model, "base": c.base, "key": protect(c.key)}
             for c in conns]
    s = _settings()
    s.setValue("api/connections", json.dumps(items))
    s.sync()


def add_connection(conn: ApiConnection) -> ApiConnection:
    conns = [c for c in load_connections()
             if not (c.provider == conn.provider and c.model == conn.model and c.base == conn.base)]
    if not conn.id:
        conn.id = uuid.uuid4().hex[:10]
    conns.append(conn)
    save_connections(conns)
    return conn


def remove_connection(conn_id: str) -> None:
    save_connections([c for c in load_connections() if c.id != conn_id])


def get_connection(conn_id: str) -> ApiConnection | None:
    return next((c for c in load_connections() if c.id == conn_id), None)
