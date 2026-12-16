"""Revisa data/estado.json y termina con error si alguna fuente necesita atención.

GitHub Actions envía un email automático al dueño del repositorio cuando un paso falla,
así que este script es el sistema de avisos: si no llega ningún email, todo va bien.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

DIAS_FALLO = 2         # una fuente que da error durante 2 días seguidos
DIAS_SIN_EVENTOS = 10  # una fuente que tenía eventos y lleva 10 días sin traer ninguno


def dias_desde(iso: str | None, ahora: datetime) -> float | None:
    return (ahora - datetime.fromisoformat(iso)).total_seconds() / 86400 if iso else None


def main() -> int:
    estado = json.loads((Path(__file__).resolve().parent.parent / "data" / "estado.json").read_text(encoding="utf-8"))
    ahora = datetime.fromisoformat(estado["generado"])
    problemas = []
    for f in estado["fuentes"]:
        if not f["ok"]:
            d = dias_desde(f.get("primer_fallo"), ahora) or 0
            if d >= DIAS_FALLO:
                problemas.append(f"✗ {f['nombre']}: falla desde hace {d:.0f} días → {f['error']}")
        else:
            d = dias_desde(f.get("ultima_vez_con_eventos"), ahora)
            # Solo avisa si la fuente ha tenido eventos alguna vez (una comunidad pequeña puede estar vacía)
            if d is not None and d >= DIAS_SIN_EVENTOS and f["tipo"] in {"luma_cercanos", "meetup_buscar", "eventbrite", "ical"}:
                problemas.append(f"⚠ {f['nombre']}: lleva {d:.0f} días sin traer eventos; puede que haya cambiado su web")
    if problemas:
        print("Fuentes que necesitan revisión:\n" + "\n".join(problemas))
        print("\nQué hacer: abre sources.yaml y revisa la URL de esa fuente, o desactívala con 'activa: false'.")
        return 1
    print("✓ Todas las fuentes funcionan")
    return 0


if __name__ == "__main__":
    sys.exit(main())
