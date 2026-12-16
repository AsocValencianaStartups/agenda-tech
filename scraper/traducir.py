"""Traduce el título y la descripción de cada evento al español y al inglés.

Así la página en español sale entera en español y la página en inglés entera en inglés.
Usa GitHub Models (gratis desde GitHub Actions) o Claude si hay ANTHROPIC_API_KEY (ver ia.py).
Las traducciones se guardan en data/cache_traducciones.json, de modo que cada evento solo se
traduce una vez. Si la IA no está disponible un día, esos eventos salen en su idioma original
y se traducen en la siguiente actualización.
"""
from __future__ import annotations

import hashlib
import json

from . import ia


def clave(titulo: str, descripcion: str) -> str:
    return hashlib.sha1(f"{titulo}\n{descripcion}".encode()).hexdigest()[:16]


def traducir(eventos: list[dict], cache: dict) -> None:
    pendientes, vistos = [], set()
    for e in eventos:
        k = clave(e["titulo"], e.get("descripcion") or "")
        if k not in cache and k not in vistos:
            vistos.add(k)
            pendientes.append((k, e))
    if pendientes and ia.disponible():
        for i in range(0, len(pendientes), 10):
            lote = pendientes[i : i + 10]
            entrada = [{"k": k, "titulo": e["titulo"], "descripcion": e.get("descripcion") or ""} for k, e in lote]
            prompt = (
                "Traduce el título y la descripción de estos eventos tech al español de España y al inglés británico. "
                "Mantén sin traducir los nombres propios y marcas (nombres de eventos como 'Spring I/O', empresas, "
                "comunidades, lugares). Respeta el tono, no añadas nada y conserva '…' si el texto lo tiene. "
                "Si un texto ya está en ese idioma, devuélvelo igual. Descripción vacía → cadena vacía.\n"
                'Responde solo con JSON: [{"k": "...", "es": {"titulo": "...", "descripcion": "..."}, '
                '"en": {"titulo": "...", "descripcion": "..."}}]\n\n' + json.dumps(entrada, ensure_ascii=False)
            )
            try:
                texto = ia.preguntar(prompt)
                for d in json.loads(texto[texto.find("[") : texto.rfind("]") + 1]):
                    if d.get("k") and d.get("es") and d.get("en"):
                        cache[d["k"]] = {"es": d["es"], "en": d["en"]}
            except Exception as ex:  # noqa: BLE001
                print(f"  ⚠ Traducción no disponible en este lote: {ex} | respuesta: {texto[:300]!r}" if "texto" in locals() else f"  ⚠ Traducción no disponible en este lote: {ex}")
    elif pendientes:
        print(f"  ℹ {len(pendientes)} eventos sin traducir (IA no disponible): se muestran en su idioma original")

    for e in eventos:
        t = cache.get(clave(e["titulo"], e.get("descripcion") or ""))
        if t:
            e["es"], e["en"] = t["es"], t["en"]
