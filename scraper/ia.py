"""Llamada a un modelo de IA para traducir y clasificar eventos.

Por defecto usa GitHub Models, gratis desde GitHub Actions con el token de la propia tarea
(permiso `models: read` en el workflow): no hace falta ninguna cuenta ni clave.
Si existe ANTHROPIC_API_KEY, usa Claude en su lugar.
"""
from __future__ import annotations

import os

import requests


def disponible() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("GITHUB_TOKEN"))


def preguntar(prompt: str, max_tokens: int = 6000) -> str:
    clave = os.environ.get("ANTHROPIC_API_KEY")
    if clave:
        r = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": clave, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5"), "max_tokens": max_tokens,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=120,
        )
        r.raise_for_status()
        return r.json()["content"][0]["text"]
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("No hay GITHUB_TOKEN ni ANTHROPIC_API_KEY")
    url = "https://models.github.ai/inference/chat/completions"
    r = requests.post(
        url,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "Accept": "application/json", "X-GitHub-Api-Version": "2022-11-28"},
        json={"model": os.environ.get("GITHUB_MODEL", "openai/gpt-4o-mini"), "max_tokens": min(max_tokens, 4000),
              "temperature": 0.2, "messages": [{"role": "user", "content": prompt}]},
        timeout=120,
        allow_redirects=False,
    )
    if r.is_redirect or r.status_code in (301, 302, 303, 307, 308):
        raise RuntimeError(f"GitHub Models redirige ({r.status_code}) a {r.headers.get('Location')}")
    r.raise_for_status()
    try:
        return r.json()["choices"][0]["message"]["content"]
    except ValueError as e:
        raise RuntimeError(f"GitHub Models respondió {r.status_code} sin JSON: {r.text[:300]!r}") from e
