"""Traduce el título y la descripción de cada evento al español y al inglés.

Así la página en español sale entera en español y la página en inglés entera en inglés.
- Por defecto: Argos Translate, un traductor de código abierto que se ejecuta dentro de
  GitHub Actions. Gratis, sin cuentas ni claves.
- Si existe el secreto ANTHROPIC_API_KEY: Claude (traducciones algo más naturales).
Las traducciones se guardan en data/cache_traducciones.json: cada evento se traduce una sola vez.
"""
from __future__ import annotations

import hashlib
import json
import re

from . import ia
from .clasificar import idioma


def clave(titulo: str, descripcion: str) -> str:
    return hashlib.sha1(f"{titulo}\n{descripcion}".encode()).hexdigest()[:16]


# ───────── Claude (opcional) ─────────

def _con_claude(lote: list[tuple[str, dict]], cache: dict) -> None:
    entrada = [{"k": k, "titulo": e["titulo"], "descripcion": e.get("descripcion") or ""} for k, e in lote]
    prompt = (
        "Traduce el título y la descripción de estos eventos tech al español de España y al inglés británico. "
        "Mantén sin traducir los nombres propios y marcas (nombres de eventos, empresas, comunidades, lugares). "
        "No añadas nada y conserva '…' si el texto lo tiene. Si un texto ya está en ese idioma, devuélvelo igual.\n"
        'Responde solo con JSON: [{"k": "...", "es": {"titulo": "...", "descripcion": "..."}, '
        '"en": {"titulo": "...", "descripcion": "..."}}]\n\n' + json.dumps(entrada, ensure_ascii=False)
    )
    texto = ia.preguntar(prompt)
    for d in json.loads(texto[texto.find("[") : texto.rfind("]") + 1]):
        if d.get("k") and d.get("es") and d.get("en"):
            cache[d["k"]] = {"es": d["es"], "en": d["en"]}


# ───────── Argos Translate (gratis, por defecto) ─────────

_argos = {}


def _argos_traductor(de: str, a: str):
    if (de, a) in _argos:
        return _argos[(de, a)]
    import argostranslate.package as pkg
    import argostranslate.translate as tr

    instalados = {(p.from_code, p.to_code) for p in pkg.get_installed_packages()}
    if (de, a) not in instalados:
        pkg.update_package_index()
        paquete = next(p for p in pkg.get_available_packages() if p.from_code == de and p.to_code == a)
        pkg.install_from_path(paquete.download())
    t = tr.get_translation_from_codes(de, a)
    _argos[(de, a)] = t
    return t


_NO_TRADUCIR = re.compile(r"(https?://\S+|[\w.+-]+@[\w-]+\.[\w.]+)")


def _traducir_texto(texto: str, de: str, a: str) -> str:
    if not texto.strip() or de == a:
        return texto
    t = _argos_traductor(de, a)
    # Protege enlaces y emails, y conserva los puntos suspensivos finales
    partes = _NO_TRADUCIR.split(texto)
    salida = "".join(p if _NO_TRADUCIR.fullmatch(p) or not p.strip() else t.translate(p) for p in partes)
    if texto.rstrip().endswith("…") and not salida.rstrip().endswith("…"):
        salida = salida.rstrip(" .") + "…"
    return salida


def _con_argos(lote: list[tuple[str, dict]], cache: dict) -> None:
    for k, e in lote:
        titulo, desc = e["titulo"], e.get("descripcion") or ""
        origen = idioma(titulo, desc)
        otro = "en" if origen == "es" else "es"
        cache[k] = {
            origen: {"titulo": titulo, "descripcion": desc},
            otro: {"titulo": _traducir_texto(titulo, origen, otro), "descripcion": _traducir_texto(desc, origen, otro)},
        }


def traducir(eventos: list[dict], cache: dict) -> None:
    pendientes, vistos = [], set()
    for e in eventos:
        k = clave(e["titulo"], e.get("descripcion") or "")
        if k not in cache and k not in vistos:
            vistos.add(k)
            pendientes.append((k, e))
    if pendientes:
        try:
            if ia.disponible():
                for i in range(0, len(pendientes), 15):
                    _con_claude(pendientes[i : i + 15], cache)
            else:
                _con_argos(pendientes, cache)
            print(f"  ✓ {len(pendientes)} eventos nuevos traducidos")
        except Exception as ex:  # noqa: BLE001
            print(f"  ⚠ Traducción no disponible hoy ({ex}); esos eventos salen en su idioma original y se reintentará")
    for e in eventos:
        t = cache.get(clave(e["titulo"], e.get("descripcion") or ""))
        if t:
            e["es"], e["en"] = t["es"], t["en"]
