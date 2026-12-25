# Patrones IA

Herramienta que analiza preguntas de exámenes médicos anteriores y las convierte en una guía de **patrones**: qué combinación de pistas aparece y en qué respuesta hay que pensar.

> *Turns past medical exam questions into a study guide of "clue + clue → answer" patterns, tracking how often each one appears and flagging unreliable answer keys.*

```text
Dolor + sangrado oscuro + útero hipertónico → Desprendimiento prematuro de placenta
```

Mira una [muestra de la guía](ejemplos/muestra-ginecologia-obstetricia.md).

## Qué resuelve

Las preguntas de años anteriores circulan en varias recopilaciones que se repiten, no coinciden en el año y a veces discrepan en la clave. El proyecto:

- **Cruza las fuentes** y detecta la misma pregunta con otra redacción, comparando enunciado y alternativas (índice de Jaccard).
- **Evita contar dos veces** el mismo examen cuando las fuentes difieren en el año, y calcula un mínimo de exámenes por patrón.
- **Cuenta solo la evidencia válida**: una pregunta cuenta si, sabiendo solo «pista → respuesta», se acierta entre sus opciones. La guía no se genera si a un patrón repetido le falta esa revisión.
- **Mantiene la trazabilidad**: cada patrón cita los ID de sus preguntas, y el generador falla si un ID no existe.
- **Marca lo dudoso**: claves contradictorias, años inciertos y claves resueltas con IA.
- **Separa el examen de la práctica actual**: si una guía clínica vigente difiere de la clave, lo anota aparte como «Guía actual», sin cambiar la respuesta.

## Estado

Versión actual: **0.2.0** ([cambios](CHANGELOG.md)).

Piloto con el examen de internado de EsSalud:

| Área | Preguntas | Patrones | Fijas (2 exámenes o más) | Con clave por revisar | Con nota «Guía actual» |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ginecología y Obstetricia | 474 | 312 | 71 | 24 | 18 |
| Cirugía | 418 | 295 | 59 | 35 | 8 |
| Pediatría | 353 | 268 | 47 | 37 | 11 |
| Salud Pública | 205 | 152 | 29 | 11 | 1 |
| Infectología | 121 | 90 | 12 | 3 | 3 |
| Neumología | 104 | 78 | 13 | 5 | 3 |
| Gastroenterología | 95 | 69 | 10 | 3 | 1 |
| Cardiología | 87 | 63 | 9 | 5 | 1 |
| Neurología | 69 | 51 | 13 | 1 | 0 |
| Endocrinología | 68 | 49 | 7 | 1 | 1 |
| Hematología | 61 | 44 | 4 | 1 | 0 |
| Reumatología | 48 | 41 | 4 | 1 | 2 |
| Nefrología y Urología | 63 | 47 | 6 | 2 | 1 |
| Traumatología | 37 | 30 | 6 | 2 | 0 |
| Piel, Psiquiatría, Ojos y Oído | 64 | 56 | 3 | 1 | 0 |
| Farmacología | 48 | 36 | 5 | 1 | 0 |
| Ciencias Básicas | 122 | 86 | 3 | 2 | 0 |
| **Total** | **2437** | **1767** | **301** | **135** | **50** |

Las áreas pequeñas van juntas en una sola guía. La comparación con guías vigentes está hecha en los primeros 239 patrones de Ginecología; en el resto solo cubre los puntos donde la clave parecía antigua.

Los patrones se redactaron con ayuda de IA (Claude) y están en revisión.

## Cómo funciona

```text
preguntas + listas de cada fuente
        │  scripts/cruzar.py   equivalencias y años
        ▼
data/proc/apariciones.json  +  data/patrones/essalud/*.json
        │  scripts/guia.py     validación, conteo y Markdown
        ▼
guias/essalud/<especialidad>.md
        │  scripts/app.py      app de estudio en una sola página
        ▼
guias/essalud/app/index.html
```

| Ruta | Contenido | En el repositorio |
| --- | --- | --- |
| `scripts/` | Código | Sí |
| `app/` | Plantilla de la app, sin datos | Sí |
| `config/essalud.ejemplo.json` | Plantilla de reglas por fuente | Sí |
| `ejemplos/` | Muestra de la guía y datos inventados | Sí |
| `tests/` | Pruebas | Sí |
| `data/`, `guias/`, `config/essalud.json` | Preguntas, patrones y guía completa | No |

## Uso

Requiere Python 3.9 o superior, sin dependencias externas. Pruébalo con los [datos inventados](ejemplos/demo/README.md):

```powershell
python scripts/cruzar.py --base ejemplos/demo
python scripts/guia.py --base ejemplos/demo
```

Las preguntas reales no se incluyen porque pertenecen a terceros. Para usar datos propios, ponlos en `data/` con la misma estructura de la demo, copia `config/essalud.ejemplo.json` como `config/essalud.json` y ejecuta los mismos comandos sin `--base`.

Cada especialidad se declara en `especialidades` de la configuración: nombre, archivo de patrones y nombre de salida. Con `incluye`, una guía reúne varias especialidades pequeñas. Los códigos de patrón no se pueden repetir entre especialidades.

### App de estudio

```powershell
python scripts/app.py --base ejemplos/demo
```

Crea `ejemplos/demo/guias/essalud/app/index.html`, que se abre con doble clic y funciona sin internet:

- **Hoy**: un botón para empezar una sesión de hasta 20 tarjetas. Primero salen las que toca repasar y después las nuevas, empezando por las fijas (cayeron en 2 exámenes o más).
- **Tarjeta**: muestra la fórmula (las pistas) y, al tocar, la respuesta y la trampa (con qué se confunde). Lo que se falla vuelve una vez al final de la sesión, y lo que se sabe, a los 1, 3, 7, 14 y 30 días.
- **Continuar**: si se sale antes de terminar, Hoy ofrece seguir donde se quedó, en el mismo equipo.
- **Las que fallé**: se repasan aparte, hasta saberlas otro día.
- **Áreas**: el avance de cada área y de cada tema; al tocar uno, se estudia solo ese. Se puede ver solo las fijas o todos los patrones.
- **Mi avance** (desde Hoy): fecha del examen con las tarjetas nuevas que tocan por día, historial de simulacros con las áreas por reforzar, y copia del avance.
- **Practicar › Exámenes**: lo que cayó cada año, completo o por área.
- **Practicar › Simulacro**: con o sin tiempo y con la cantidad de tarjetas que se quiera; mezcla, típico (lo que más viene) o atípico (lo que casi no sale); tarjetas nuevas, al azar o ya vistas; y filtros por área, tema, año y fijas. Al final muestra el resultado por área.
- **Practicar › Buscar**: por pista, enfermedad o código, sin importar tildes, y practicar lo encontrado.
- **Revisar** (desde Hoy): marca cada patrón como correcto o por corregir, y copia el resultado para enviarlo.

Abierta como archivo, el avance se guarda solo en ese navegador. La página no incluye las preguntas ni sus fuentes.

### Publicarla con guardado automático

El mismo comando copia `app/worker.js` junto a la app. Ese Worker de Cloudflare entrega la página y guarda el avance de cada persona en Workers KV, para seguir en cualquier equipo.

1. Copia `app/wrangler.ejemplo.jsonc` como `wrangler.jsonc` en la carpeta que contiene `worker.js`.
2. Desde esa carpeta, ejecuta `npx wrangler deploy`. El almacenamiento se crea solo la primera vez.
3. Protege el Worker con Cloudflare Access. El correo con que se entra identifica el avance; sin Access, la app funciona, pero no guarda en la nube.

Cada navegador conserva su copia. Al sincronizar se juntan las dos y queda lo más reciente de cada tarjeta.

### Word de revisión

Para generar un Word de revisión (requiere `pip install python-docx`):

```powershell
python scripts/word.py ginecologia-obstetricia --base ejemplos/demo
```

No reemplaza un Word que ya existe, porque puede tener anotaciones. Con `--salida ARCHIVO` se guarda con otro nombre.

### Hoja de fijas

```powershell
python scripts/word.py fijas --base ejemplos/demo
```

Crea un Word corto con los patrones que cayeron en 2 exámenes o más, primero los más repetidos.

### Tarjetas de Anki

```powershell
python scripts/anki.py --base ejemplos/demo
```

Crea en la carpeta `guias/essalud`:

- `anki-essalud.csv`: todas las tarjetas. Al importarlo, Anki crea un mazo por curso, como `EsSalud::Cardiología`.
- `anki-por-curso/`: un archivo por curso, sin encabezado y con dos columnas separadas por punto y coma: la pregunta, y la respuesta con su retroalimentación.

Las preguntas y las pepas se leen de `data/anki/essalud.json`; si falta una, la pregunta se arma con la fórmula. El formato está explicado al inicio de `scripts/anki.py`.

En Anki: **Archivo › Importar** y tipo de nota **Básico**. Con los archivos por curso, elige también el mazo.

## Pruebas

```powershell
python -m unittest discover tests
```

## Aviso

Proyecto independiente, sin relación con EsSalud. Es material de estudio y no sirve para tomar decisiones clínicas.

© 2026 Adriel Zumaeta. Todos los derechos reservados.
