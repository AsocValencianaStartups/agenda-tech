"""Lectores de cada tipo de fuente.

Cada lector devuelve una lista de diccionarios "crudos" con la misma forma:
    titulo, inicio (datetime con zona), fin (datetime o None), todo_el_dia,
    url, descripcion, organizador, lugar, direccion, ciudad, online (bool o None),
    imagen, gratis (bool o None), precio (texto o None)
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests
from dateutil import parser as dtparser

TZ = ZoneInfo("Europe/Madrid")
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 CalendarioTechCV/1.0 (+https://startupvalencia.org/calendar/)"
)

_session = requests.Session()
_session.headers.update({"User-Agent": UA, "Accept-Language": "es-ES,es;q=0.9,en;q=0.8"})


def http_get(url: str, *, as_json: bool = False, intentos: int = 3):
    ultimo = None
    for i in range(intentos):
        try:
            r = _session.get(url, timeout=30)
            if r.status_code == 429 or r.status_code >= 500:
                raise requests.HTTPError(f"HTTP {r.status_code}")
            r.raise_for_status()
            return r.json() if as_json else r.text
        except Exception as e:  # noqa: BLE001
            ultimo = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"No se pudo leer {url}: {ultimo}")


# ───────────────────────── utilidades ─────────────────────────

_TAG = re.compile(r"<[^>]+>")
_URL = re.compile(r"https?://[^\s\"'<>)\]]+")


def html_a_texto(s: str | None) -> str:
    if not s:
        return ""
    s = re.sub(r"<br\s*/?>|</p>|</li>", "\n", s, flags=re.I)
    s = _TAG.sub(" ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()


def markdown_a_texto(s: str | None) -> str:
    if not s:
        return ""
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)  # enlaces
    s = re.sub(r"[*_#>`]+", "", s)
    return re.sub(r"\s+", " ", s).strip()


def primer_enlace(*textos: str | None) -> str | None:
    for t in textos:
        if not t:
            continue
        m = re.search(r'href="([^"]+)"', t)
        if m:
            return html.unescape(m.group(1))
        m = _URL.search(t)
        if m:
            return m.group(0).rstrip(".,;")
    return None


def a_datetime(v) -> tuple[datetime | None, bool]:
    """Convierte cualquier fecha a datetime con zona. Devuelve (fecha, es_todo_el_dia)."""
    if v is None or v == "":
        return None, False
    if isinstance(v, datetime):
        return (v if v.tzinfo else v.replace(tzinfo=TZ)), False
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day, tzinfo=TZ), True
    s = str(v).strip()
    try:
        d = dtparser.isoparse(s)
    except ValueError:
        d = dtparser.parse(s)
    todo_dia = len(s) <= 10  # "2026-12-29"
    # "2027-02-04T00:00:00Z" suele ser una fecha sin hora: se trata como día completo en hora de Valencia
    if not todo_dia and d.tzinfo and d.utcoffset() == timedelta(0) and (d.hour, d.minute, d.second) == (0, 0, 0):
        return datetime(d.year, d.month, d.day, tzinfo=TZ), True
    return (d if d.tzinfo else d.replace(tzinfo=TZ)), todo_dia


def evento(**kw) -> dict:
    base = dict(
        titulo=None, inicio=None, fin=None, todo_el_dia=False, url=None, descripcion="",
        organizador=None, lugar=None, direccion=None, ciudad=None, region=None, online=None,
        imagen=None, gratis=None, precio=None, sin_hora=False, serie=None,
    )
    base.update(kw)
    return base


# ───────────────────────── iCal ─────────────────────────

def leer_ical(fuente: dict, desde: datetime, hasta: datetime) -> list[dict]:
    import icalendar
    import recurring_ical_events

    texto = http_get(fuente["url"])
    cal = icalendar.Calendar.from_ical(texto)
    con_repeticion = {str(c.get("UID")) for c in cal.walk("VEVENT") if c.get("RRULE")}
    salida = []
    for comp in recurring_ical_events.of(cal).between(desde, hasta):
        if str(comp.get("STATUS", "")).upper() == "CANCELLED":
            continue  # cancelado por el organizador
        inicio, todo_dia = a_datetime(comp.decoded("DTSTART") if comp.get("DTSTART") else None)
        if not inicio:
            continue
        fin = None
        if comp.get("DTEND"):
            fin, _ = a_datetime(comp.decoded("DTEND"))
        desc_html = str(comp.get("DESCRIPTION", "") or "")
        loc = str(comp.get("LOCATION", "") or "").strip()
        url = str(comp.get("URL", "") or "").strip() or primer_enlace(desc_html)
        lugar = loc.split(",")[0].strip() if loc else None
        es_online = None
        if loc and re.search(r"^(online|virtual|zoom|google meet|teams)\b", loc, re.I):
            es_online, lugar = True, None
        salida.append(evento(
            titulo=str(comp.get("SUMMARY", "")).strip(),
            inicio=inicio, fin=fin, todo_el_dia=todo_dia, url=url,
            descripcion=html_a_texto(desc_html), lugar=lugar, direccion=loc or None,
            online=es_online,
            # Eventos que se repiten (p. ej. cada mes): el panel muestra solo la próxima fecha
            serie=hashlib.sha1(str(comp.get("UID")).encode()).hexdigest()[:10]
            if str(comp.get("UID")) in con_repeticion else None,
        ))
    return salida


# ───────────────────────── Luma ─────────────────────────

def leer_luma_cercanos(fuente: dict, desde: datetime, hasta: datetime) -> list[dict]:
    base = (
        "https://api.lu.ma/discover/get-paginated-events"
        f"?latitude={fuente['lat']}&longitude={fuente['lon']}&pagination_limit=50"
    )
    salida, cursor = [], None
    for _ in range(8):
        url = base + (f"&pagination_cursor={requests.utils.quote(cursor)}" if cursor else "")
        datos = http_get(url, as_json=True)
        for e in datos.get("entries", []):
            ev = e.get("event") or {}
            geo = ev.get("geo_address_info") or {}
            loc_es = (geo.get("localized") or {}).get("es") or {}
            tic = e.get("ticket_info") or {}
            precio = None
            if tic.get("price") and tic["price"].get("cents") is not None:
                precio = f"{tic['price']['cents'] / 100:.0f} {tic['price'].get('currency', 'EUR').upper()}"
            cal = e.get("calendar") or {}
            organizador = None if cal.get("is_personal") else cal.get("name")
            if not organizador:
                hosts = [h.get("name") for h in (e.get("hosts") or []) if h.get("name")]
                organizador = ", ".join(hosts[:2]) or None
            salida.append(evento(
                titulo=ev.get("name"),
                inicio=a_datetime(ev.get("start_at"))[0],
                fin=a_datetime(ev.get("end_at"))[0],
                url=f"https://luma.com/{ev.get('url')}" if ev.get("url") else None,
                organizador=organizador,
                lugar=geo.get("address"),
                direccion=loc_es.get("full_address") or geo.get("full_address"),
                ciudad=geo.get("city"), region=geo.get("region"),
                online=ev.get("location_type") == "online",
                imagen=ev.get("cover_url"),
                gratis=tic.get("is_free"), precio=precio,
            ))
        if not datos.get("has_more") or not datos.get("next_cursor"):
            break
        cursor = datos["next_cursor"]
    return salida


# ───────────────────────── Meetup ─────────────────────────

def _apollo(html_txt: str) -> dict:
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html_txt, re.S)
    if not m:
        raise RuntimeError("La página de Meetup no trae datos (__NEXT_DATA__); puede haber cambiado su formato")
    return json.loads(m.group(1)).get("props", {}).get("pageProps", {}).get("__APOLLO_STATE__", {}) or {}


def _meetup_eventos(estado: dict) -> list[dict]:
    def ref(v):
        return estado.get(v["__ref"]) if isinstance(v, dict) and "__ref" in v else v

    salida = []
    for clave, v in estado.items():
        if not clave.startswith("Event:") or not v.get("title") or not v.get("dateTime"):
            continue
        if str(v.get("status", "")).upper() in ("CANCELLED", "CANCELED", "DELETED"):
            continue  # cancelado por el organizador
        ven = ref(v.get("venue")) or {}
        grp = ref(v.get("group")) or {}
        foto = ref(v.get("featuredEventPhoto")) or ref(v.get("displayPhoto")) or {}
        fee = v.get("feeSettings")
        online = bool(v.get("isOnline")) or v.get("eventType") == "ONLINE"
        salida.append(evento(
            titulo=v["title"],
            inicio=a_datetime(v["dateTime"])[0],
            fin=a_datetime(v.get("endTime"))[0],
            url=v.get("eventUrl"),
            descripcion=markdown_a_texto(v.get("description")),
            organizador=grp.get("name"),
            lugar=None if online else ven.get("name"),
            direccion=None if online else ven.get("address"),
            ciudad=None if online else (ven.get("city") or grp.get("city")),
            online=online,
            imagen=foto.get("highResUrl") or foto.get("baseUrl"),
            gratis=(fee is None) or (fee.get("amount") in (0, None)),
            precio=f"{fee['amount']:g} {fee.get('currency', 'EUR')}" if fee and fee.get("amount") else None,
        ))
    return salida


def leer_meetup_grupo(fuente: dict, desde, hasta) -> list[dict]:
    return _meetup_eventos(_apollo(http_get(f"https://www.meetup.com/{fuente['grupo']}/events/?type=upcoming")))


def leer_meetup_buscar(fuente: dict, desde, hasta) -> list[dict]:
    url = (
        "https://www.meetup.com/find/?source=EVENTS&eventType=inPerson"
        f"&location={requests.utils.quote(fuente['ubicacion'])}&categoryId={fuente['categoria']}"
    )
    return _meetup_eventos(_apollo(http_get(url)))


# ───────────────────────── schema.org (Eventbrite y webs) ─────────────────────────

def _recorrer_jsonld(nodo, salida):
    if isinstance(nodo, list):
        for n in nodo:
            _recorrer_jsonld(n, salida)
    elif isinstance(nodo, dict):
        tipo = nodo.get("@type")
        tipos = tipo if isinstance(tipo, list) else [tipo]
        if any(isinstance(t, str) and t.endswith("Event") for t in tipos) and nodo.get("startDate"):
            salida.append(nodo)
            return
        for k in ("@graph", "itemListElement", "item", "event", "events", "subEvent"):
            if k in nodo:
                _recorrer_jsonld(nodo[k], salida)


def _completar_desde_ficha(ev: dict) -> None:
    """Las páginas de listado de Eventbrite solo dan el día (sin hora ni precio).
    La ficha de cada evento sí trae la hora exacta y el precio: se completan desde ahí."""
    try:
        ficha = next(iter(leer_jsonld({"url": ev["url"], "_ficha": True}, None, None)), None)
    except Exception as e:  # noqa: BLE001
        print(f"   (no se pudo leer la ficha {ev['url']}: {e})")
        return
    if not ficha or not ficha.get("inicio"):
        return
    if ev.get("sin_hora") and not ficha.get("sin_hora") and ficha["inicio"].date() == ev["inicio"].date():
        ev.update(inicio=ficha["inicio"], fin=ficha.get("fin"), todo_el_dia=False, sin_hora=False)
    if ev.get("gratis") is None and ficha.get("gratis") is not None:
        ev.update(gratis=ficha["gratis"], precio=ficha.get("precio"))


def leer_jsonld(fuente: dict, desde, hasta) -> list[dict]:
    texto = http_get(fuente["url"])
    bloques = re.findall(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', texto, re.S | re.I)
    nodos: list[dict] = []
    for b in bloques:
        try:
            _recorrer_jsonld(json.loads(b.strip()), nodos)
        except json.JSONDecodeError:
            continue
    salida = []
    for e in nodos:
        if re.search(r"Cancelled|Postponed", str(e.get("eventStatus", "")), re.I):
            continue  # cancelado o aplazado sin fecha
        loc = e.get("location") or {}
        if isinstance(loc, list):
            loc = loc[0] if loc else {}
        dirc = loc.get("address") or {}
        if isinstance(dirc, str):
            dirc = {"streetAddress": dirc}
        modo = str(e.get("eventAttendanceMode", ""))
        online = "Online" in modo and "Mixed" not in modo or loc.get("@type") == "VirtualLocation"
        ofertas = e.get("offers") or {}
        if isinstance(ofertas, list):
            ofertas = ofertas[0] if ofertas else {}
        gratis, precio = None, None
        if e.get("isAccessibleForFree") is True:
            gratis = True
        p = ofertas.get("price") or ofertas.get("lowPrice")
        if p not in (None, ""):
            try:
                gratis = float(p) == 0
                precio = None if gratis else f"{float(p):g} {ofertas.get('priceCurrency', 'EUR')}"
            except ValueError:
                pass
        img = e.get("image")
        if isinstance(img, list):
            img = img[0] if img else None
        if isinstance(img, dict):
            img = img.get("url")
        org = e.get("organizer")
        if isinstance(org, list):
            org = org[0] if org else None
        inicio, todo_dia = a_datetime(e.get("startDate"))
        fin, fin_dia = a_datetime(e.get("endDate"))
        if fin and fin_dia:
            fin = fin + timedelta(days=1) - timedelta(seconds=1)  # fin del último día
        if todo_dia and fin and fin.date() == inicio.date():
            fin = None
        partes = [dirc.get("streetAddress"), dirc.get("postalCode"), dirc.get("addressLocality")]
        salida.append(evento(
            titulo=html.unescape(str(e.get("name", ""))).strip(),
            inicio=inicio, fin=fin, todo_el_dia=todo_dia, sin_hora=todo_dia,
            url=e.get("url") or fuente["url"],
            descripcion=html_a_texto(e.get("description")),
            organizador=(org or {}).get("name") if isinstance(org, dict) else org,
            lugar=None if online else loc.get("name"),
            direccion=", ".join(x for x in partes if x) or None,
            ciudad=dirc.get("addressLocality"), region=dirc.get("addressRegion"),
            online=online, imagen=img, gratis=gratis, precio=precio,
        ))
    if fuente.get("_ficha"):
        if salida and salida[0]["gratis"] is None and re.search(r'"isFree"\s*:\s*true', texto):
            salida[0]["gratis"] = True
        return salida
    fichas = [ev for ev in salida if ev.get("url") and "eventbrite." in ev["url"] and (ev["sin_hora"] or ev["gratis"] is None)]
    for ev in fichas[:60]:
        _completar_desde_ficha(ev)
    return salida


LECTORES = {
    "ical": leer_ical,
    "luma_cercanos": leer_luma_cercanos,
    "meetup_grupo": leer_meetup_grupo,
    "meetup_buscar": leer_meetup_buscar,
    "eventbrite": leer_jsonld,
    "web": leer_jsonld,
}
