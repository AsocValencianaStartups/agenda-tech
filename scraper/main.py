"""Recoge los eventos de todas las fuentes y genera data/events.json, data/events.ics y data/estado.json.

Uso:  python -m scraper.main
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from pathlib import Path

import yaml

from .clasificar import clasificar_con_ia, idioma, sin_acentos, temas_y_formatos, ubicar
from .fetchers import LECTORES, TZ
from . import ia
from .traducir import traducir

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data"
MESES_VISTA = 12          # hasta cuándo se muestran eventos futuros
UMBRAL_TECH = 3           # puntos mínimos del filtro por palabras clave


def cargar_json(ruta: Path, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return defecto


def id_evento(titulo: str, inicio: datetime) -> str:
    base = re.sub(r"[^a-z0-9]+", " ", sin_acentos(titulo)).strip() + "|" + inicio.astimezone(TZ).strftime("%Y-%m-%d")
    return hashlib.sha1(base.encode()).hexdigest()[:12]


_RELLENO = re.compile(
    r"^\s*((m[aá]s informaci[oó]n|toda la informaci[oó]n y la inscripci[oó]n|inscr[ií]bete|inscribirse|"
    r"registrarse|reg[ií]strate|more info|info)( aqu[ií])?[\s!:.,]*(https?://\S+)?[\s!:.,]*)+",
    re.I,
)


# «… Más información aquí» al final (era un enlace): se quita
_RELLENO_FINAL = re.compile(
    r"[\s:,-]*(m[aá]s informaci[oó]n|inscr[ií]bete|reg[ií]strate|more info|register here|sign up)( aqu[ií]| here)?[\s!:.,]*(https?://\S+)?[\s!:.,]*$",
    re.I,
)


# Emojis y pictogramas (el traductor los convierte en palabras sin sentido y no encajan con el estilo de la web)
_EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002B00-\U00002BFF\U0001F900-\U0001F9FF"
    "\U00002190-\U000021FF\U00002300-\U000023FF\U0000FE0F\U0000200D\U000020E3\U000E0020-\U000E007F]+"
)
# Nunca enlaces en las descripciones: URLs, dominios sueltos, emails y su etiqueta («Website:», «Grupo de WhatsApp:»…)
_ETIQUETA = r"(?:(?:sitio )?web(?:site)?|p[aá]gina web|grupo(?: de)? whatsapp|whatsapp(?: group)?|telegram|discord|link|enlace|url|inscripci[oó]n|registro|registration|tickets?|entradas|m[aá]s info(?:rmaci[oó]n)?|more info|info)\s*:?\s*"
_ENLACE = re.compile(
    rf"(?:{_ETIQUETA})?(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+\.[\w.]+"
    r"|\b[a-z][\w-]*(?:\.[\w-]+)*\.[a-z]{2,6}/\S*"                                  # dominio con ruta: lu.ma/abc
    r"|\b[a-z][\w-]*(?:\.[\w-]+)*\.(?:com|es|org|net|io|eu|dev|tech|app|co|me|ly|gl|ai|ma|link|info|cat)\b)",
    re.I,
)
# Lo que queda colgando delante del enlace quitado: «Más info en», «escríbenos a», «visit», «o»…
_ANTES_ENLACE = re.compile(
    r"(?:\b(?:m[aá]s info(?:rmaci[oó]n)?|info|escr[ií]be(?:nos)?|contacta(?:nos)?|visita|consulta|s[ií]guenos|"
    r"ap[uú]ntate|inscr[ií]bete|reg[ií]strate|write to|e-?mail|contact(?: us)?|visit|see|follow us|join|ver|"
    r"at|en|a|in|on|via|v[ií]a|o|or|y|and)\b[\s:]*)*\x00",
    re.I,
)


def _quitar_enlaces(frase: str) -> str:
    con = _ENLACE.sub("\x00", frase)
    if "\x00" not in con:
        return frase
    sin = re.sub(r"\s+", " ", _ANTES_ENLACE.sub(" ", con).replace("\x00", " ")).strip()
    # Frase corta que solo servía para dar el enlace («Regístrate en …», «Más info en …»): fuera entera
    if len(re.findall(r"\w+", sin)) <= 14:
        return ""
    return sin


# Frases con instrucciones de inscripción de una plataforma («RSVP here on Meetup is not enough», «DM the admin…»)
_INSTRUCCIONES = re.compile(
    r"\b(rsvp|dm (?:the|an?) admin|escribe al admin|send (?:a|us a) dm)\b"
    r"|\b(meetup|luma|eventbrite)\b.*\b(regist|inscri|rsvp|link|enlace|confirm|plaza|spot)"
    r"|\b(regist|inscri|rsvp|confirm)\w*\b.*\b(meetup|luma|eventbrite)\b",
    re.I,
)


def limpiar(texto: str) -> str:
    texto = _EMOJI.sub(" ", texto or "")
    frases = re.split(r"(?<=[.!?])\s+|\n+", texto)
    frases = [re.sub(r"^\s*(?:IMPORTANT[EO]?|ATENCI[OÓ]N|NOTE|NOTA)\s*:\s*", "", f) for f in frases if not _INSTRUCCIONES.search(f)]
    texto = " ".join(f for f in (_quitar_enlaces(x) for x in frases) if f.strip())
    texto = re.sub(r"\(\s*(?:ver|see)?\s*\)|\[\s*\]", " ", texto)  # paréntesis que quedan vacíos
    texto = re.sub(r"\s+([,.;:!?])", r"\1", texto)
    texto = re.sub(r"([:;,])\s*(?=[:;,.])", "", texto)
    texto = re.sub(r"\s+", " ", texto).strip(" -–—|:")
    return texto


def resumen(texto: str, n: int = 600) -> str:
    """Descripción corta para la tarjeta. Si es larga, se corta al final de una frase (sin «…» a medias)."""
    texto = limpiar(texto)
    texto = _RELLENO.sub("", texto).strip()
    texto = _RELLENO_FINAL.sub("", texto).strip()
    # Una «descripción» que solo es un nombre (pocas palabras, sin frase) no aporta y a veces es errónea
    if len(re.findall(r"\w+", texto)) <= 9 and not re.search(r"[.!?]", texto):
        return ""
    if len(texto) <= n:
        return texto
    corte = texto[:n]
    fin_frase = max(corte.rfind(". "), corte.rfind("! "), corte.rfind("? "))
    if fin_frase >= n // 3:
        return corte[: fin_frase + 1]
    return corte[: n - 1].rsplit(" ", 1)[0] + "…"


def parecidos(a: dict, b: dict) -> bool:
    if a["inicio"][:10] != b["inicio"][:10]:
        return False
    ta = re.sub(r"[^a-z0-9 ]", "", sin_acentos(a["titulo"]))
    tb = re.sub(r"[^a-z0-9 ]", "", sin_acentos(b["titulo"]))
    return ta == tb or SequenceMatcher(None, ta, tb).ratio() > 0.86 or (len(ta) > 12 and (ta in tb or tb in ta))


def fusionar(principal: dict, otro: dict) -> None:
    for k, v in otro.items():
        if principal.get(k) in (None, "", []) and v not in (None, "", []):
            principal[k] = v
    principal["fuentes"] = sorted(set(principal["fuentes"]) | set(otro["fuentes"]))
    principal["temas"] = list(dict.fromkeys(principal["temas"] + otro["temas"]))


def _fecha(v) -> datetime | None:
    """Acepta fechas de YAML (date) o texto 'AAAA-MM-DD'."""
    if not v:
        return None
    d = v if hasattr(v, "year") else datetime.strptime(str(v), "%Y-%m-%d")
    return datetime(d.year, d.month, d.day, tzinfo=TZ)


def destacados(cfg: dict, ahora: datetime, hasta: datetime) -> list[dict]:
    """Eventos importantes añadidos a mano en sources.yaml (pueden ser fuera de la Comunitat Valenciana).

    No pasan por el filtro tech, ni por el de provincia, ni por la lista de exclusión.
    Los que no tienen fecha («desde» vacío) se ignoran hasta que se publique la fecha.
    """
    salida = []
    for d in cfg.get("destacados") or []:
        inicio = _fecha(d.get("desde"))
        if not d.get("titulo") or not inicio or d.get("activa") is False:
            continue
        fin = (_fecha(d.get("hasta")) or inicio) + timedelta(hours=23, minutes=59)
        if fin < ahora or inicio > hasta:
            continue
        provincia, ciudad = ubicar(d.get("ciudad"), d.get("lugar"), None)
        desc = {"es": (d.get("es") or "").strip(), "en": (d.get("en") or "").strip()}
        salida.append({
            "id": id_evento(d["titulo"], inicio),
            "titulo": d["titulo"],
            "inicio": inicio.isoformat(),
            "fin": fin.isoformat(),
            "todo_el_dia": True,
            "sin_hora": False,
            "url": d.get("url"),
            "descripcion": desc["es"] or desc["en"],
            "organizador": d.get("organizador"),
            "lugar": d.get("lugar"),
            "direccion": None,
            "ciudad": ciudad or d.get("ciudad"),
            "provincia": provincia,
            "modalidad": "presencial",
            "gratis": d.get("gratis"),
            "precio": d.get("precio"),
            "idioma": d.get("idioma", "en"),
            "temas": d.get("temas") or ["Tecnología e innovación"],
            "formato": [],
            "imagen": None,
            "fuentes": ["Destacados (sources.yaml)"],
            "serie": None,
            "destacado": True,
            "_confianza": "alta",
            "_puntos": 99,
            "_tr": {
                "es": {"titulo": d.get("titulo_es") or d["titulo"], "descripcion": desc["es"] or desc["en"]},
                "en": {"titulo": d.get("titulo_en") or d["titulo"], "descripcion": desc["en"] or desc["es"]},
            },
        })
    return salida


# El evento se llama siempre «VDS», nunca «Valencia Digital Summit»
_VDS = [
    re.compile(r"\bVDS\s*[\(\[]\s*Val[eè]ncia\s+Digital\s+Summit\s*[\)\]]", re.I),
    re.compile(r"\bVal[eè]ncia\s+Digital\s+Summit\s*[\(\[]\s*VDS\s*[\)\]]", re.I),
    re.compile(r"\bVDS\s*[-–—:|·]\s*Val[eè]ncia\s+Digital\s+Summit\b", re.I),
    re.compile(r"\bVal[eè]ncia\s+Digital\s+Summit\s*[-–—:|·]\s*VDS\b", re.I),
    re.compile(r"\bVal[eè]ncia\s+Digital\s+Summit\b", re.I),
]


def solo_vds(texto):
    if not texto:
        return texto
    # «VDS 2027 (Valencia Digital Summit)» → «VDS 2027»
    texto = re.sub(r"(\bVDS(?:\s*'?\d{2,4})?)\s*[\(\[]\s*Val[eè]ncia\s+Digital\s+Summit\s*[\)\]]", r"\1", texto, flags=re.I)
    for patron in _VDS:
        texto = patron.sub("VDS", texto)
    return re.sub(r"\bVDS\s*\(\s*VDS\s*\)", "VDS", texto)


def main(config: Path | None = None, datos: Path | None = None) -> int:
    global DATOS
    if datos:
        DATOS = datos
    cfg = yaml.safe_load((config or RAIZ / "sources.yaml").read_text(encoding="utf-8"))
    excluir = [sin_acentos(x) for x in cfg.get("excluir", [])]
    ahora = datetime.now(TZ)
    desde, hasta = ahora - timedelta(days=1), ahora + timedelta(days=30 * MESES_VISTA)

    estado_prev = {f["nombre"]: f for f in cargar_json(DATOS / "estado.json", {}).get("fuentes", [])}
    cache_ia = cargar_json(DATOS / "cache_clasificacion.json", {})
    estado, candidatos = [], []

    for fuente in cfg["fuentes"]:
        if fuente.get("activa") is False:
            continue
        nombre, tipo = fuente["nombre"], fuente["tipo"]
        print(f"→ {nombre} ({tipo})")
        prev = estado_prev.get(nombre, {})
        try:
            crudos = LECTORES[tipo](fuente, desde, hasta)
            n = len(crudos)
            estado.append({
                "nombre": nombre, "tipo": tipo, "ok": True, "eventos": n, "error": None,
                "ultima_vez_ok": ahora.isoformat(),
                "ultima_vez_con_eventos": ahora.isoformat() if n else prev.get("ultima_vez_con_eventos"),
                "primer_fallo": None,
            })
            print(f"   {n} eventos")
        except Exception as e:  # noqa: BLE001
            estado.append({
                "nombre": nombre, "tipo": tipo, "ok": False, "eventos": 0, "error": str(e)[:300],
                "ultima_vez_ok": prev.get("ultima_vez_ok"),
                "ultima_vez_con_eventos": prev.get("ultima_vez_con_eventos"),
                "primer_fallo": prev.get("primer_fallo") if not prev.get("ok", True) and prev.get("primer_fallo") else ahora.isoformat(),
            })
            print(f"   ✗ ERROR: {e}")
            continue
        for c in crudos:
            c["_fuente"], c["_confianza"] = nombre, fuente.get("confianza", "normal")
        candidatos += crudos

    # ── Normalizar y filtrar ──
    eventos, dudosos = [], []
    for c in candidatos:
        if not c.get("titulo") or not c.get("inicio"):
            continue
        inicio = c["inicio"].astimezone(TZ)
        fin = (c.get("fin") or inicio + timedelta(hours=2)).astimezone(TZ)
        if fin < ahora or inicio > hasta:
            continue                                            # pasado o demasiado lejos
        if re.search(r"\b(cancelad[oa]|cancel·lat|cancell?ed|suspendid[oa]|aplazad[oa]|postponed)\b", sin_acentos(c["titulo"])):
            continue                                            # el título dice que está cancelado
        if c["_confianza"] != "alta" and re.search(r"[\u0400-\u04ff\u0600-\u06ff\u4e00-\u9fff]", c["titulo"]):
            continue                                            # títulos en otros alfabetos (otro público)
        texto_todo = sin_acentos(" ".join(str(c.get(k) or "") for k in ("titulo", "organizador", "descripcion")))
        if any(x in texto_todo for x in excluir):
            continue                                            # lista de exclusión
        provincia, ciudad = ubicar(c.get("ciudad"), c.get("direccion") or c.get("lugar"), c.get("region"))
        online = bool(c.get("online"))
        if not provincia and not online and c["_confianza"] != "alta":
            continue                                            # fuera de la Comunitat Valenciana
        if online and c["_confianza"] != "alta":
            continue                                            # online solo de comunidades conocidas
        temas, formatos, puntos = temas_y_formatos(
            c["titulo"], c.get("descripcion") or "", c.get("organizador") or "",
            " ".join(str(c.get(k) or "") for k in ("lugar", "direccion")),
        )
        ev = {
            "id": id_evento(c["titulo"], inicio),
            "titulo": re.sub(r"\s+", " ", _EMOJI.sub(" ", c["titulo"])).strip(" -–—|"),
            "inicio": inicio.isoformat(),
            "fin": fin.isoformat() if c.get("fin") else None,
            "todo_el_dia": bool(c.get("todo_el_dia")),
            "sin_hora": bool(c.get("sin_hora")),
            "url": c.get("url"),
            "descripcion": resumen(c.get("descripcion") or ""),
            "organizador": c.get("organizador"),
            "lugar": c.get("lugar"),
            "direccion": c.get("direccion"),
            "ciudad": ciudad,
            "provincia": provincia,
            "modalidad": "online" if online else "presencial",
            "gratis": c.get("gratis"),
            "precio": c.get("precio"),
            "idioma": idioma(c["titulo"], c.get("descripcion") or ""),
            "temas": temas or (["Tecnología e innovación"] if c["_confianza"] == "alta" else []),
            "formato": formatos,
            "imagen": c.get("imagen"),
            "fuentes": [c["_fuente"]],
            "serie": c.get("serie"),
            "_confianza": c["_confianza"],
            "_puntos": puntos,
        }
        if ev["gratis"] is None and re.search(r"\b(gratis|gratuit[oa]|free|entrada libre)\b", texto_todo):
            ev["gratis"] = True
        if c["_confianza"] == "alta" or puntos >= UMBRAL_TECH + 3:
            eventos.append(ev)
        elif puntos >= 0:
            dudosos.append(ev)

    # ── Dudosos: IA si hay clave; si no, umbral de palabras clave ──
    clasificar_con_ia(dudosos, cache_ia)
    for ev in dudosos:
        veredicto = cache_ia.get(ev["id"])
        if veredicto is not None:
            if veredicto["relevante"]:
                ev["temas"] = veredicto["temas"] or ev["temas"]
                eventos.append(ev)
        elif ev["_puntos"] >= UMBRAL_TECH and ev["temas"]:
            eventos.append(ev)

    # ── Eventos destacados añadidos a mano (van primero: ganan si hay duplicado) ──
    eventos = destacados(cfg, ahora, hasta) + eventos

    # ── Quitar duplicados (el mismo evento publicado en varias plataformas) ──
    eventos.sort(key=lambda e: (e["inicio"], not e.get("destacado"), e["_confianza"] != "alta"))
    unicos: list[dict] = []
    for ev in eventos:
        igual = next((u for u in unicos if parecidos(u, ev)), None)
        if igual:
            fusionar(igual, ev)
        else:
            unicos.append(ev)
    for ev in unicos:
        ev.pop("_confianza", None)
        ev.pop("_puntos", None)

    # ── Traducir títulos y descripciones (página en español / página en inglés) ──
    # El título es el nombre que le da el organizador: no se traduce nunca.
    # Las descripciones solo se traducen con Claude (ANTHROPIC_API_KEY); el traductor gratuito daba textos
    # sin sentido, así que sin clave cada evento sale con su texto original en las dos páginas.
    # 1) traducciones revisadas a mano (traducciones.yaml)  2) Claude, si hay clave  3) texto original
    from .traducir import clave
    revisadas = yaml.safe_load((RAIZ / "traducciones.yaml").read_text(encoding="utf-8")) if (RAIZ / "traducciones.yaml").exists() else {}
    revisadas = revisadas or {}
    cache_tr = cargar_json(DATOS / "cache_traducciones.json", {})
    pendientes = [e for e in unicos if "_tr" not in e and clave(e["titulo"], e.get("descripcion") or "") not in revisadas]
    if ia.disponible() and pendientes:
        traducir(pendientes, cache_tr)
    sin_traducir = []
    for ev in unicos:
        tr = ev.pop("_tr", None)
        if tr:                                                  # destacados: textos ya escritos en ES y EN
            ev["es"], ev["en"] = tr["es"], tr["en"]
            continue
        k = clave(ev["titulo"], ev.get("descripcion") or "")
        original = {"titulo": ev["titulo"], "descripcion": ev.get("descripcion") or ""}
        if k in revisadas:
            ev["es"], ev["en"] = dict(revisadas[k]["es"]), dict(revisadas[k]["en"])
        elif ia.disponible() and ev.get("es") and ev.get("en"):
            ev["es"] = {"titulo": ev["es"]["titulo"], "descripcion": limpiar(ev["es"]["descripcion"])}
            ev["en"] = {"titulo": ev["en"]["titulo"], "descripcion": limpiar(ev["en"]["descripcion"])}
        else:
            ev["es"], ev["en"] = dict(original), dict(original)
            sin_traducir.append((k, ev["titulo"]))
    if sin_traducir:
        print(f"\n  ℹ {len(sin_traducir)} eventos sin traducción revisada (salen en su idioma original):")
        for k, t in sin_traducir:
            print(f"     {k}  {t}")

    # ── Enlaces rotos: si la página del evento no existe, se muestra «Más info próximamente» ──
    comprobar_enlaces(unicos)

    for ev in unicos:
        for obj in (ev, ev.get("es") or {}, ev.get("en") or {}):
            for k in ("titulo", "descripcion"):
                if obj.get(k):
                    obj[k] = solo_vds(obj[k])

    # ── Guardar ──
    DATOS.mkdir(exist_ok=True)
    (DATOS / "cache_traducciones.json").write_text(json.dumps(cache_tr, ensure_ascii=False), encoding="utf-8")
    salida = {"generado": ahora.isoformat(), "total": len(unicos), "eventos": unicos}
    (DATOS / "events.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    (DATOS / "events.ics").write_bytes(generar_ics(unicos))
    (DATOS / "estado.json").write_text(
        json.dumps({"generado": ahora.isoformat(), "fuentes": estado}, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    (DATOS / "cache_clasificacion.json").write_text(json.dumps(cache_ia, ensure_ascii=False), encoding="utf-8")
    print(f"\n✓ {len(unicos)} eventos publicados ({len(candidatos)} leídos de {len(estado)} fuentes)")
    return 0


_SIN_INFO = re.compile(r"preview is not available", re.I)     # fichas vacías de dev.events


def comprobar_enlaces(eventos: list[dict]) -> None:
    """Quita el enlace de los eventos cuya página no existe (404/410) o es una ficha vacía.
    Si una web no responde o bloquea a los robots (403, 429…), el enlace se mantiene: no se sabe si está roto."""
    from .fetchers import _session

    vistos: dict[str, bool] = {}
    for ev in eventos:
        url = ev.get("url")
        if not url or ev.get("destacado"):
            continue
        if url not in vistos:
            roto, motivo = False, ""
            try:
                r = _session.get(url, timeout=20, allow_redirects=True)
                if r.status_code in (404, 410):
                    roto, motivo = True, f"HTTP {r.status_code}"
                elif r.ok and _SIN_INFO.search(r.text[:200000]):
                    roto, motivo = True, "ficha sin información"
            except Exception:  # noqa: BLE001
                pass
            vistos[url] = roto
            if roto:
                print(f"   ✗ enlace roto ({motivo}), se quita: {url}")
        if vistos[url]:
            ev["url"] = None


def generar_ics(eventos: list[dict]) -> bytes:
    from icalendar import Calendar, Event

    cal = Calendar()
    cal.add("prodid", "-//Startup Valencia//Calendario tech Comunitat Valenciana//ES")
    cal.add("version", "2.0")
    cal.add("x-wr-calname", "Eventos tech · Comunitat Valenciana")
    cal.add("x-wr-timezone", "Europe/Madrid")
    for e in eventos:
        v = Event()
        v.add("uid", f"{e['id']}@startupvalencia.org")
        inicio = datetime.fromisoformat(e["inicio"])
        if e["todo_el_dia"]:
            v.add("dtstart", inicio.date())
            if e.get("fin"):                                    # eventos de varios días
                v.add("dtend", datetime.fromisoformat(e["fin"]).date() + timedelta(days=1))
        else:
            v.add("dtstart", inicio)
            v.add("dtend", datetime.fromisoformat(e["fin"]) if e["fin"] else inicio + timedelta(hours=2))
        v.add("summary", e["titulo"])
        lugar = ", ".join(x for x in (e.get("lugar"), e.get("ciudad")) if x) or ("Online" if e["modalidad"] == "online" else "")
        if lugar:
            v.add("location", lugar)
        if e.get("url"):
            v.add("url", e["url"])
        v.add("description", (e.get("descripcion") or "") + (f"\n\n{e['url']}" if e.get("url") else ""))
        cal.add_component(v)
    return cal.to_ical()


if __name__ == "__main__":
    sys.exit(main())
