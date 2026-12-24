"""Genera la app de estudio: una sola página que funciona sin internet.

Uso: python scripts/app.py [--base CARPETA]   ->  guias/essalud/app/index.html
"""
import argparse, json, pathlib, sys

from guia import ESPECIALIDAD, ROOT, cargar, limpio, lista, nivel

PLANTILLA = ROOT / "app/plantilla.html"


def datos(patrones):
    """Solo lo que se muestra: ni preguntas, ni sus ID, ni nombres de academias."""
    def avisos(p):
        a = [limpio(p["alerta"])] if p["alerta"] else []
        return a + ["La clave la resolvió una IA; ninguna academia la traía."] * p["ia"]
    return {
        "titulo": f"Patrones EsSalud: {ESPECIALIDAD}",
        "clave": "patrones-essalud",
        "patrones": [{"id": p["id"], "tema": p["tema"], "pistas": p["pistas"], "respuesta": p["respuesta"],
                      "distincion": limpio(p["distincion"]) if p["distincion"] else None, "avisos": avisos(p),
                      "nivel": len(nivel(p)), "cayo": lista(p)} for p in patrones],
    }


def pagina(patrones):
    # «<» se escapa para que ningún texto pueda cerrar la etiqueta <script>.
    texto = json.dumps(datos(patrones), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return PLANTILLA.read_text(encoding="utf-8").replace("__DATOS__", texto)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Genera la app de estudio.")
    ap.add_argument("--base", type=pathlib.Path, default=ROOT, help="carpeta con config/ y data/")
    base = ap.parse_args(argv).base
    patrones = cargar(base)[0]
    salida = base / "guias/essalud/app/index.html"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(pagina(patrones), encoding="utf-8", newline="\n")
    print(f"{len(patrones)} patrones -> {salida}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
