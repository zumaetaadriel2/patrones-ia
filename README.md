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

## Estado

Piloto con el examen de internado de EsSalud, en Ginecología y Obstetricia:

| | |
| --- | ---: |
| Preguntas analizadas | 474 |
| Patrones | 239 |
| Patrones vistos en 2 exámenes o más | 70 |
| Patrones con clave por revisar | 24 |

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

### App de estudio

```powershell
python scripts/app.py --base ejemplos/demo
```

Crea `ejemplos/demo/guias/essalud/app/index.html`, que se abre con doble clic y funciona sin internet:

- **Estudiar**: muestra las pistas y luego la respuesta. Lo que se falla vuelve en la misma sesión, y lo que se sabe, a los 1, 3, 7, 14 y 30 días.
- **Buscar**: por pista, enfermedad o código, sin importar tildes.
- **Revisar**: marca cada patrón como correcto o por corregir, y copia el resultado para enviarlo.

El avance se guarda solo en ese navegador. La página no incluye las preguntas ni sus fuentes.

### Word de revisión

Para generar un Word de revisión (requiere `pip install python-docx`):

```powershell
python scripts/word.py --base ejemplos/demo
```

Con `--salida ARCHIVO` se guarda con otro nombre, para no pisar un Word que ya tenga anotaciones.

## Pruebas

```powershell
python -m unittest discover tests
```

## Aviso

Proyecto independiente, sin relación con EsSalud. Es material de estudio y no sirve para tomar decisiones clínicas.

© 2026 Adriel Zumaeta. Todos los derechos reservados.
