/*!
 * Agenda tech de la Comunitat Valenciana · Startup Valencia
 * Se inserta directamente en la página (sin iframe) y hereda sus tipografías.
 *
 * Uso en WordPress (bloque "HTML personalizado"):
 *   <div id="sv-agenda"></div>
 *   <script src="https://asocvalencianastartups.github.io/agenda-tech/agenda.js" defer></script>
 *
 * Opciones en el div: data-lang="es|en" (por defecto, el idioma de la página)
 *                     data-form="https://…" (enlace del formulario «Envía tu evento»)
 */
(function () {
  "use strict";
  var script = document.currentScript || [].slice.call(document.scripts).filter(function (s) { return /agenda\.js/.test(s.src); })[0];
  var BASE = script ? script.src.replace(/agenda\.js(\?.*)?$/, "") : "./";
  var TZ = "Europe/Madrid";
  var FORM_DEFECTO = "https://startupvalencia.org/contact/";

  /* ───────── Textos ───────── */
  var T = {
    es: {
      buscar: "Buscar evento, organizador o lugar", lugares: "Todos los lugares", provincia: "Toda la provincia de ",
      fecha: "Cualquier fecha", hoy: "Hoy", manana: "Mañana", semana: "Esta semana", d7: "Próximos 7 días", d30: "Próximos 30 días",
      modalidad: "Presencial y online", presencial: "Presencial", online: "Online",
      precio: "Gratis y de pago", gratis: "Gratis", pago: "De pago",
      agenda: "Agenda", ingles: "En inglés", guardados: "Guardados",
      eventos: function (n) { return n === 1 ? "1 evento" : n + " eventos"; },
      quitar: "Quitar filtros", masInfo: "Más info", verHorario: "Ver horario", todoDia: "Todo el día",
      repite: function (n) { return "Se repite · ver " + n + " fechas más"; },
      guardar: "Guardar", quitarGuardado: "Quitar de guardados", anadirCal: "Añadir a mi calendario",
      vacioG: "Aún no has guardado eventos", vacioGt: "Pulsa la estrella de un evento para tenerlo aquí.",
      vacio: "No hay eventos con estos filtros", vaciot: "Prueba a quitar algún filtro o a buscar otra cosa.",
      error: "No se ha podido cargar la agenda. Inténtalo de nuevo en unos minutos.",
      suscribir: "Suscribirme al calendario", actualizado: "Actualizado el ",
      ctaT: "¿Organizas un evento tech?", ctaP: "Si no aparece en la agenda, envíanoslo y lo añadimos.", enviar: "Envía tu evento",
      nota: "Hora de Valencia. Las inscripciones se hacen en la web de cada organizador.", locale: "es-ES",
    },
    en: {
      buscar: "Search event, organiser or venue", lugares: "All locations", provincia: "All of ",
      fecha: "Any date", hoy: "Today", manana: "Tomorrow", semana: "This week", d7: "Next 7 days", d30: "Next 30 days",
      modalidad: "In person & online", presencial: "In person", online: "Online",
      precio: "Free & paid", gratis: "Free", pago: "Paid",
      agenda: "All events", ingles: "In English", guardados: "Saved",
      eventos: function (n) { return n === 1 ? "1 event" : n + " events"; },
      quitar: "Clear filters", masInfo: "More info", verHorario: "See schedule", todoDia: "All day",
      repite: function (n) { return "Recurring · see " + n + " more dates"; },
      guardar: "Save", quitarGuardado: "Remove from saved", anadirCal: "Add to my calendar",
      vacioG: "You haven't saved any events yet", vacioGt: "Tap the star on an event to keep it here.",
      vacio: "No events match these filters", vaciot: "Try removing a filter or searching for something else.",
      error: "The calendar couldn't be loaded. Please try again in a few minutes.",
      suscribir: "Subscribe to the calendar", actualizado: "Updated on ",
      ctaT: "Organising a tech event?", ctaP: "If it's not in the calendar, send it to us and we'll add it.", enviar: "Submit your event",
      nota: "Valencia time. Registration is handled on each organiser's website.", locale: "en-GB",
    },
  };
  var TEMAS_EN = {
    "Inteligencia artificial": "Artificial intelligence", "Startups e inversión": "Startups & investment",
    "Desarrollo de software": "Software development", "Cloud y datos": "Cloud & data", "Ciberseguridad": "Cybersecurity",
    "Blockchain y Web3": "Blockchain & Web3", "Hardware, robótica e industria": "Hardware, robotics & industry",
    "Producto, diseño y marketing digital": "Product, design & digital marketing", "Tecnología e innovación": "Tech & innovation",
  };

  /* ───────── Iconos (sólidos, como los de la web) ───────── */
  var I = {
    reloj: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm1 10.6 3.3 2.4-1.2 1.6L11 13.6V6h2v6.6Z"/></svg>',
    lugar: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a7.5 7.5 0 0 0-7.5 7.5C4.5 15.1 12 22 12 22s7.5-6.9 7.5-12.5A7.5 7.5 0 0 0 12 2Zm0 10.2a2.7 2.7 0 1 1 0-5.4 2.7 2.7 0 0 1 0 5.4Z"/></svg>',
    org: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 12a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9Zm0 2c-4.4 0-8 2.2-8 5v2h16v-2c0-2.8-3.6-5-8-5Z"/></svg>',
    online: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M3 4h18a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1h-7v2h3v2H7v-2h3v-2H3a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1Z"/></svg>',
    estrella: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/></svg>',
    cal: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.8" d="M4 6h16v14H4zM8 3v5M16 3v5M4 10h16M12 13v5M9.5 15.5h5"/></svg>',
    flecha: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" d="M5 12h14M13 6l6 6-6 6"/></svg>',
    lupa: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="2"/><path stroke="currentColor" stroke-width="2" d="m20 20-3.5-3.5"/></svg>',
    rayo: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" d="M13 2 4 14h7l-1 8 9-12h-7z"/></svg>',
  };

  /* ───────── Estilos (todo bajo .sva para no tocar el resto de la web) ───────── */
  var CSS = [
    ".sva{--sva-azul:#024daa;--sva-azul-h:#013d88;--sva-borde:rgba(85,118,209,.2);--sva-borde-h:rgba(85,118,209,.45);--sva-gris:#9a9a9a;--sva-tinta:#000;--sva-suave:#f2f5fc;",
    "font-family:'Plus Jakarta Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:var(--sva-tinta);font-size:16px;line-height:1.5;text-align:left}",
    ".sva *{box-sizing:border-box;min-width:0}",
    ".sva :where(button,input,select){font:inherit;color:inherit;margin:0}",
    ".sva [hidden]{display:none!important}",
    ".sva svg{width:16px;height:16px;flex:none;display:block}",
    ".sva .sva-tit{font-family:'Aeonik Pro','Plus Jakarta Sans',sans-serif}",
    /* barra superior */
    ".sva-top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin:0 0 18px}",
    ".sva-top .sva-n{font-size:16px}",
    ".sva-top .sva-act{font-size:14px;color:var(--sva-gris)}",
    ".sva-link{display:inline-flex;align-items:center;gap:6px;color:var(--sva-azul)!important;font-size:14px;font-weight:500;text-decoration:none!important;background:none;border:0;padding:0;cursor:pointer}",
    ".sva-link:hover{text-decoration:underline!important}",
    /* filtros */
    ".sva-filtros{display:flex;flex-wrap:wrap;gap:10px}",
    ".sva-buscar{position:relative;flex:1 1 200px}",
    ".sva-buscar svg{position:absolute;left:16px;top:50%;transform:translateY(-50%);color:var(--sva-gris)}",
    ".sva-buscar input{width:100%;height:46px;border:1.5px solid var(--sva-borde)!important;border-radius:160px!important;background:#fff!important;padding:0 18px 0 44px!important;outline:none;box-shadow:none!important;font-size:15px}",
    ".sva-buscar input:focus{border-color:var(--sva-azul)!important}",
    ".sva-sel{height:46px;appearance:none;-webkit-appearance:none;border:1.5px solid var(--sva-borde)!important;border-radius:160px!important;background:#fff url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' fill='none' stroke='%23000' stroke-width='1.6'%3E%3Cpath d='M1 1.5l5 5 5-5'/%3E%3C/svg%3E\") no-repeat right 16px center!important;padding:0 40px 0 18px!important;font-size:15px;cursor:pointer;outline:none;box-shadow:none!important;width:auto;flex:0 1 auto;max-width:200px;text-overflow:ellipsis}",
    ".sva-sel:focus{border-color:var(--sva-azul)!important}",
    ".sva-sel.on{border-color:var(--sva-azul)!important;color:var(--sva-azul)}",
    ".sva-chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}",
    ".sva-chip{border:1.5px solid var(--sva-borde);background:#fff;border-radius:160px;padding:7px 14px;font-size:14px;cursor:pointer;line-height:1.2;transition:border-color .15s,background .15s,color .15s}",
    ".sva-chip:hover{border-color:var(--sva-borde-h)}",
    ".sva-chip[aria-pressed=true]{background:var(--sva-azul);border-color:var(--sva-azul);color:#fff}",
    /* pestañas */
    ".sva-barra{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin:28px 0 4px;border-bottom:1.5px solid var(--sva-borde)}",
    ".sva-tabs{display:flex;gap:24px}",
    ".sva-tab{background:none;border:0;border-bottom:2px solid transparent;padding:10px 0;margin-bottom:-1.5px;font-size:16px;cursor:pointer;color:var(--sva-gris)}",
    ".sva-tab[aria-selected=true]{color:var(--sva-tinta);border-bottom-color:var(--sva-tinta)}",
    ".sva-tab b{font-weight:500;color:var(--sva-azul);margin-left:4px}",
    ".sva-res{font-size:14px;color:var(--sva-gris);padding:10px 0}",
    ".sva-res .sva-link{margin-left:10px}",
    /* lista */
    ".sva-dia{margin-top:36px}",
    ".sva-dia h3{font-family:'Aeonik Pro','Plus Jakarta Sans',sans-serif;font-weight:400;font-size:26px;line-height:1.2;margin:0 0 14px;color:var(--sva-tinta)}",
    ".sva-dia h3 span{color:var(--sva-gris)}",
    ".sva-ev{display:grid;grid-template-columns:1fr auto;gap:20px;border:1.5px solid var(--sva-borde);border-radius:16px;background:#fff;padding:22px 24px;margin-bottom:12px;transition:border-color .15s}",
    ".sva-ev:hover{border-color:var(--sva-borde-h)}",
    ".sva-ev h4{font-size:20px;font-weight:500;line-height:28px;margin:0 0 6px;color:var(--sva-tinta);font-family:inherit}",
    ".sva-ev h4 a{color:inherit!important;text-decoration:none!important}",
    ".sva-ev h4 a:hover{color:var(--sva-azul)!important}",
    ".sva-desc{color:var(--sva-gris);font-size:16px;line-height:28px;margin:0 0 12px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}",
    ".sva-meta{display:flex;flex-direction:column;gap:6px;font-size:14px}",
    ".sva-meta span{display:flex;align-items:center;gap:8px}",
    ".sva-meta svg{width:14px;height:14px}",
    ".sva-etqs{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}",
    ".sva-etq{font-size:13px;line-height:1.2;border-radius:160px;padding:5px 11px;background:var(--sva-suave);color:#2b3b63;border:0;cursor:pointer}",
    ".sva-etq:hover{background:#e3e9f7}",
    ".sva-etq.g{background:#e9f7ee;color:#11713a;cursor:default}",
    ".sva-etq.p{background:#fff3e2;color:#8c5300;cursor:default}",
    ".sva-etq.o,.sva-etq.en{background:transparent;border:1.5px solid var(--sva-borde);color:var(--sva-tinta);cursor:default}",
    ".sva-etq.s{background:transparent;border:1.5px dashed var(--sva-borde-h);color:var(--sva-azul)}",
    ".sva-acc{display:flex;flex-direction:column;align-items:flex-end;justify-content:space-between;gap:12px}",
    ".sva-iconos{display:flex;gap:8px}",
    ".sva-ico{width:40px;height:40px;border-radius:50%;border:1.5px solid var(--sva-borde);background:#fff;display:grid;place-items:center;cursor:pointer;padding:0;position:relative;color:var(--sva-tinta)}",
    ".sva-ico:hover{border-color:var(--sva-borde-h)}",
    ".sva-ico[aria-pressed=true]{color:var(--sva-azul);border-color:var(--sva-azul);background:var(--sva-suave)}",
    ".sva-ico[aria-pressed=true] path{fill:currentColor}",
    ".sva-menu{position:absolute;right:0;top:46px;background:#fff;border:1.5px solid var(--sva-borde);border-radius:12px;box-shadow:0 12px 32px rgba(2,77,170,.12);padding:6px;min-width:200px;z-index:30;display:none}",
    ".sva-menu.on{display:block}",
    ".sva-menu a{display:block;padding:9px 12px;border-radius:8px;color:var(--sva-tinta)!important;text-decoration:none!important;font-size:14px}",
    ".sva-menu a:hover{background:var(--sva-suave)}",
    ".sva-btn{display:inline-flex;align-items:center;gap:8px;background:var(--sva-azul);color:#fff!important;border-radius:160px;padding:10px 18px;font-size:16px;font-weight:500;text-decoration:none!important;white-space:nowrap;border:0;transition:background .15s}",
    ".sva-btn:hover{background:var(--sva-azul-h)}",
    ".sva-btn .sva-r{width:26px;height:26px;border-radius:50%;background:rgba(255,255,255,.16);display:grid;place-items:center;margin-left:-8px}",
    ".sva-btn .sva-r svg{width:14px;height:14px}",
    ".sva-vacio{text-align:center;padding:64px 20px;color:var(--sva-gris)}",
    ".sva-vacio strong{display:block;color:var(--sva-tinta);font-weight:500;font-size:20px;margin-bottom:6px}",
    /* llamada final */
    ".sva-cta{margin-top:48px;border:1.5px solid var(--sva-borde);border-radius:16px;background:#fff;padding:28px;display:flex;justify-content:space-between;align-items:center;gap:20px;flex-wrap:wrap}",
    ".sva-cta h3{font-family:'Aeonik Pro','Plus Jakarta Sans',sans-serif;font-weight:400;font-size:28px;line-height:1.2;margin:0 0 4px}",
    ".sva-cta p{margin:0;color:var(--sva-gris)}",
    ".sva-nota{font-size:13px;color:var(--sva-gris);margin-top:18px}",
    "@media (max-width:720px){.sva-ev{grid-template-columns:1fr;padding:18px}.sva-acc{flex-direction:row;align-items:center}.sva-filtros .sva-sel{flex:1 1 calc(50% - 5px);max-width:none;font-size:14px;padding-left:14px!important;padding-right:30px!important;background-position:right 12px center!important}.sva-buscar{flex-basis:100%}.sva-dia h3{font-size:22px}.sva-tabs{gap:18px}}",
  ].join("");

  /* ───────── Utilidades ───────── */
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function norm(s) { return String(s == null ? "" : s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }
  function leer(k, d) { try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } }
  function guardarLS(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }

  function iniciar(raiz) {
    var lang = (raiz.getAttribute("data-lang") || document.documentElement.lang || "es").slice(0, 2).toLowerCase() === "en" ? "en" : "es";
    var t = T[lang];
    var tema = function (x) { return lang === "en" ? (TEMAS_EN[x] || x) : x; };
    var fmt = function (d, o) { var opts = { timeZone: TZ }; for (var k in o) opts[k] = o[k]; return new Intl.DateTimeFormat(t.locale, opts).format(d); };
    var dia = function (d) { var p = new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" }).format(d); return p; };
    var form = raiz.getAttribute("data-form") || FORM_DEFECTO;
    var st = { vista: "agenda", texto: "", lugar: "", fecha: "", modalidad: "", precio: "", temas: {}, series: {} };
    var EV = [], guard = leer("sv-guardados", []);

    if (!document.getElementById("sva-css")) {
      var s = document.createElement("style"); s.id = "sva-css"; s.textContent = CSS; document.head.appendChild(s);
    }
    raiz.classList.add("sva");
    raiz.innerHTML = '<div class="sva-vacio">…</div>';

    fetch(BASE + "data/events.json", { cache: "no-cache" }).then(function (r) { return r.json(); }).then(function (datos) {
      EV = datos.eventos.map(function (e) {
        e._ini = new Date(e.inicio); e._fin = e.fin ? new Date(e.fin) : null;
        e._txt = norm([e.titulo, e.organizador, e.lugar, e.ciudad, e.descripcion, (e.temas || []).join(" "), (e.temas || []).map(tema).join(" ")].join(" "));
        return e;
      });
      montar(datos);
    }).catch(function () { raiz.innerHTML = '<div class="sva-vacio">' + t.error + "</div>"; });

    function montar(datos) {
      var porProv = {}, cuenta = {};
      EV.forEach(function (e) {
        if (e.provincia) { porProv[e.provincia] = porProv[e.provincia] || {}; porProv[e.provincia][e.ciudad || e.provincia] = 1; }
        (e.temas || []).forEach(function (x) { cuenta[x] = (cuenta[x] || 0) + 1; });
      });
      var lugares = ["Valencia", "Alicante", "Castellón"].filter(function (p) { return porProv[p]; }).map(function (p) {
        var cs = Object.keys(porProv[p]).sort(function (a, b) { return a.localeCompare(b, "es"); });
        return '<optgroup label="' + p + '"><option value="p:' + p + '">' + t.provincia + p + "</option>" +
          cs.map(function (c) { return '<option value="c:' + esc(c) + '">' + esc(c) + "</option>"; }).join("") + "</optgroup>";
      }).join("");
      var temas = Object.keys(cuenta).sort(function (a, b) { return cuenta[b] - cuenta[a]; });
      var ics = BASE + "data/events.ics", webcal = ics.replace(/^https?:/, "webcal:");
      var gen = new Date(datos.generado);
      raiz.innerHTML =
        '<div class="sva-top"><span class="sva-act">' + t.actualizado + fmt(gen, { day: "numeric", month: "long" }) + ", " + fmt(gen, { hour: "2-digit", minute: "2-digit" }) + "</span>" +
        '<a class="sva-link" href="' + webcal + '">' + I.cal + t.suscribir + "</a></div>" +
        '<div class="sva-filtros">' +
        '<label class="sva-buscar">' + I.lupa + '<input type="search" data-f="texto" placeholder="' + t.buscar + '" aria-label="' + t.buscar + '"></label>' +
        '<select class="sva-sel" data-f="lugar" aria-label="' + t.lugares + '"><option value="">' + t.lugares + "</option>" + lugares +
        (EV.some(function (e) { return e.modalidad === "online"; }) ? '<option value="online">' + t.online + "</option>" : "") + "</select>" +
        '<select class="sva-sel" data-f="fecha" aria-label="' + t.fecha + '"><option value="">' + t.fecha + '</option><option value="hoy">' + t.hoy +
        '</option><option value="semana">' + t.semana + '</option><option value="7">' + t.d7 + '</option><option value="30">' + t.d30 + "</option></select>" +
        '<select class="sva-sel" data-f="modalidad" aria-label="' + t.modalidad + '"><option value="">' + t.modalidad + '</option><option value="presencial">' +
        t.presencial + '</option><option value="online">' + t.online + "</option></select>" +
        '<select class="sva-sel" data-f="precio" aria-label="' + t.precio + '"><option value="">' + t.precio + '</option><option value="gratis">' + t.gratis +
        '</option><option value="pago">' + t.pago + "</option></select></div>" +
        '<div class="sva-chips">' + temas.map(function (x) { return '<button type="button" class="sva-chip" aria-pressed="false" data-tema="' + esc(x) + '">' + esc(tema(x)) + "</button>"; }).join("") + "</div>" +
        '<div class="sva-barra"><div class="sva-tabs" role="tablist">' +
        '<button type="button" class="sva-tab" role="tab" aria-selected="true" data-vista="agenda">' + t.agenda + "</button>" +
        '<button type="button" class="sva-tab" role="tab" aria-selected="false" data-vista="en">' + t.ingles + "</button>" +
        '<button type="button" class="sva-tab" role="tab" aria-selected="false" data-vista="guardados">' + t.guardados + '<b data-ng></b></button></div>' +
        '<div class="sva-res"><span data-res></span><button type="button" class="sva-link" data-limpiar hidden>' + t.quitar + "</button></div></div>" +
        '<div data-lista aria-live="polite"></div>' +
        '<div class="sva-cta"><div><h3>' + t.ctaT + "</h3><p>" + t.ctaP + '</p></div><a class="sva-btn" href="' + esc(form) + '" target="_blank" rel="noopener"><span class="sva-r">' + I.rayo + "</span>" + t.enviar + "</a></div>" +
        '<p class="sva-nota">' + t.nota + "</p>";
      eventosUI();
      pintar();
    }

    function filtrar() {
      var ahora = new Date(), hoy = dia(ahora), lim = null;
      if (st.fecha === "7" || st.fecha === "30") lim = new Date(ahora.getTime() + Number(st.fecha) * 864e5);
      if (st.fecha === "semana") { var d = new Date(ahora); d.setDate(d.getDate() + (6 - (d.getDay() + 6) % 7)); d.setHours(23, 59, 59); lim = d; }
      var pal = norm(st.texto).split(/\s+/).filter(Boolean), temasSel = Object.keys(st.temas);
      var lista = EV.filter(function (e) {
        var fin = e._fin || new Date(e._ini.getTime() + 2 * 36e5);
        if (fin < ahora) return false;
        if (st.vista === "guardados" && guard.indexOf(e.id) < 0) return false;
        if (st.vista === "en" && e.idioma !== "en") return false;
        if (st.fecha === "hoy" && dia(e._ini) !== hoy) return false;
        if (lim && e._ini > lim) return false;
        if (st.lugar === "online" && e.modalidad !== "online") return false;
        if (st.lugar.indexOf("p:") === 0 && e.provincia !== st.lugar.slice(2)) return false;
        if (st.lugar.indexOf("c:") === 0 && e.ciudad !== st.lugar.slice(2)) return false;
        if (st.modalidad && e.modalidad !== st.modalidad) return false;
        if (st.precio === "gratis" && e.gratis !== true) return false;
        if (st.precio === "pago" && e.gratis !== false) return false;
        if (temasSel.length && !(e.temas || []).some(function (x) { return st.temas[x]; })) return false;
        for (var i = 0; i < pal.length; i++) if (e._txt.indexOf(pal[i]) < 0) return false;
        return true;
      });
      var vistos = {};
      return lista.filter(function (e) {
        if (!e.serie || st.series[e.serie] || st.vista === "guardados") return true;
        vistos[e.serie] = (vistos[e.serie] || 0) + 1;
        return vistos[e.serie] === 1;
      });
    }

    function gcal(e) {
      var f = function (d) { return d.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, ""); };
      var fin = e._fin || new Date(e._ini.getTime() + 2 * 36e5);
      var fechas = e.todo_el_dia ? dia(e._ini).replace(/-/g, "") + "/" + dia(new Date(e._ini.getTime() + 864e5)).replace(/-/g, "") : f(e._ini) + "/" + f(fin);
      var p = new URLSearchParams({ action: "TEMPLATE", text: e.titulo, dates: fechas, ctz: TZ, details: (e.descripcion || "") + "\n\n" + (e.url || ""),
        location: [e.lugar, e.direccion || e.ciudad].filter(Boolean).join(", ") });
      return "https://calendar.google.com/calendar/render?" + p.toString();
    }
    function ics(e) {
      var f = function (d) { return d.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, ""); };
      var fin = e._fin || new Date(e._ini.getTime() + 2 * 36e5);
      var l = function (s) { return String(s || "").replace(/[\\,;]/g, function (m) { return "\\" + m; }).replace(/\n/g, "\\n"); };
      var txt = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Startup Valencia//Agenda tech//ES", "BEGIN:VEVENT", "UID:" + e.id + "@startupvalencia.org", "DTSTAMP:" + f(new Date()),
        e.todo_el_dia ? "DTSTART;VALUE=DATE:" + dia(e._ini).replace(/-/g, "") : "DTSTART:" + f(e._ini), e.todo_el_dia ? "" : "DTEND:" + f(fin),
        "SUMMARY:" + l(e.titulo), "LOCATION:" + l([e.lugar, e.ciudad].filter(Boolean).join(", ")), "URL:" + (e.url || ""),
        "DESCRIPTION:" + l((e.descripcion || "") + "\n\n" + (e.url || "")), "END:VEVENT", "END:VCALENDAR"].filter(Boolean).join("\r\n");
      var a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([txt], { type: "text/calendar" }));
      a.download = (e.titulo.slice(0, 40).replace(/[^\w\- ]+/g, "").trim() || "evento") + ".ics";
      document.body.appendChild(a); a.click(); a.remove();
    }

    function tarjeta(e) {
      var hora = e.sin_hora ? t.verHorario : e.todo_el_dia ? t.todoDia : fmt(e._ini, { hour: "2-digit", minute: "2-digit" }) + (e._fin && !e.todo_el_dia ? " – " + fmt(e._fin, { hour: "2-digit", minute: "2-digit" }) : "");
      var lugar = e.modalidad === "online" ? "<span>" + I.online + t.online + "</span>"
        : (e.lugar || e.ciudad) ? "<span>" + I.lugar + esc([e.lugar, e.ciudad].filter(Boolean).filter(function (v, i, a) { return a.indexOf(v) === i; }).join(", ")) + "</span>" : "";
      var precio = e.gratis === true ? '<span class="sva-etq g">' + t.gratis + "</span>" : e.gratis === false ? '<span class="sva-etq p">' + esc(e.precio || t.pago) + "</span>" : "";
      var otras = e.serie ? EV.filter(function (x) { return x.serie === e.serie && x.id !== e.id && x._ini > e._ini; }).length : 0;
      var serie = otras && !st.series[e.serie] ? '<button type="button" class="sva-etq s" data-serie="' + e.serie + '">' + t.repite(otras) + "</button>" : "";
      var g = guard.indexOf(e.id) >= 0;
      var titulo = e.url ? '<a href="' + esc(e.url) + '" target="_blank" rel="noopener">' + esc(e.titulo) + "</a>" : esc(e.titulo);
      return '<article class="sva-ev"><div>' +
        "<h4>" + titulo + "</h4>" +
        (e.descripcion ? '<p class="sva-desc">' + esc(e.descripcion) + "</p>" : "") +
        '<div class="sva-meta"><span>' + I.reloj + hora + "</span>" + lugar + (e.organizador ? "<span>" + I.org + esc(e.organizador) + "</span>" : "") + "</div>" +
        '<div class="sva-etqs">' + precio + (e.modalidad === "online" ? '<span class="sva-etq o">' + t.online + "</span>" : "") + (e.idioma === "en" && lang === "es" ? '<span class="sva-etq en">En inglés</span>' : "") +
        (e.temas || []).map(function (x) { return '<button type="button" class="sva-etq" data-tema="' + esc(x) + '">' + esc(tema(x)) + "</button>"; }).join("") + serie + "</div></div>" +
        '<div class="sva-acc"><div class="sva-iconos">' +
        '<button type="button" class="sva-ico" data-guardar="' + e.id + '" aria-pressed="' + g + '" title="' + (g ? t.quitarGuardado : t.guardar) + '" aria-label="' + t.guardar + '">' + I.estrella + "</button>" +
        '<div style="position:relative"><button type="button" class="sva-ico" data-menu="' + e.id + '" title="' + t.anadirCal + '" aria-label="' + t.anadirCal + '">' + I.cal + "</button>" +
        '<div class="sva-menu" data-menu-de="' + e.id + '"><a href="' + gcal(e) + '" target="_blank" rel="noopener">Google Calendar</a><a href="#" data-ics="' + e.id + '">Apple / Outlook (.ics)</a></div></div></div>' +
        (e.url ? '<a class="sva-btn" href="' + esc(e.url) + '" target="_blank" rel="noopener">' + t.masInfo + " " + I.flecha + "</a>" : "") +
        "</div></article>";
    }

    function $(sel) { return raiz.querySelector(sel); }
    function pintar() {
      var lista = filtrar();
      var hay = st.texto || st.lugar || st.fecha || st.modalidad || st.precio || Object.keys(st.temas).length;
      $("[data-limpiar]").hidden = !hay;
      $("[data-res]").textContent = t.eventos(lista.length);
      $("[data-ng]").textContent = guard.length ? guard.length : "";
      [].forEach.call(raiz.querySelectorAll(".sva-sel"), function (s) { s.classList.toggle("on", !!s.value); });
      var cont = $("[data-lista]");
      if (!lista.length) {
        cont.innerHTML = st.vista === "guardados" && !guard.length
          ? '<div class="sva-vacio"><strong>' + t.vacioG + "</strong>" + t.vacioGt + "</div>"
          : '<div class="sva-vacio"><strong>' + t.vacio + "</strong>" + t.vaciot + "</div>";
        return;
      }
      var hoy = dia(new Date()), man = dia(new Date(Date.now() + 864e5)), grupos = [], idx = {};
      lista.forEach(function (e) { var k = dia(e._ini); if (!(k in idx)) { idx[k] = grupos.length; grupos.push([k, []]); } grupos[idx[k]][1].push(e); });
      var anio = new Date().getFullYear();
      cont.innerHTML = grupos.map(function (g) {
        var d = g[1][0]._ini;
        var cab = g[0] === hoy ? t.hoy : g[0] === man ? t.manana : fmt(d, { weekday: "long" });
        cab = cab.charAt(0).toUpperCase() + cab.slice(1);
        var fecha = fmt(d, { day: "numeric", month: "long", year: d.getFullYear() !== anio ? "numeric" : undefined });
        return '<section class="sva-dia"><h3>' + cab + " <span>" + fecha + "</span></h3>" + g[1].map(tarjeta).join("") + "</section>";
      }).join("");
    }

    function eventosUI() {
      var tmr;
      raiz.addEventListener("input", function (ev) {
        if (ev.target.getAttribute("data-f") === "texto") { clearTimeout(tmr); tmr = setTimeout(function () { st.texto = ev.target.value; pintar(); }, 150); }
      });
      raiz.addEventListener("change", function (ev) {
        var f = ev.target.getAttribute("data-f"); if (f && f !== "texto") { st[f] = ev.target.value; pintar(); }
      });
      raiz.addEventListener("click", function (ev) {
        var el = ev.target.closest("[data-tema],[data-guardar],[data-menu],[data-ics],[data-serie],[data-vista],[data-limpiar]");
        [].forEach.call(raiz.querySelectorAll(".sva-menu.on"), function (m) { if (!el || m.getAttribute("data-menu-de") !== el.getAttribute("data-menu")) m.classList.remove("on"); });
        if (!el) return;
        if (el.hasAttribute("data-tema")) {
          var x = el.getAttribute("data-tema"); if (st.temas[x]) delete st.temas[x]; else st.temas[x] = 1;
          [].forEach.call(raiz.querySelectorAll(".sva-chip"), function (c) { c.setAttribute("aria-pressed", !!st.temas[c.getAttribute("data-tema")]); });
          pintar();
        } else if (el.hasAttribute("data-guardar")) {
          var id = el.getAttribute("data-guardar"), i = guard.indexOf(id);
          if (i >= 0) guard.splice(i, 1); else guard.push(id);
          guardarLS("sv-guardados", guard); pintar();
        } else if (el.hasAttribute("data-menu")) {
          raiz.querySelector('[data-menu-de="' + el.getAttribute("data-menu") + '"]').classList.toggle("on");
        } else if (el.hasAttribute("data-ics")) {
          ev.preventDefault(); var e = EV.filter(function (x) { return x.id === el.getAttribute("data-ics"); })[0]; if (e) ics(e);
        } else if (el.hasAttribute("data-serie")) {
          st.series[el.getAttribute("data-serie")] = 1; pintar();
        } else if (el.hasAttribute("data-vista")) {
          [].forEach.call(raiz.querySelectorAll(".sva-tab"), function (b) { b.setAttribute("aria-selected", b === el); });
          st.vista = el.getAttribute("data-vista"); pintar();
        } else if (el.hasAttribute("data-limpiar")) {
          st.texto = st.lugar = st.fecha = st.modalidad = st.precio = ""; st.temas = {};
          [].forEach.call(raiz.querySelectorAll(".sva-sel,.sva-buscar input"), function (s) { s.value = ""; });
          [].forEach.call(raiz.querySelectorAll(".sva-chip"), function (c) { c.setAttribute("aria-pressed", "false"); });
          pintar();
        }
      });
    }
  }

  function arrancar() { [].forEach.call(document.querySelectorAll("#sv-agenda,[data-sv-agenda]"), function (r) { if (!r.__sva) { r.__sva = 1; iniciar(r); } }); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", arrancar); else arrancar();
})();
