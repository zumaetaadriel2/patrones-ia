"""Cruza preguntas.jsonl con las listas completas y calcula en qué exámenes aparece cada pregunta.

Uso: python scripts/cruzar.py   ->  data/proc/apariciones.json
Las reglas de cada fuente están en config/essalud.json (copia config/essalud.ejemplo.json):
- resta_un_anio: años en que esa fuente pone uno más que las otras.
- anio_incierto: años que no se pueden comparar con otra fuente (no se ajustan, se marcan).
- etiqueta_erronea: año mal etiquetado, que no cuenta como otra aparición.
Los años solo se alinean para no contar dos veces el mismo examen; el original se conserva.
"""
import collections, json, pathlib, re, sys, unicodedata

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/essalud"
Q = {q["id"]: q for q in map(json.loads, open(RAW / "preguntas.jsonl", encoding="utf-8"))}


CFG = json.load(open(ROOT / "config/essalud.json", encoding="utf-8"))
ERRONEAS = {r["fuente"]: r for r in CFG["etiqueta_erronea"]}


def ajustar(a):
    return a["anio"] - (a["anio"] in CFG["resta_un_anio"].get(a["fuente"], []))


def resumen(aps):
    """Años alineados, y los que solo se apoyan en un año incierto de su fuente."""
    aps = [a for a in aps if a["anio"]]

    def mal_etiquetada(a):
        r = ERRONEAS.get(a["fuente"])
        otros = {ajustar(b) for b in aps if b["fuente"] != a["fuente"]}
        return bool(r) and a["anio"] == r["dice"] and r["si_otra_dice"] in otros and not otros & set(r["y_ninguna_dice"])

    aps = [a for a in aps if not mal_etiquetada(a)]
    todos = {ajustar(a) for a in aps}
    firmes = {ajustar(a) for a in aps if a["anio"] not in CFG["anio_incierto"].get(a["fuente"], [])}
    return {"anios_ajustados": sorted(todos), "anios_inciertos": sorted(todos - firmes)}


def words(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return set(re.findall(r"[a-z0-9]{3,}", "".join(c for c in s if unicodedata.category(c) != "Mn")))


def jac(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


# Palabras de cada pregunta, calculadas una sola vez (enunciado, alternativas)
W = {i: (words(q["enunciado"]), words(" ".join(v for v in q["alternativas"].values() if v))) for i, q in Q.items()}


# Prefijos de id por sección, leídos de LEEME.md
pref = {}
for line in open(RAW / "completas/LEEME.md", encoding="utf-8"):
    m = re.match(r"\| (.+?) \| `(ESS_([A-Z]+)_\w+?_)` \|", line)
    if m:
        pref[(m[3], m[1])] = m[2]

app = collections.defaultdict(list)
for i, q in Q.items():
    g = q["extra"]["grupo_fuente"]
    if q["extra"]["atribuida_a_examen_real"]:
        for a in q["extra"]["anios_en_fuente"] or [None]:
            app[i].append({"fuente": g, "anio": a, "via": "publicada"})

stats, sueltas = collections.Counter(), []
for code, fn, g in ((f["codigo"], f["archivo"], f["nombre"]) for f in CFG["fuentes"]):
    pos = collections.Counter()
    for r in json.load(open(RAW / f"completas/{fn}", encoding="utf-8")):
        pos[r["seccion"]] += 1
        rid = f"{pref.get((code, r['seccion']), '?')}{pos[r['seccion']]:03d}"
        if rid in Q:
            stats[code, "publicada"] += 1
            continue
        if not r.get("enunciado"):
            stats[code, "ilegible"] += 1
            continue
        years = [int(y) for y in re.findall(r"20\d\d", r.get("origen") or str(r.get("anio") or ""))] or [None]
        # Se verifica la equivalencia con enunciado y alternativas; no se confía en `match`.
        ops = r.get("opciones") or []
        we, wo = words(r["enunciado"]), words(" ".join(ops))
        best = max(((jac(we, e), jac(wo, o), i) for i, (e, o) in W.items()), key=lambda x: x[0] + x[1])
        if best[0] + best[1] >= 1.0 and min(best[:2]) >= 0.25:
            stats[code, "equivalente"] += 1
            for a in years:
                app[best[2]].append({"fuente": g, "anio": a, "via": rid})
        else:
            stats[code, "suelta"] += 1
            sueltas.append({"rid": rid, "seccion": r["seccion"], "anio": years, "enunciado": r["enunciado"],
                            "opciones": ops, "resp": r.get("resp"), "parecida": best[2],
                            "sim": [round(x, 2) for x in best[:2]],
                            **resumen([{"fuente": g, "anio": a} for a in years])})

out = {}
for i, aps in app.items():
    out[i] = {"apariciones": aps, **resumen(aps)}
json.dump({"preguntas": out, "sueltas": sueltas}, open(ROOT / "data/proc/apariciones.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(dict(stats))
print("anios ajustados por pregunta:", collections.Counter(len(v["anios_ajustados"]) for v in out.values()))
print("sueltas por seccion:", collections.Counter(s["seccion"] for s in sueltas).most_common())
