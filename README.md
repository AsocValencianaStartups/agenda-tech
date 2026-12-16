# Agenda tech de la Comunitat Valenciana · Startup Valencia

Panel de eventos tech que **se actualiza solo cada día**: recoge los eventos de Luma, Meetup, Eventbrite,
el Google Calendar de Startup Valencia y webs de organizadores; filtra los que son tech; les pone etiquetas;
quita duplicados y eventos pasados; y lo publica en una web que se incrusta en startupvalencia.org.

```
 Cada día a las 6:17  ──►  GitHub Actions ejecuta el recolector (scraper/)
                            │  lee las fuentes de sources.yaml
                            │  filtra, etiqueta, quita duplicados y pasados
                            ▼
                      data/events.json + data/events.ics
                            │
                            ▼
                      GitHub Pages publica la web (web/index.html)
                            │
                            ▼
              startupvalencia.org/calendar/ la muestra (bloque de WordPress)
```

---

## Puesta en marcha (unos 20 minutos, solo la primera vez)

### 1. Crear la cuenta y el repositorio en GitHub
1. Crea una cuenta gratuita en https://github.com/signup (mejor con un email del equipo, p. ej. tech@startupvalencia.org).
2. Arriba a la derecha pulsa **+ → New repository**.
3. Nombre: `agenda-tech`. Marca **Public** (GitHub Pages gratis necesita que sea público; los datos son eventos públicos).
4. Pulsa **Create repository**.

### 2. Subir los archivos
1. En el repositorio vacío pulsa **uploading an existing file**.
2. Descomprime el .zip y arrastra **todo el contenido** de la carpeta a la ventana del navegador.
3. ⚠️ La carpeta `.github` está oculta en Mac y Windows. Si no aparece entre los archivos subidos:
   - Mac: en Finder pulsa `Cmd + Shift + .` para ver archivos ocultos y arrástrala también.
   - O créala a mano: **Add file → Create new file**, escribe como nombre `.github/workflows/actualizar.yml`
     y pega el contenido del archivo `actualizar.yml`.
4. Pulsa **Commit changes**.

### 3. Activar la web (GitHub Pages)
1. En el repositorio: **Settings → Pages**.
2. En **Source** elige **GitHub Actions**.

### 4. Lanzar la primera actualización
1. Pestaña **Actions** → si pide permiso, pulsa **I understand my workflows, go ahead and enable them**.
2. Elige **Actualizar agenda** → **Run workflow** → **Run workflow**.
3. En 2-3 minutos aparecerá un tick verde. La web estará en `https://asocvalencianastartups.github.io/agenda-tech/`.

### 5. Ponerla en la web de Startup Valencia
1. En WordPress, edita la página **Calendar**.
2. Borra el bloque del Google Calendar antiguo.
3. Añade un bloque **HTML personalizado** y pega las dos líneas de `bloque-wordpress.html`.
   La agenda se integra en la página (sin iframe), usa sus tipografías y sale en inglés o en español según la página.
4. Actualiza la página. Listo.

### 6. Traducción y clasificación con IA (recomendado)
Con una clave de Anthropic, cada evento nuevo se traduce al español y al inglés (la página en inglés sale
entera en inglés y la española entera en español) y la IA revisa los eventos dudosos del filtro tech.
Sin la clave, los eventos nuevos se muestran en su idioma original. Cuesta unos céntimos al mes:
1. Crea una clave en https://console.anthropic.com → **API Keys**.
2. En GitHub: **Settings → Secrets and variables → Actions → New repository secret**.
3. Nombre `ANTHROPIC_API_KEY`, valor: la clave. Guardar.

---

## El día a día

**No hay que hacer nada.** Cada mañana se añaden los eventos nuevos y desaparecen los pasados.

- **Avisos:** si una fuente falla, GitHub te envía un email («Run failed: Actualizar agenda»). El email dice qué fuente
  y por qué. Si no llega ningún email, todo funciona.
- **El Google Calendar de siempre sigue sirviendo:** lo que el equipo añada ahí aparece en la agenda al día siguiente.
  Pon el enlace de inscripción en la descripción del evento y se usará como botón «Más info».

### Añadir o quitar una fuente
Edita `sources.yaml` en GitHub (abre el archivo → icono del lápiz), copia un bloque parecido, cambia los datos
y pulsa **Commit changes**. La agenda se regenera sola en un par de minutos.

```yaml
  - {nombre: GDG Valencia, tipo: meetup_grupo, grupo: gdg-valencia, confianza: alta}
```

- `confianza: alta` → todo lo que publica esa fuente entra (comunidades tech conocidas).
- `confianza: normal` → pasa por el filtro tech (búsquedas generales de Luma, Meetup o Eventbrite).

### Excluir un organizador o una palabra
Añádelo a la lista `excluir:` al final de `sources.yaml` (ahí están los competidores de VDS).

### Cambiar el formulario «Envía tu evento»
Añade `data-form="https://…"` al `<div id="sv-agenda">` del bloque de WordPress con el enlace de vuestro formulario.

### Actualizar a mano
**Actions → Actualizar agenda → Run workflow.**

---

## Estructura

| Archivo | Para qué sirve |
| --- | --- |
| `sources.yaml` | Lista de fuentes y exclusiones. **Lo único que normalmente se toca.** |
| `scraper/fetchers.py` | Cómo se lee cada tipo de fuente (iCal, Luma, Meetup, Eventbrite, schema.org). |
| `scraper/clasificar.py` | Provincia y ciudad, temáticas, idioma, filtro tech y clasificación con IA. |
| `scraper/main.py` | Junta todo: filtra pasados, quita duplicados y genera los archivos de `data/`. |
| `scraper/comprobar.py` | Revisa que todas las fuentes funcionan (si no, GitHub envía el email). |
| `web/agenda.js` | El panel que se inserta en la web: filtros, etiquetas, guardados, añadir al calendario, suscripción, ES/EN. |
| `web/index.html` | Página independiente con el panel (por si se quiere enlazar fuera de la web). |
| `data/events.json` | Los eventos publicados (se regenera cada día). |
| `data/events.ics` | El mismo calendario para suscribirse desde Google Calendar, Apple u Outlook. |
| `data/estado.json` | Cómo fue la última lectura de cada fuente. |
| `bloque-wordpress.html` | El código que se pega en WordPress. |
| `tests/replay_datos_reales.py` | Prueba sin conexión con datos reales del 15/12/2026. |

Para probar en tu ordenador: `pip install -r requirements.txt && python -m scraper.main`, y abre `web/index.html`
con un servidor local (`python -m http.server` y entra en http://localhost:8000/web/… copiando antes `data/` dentro de `web/`).

## Notas
- Luma y Meetup no tienen una API pública gratuita para esto; se leen sus páginas públicas. Si cambian su formato,
  llegará el email de aviso y habrá que ajustar `scraper/fetchers.py`.
- La agenda solo enlaza a la web de cada organizador; no copia descripciones completas ni gestiona inscripciones.
