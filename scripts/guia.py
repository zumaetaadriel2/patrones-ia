"""Valida los patrones y genera la guía en Markdown.

Uso: python scripts/guia.py                       (genera guias/essalud/<especialidad>.md)
     python scripts/guia.py --claves              (además lista cada patrón con la clave de sus preguntas)
     python scripts/guia.py --base ejemplos/demo  (usa los datos inventados)

Cada patrón ★★ o ★★★ debe llevar en `revision` todas sus preguntas, comparadas una por una con el patrón:
"igual" si, sabiendo solo «pista → respuesta», se acierta entre sus opciones; si no, "distinta: motivo".
Las distintas quedan como evidencia, pero no cuentan para las estrellas.

`guia` es opcional: lo que dice una guía clínica vigente cuando difiere de la clave. No cambia la respuesta.
Las especialidades se declaran en `especialidades` de config/essalud.json. Una guía puede reunir varias:
`incluye` lista los nombres que tienen esas preguntas en los datos.
"""
import argparse, itertools, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def grupos(ys):
    """Agrupa años contiguos: entre academias el mismo examen puede diferir en un año."""
    g = []
    for y in sorted(set(ys)):
        if g and y - g[-1][0] <= 1:
            g[-1].append(y)
        else:
            g.append([y])
    return g


def minimo(registros):
    """Número mínimo de exámenes: un año incierto Y puede ser Y o Y-1."""
    todos = {y for r in registros for y in r["anios_ajustados"]}
    inciertos = {y for r in registros for y in r["anios_inciertos"]}
    inciertos -= {y for r in registros for y in r["anios_ajustados"] if y not in r["anios_inciertos"]}
    opciones = itertools.product(*[(y, y - 1) for y in sorted(inciertos)])
    n = min(len(grupos((todos - inciertos) | set(c))) for c in opciones)
    return grupos(todos), inciertos, n


def nivel(p):
    return "★★★" if p["n"] >= 4 else "★★" if p["n"] >= 2 else "★"


def fijas(patrones):
    """Los que cayeron en 2 exámenes o más, primero los más repetidos."""
    return sorted((p for p in patrones if p["n"] >= 2), key=lambda p: -p["n"])


def revisar(p):
    """Errores de revisión: un patrón repetido exige haber comparado cada enunciado con lo que dice el patrón."""
    if p["n"] < 2:
        return []
    revision = p.get("revision", {})
    return [f"{p['id']}: falta revisar {i}" for i in p["ids"]
            if revision.get(i) != "igual" and not re.match(r"distinta: \S", revision.get(i, ""))]


def distintas(p):
    """Preguntas que se revisaron y piden otra cosa, con el motivo."""
    return {i: p["revision"][i].removeprefix("distinta: ") for i in p["ids"]
            if p.get("revision", {}).get(i, "igual") != "igual"}


def lista(p):
    def fmt(g):
        texto = str(g[0]) if len(g) == 1 else f"{g[0]}-{g[-1] % 100:02d}"
        return texto + ("?" if set(g) <= p["inc"] else "")
    return ", ".join(map(fmt, p["ex"])) or "sin año"


def limpio(s):
    """Cambia los ID de pregunta, que no le sirven a quien revisa, por «una pregunta» y «otra»."""
    empieza_con_id = s.startswith("`")
    s = re.sub(r" \(`[^`]*`\)", "", s)
    nombres = iter(("una pregunta", "otra"))
    s = re.sub(r"`[^`]*`", lambda m: next(nombres, "otra"), s)
    return s[:1].upper() + s[1:] if empieza_con_id else s  # «pH» no se cambia por «PH»


def contar(patrones, preguntas, ap):
    """Añade a cada patrón sus ID válidos y en cuántos exámenes cayó. Falla si un ID no existe o falta revisar."""
    sueltas = {s["rid"]: s for s in ap["sueltas"]}
    via = {a["via"]: i for i, v in ap["preguntas"].items() for a in v["apariciones"] if a["via"].startswith("ESS_")}
    errores = []
    for p in patrones:
        p["ids"] = []
        for i in p["preguntas"]:
            i = i if i in preguntas or i in sueltas else via.get(i)
            if i is None:
                errores.append((p["id"], p["preguntas"]))
            elif i not in p["ids"]:
                p["ids"].append(i)
        p["ex"], p["inc"], p["n"] = minimo([ap["preguntas"].get(i) or sueltas[i] for i in p["ids"]])
        p["ia"] = all(preguntas[i]["extra"]["clave_resuelta_por"] == "app" if i in preguntas else not sueltas[i]["resp"]
                      for i in p["ids"])
    if errores:
        raise ValueError(f"ID inexistentes: {errores}")
    pendientes = [e for p in patrones for e in revisar(p)]
    if pendientes:
        raise ValueError("Compara el enunciado con el patrón y anótalo en `revision`:\n" + "\n".join(pendientes))
    for p in patrones:
        cuentan = [i for i in p["ids"] if i not in distintas(p)]
        if cuentan:
            p["ex"], p["inc"], p["n"] = minimo([ap["preguntas"].get(i) or sueltas[i] for i in cuentan])
        else:
            p["n"] = 0
    return patrones


def cargar(base):
    """Devuelve (especialidades con sus patrones ya contados, preguntas por id, configuración)."""
    base = pathlib.Path(base)
    with open(base / "data/raw/essalud/preguntas.jsonl", encoding="utf-8") as f:
        preguntas = {q["id"]: q for q in map(json.loads, f)}
    ap, cfg = leer(base / "data/proc/apariciones.json"), leer(base / "config/essalud.json")
    especialidades = [{**e, "patrones": contar(leer(base / "data/patrones/essalud" / e["archivo"]), preguntas, ap)}
                      for e in cfg["especialidades"]]
    ids = [p["id"] for e in especialidades for p in e["patrones"]]
    repetidos = sorted({i for i in ids if ids.count(i) > 1})
    if repetidos:
        raise ValueError(f"Códigos de patrón repetidos: {repetidos}")  # el avance de la app se guarda por código
    return especialidades, preguntas, cfg


def markdown(esp, preguntas, cfg, en_otras=frozenset()):
    """`en_otras`: ID de preguntas que ya están en un patrón de otra especialidad."""
    patrones, nombre = esp["patrones"], esp["nombre"]
    nombres = esp.get("incluye", [nombre])
    total = {i for i, q in preguntas.items()
             if q["extra"]["atribuida_a_examen_real"] and q["especialidad"] in nombres}
    usadas = {i for p in patrones for i in p["ids"]}
    n = {k: sum(nivel(p) == k for p in patrones) for k in ("★★★", "★★", "★")}
    anios = [preguntas[i]["anio"] for i in total if preguntas[i]["anio"]]
    o = [f"# Patrones EsSalud: {nombre}", "",
         f"**{len(patrones)} patrones** sacados de {len(usadas & total)} de las {len(total)} preguntas de la especialidad "
         f"({min(anios)}–{max(anios)}). Uso personal: las claves vienen de academias, ninguna es oficial.", "",
         "## Cómo leerla", "",
         "- **Pistas → Pensar en**: lo que aparece en el caso y la respuesta que suele buscar.",
         f"- **★★★** cayó en 4 exámenes o más ({n['★★★']}) · **★★** en 2 o 3 ({n['★★']}) · "
         f"**★** visto una sola vez o sin año ({n['★']}).",
         *cfg["notas_anios"],
         "- 🤖 indica que ninguna academia traía la clave: se resolvió con IA.",
         "- ⚠️ marca una clave dudosa o contradictoria: revísala antes de memorizarla.",
         "- 📘 **Guía actual** dice qué recomienda hoy una guía clínica cuando difiere de la clave. "
         "En el examen manda la clave.", "",
         "## Lo primero: cómo pregunta EsSalud", "",
         *esp["estilo_examen"], "",
         "## Los que más se repiten", "", "| Pistas | Pensar en | Exámenes |", "| --- | --- | --- |"]
    for p in sorted((p for p in patrones if nivel(p) == "★★★"), key=lambda p: -p["n"]):
        o.append(f"| {p['pistas']} | **{p['respuesta']}** | {lista(p)} |")
    o += ["", "## Patrones por tema"]
    tema = None
    for p in patrones:
        if p["tema"] != tema:
            tema = p["tema"]
            o += ["", f"### {tema}"]
        o += ["", f"**{p['pistas']} → {p['respuesta']}** {nivel(p)}{' 🤖' if p['ia'] else ''} · {p['id']}"]
        if p["distincion"]:
            o.append(f"- Trampa: {p['distincion']}{' (escrita con IA, sin revisar)' if p.get('trampa_ia') else ''}")
        if p.get("marca"):
            o.append(f"- ✅ Qué marcar: {p['marca']}")
        if p["alerta"]:
            o.append(f"- ⚠️ {p['alerta']}")
        if p.get("guia"):
            o.append(f"- 📘 Guía actual: {p['guia']}")
        o.append(f"- Evidencia: {lista(p)} · `{', '.join(i.removeprefix('ESS_') for i in p['ids'])}`")
    o += ["", "## Claves por revisar", ""]
    o += [f"- **{p['pistas']}** ({p['id']}): {p['alerta']}" for p in patrones if p["alerta"]]
    fuera = sorted(total - usadas - en_otras)
    ajenas = len((total - usadas) & en_otras)
    o += ["", "## Preguntas sin patrón", ""]
    if fuera:
        o += [f"{len(fuera)} preguntas no entraron en ningún patrón, por ser datos sueltos o de poca utilidad:", "",
              ", ".join(f"`{i.removeprefix('ESS_')}`" for i in fuera), ""]
    elif not ajenas:
        o += ["Ninguna.", ""]
    if ajenas:
        o += [f"Preguntas de esta especialidad que ya están en patrones de otra: {ajenas}.", ""]
    return "\n".join(o)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Genera la guía de patrones en Markdown.")
    ap.add_argument("--base", type=pathlib.Path, default=ROOT, help="carpeta con config/ y data/")
    ap.add_argument("--claves", action="store_true", help="lista cada patrón con la clave de sus preguntas")
    args = ap.parse_args(argv)
    especialidades, preguntas, cfg = cargar(args.base)
    for esp in especialidades:
        patrones = esp["patrones"]
        if args.claves:
            for p in patrones:
                claves = [preguntas[i]["alternativas"][preguntas[i]["clave"]][:70] if i in preguntas else "(sin clave)"
                          for i in p["ids"]]
                print(f"{p['id']} {p['pistas'][:80]} => {p['respuesta'][:80]} || " + " ; ".join(dict.fromkeys(claves)))
        salida = args.base / f"guias/essalud/{esp['salida']}.md"
        salida.parent.mkdir(parents=True, exist_ok=True)
        en_otras = {i for e in especialidades if e is not esp for p in e["patrones"] for i in p["ids"]}
        salida.write_text(markdown(esp, preguntas, cfg, en_otras), encoding="utf-8", newline="\n")
        print(f"{len(patrones)} patrones -> {salida}")
        for p in patrones:
            for i, motivo in distintas(p).items():
                print(f"No cuenta en {p['id']} {nivel(p)}: {i}, {motivo}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
