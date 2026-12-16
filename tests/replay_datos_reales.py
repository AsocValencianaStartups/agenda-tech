"""Pasa por todo el proceso una copia de datos reales recogidos el 15/12/2026 (sin conexión).

Sirve para comprobar que leer → filtrar → etiquetar → quitar duplicados funciona,
y genera data/ con una muestra real para enseñar el panel.

Uso:  python -m tests.replay_datos_reales
"""
from __future__ import annotations

import json
from pathlib import Path

from scraper import fetchers, main as principal

RAIZ = Path(__file__).resolve().parent.parent

# ── 1. Calendario de Startup Valencia (iCal real, extracto) ──
ICS = r"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Google Inc//Google Calendar 70.9054//EN
X-WR-CALNAME:Tech Events Comunidad Valenciana
X-WR-TIMEZONE:Europe/Madrid
BEGIN:VEVENT
DTSTART;TZID=Europe/Madrid:20251217T170000
DTEND;TZID=Europe/Madrid:20251217T183000
RRULE:FREQ=MONTHLY;BYDAY=3WE
SUMMARY:Foro de Inversión de Angels
LOCATION:Lanzadera\, La Marina de\, Edificio Lanzadera\, C. Mlle. de la Aduana\, s/n\, Poblados Marítimos\, 46024 Valencia\, España
DESCRIPTION:<p>El Foro de Inversión de Angels es una cita de inversión mensual y gratuita. Un comité de inversión profesional selecciona 5 startups de Lanzadera para presentar sus empresas y necesidades.</p><p>Se celebra el tercer miércoles de cada mes.</p>
UID:foro-angels@google.com
END:VEVENT
BEGIN:VEVENT
DTSTART:20261216T080000Z
DTEND:20261216T130000Z
SUMMARY:EDOS 2026: València acoge la cumbre europea de operadores de drones y nuevas tecnologías
LOCATION:Feria Valencia\, Av. de les Fires\, s/n\, Pobles de l'Oest\, 46035 València\, Valencia\, España
DESCRIPTION:<p><a href="https://europeandroneoperatorsummit.com/entradas" target="_blank"><b>Más información</b></a></p><p>Los próximos 16 y 17 de diciembre de 2026\, Feria Valencia acogerá el European Drone Operators Summit.</p>
UID:edos@google.com
END:VEVENT
BEGIN:VEVENT
DTSTART:20261216T090000Z
DTEND:20261216T123000Z
SUMMARY:Horizonte Tech 2026
LOCATION:Innsomnia Group\, C. de la Travesía\, 15b\, base 2\, Poblados Marítimos\, 46024 Valencia\, España
DESCRIPTION:<a href="https://ceeivalencia.emprenemjunts.es/?op=14&amp;n=27558">Mas información aquí!</a><br><br>Veremos usos de tecnología (que desconocíamos) aplicados a las startups. Desde <b>cómo se usa la IA en el fútbol</b>.
UID:horizonte@google.com
END:VEVENT
BEGIN:VEVENT
DTSTART:20270315T080000Z
DTEND:20270315T130000Z
SUMMARY:Horizonte Tech\, Innovation DAY
LOCATION:Huerto del Gato\, Cam. del Gato\, 03203 Elche\, Alicante\, España
DESCRIPTION:<a href="https://ceeielche.emprenemjunts.es/?op=14&amp;n=27691">Registrarse aquí!</a><br><br>Un encuentro dedicado a la innovación que tiene como objetivo mostrar cómo el conocimiento y la tecnología se convierten en soluciones.
UID:horizonte-elche@google.com
END:VEVENT
BEGIN:VEVENT
DTSTART:20270617T170000Z
DTEND:20270617T200000Z
SUMMARY:Startup Valencia 10th Anniversary
LOCATION:Base 2\, C. de la Travesía\, 15B\, Poblados Marítimos\, 46024 Valencia\, España
UID:sv10@google.com
END:VEVENT
BEGIN:VEVENT
DTSTART:20261215T083000Z
DTEND:20261215T130000Z
SUMMARY:Demos de IA
LOCATION:The Terminal Hub\, C. de la Travesía\, Poblados Marítimos\, 46024 Valencia\, España
DESCRIPTION:<p>Toda la información y la inscripción\, aquí: <a href="https://modobuilder.es/demos-ia">https://modobuilder.es/demos-ia</a></p><p>Empresas reales enseñando en directo cómo usan la IA por dentro.</p>
UID:demos-ia@google.com
END:VEVENT
END:VCALENDAR
"""

# ── 2. Luma, eventos cercanos a Valencia y Alicante (extracto real) ──
def _luma(nombre, ini, fin, url, ciudad, lugar, dirc, cal, personal, gratis=True, precio=None, img=None):
    return {"event": {"name": nombre, "start_at": ini, "end_at": fin, "url": url, "location_type": "offline",
                      "cover_url": img, "geo_address_info": {"city": ciudad, "region": "Comunidad Valenciana",
                      "address": lugar, "localized": {"es": {"full_address": dirc}}}},
            "calendar": {"name": cal, "is_personal": personal}, "hosts": [],
            "ticket_info": {"is_free": gratis, "price": precio}}

LUMA = {"has_more": False, "entries": [
    _luma("Taller de Joyería y Vino", "2026-12-15T17:30:00.000Z", "2026-12-15T20:00:00.000Z", "yhi3lowl", "València", "La Inocente - Healthy Restaurant", "La Inocente - Healthy Restaurant, Pg. de l'Albereda, 15, 46010 València, España", "Personal", True),
    _luma("CONNECT‿Point #10", "2026-12-15T18:00:00.000Z", "2026-12-15T20:00:00.000Z", "8g3es8dd", "València", "Potal’", "Potal’, Av. del Regne de València, 82, L'Eixample, 46005 València, España", "Tech‿Connect Events", False, img="https://images.lumacdn.com/uploads/p2/ffd5023b-4d23-4f31-bf19-c961fbf83c43.jpg"),
    _luma("Whales AI en Criscolor", "2026-12-16T08:30:00.000Z", "2026-12-16T12:30:00.000Z", "d851925e", "Paterna", None, None, "Personal", True, img="https://images.lumacdn.com/uploads/t2/22038966-aa17-447c-b193-9c740df3c704.png"),
    _luma("16/12 👉 MasterClass IA + Sistema Inmobiliario", "2026-12-16T09:00:00.000Z", "2026-12-16T13:00:00.000Z", "k338th5w", "Valencia", None, None, "Personal", True),
    _luma("eXpgo Valencia | Masterclass de IA y networking inmobiliario", "2026-12-16T09:00:00.000Z", "2026-12-16T13:00:00.000Z", "nsoz8uyt", "València", "The Terminal Hub", "The Terminal Hub, C. de la Travesía, 46024 València, España", "Personal", True),
    _luma("Automatiza tu presencia digital", "2026-12-17T17:30:00.000Z", "2026-12-17T19:30:00.000Z", "94q58p9q", "València", "CISMA", "CISMA, C/ de la Trinitat, 10, La Saïdia, 46009 València, España", "Personal", True, img="https://images.lumacdn.com/uploads/dn/64f6e440-06ba-4622-80ea-ec569984d14c.png"),
    _luma("Christmas Sweater Party", "2026-12-18T19:00:00.000Z", "2026-12-18T23:00:00.000Z", "yue6t344", "València", "Noisy Hops", "Noisy Hops, Benimaclet, 46020 València, España", "Noisy Hops", False),
    _luma("Crea tu Collar + Aperitivo", "2026-12-19T11:00:00.000Z", "2026-12-19T12:30:00.000Z", "xo702vkp", "València", "Palacio Santa Clara", "Palacio Santa Clara, 46002 València, España", "Personal", True, False, {"cents": 4000, "currency": "eur"}),
    _luma("Sobreviviend@ ¨El Futuro del Real Estate¨ by Match Owner", "2027-02-11T16:00:00.000Z", "2027-02-11T20:00:00.000Z", "stpsauby", "Valencia", "Base One Events", "Base One Events, C. de la Travesía, s/n, 46024 Valencia, España", "Match Owner presenta", False, False, {"cents": 4900, "currency": "eur"}),
    _luma("Cuentina: El elfo de la Navidad", "2026-12-16T17:00:00.000Z", "2026-12-16T18:00:00.000Z", "6hq1q88z", "Alicante", "Librería 80 Mundos", "Librería 80 Mundos, C. Segura, 22, 03004 Alicante, España", "Chiquiforum", False),
    _luma("Grok Build Hackathon Alicante", "2027-02-20T14:00:00.000Z", "2027-02-20T18:00:00.000Z", "spacexai-yc1v", "Alacant", "ULab", "ULab, Plaça de San Cristóbal, 14, 03002 Alacant, Alicante, España", "SpaceXSI for Alicante, Spain", False, img="https://images.lumacdn.com/api-uploads/53/4a7476b6-a9a2-4d1d-a36f-7b50b4060a11.png"),
]}

# ── 3. Meetup, búsqueda en Valencia y Alicante (extracto real) ──
def _mu(i, titulo, ini, url, grupo, lugar, dirc, ciudad, desc, fee=None, img=None):
    return (f"Event:{i}", {"__typename": "Event", "id": str(i), "title": titulo, "dateTime": ini, "eventType": "PHYSICAL",
            "eventUrl": url, "description": desc, "feeSettings": fee,
            "group": {"name": grupo}, "venue": {"name": lugar, "address": dirc, "city": ciudad},
            "featuredEventPhoto": {"highResUrl": img} if img else None})

MEETUP = dict([
    _mu(1, "Awakatech #31 | Lo que guardan los sistemas y las palabras", "2026-12-17T18:45:00+01:00", "https://www.meetup.com/awakatech/events/317670829/", "Awakatech", "Pl. d'Amèrica, 2", "Pl. d'Amèrica, 2", "València", "¡Cerramos 2026 por todo lo alto con la última edición de #Awakatech del año! Charlas sobre tecnología, sistemas y desarrollo de software.", img="https://secure.meetupstatic.com/photos/event/c/e/e/e/highres_537592974.jpeg"),
    _mu(2, "Martes de puertas abiertas", "2026-12-22T18:30:00+01:00", "https://www.meetup.com/hackerspace-valencia/events/317726388/", "Hackerspace Valencia", "Hackerspace Valencia", "Calle Francisco Martínez, 19, bajo", "Valencia", "Los martes cada 2 semanas, el Hackerspace Valencia celebra su jornada de puertas abiertas donde los socios se reúnen para trabajar en diferentes proyectos de electrónica, impresión 3D y software.", img="https://secure.meetupstatic.com/photos/event/3/d/d/6/highres_511995830.jpeg"),
    _mu(3, "Entrepreneur Rooftop Bar Networking", "2026-12-16T20:00:00+01:00", "https://www.meetup.com/valencia-entrepreneurs/events/317597386/", "Valencia Entrepreneurs", "Palau Alameda", "Carrer de Muñoz Seca, 2", "València", "Hello fellow Valencia Entrepreneurs! We will be hosting a networking event this week at the amazing Palau Alameda. For founders and startup people.", img="https://secure.meetupstatic.com/photos/event/3/4/9/a/highres_506053466.jpeg"),
    _mu(4, "Valencia Founders Brunch", "2026-12-26T11:00:00+01:00", "https://www.meetup.com/valencia-entrepreneurs/events/317604968/", "Valencia Entrepreneurs", "La Inocente - Healthy Restaurant", "Pg. de l'Albereda, 15, El Pla del Real, 46010 València, Valencia, Spain", "València", "Valencia Founders Brunch is an intimate monthly brunch for founders who are actively building and growing a business."),
    _mu(5, "Co-working Brunch for Founders", "2027-01-09T11:00:00+01:00", "https://www.meetup.com/valencia-entrepreneurs/events/317347244/", "Valencia Entrepreneurs", "La Inocente - Gastrobar", "Pg. de l'Albereda, 15, El Pla del Real, 46010 València, Valencia, Spain", "València", "Welcome to the tastiest co-working session in Valencia for founders! This event is not for people trying to figure out if they want to become an entrepreneur."),
    _mu(6, "Investing in AI Stocks: Too Late, or Is Now The Time?", "2026-12-17T18:30:00+01:00", "https://www.meetup.com/finance-valencia/events/317657560/", "Finance Valencia", "ExpresHub coworking", "Carrer de l'Alcalde Cano Coloma, 4, 46022 València, Valencia, Spain", "València", "Artificial Intelligence has been the driving theme for stock market returns for the last 4 years."),
    _mu(7, "Practica oratoria con Valencia Toastmasters", "2026-12-15T19:00:00+01:00", "https://www.meetup.com/valencia-toastmasters-public-speaking-meetup/events/317259096/", "Valencia Toastmasters Public Speaking Meetup", "American Space Valencia", "Avenida de los Naranjos.", "Valencia", "¡Únete a nuestra próxima reunión de Toastmasters Valencia!"),
    _mu(8, "🎤 Karaoke Party Alicante December 19🎄", "2026-12-19T20:00:00+01:00", "https://www.meetup.com/alicante-tech-vibes/events/317595104/", "Alicante Tech Vibes", "KARAOKE FEELING'S", "Muelle 6, Mlle. Levante, 6, 03001 Alicante, Spain", "Alicante", "Still in Alicante for Christmas? Let's make some noise! Alicante Tech Vibes community karaoke."),
    _mu(9, "Mind - Movement - Meditation", "2026-12-17T19:00:00+01:00", "https://www.meetup.com/citalent-community-alicante/events/317608434/", "CITALENT Community Alicante", "CITALENT BOUTIQUE", "Pl. Portal de Elche, 6, 1, 03001 Alicante, Spain", "Alicante", "Each week we gather to slow down, listen to our bodies, and cultivate balance together.", {"amount": 12, "currency": "EUR"}),
])
MEETUP_HTML = ('<html><script id="__NEXT_DATA__" type="application/json">'
               + json.dumps({"props": {"pageProps": {"__APOLLO_STATE__": MEETUP}}}) + "</script></html>")

# ── 4. Eventbrite (extracto real, schema.org) ──
def _eb(nombre, ini, fin, url, lugar, calle, cp, ciudad, desc):
    return {"@type": "ListItem", "item": {"@type": "Event", "name": nombre, "startDate": ini, "endDate": fin, "url": url,
            "description": desc, "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
            "location": {"@type": "Place", "name": lugar, "address": {"streetAddress": calle, "postalCode": cp, "addressLocality": ciudad, "addressCountry": "ES"}}}}

EVENTBRITE = {"@type": "ItemList", "itemListElement": [
    _eb("QA Breakfast Valencia", "2026-12-16", "2026-12-16", "https://www.eventbrite.com/e/qa-breakfast-valencia-tickets-2004282751664", "RingCentral - Valencia", "Edificio Alameda, El Pla del Real", "46023", "València", "QA Breakfasts are regular bi-weekly morning meetups for Software Engineers and anyone connected to software development to share knowledge"),
    _eb("Tech and Business Networking | Elevating Your Potential - Valencia", "2026-12-30", "2026-12-30", "https://www.eventbrite.com/e/tech-and-business-networking-elevating-your-potential-valencia-tickets-1986084253466", "Café Berlín", "Carrer de Cadis", "46006", "València", "Strive welcomes you to 'Tech and Business Networking'"),
    _eb("Título oficial GRATUITO: aplicaciones informáticas, hojas de cálculo Excel", "2026-12-16", "2026-12-16", "https://www.eventbrite.es/e/entradas-titulo-oficial-gratuito-aplicaciones-informaticas-hojas-de-calculo-excel-2004642802586", "Femxa Valencia - Benimàmet", "nº75 Calle Campamento", "46035", "Valencia", "Título oficial 100% subvencionado por la Generalitat Valenciana, LABORA."),
    _eb("AI-Native SDLC: de señales a prod!", "2027-01-25", "2027-01-25", "https://www.eventbrite.es/e/ai-native-sdlc-de-senales-a-prod-tickets-2004446539558", "ULab", "14 Plaça de San Cristóbal", "03002", "Alacant", "Ven a descubrir cómo llevar tus proyectos AI desde la idea hasta la producción sin complicaciones."),
    _eb("Global Power Platform Bootcamp 2027 | Alicante", "2027-02-20", "2027-02-20", "https://www.eventbrite.es/e/global-power-platform-bootcamp-2027-alicante-tickets-2003347099102", "Parque Científico de Alicante", "Universidad de Alicante", "03690", "San Vicente del Raspeig", "¡Ya está aquí la 8ª edición de Power Platform Bootcamp Alicante! Aprende y mejora en Microsoft Power Platform con expertos del sector."),
    _eb("Global Power Platform Bootcamp & Global AI Bootcamp - Castellón 2027", "2027-02-20", "2027-02-20", "https://www.eventbrite.es/e/entradas-global-power-platform-bootcamp-global-ai-bootcamp-castellon-2027-2004278286308", "Espaitec 2", "Avenida de Vicente Sos Banyat sn", "12006", "Castellón", "Vente al Global Power Platform Bootcamp & Global AI Bootcamp 2027 en Castellón. Con mucha diversión y más conocimiento."),
    _eb("LinkUp Networking Alicante - The Christmas Edition", "2026-12-17", "2026-12-17", "https://www.eventbrite.es/e/linkup-networking-alicante-the-christmas-edition-tickets-2005633462677", "Café El Mirador", "37 Calle de la Virgen del Socorro", "03002", "Alicante", "A FREE in person networking breakfast bringing together professionals, entrepreneurs, founders and business people in Alicante."),
    _eb("LinkUp Networking Alicante", "2027-01-28", "2027-01-28", "https://www.eventbrite.es/e/linkup-networking-alicante-tickets-2005633705403", "Sausalito Premium Club", "6 Muelle Levante", "03001", "Alicante (Alacant)", "FREE in person networking bringing together professionals, entrepreneurs, founders and business people in Alicante."),
    _eb("Alicante Nomad Summit 2027 - The Alchemy Edition", "2027-04-19", "2027-04-25", "https://www.eventbrite.es/e/alicante-nomad-summit-2027-the-alchemy-edition-tickets-2004312107468", "Cámara Alicante", "Cl. Cervantes, 3", "03002", "Alicante", "A week of ideas, learning, and meaningful connections in Alicante. Explore new perspectives, build projects, and find your community."),
    _eb("YOGA EN LA PLAYA: DES-CONECTAR PARA RE-CONECTAR. *English & Spanish*", "2026-12-19", "2026-12-19", "https://www.eventbrite.com/e/entradas-yoga-en-la-playa-2004530463577", "El Campello", "C. de Sant Vicent, 1", "03560", "El Campello - ALICANTE", "Yoga en la PLAYA + 15' de baño de sonido."),
    _eb("HUSTLE Valencia Entrepreneur Networking Event", "2027-01-07", "2027-01-07", "https://www.eventbrite.co.uk/e/hustle-valencia-entrepreneur-networking-event-tickets-2000057226003", "Café Berlín", "Carrer de Cadis", "46006", "València", "HUSTLE Entrepreneur Networking Event for founders and business owners."),
    _eb("Vibrant Networking for Entrepreneurs & Digital Nomads", "2026-12-17", "2026-12-17", "https://www.eventbrite.es/e/vibrant-networking-for-entrepreneurs-digital-nomads-tickets-1759760173049", "Pub Slavia Valencia", "8 Plaça de Sant Jaume", "46003", "València", "Join us for a lively networking event where entrepreneurs and digital nomads come together to share ideas and make connections!"),
    _eb("Connect: Valencia", "2027-01-20", "2027-01-20", "https://www.eventbrite.com/e/connect-valencia-tickets-2004028071910", "Innsomnia Group", "15b Calle de la Travesía", "46024", "Valencia", "Tu startup tiene una historia que contar. Nosotros te conectamos con quienes pueden escucharla."),
    _eb("2nd Edition of International Energy Future Conference (IEFC 2027)", "2027-09-09", "2027-09-11", "https://www.eventbrite.com/e/2nd-edition-of-international-energy-future-conference-iefc-2027-tickets-2006052292408", "Olympia Hotel, Events & Spa", "5 Carrer Mestre Serrano", "46120", "Alboraia", "Organised by Magnus Group LLC, the 2nd Edition of International Energy Future Conference will be held September 9-11, 2027."),
]}
EVENTBRITE_HTML = '<html><script type="application/ld+json">' + json.dumps(EVENTBRITE) + "</script></html>"

CONFIG = """
fuentes:
  - {nombre: Calendario de Startup Valencia, tipo: ical, url: "https://calendar.google.com/x.ics", confianza: alta}
  - {nombre: Luma – Valencia, tipo: luma_cercanos, lat: 39.47, lon: -0.37, confianza: normal}
  - {nombre: Meetup – Valencia y Alicante, tipo: meetup_buscar, ubicacion: es--Valencia, categoria: 405, confianza: normal}
  - {nombre: Eventbrite – Comunitat Valenciana, tipo: eventbrite, url: "https://www.eventbrite.es/d/x", confianza: normal}
excluir: [Slush, 4YFN, Web Summit, South Summit, Startup Grind, Tech Barcelona, Elevating Your Potential]
"""


def falso_http_get(url, *, as_json=False, intentos=3):
    if "calendar.google.com" in url:
        return ICS
    if "lu.ma" in url:
        return LUMA
    if "meetup.com" in url:
        return MEETUP_HTML
    if "eventbrite" in url:
        return EVENTBRITE_HTML
    raise RuntimeError(url)


if __name__ == "__main__":
    fetchers.http_get = falso_http_get
    cfg = RAIZ / "tests" / "_config_replay.yaml"
    cfg.write_text(CONFIG, encoding="utf-8")
    principal.main(config=cfg, datos=RAIZ / "data")
    datos = json.loads((RAIZ / "data" / "events.json").read_text(encoding="utf-8"))
    print()
    for e in datos["eventos"]:
        print(f"{e['inicio'][:16]} | {e['provincia'] or '-':9} | {e['titulo'][:55]:55} | {', '.join(e['temas'])}")
