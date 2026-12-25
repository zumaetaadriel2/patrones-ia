"""Exporta todos los patrones como tarjetas de Anki: pregunta; respuesta con su retroalimentación.

Uso: python scripts/anki.py [--base CARPETA]

- guias/essalud/anki-essalud.csv: todas; al importarlo, Anki crea un mazo por curso (EsSalud::Cardiología).
- guias/essalud/anki-por-curso/<curso>.csv: un archivo por curso, solo con pregunta y respuesta.

La pregunta, la «pepa» y la trampa que falte salen de data/anki/essalud.json, por código de patrón:
{"DEM-001": {"pregunta": "...", "pepa": "...", "trampa": "..."}}
Si la pregunta empieza con «~», se antepone la fórmula del patrón.
"""
import argparse, csv, html, json, pathlib, re, sys, unicodedata

from app import trampa
from guia import ROOT, cargar, limpio

MAZO = "EsSalud"
# Anki lee estas líneas al importar; no son tarjetas.
CABECERA = "#separator:Semicolon\n#html:true\n#deck column:3\n"


def curso(p, e):
    """Una guía puede reunir varias especialidades; si sus temas son esas especialidades, cada una es un curso."""
    return p["tema"] if {x["tema"] for x in e["patrones"]} <= set(e.get("incluye", [])) else e["nombre"]


def nombre_archivo(texto):
    sin_tildes = unicodedata.normalize("NFD", texto.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sin_tildes).strip("-")


def pregunta(p, texto):
    if not texto.startswith("~"):
        return texto
    formula = p["pistas"].replace(" + ", ", ")
    return f"{formula[:1].upper()}{formula[1:]}{'' if formula.endswith(('.', '?')) else '.'} {texto[1:]}"


def reverso(p, extra, nombre_curso):
    """Respuesta corta y retroalimentación, en HTML: Anki lo reconoce al importar."""
    propia = trampa(p)
    partes = [("Pepa", extra.get("pepa")), ("Trampa", propia or extra.get("trampa")), ("Qué marcar", p.get("marca")),
              ("Clave dudosa", p["alerta"] and limpio(p["alerta"])), ("Guía actual", p.get("guia"))]
    veces = {0: "Sin año confirmado", 1: "Cayó en 1 examen"}.get(p["n"], f"Fija: cayó en {p['n']} exámenes")
    pie = [nombre_curso, veces, p["id"]]
    if p["ia"]:
        pie.append("clave resuelta con IA")
    if p.get("trampa_ia") or not propia and extra.get("trampa"):
        pie.append("trampa sin revisar")
    return "<br>".join([f"<b>{html.escape(p['respuesta'], quote=False)}</b>", "",
                        *(f"<b>{titulo}:</b> {html.escape(texto, quote=False)}" for titulo, texto in partes if texto),
                        "", f"<small>{html.escape(' · '.join(pie), quote=False)}</small>"])


def tarjetas(especialidades, textos):
    """Pregunta, respuesta y curso de cada patrón. Primero lo que más se repite: Anki muestra las nuevas en este orden."""
    todos = [(p, curso(p, e)) for e in especialidades for p in e["patrones"]]
    filas = []
    for p, nombre_curso in sorted(todos, key=lambda x: -x[0]["n"]):
        extra = textos.get(p["id"], {})
        filas.append([html.escape(pregunta(p, extra.get("pregunta", "~¿En qué piensas?")), quote=False),
                      reverso(p, extra, nombre_curso), nombre_curso])
    preguntas = [f[0] for f in filas]
    if repetidas := sorted({x for x in preguntas if preguntas.count(x) > 1}):
        raise ValueError(f"Anki descarta las preguntas repetidas: {repetidas}")
    return filas


def escribir(archivo, filas, cabecera=""):
    with open(archivo, "w", encoding="utf-8", newline="") as f:
        f.write(cabecera)
        csv.writer(f, delimiter=";", lineterminator="\n").writerows(filas)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Exporta los patrones a un CSV para Anki.")
    ap.add_argument("--base", type=pathlib.Path, default=ROOT, help="carpeta con config/ y data/")
    base = ap.parse_args(argv).base
    archivo = base / "data/anki/essalud.json"
    textos = json.loads(archivo.read_text(encoding="utf-8")) if archivo.exists() else {}
    filas = tarjetas(cargar(base)[0], textos)
    salida, carpeta = base / "guias/essalud/anki-essalud.csv", base / "guias/essalud/anki-por-curso"
    carpeta.mkdir(parents=True, exist_ok=True)
    escribir(salida, [[q, r, f"{MAZO}::{c}"] for q, r, c in filas], CABECERA)
    print(f"{len(filas)} tarjetas -> {salida}")
    for nombre in dict.fromkeys(c for _, _, c in sorted(filas, key=lambda f: f[2])):
        propias = [[q, r] for q, r, c in filas if c == nombre]
        escribir(carpeta / f"{nombre_archivo(nombre)}.csv", propias)
        print(f"  {nombre}: {len(propias)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
