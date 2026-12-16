"""Llamada opcional a Claude (solo si existe el secreto ANTHROPIC_API_KEY).

Sin clave, la traducción se hace con Argos Translate (código abierto, gratis, funciona dentro
de GitHub Actions sin cuentas) y el filtro tech funciona con palabras clave.
"""
from __future__ import annotations

import os

import requests


def disponible() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def preguntar(prompt: str, max_tokens: int = 6000) -> str:
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
        json={"model": os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5"), "max_tokens": max_tokens,
              "messages": [{"role": "user", "content": prompt}]},
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["content"][0]["text"]
