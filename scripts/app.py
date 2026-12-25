"""Genera la app de estudio: una sola página que funciona sin internet.

Uso: python scripts/app.py [--base CARPETA]   ->  guias/essalud/app/index.html
"""
import argparse, json, pathlib, sys

from guia import ROOT, cargar, limpio, lista, nivel

PLANTILLA = ROOT / "app/plantilla.html"


def anios(p):
    """Años en que cayó, para practicar un examen. Vacío si ninguna pregunta lo confirma."""
    return [y for grupo in p["ex"] for y in grupo] if p["n"] else []


def datos(especialidades):
    """Solo lo que se muestra: ni preguntas, ni sus ID, ni nombres de academias."""
    return {
        "titulo": "Patrones EsSalud",
        "clave": "patrones-essalud",  # si cambia, se pierde el avance guardado
        "patrones": [{"id": p["id"], "esp": e["nombre"], "tema": p["tema"], "pistas": p["pistas"],
                      "respuesta": p["respuesta"], "distincion": limpio(p["distincion"]) if p["distincion"] else None,
                      "alerta": limpio(p["alerta"]) if p["alerta"] else None, "guia": p.get("guia"), "ia": p["ia"],
                      "nivel": len(nivel(p)), "n": p["n"], "anios": anios(p),
                      "inciertos": sorted(set(anios(p)) & p["inc"]), "cayo": lista(p)} for e in especialidades for p in e["patrones"]],
    }


def pagina(especialidades):
    # «<» se escapa para que ningún texto pueda cerrar la etiqueta <script>.
    texto = json.dumps(datos(especialidades), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return PLANTILLA.read_text(encoding="utf-8").replace("__DATOS__", texto)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Genera la app de estudio.")
    ap.add_argument("--base", type=pathlib.Path, default=ROOT, help="carpeta con config/ y data/")
    base = ap.parse_args(argv).base
    especialidades = cargar(base)[0]
    salida = base / "guias/essalud/app/index.html"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(pagina(especialidades), encoding="utf-8", newline="\n")
    print(f"{sum(len(e['patrones']) for e in especialidades)} patrones -> {salida}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
