"""Valida los patrones y genera la guía en Markdown.

Uso: python scripts/guia.py          (genera guias/essalud/ginecologia-obstetricia.md)
     python scripts/guia.py --claves (además lista cada patrón con la clave de sus preguntas)
"""
import itertools, json, pathlib, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
Q = {q["id"]: q for q in map(json.loads, open(ROOT / "data/raw/essalud/preguntas.jsonl", encoding="utf-8"))}
AP = json.load(open(ROOT / "data/proc/apariciones.json", encoding="utf-8"))
CFG = json.load(open(ROOT / "config/essalud.json", encoding="utf-8"))
PAT = json.load(open(ROOT / "data/patrones/essalud/gyo.json", encoding="utf-8"))
SUELTAS = {s["rid"]: s for s in AP["sueltas"]}
VIA = {a["via"]: i for i, v in AP["preguntas"].items() for a in v["apariciones"] if a["via"].startswith("ESS_")}


def grupos(ys):
    """Agrupa años contiguos: entre academias el mismo examen puede diferir en un año."""
    g = []
    for y in sorted(set(ys)):
        if g and y - g[-1][0] <= 1:
            g[-1].append(y)
        else:
            g.append([y])
    return g


def minimo(ids):
    """Número mínimo de exámenes: un año incierto Y puede ser Y o Y-1."""
    reg = [AP["preguntas"].get(i) or SUELTAS[i] for i in ids]
    todos = {y for r in reg for y in r["anios_ajustados"]}
    inc = sorted({y for r in reg for y in r["anios_inciertos"]}
                 - {y for r in reg for y in r["anios_ajustados"] if y not in r["anios_inciertos"]})
    n = min(len(grupos((todos - set(inc)) | set(c))) for c in itertools.product(*[(y, y - 1) for y in inc]))
    return grupos(todos), set(inc), n


errores = []
for p in PAT:
    ids = []
    for i in p["preguntas"]:
        i = i if i in Q or i in SUELTAS else VIA.get(i)
        if i is None:
            errores.append((p["id"], p["preguntas"]))
        elif i not in ids:
            ids.append(i)
    p["ids"] = ids
    p["ex"], p["inc"], p["n"] = minimo(ids)
    p["ia"] = all(i not in Q or Q[i]["extra"]["clave_resuelta_por"] == "app" for i in ids)
if errores:
    sys.exit(f"ID inexistentes: {errores}")

if "--claves" in sys.argv:
    for p in PAT:
        ks = [Q[i]["alternativas"][Q[i]["clave"]][:70] if i in Q else "(sin clave)" for i in p["ids"]]
        print(f"{p['id']} {p['pistas'][:80]} => {p['respuesta'][:80]} || " + " ; ".join(dict.fromkeys(ks)))

nivel = lambda p: "★★★" if p["n"] >= 4 else "★★" if p["n"] >= 2 else "★"
fmt = lambda g, inc: (str(g[0]) if len(g) == 1 else f"{g[0]}-{g[-1] % 100:02d}") + ("?" if set(g) <= inc else "")
lista = lambda p: ", ".join(fmt(g, p["inc"]) for g in p["ex"]) or "sin año"
gyo = {i for i, q in Q.items() if q["extra"]["atribuida_a_examen_real"] and q["especialidad"].startswith("Ginec")}
usadas = {i for p in PAT for i in p["ids"]}
n = {k: sum(nivel(p) == k for p in PAT) for k in ("★★★", "★★", "★")}

o = ["# Patrones EsSalud: Ginecología y Obstetricia", "",
     f"**{len(PAT)} patrones** sacados de {len(usadas & gyo)} de las {len(gyo)} preguntas de la especialidad (2001–2026). "
     "Uso personal: las claves vienen de academias, ninguna es oficial.", "",
     "## Cómo leerla", "",
     "- **Pistas → Pensar en**: lo que aparece en el caso y la respuesta que suele buscar.",
     f"- **★★★** cayó en 4 exámenes o más ({n['★★★']}) · **★★** en 2 o 3 ({n['★★']}) · **★** visto una sola vez o sin año ({n['★']}).",
     *CFG["notas_anios"],
     "- 🤖 indica que ninguna academia traía la clave: se resolvió con IA.",
     "- ⚠️ marca una clave dudosa o contradictoria: revísala antes de memorizarla.", "",
     "## Lo primero: cómo pregunta EsSalud", "",
     *CFG["estilo_examen"], "",
     "## Los que más se repiten", "", "| Pistas | Pensar en | Exámenes |", "| --- | --- | --- |"]
for p in sorted((p for p in PAT if nivel(p) == "★★★"), key=lambda p: -p["n"]):
    o.append(f"| {p['pistas']} | **{p['respuesta']}** | {lista(p)} |")
o += ["", "## Patrones por tema"]
tema = None
for p in PAT:
    if p["tema"] != tema:
        tema = p["tema"]
        o += ["", f"### {tema}"]
    o += ["", f"**{p['pistas']} → {p['respuesta']}** {nivel(p)}{' 🤖' if p['ia'] else ''} · {p['id']}"]
    if p["distincion"]:
        o.append(f"- No confundir: {p['distincion']}")
    if p["alerta"]:
        o.append(f"- ⚠️ {p['alerta']}")
    ids = ", ".join(i.removeprefix("ESS_") for i in p["ids"])
    o.append(f"- Evidencia: {lista(p)} · `{ids}`")
o += ["", "## Claves por revisar", ""]
o += [f"- **{p['pistas']}** ({p['id']}): {p['alerta']}" for p in PAT if p["alerta"]]
fuera = sorted(gyo - usadas)
o += ["", "## Preguntas sin patrón", "",
      f"{len(fuera)} preguntas no entraron en ningún patrón, por ser datos sueltos o de poca utilidad:", "",
      ", ".join(f"`{i.removeprefix('ESS_')}`" for i in fuera), ""]
(ROOT / "guias/essalud/ginecologia-obstetricia.md").write_text("\n".join(o), encoding="utf-8", newline="\n")
nov = [i for i in gyo if i.startswith("ESS_2026")]
prev = [i for i in nov if any(i in p["ids"] and p["ex"][0][0] < 2026 for p in PAT)]
print(len(PAT), "patrones", n, "| solo IA", sum(p["ia"] for p in PAT), "| usadas", len(usadas & gyo), "de", len(gyo), "| 2026 con antecedente:", len(prev), "de", len(nov),
      sorted(set(nov) - set(prev)), "| alertas", sum(bool(p["alerta"]) for p in PAT))
print("sin patrón:", [i[4:] for i in fuera])
