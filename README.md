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
- **Mantiene la trazabilidad**: cada patrón cita los ID de sus preguntas, y el generador falla si un ID no existe.
- **Marca lo dudoso**: claves contradictorias, años inciertos y claves resueltas con IA.

## Estado

Piloto con el examen de internado de EsSalud, en Ginecología y Obstetricia:

| | |
| --- | ---: |
| Preguntas analizadas | 474 |
| Patrones | 232 |
| Patrones vistos en 2 exámenes o más | 86 |
| Patrones con clave por revisar | 20 |

Los patrones se redactaron con ayuda de IA (Claude) y están en revisión.

## Cómo funciona

```text
preguntas + listas de cada fuente
        │  scripts/cruzar.py   equivalencias y años
        ▼
data/proc/apariciones.json  +  data/patrones/essalud/gyo.json
        │  scripts/guia.py     validación, conteo y Markdown
        ▼
guias/essalud/ginecologia-obstetricia.md
```

| Ruta | Contenido | En el repositorio |
| --- | --- | --- |
| `scripts/` | Código | Sí |
| `config/essalud.ejemplo.json` | Plantilla de reglas por fuente | Sí |
| `ejemplos/` | Muestra de la guía | Sí |
| `data/`, `guias/`, `config/essalud.json` | Preguntas, patrones y guía completa | No |

## Uso

Requiere Python 3.9 o superior, sin dependencias externas. Las preguntas no se incluyen porque pertenecen a terceros, así que hacen falta datos propios en `data/raw/`.

```powershell
Copy-Item config/essalud.ejemplo.json config/essalud.json
python scripts/cruzar.py
python scripts/guia.py
```

## Aviso

Proyecto independiente, sin relación con EsSalud. Es material de estudio y no sirve para tomar decisiones clínicas.

© 2026 Adriel Zumaeta. Todos los derechos reservados.
