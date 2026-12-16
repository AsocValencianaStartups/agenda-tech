"""Traduce el título y la descripción de cada evento al español y al inglés.

Así la página en español sale entera en español y la página en inglés entera en inglés.
Usa Claude (ANTHROPIC_API_KEY). Las traducciones se guardan en data/cache_traducciones.json,
de modo que cada evento solo se traduce una vez. Sin clave, los eventos nuevos se muestran
en su idioma original hasta que se añada.
"""
from __future__ import annotations

import hashlib
import json
import os

import requests


def clave(titulo: str, descripcion: str) -> str:
    return hashlib.sha1(f"{titulo}\n{descripcion}".encode()).hexdigest()[:16]


def traducir(eventos: list[dict], cache: dict) -> None:
    pendientes, vistos = [], set()
    for e in eventos:
        k = clave(e["titulo"], e.get("descripcion") or "")
        if k not in cache and k not in vistos:
            vistos.add(k)
            pendientes.append((k, e))
    api = os.environ.get("ANTHROPIC_API_KEY")
    if pendientes and api:
        modelo = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")
        for i in range(0, len(pendientes), 15):
            lote = pendientes[i : i + 15]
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
                r = requests.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={"x-api-key": api, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                    json={"model": modelo, "max_tokens": 8000, "messages": [{"role": "user", "content": prompt}]},
                    timeout=120,
                )
                r.raise_for_status()
                texto = r.json()["content"][0]["text"]
                for d in json.loads(texto[texto.find("[") : texto.rfind("]") + 1]):
                    if d.get("k") and d.get("es") and d.get("en"):
                        cache[d["k"]] = {"es": d["es"], "en": d["en"]}
            except Exception as ex:  # noqa: BLE001
                print(f"  ⚠ Traducción no disponible en este lote: {ex}")
    elif pendientes:
        print(f"  ℹ {len(pendientes)} eventos sin traducir (falta ANTHROPIC_API_KEY): se muestran en su idioma original")

    for e in eventos:
        t = cache.get(clave(e["titulo"], e.get("descripcion") or ""))
        if t:
            e["es"], e["en"] = t["es"], t["en"]
