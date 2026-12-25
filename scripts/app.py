"""Genera la app de estudio: una sola página que funciona sin internet.

Uso: python scripts/app.py [--base CARPETA]   ->  guias/essalud/app/index.html y guias/essalud/worker.js
"""
import argparse, json, pathlib, re, shutil, sys

from guia import ROOT, cargar, limpio, lista, nivel

PLANTILLA, WORKER = ROOT / "app/plantilla.html", ROOT / "app/worker.js"


def anios(p):
    """Años en que cayó, para practicar un examen. Vacío si ninguna pregunta lo confirma."""
    return [y for grupo in p["ex"] for y in grupo] if p["n"] else []


def trampa(p):
    """La tarjeta ya pone el título «Trampa»: se quita si el texto lo repite."""
    texto = re.sub(r"^Trampas?: ", "", limpio(p["distincion"])) if p["distincion"] else ""
    return texto[:1].upper() + texto[1:] or None


def datos(especialidades):
    """Solo lo que se muestra: ni preguntas, ni sus ID, ni nombres de academias."""
    return {
        "titulo": "Patrones EsSalud",
        "clave": "patrones-essalud",  # si cambia, se pierde el avance guardado
        "patrones": [{"id": p["id"], "esp": e["nombre"], "tema": p["tema"], "pistas": p["pistas"],
                      "respuesta": p["respuesta"], "distincion": trampa(p),
                      "alerta": limpio(p["alerta"]) if p["alerta"] else None, "marca": p.get("marca"), "guia": p.get("guia"),
                      "ia": p["ia"], "trampa_ia": p.get("trampa_ia", False),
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
    shutil.copyfile(WORKER, base / "guias/essalud/worker.js")  # wrangler lo busca junto a la carpeta app/
    print(f"{sum(len(e['patrones']) for e in especialidades)} patrones -> {salida}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
