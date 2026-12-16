"""Provincia, temática, idioma, modalidad y filtro tech."""
from __future__ import annotations

import json
import os
import re
import unicodedata

import requests


def sin_acentos(s: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[_\u203f\u2040]", " ", s)  # "Tech‿Connect" → "tech connect"


# ───────────────────────── Provincia y ciudad ─────────────────────────

CIUDADES = {
    "Valencia": [
        "valencia", "paterna", "burjassot", "alboraia", "alboraya", "torrent", "gandia", "sagunto", "sagunt",
        "mislata", "manises", "quart de poblet", "betera", "moncada", "montcada", "xativa", "alzira", "lliria",
        "cullera", "ontinyent", "requena", "riba-roja", "picassent", "catarroja", "aldaia", "godella", "rocafort",
        "puzol", "pucol", "sueca", "oliva", "silla", "alaquas", "xirivella", "chirivella", "massamagrell", "almussafes",
    ],
    "Alicante": [
        "alicante", "alacant", "elche", "elx", "san vicente del raspeig", "sant vicent del raspeig", "benidorm",
        "torrevieja", "orihuela", "alcoy", "alcoi", "elda", "petrer", "denia", "javea", "xabia", "villena",
        "santa pola", "el campello", "altea", "calp", "calpe", "villajoyosa", "la vila joiosa", "novelda",
        "mutxamel", "muchamiel", "san juan de alicante", "sant joan d'alacant", "crevillent", "aspe",
    ],
    "Castellón": [
        "castellon", "castello", "vila-real", "villarreal", "burriana", "borriana", "benicassim", "vinaros",
        "onda", "vall d'uixo", "benicarlo", "almassora", "almazora", "grao de castellon", "grau de castello",
        "nules", "segorbe", "oropesa", "peniscola",
    ],
}
# Grafía bonita para mostrar
NOMBRE_CIUDAD = {
    "valencia": "Valencia", "alacant": "Alicante", "alicante": "Alicante", "elx": "Elche", "elche": "Elche",
    "castello": "Castellón", "castellon": "Castellón", "alboraia": "Alboraya", "alcoi": "Alcoy",
    "sant vicent del raspeig": "San Vicente del Raspeig", "borriana": "Burriana", "vila-real": "Vila-real",
    "xabia": "Jávea", "sagunt": "Sagunto",
}
_MINUSCULAS = {"de", "del", "la", "el", "d'uixo"}


def _bonito(c: str) -> str:
    return " ".join(p if p in _MINUSCULAS else p.capitalize() for p in c.split())


NOMBRE_CIUDAD.update({
    "san vicente del raspeig": "San Vicente del Raspeig", "castello": "Castellón", "grao de castellon": "Castellón",
    "grau de castello": "Castellón", "betera": "Bétera", "xativa": "Xàtiva", "lliria": "Llíria", "denia": "Dénia",
    "javea": "Jávea", "benicassim": "Benicàssim", "vinaros": "Vinaròs", "almassora": "Almassora", "pucol": "Puçol",
    "mutxamel": "Mutxamel", "riba-roja": "Riba-roja", "montcada": "Montcada", "quart de poblet": "Quart de Poblet",
})

_CP = re.compile(r"\b(03|12|46)\d{3}\b")
_PROV_CP = {"03": "Alicante", "12": "Castellón", "46": "Valencia"}


def ubicar(ciudad: str | None, direccion: str | None, region: str | None) -> tuple[str | None, str | None]:
    """Devuelve (provincia, ciudad) o (None, None) si no está en la Comunitat Valenciana."""
    def buscar(texto: str):
        for prov, lista in CIUDADES.items():
            for c in lista:
                if re.search(rf"(^|[\s,(]){re.escape(c)}($|[\s,)\-])", texto):
                    return prov, NOMBRE_CIUDAD.get(c, _bonito(c))
        return None

    # 1) la ciudad declarada  2) el código postal  3) la dirección completa
    if r := buscar(sin_acentos(ciudad or "")):
        return r
    m = _CP.search(direccion or "")
    if m and re.search(r"espa|spain|\bes\b|valencia|alicante|alacant|castell", sin_acentos(direccion or "")):
        prov = _PROV_CP[m.group(1)]
        r = buscar(sin_acentos(direccion or ""))
        return prov, (r[1] if r and r[0] == prov else (ciudad or "").strip() or None)
    if r := buscar(sin_acentos(direccion or "")):
        return r
    if region and "valencian" in sin_acentos(region) and ciudad:
        return None, ciudad  # Comunitat Valenciana pero provincia desconocida
    return None, None


# ───────────────────────── Temas ─────────────────────────

TEMAS = {
    "Inteligencia artificial": [
        r"\bia\b", r"\bai\b", "inteligencia artificial", "artificial intelligence", "machine learning", r"\bllm", "genai",
        "chatgpt", r"\bgpt\b", "agentes de ia", r"\bagents?\b", "agentic", "deep learning", "claude", "gemini", r"\bmcp\b",
    ],
    "Startups e inversión": [
        "startup", "start-up", "emprend", "entrepreneur", "founder", "fundador", "inversi", "invest", "angels",
        "business angel", "venture", "pitch", "aceleradora", "accelerator", "incubadora", "scaleup", "lanzadera",
        "demo day", "financiaci", "fundraising",
    ],
    "Desarrollo de software": [
        "developer", "desarroll", "programaci", "software", r"\bcode\b", r"\bcoding\b", "codigo", "python", "javascript",
        "typescript", r"\breact\b", r"\bjava\b", "kotlin", "ruby", r"\.net\b", "php", "rust", r"\bgo(lang)?\b meetup",
        "frontend", "backend", "devops", "testing", r"\bqa\b", "sdlc", "api", "open source", "hacknight", "drupal",
        "wordpress", "power platform", "low-code", "no-code",
    ],
    "Cloud y datos": [
        r"\baws\b", "azure", "google cloud", "cloud", "kubernetes", "cloud native", r"\bdata\b", r"\bdatos\b",
        "big data", "analytics", "database", "postgres",
    ],
    "Ciberseguridad": ["ciberseguridad", "cybersecurity", "seguridad informatica", "hacking", "infosec", "pentest"],
    "Blockchain y Web3": ["blockchain", r"\bweb3\b", "crypto", "cripto", "bitcoin", "ethereum", "polkadot", r"\bdefi\b"],
    "Hardware, robótica e industria": [
        "robot", "dron", "drone", r"\biot\b", "hardware", "maker", "hackerspace", "impresion 3d", "3d printing",
        "industria 4.0", "electronica", "quantum", "cuantica", "space", "espacial",
    ],
    "Producto, diseño y marketing digital": [
        r"\bux\b", r"\bui\b", "product manager", "producto digital", "diseno de producto", "growth", "go-to-market",
        "marketing digital", "ecommerce", "e-commerce", "comercio electronico", "marketplace", r"\bseo\b", "saas",
    ],
    "Tecnología e innovación": [
        "tecnolog", r"\btech\b", "technology", "innovaci", "innovation", r"\bdigital\b(?!\s+nomad)", "transformacion digital", "hackathon",
        "fintech", "healthtech", "proptech", "edtech", "smart city", "automatiza",
    ],
}
FORMATOS = {
    "Networking": ["networking", "network", "afterwork", "meetup", "mixer", "brunch", "terraza", "encuentro"],
    "Charla o mesa redonda": ["charla", "talk", "ponencia", "mesa redonda", "panel", "conferencia", "keynote", "foro"],
    "Taller o formación": ["taller", "workshop", "masterclass", "curso", "bootcamp", "formacion", "training", "hands-on"],
    "Hackathon": ["hackathon", "hackaton", "game jam"],
    "Congreso o feria": ["congreso", "summit", "conference", "feria", r"\bexpo\b", "festival", "cumbre", r"\bdays?\b"],
    "Demo day o pitch": ["demo day", "demos", "pitch", "foro de inversion"],
}

# Palabras que indican que NO es un evento tech aunque aparezca alguna palabra clave
NEGATIVAS = [
    "yoga", "meditaci", "meditation", "karaoke", "flamenco", "nochevieja", "new year", "nochebuena", "tapas",
    "joyeria", "collar", "beerpong", "open bar", "gala navide", "planetari", "astronom", "paciente", "solstic",
    "ritual", "apegos", "toastmasters", "oratoria", "public speaking", "inmobiliari", "real estate", "fiesta",
    "party", "secret santa", "cata de vino", "vino", "curso gratuito", "curso online gratuito", "titulo oficial",
    "alumni reunion", "almacen de productos quimicos", "contabilidad", "auditoria medioambiental", "cuentacuentos",
    "cuentina", "concierto", "property", "propiedades", "free coworking", "coworking day", "coworking session", "dj ", "teatro", "psicoterapia", "coaching de vida", "job fair", "feria de empleo",
]


def _coinciden(patrones: list[str], texto: str) -> int:
    return sum(1 for p in patrones if re.search(p if p.startswith(r"\b") or "\\" in p else re.escape(p), texto))


# Espacios del ecosistema: un evento allí suele ser relevante
LUGARES_TECH = [
    "innsomnia", "lanzadera", "terminal hub", "base 2", "base one", "gohub", "marina de empresas", "las naves",
    "ulab", "espaitec", "distrito digital", "parque cientifico", "parc cientific", "ciudad politecnica",
    "ceei", "demium", "wayra", "flywire",
]


def temas_y_formatos(titulo: str, descripcion: str, organizador: str = "", lugar: str = "") -> tuple[list[str], list[str], int]:
    t = sin_acentos(titulo)
    d = sin_acentos(descripcion[:1500])
    o = sin_acentos(organizador or "")
    temas, puntos, debiles = [], 0, []
    for tema, pats in TEMAS.items():
        en_titulo, en_desc, en_org = _coinciden(pats, t), _coinciden(pats, d), _coinciden(pats, o)
        if en_titulo or en_org or en_desc >= 2:
            temas.append(tema)
        elif en_desc:
            debiles.append(tema)
        puntos += 3 * en_titulo + 3 * min(en_org, 1) + min(en_desc, 3)
    if any(x in sin_acentos(lugar or "") for x in LUGARES_TECH):
        puntos += 2
    if not temas and puntos > 0:
        temas = debiles[:2]
    formatos = [f for f, pats in FORMATOS.items() if _coinciden(pats, t) or _coinciden(pats, d[:400])]
    neg_t, neg_d = _coinciden(NEGATIVAS, t), _coinciden(NEGATIVAS, d)
    puntos -= 6 * neg_t + 2 * neg_d
    if neg_t:
        puntos = min(puntos, -1)  # una palabra negativa en el título descarta el evento (salvo fuentes de confianza alta)
    # "Tecnología e innovación" es genérico: solo si no hay otro tema más concreto
    if len(temas) > 1 and "Tecnología e innovación" in temas:
        temas.remove("Tecnología e innovación")
    return temas, formatos[:2], puntos


# ───────────────────────── Idioma ─────────────────────────

_EN = {"the", "and", "for", "with", "you", "your", "join", "our", "how", "what", "event", "we", "to", "of", "is"}
_ES = {"el", "la", "los", "las", "y", "para", "con", "tu", "de", "del", "que", "una", "evento", "en", "por", "es"}


def idioma(titulo: str, descripcion: str) -> str:
    palabras = re.findall(r"[a-záéíóúñ]+", (titulo + " " + titulo + " " + descripcion[:600]).lower())
    en = sum(w in _EN for w in palabras)
    es = sum(w in _ES for w in palabras)
    return "en" if en > es * 1.2 else "es"


# ───────────────────────── IA (opcional) ─────────────────────────

def clasificar_con_ia(pendientes: list[dict], cache: dict) -> None:
    """Para eventos dudosos, pregunta a Claude si son relevantes. Solo si hay ANTHROPIC_API_KEY.
    Guarda la respuesta en `cache` (id → {relevante, temas}) para no volver a preguntar."""
    clave = os.environ.get("ANTHROPIC_API_KEY")
    if not clave:
        return
    modelo = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")
    nuevos = [e for e in pendientes if e["id"] not in cache]
    temas_validos = list(TEMAS)
    for i in range(0, len(nuevos), 30):
        lote = nuevos[i : i + 30]
        lista = "\n".join(
            f'- id={e["id"]} | {e["titulo"]} | org: {e.get("organizador") or "?"} | {e["descripcion"][:300]}'
            for e in lote
        )
        prompt = (
            "Eres el editor del calendario de eventos tech de Startup Valencia (ecosistema startup y tecnológico "
            "de la Comunitat Valenciana). Para cada evento decide si encaja: eventos de tecnología, software, IA, "
            "datos, startups, emprendimiento tecnológico, inversión, innovación digital o comunidades tech. "
            "NO encajan: ocio, fiestas, bienestar, cursos genéricos de empleo, inmobiliario, ventas o eventos "
            "sociales sin componente tech.\n"
            f"Temas posibles: {temas_validos}.\n"
            'Responde solo con JSON: [{"id": "...", "relevante": true/false, "temas": ["..."]}]\n\n' + lista
        )
        try:
            r = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": clave, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={"model": modelo, "max_tokens": 4000, "messages": [{"role": "user", "content": prompt}]},
                timeout=90,
            )
            r.raise_for_status()
            texto = r.json()["content"][0]["text"]
            datos = json.loads(texto[texto.find("[") : texto.rfind("]") + 1])
            for d in datos:
                cache[str(d["id"])] = {
                    "relevante": bool(d.get("relevante")),
                    "temas": [t for t in d.get("temas", []) if t in temas_validos],
                }
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠ Clasificación con IA no disponible en este lote: {e}")
