"""Cruza preguntas.jsonl con las listas completas y calcula en qué exámenes aparece cada pregunta.

Uso: python scripts/cruzar.py [--base CARPETA]   ->  data/proc/apariciones.json
Las reglas de cada fuente están en config/essalud.json (copia config/essalud.ejemplo.json):
- resta_un_anio: años en que esa fuente pone uno más que las otras.
- anio_incierto: años que no se pueden comparar con otra fuente (no se ajustan, se marcan).
- etiqueta_erronea: año mal etiquetado, que no cuenta como otra aparición.
Los años solo se alinean para no contar dos veces el mismo examen; el original se conserva.
"""
import argparse, collections, json, pathlib, re, sys, unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def ajustar(a, cfg):
    return a["anio"] - (a["anio"] in cfg["resta_un_anio"].get(a["fuente"], []))


def resumen(aps, cfg):
    """Años alineados, y los que solo se apoyan en un año incierto de su fuente."""
    erroneas = {r["fuente"]: r for r in cfg["etiqueta_erronea"]}
    aps = [a for a in aps if a["anio"]]

    def mal_etiquetada(a):
        r = erroneas.get(a["fuente"])
        otros = {ajustar(b, cfg) for b in aps if b["fuente"] != a["fuente"]}
        return bool(r) and a["anio"] == r["dice"] and r["si_otra_dice"] in otros and not otros & set(r["y_ninguna_dice"])

    aps = [a for a in aps if not mal_etiquetada(a)]
    todos = {ajustar(a, cfg) for a in aps}
    firmes = {ajustar(a, cfg) for a in aps if a["anio"] not in cfg["anio_incierto"].get(a["fuente"], [])}
    return {"anios_ajustados": sorted(todos), "anios_inciertos": sorted(todos - firmes)}


def words(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return set(re.findall(r"[a-z0-9]{3,}", "".join(c for c in s if unicodedata.category(c) != "Mn")))


def jac(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def mas_parecida(registro, palabras):
    """(parecido del enunciado, parecido de las alternativas, id) de la pregunta más parecida."""
    we, wo = words(registro["enunciado"]), words(" ".join(registro.get("opciones") or []))
    return max(((jac(we, e), jac(wo, o), i) for i, (e, o) in palabras.items()), key=lambda x: x[0] + x[1])


def es_equivalente(parecido):
    return parecido[0] + parecido[1] >= 1.0 and min(parecido[:2]) >= 0.25


def cruzar(base):
    base = pathlib.Path(base)
    raw, cfg = base / "data/raw/essalud", leer(base / "config/essalud.json")
    with open(raw / "preguntas.jsonl", encoding="utf-8") as f:
        preguntas = {q["id"]: q for q in map(json.loads, f)}
    # Palabras de cada pregunta, calculadas una sola vez (enunciado, alternativas)
    palabras = {i: (words(q["enunciado"]), words(" ".join(v for v in q["alternativas"].values() if v)))
                for i, q in preguntas.items()}
    # Prefijos de id por sección, leídos de LEEME.md
    prefijos = {}
    for linea in (raw / "completas/LEEME.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\| (.+?) \| `(ESS_([A-Z]+)_\w+?_)` \|", linea)
        if m:
            prefijos[(m[3], m[1])] = m[2]

    apariciones = collections.defaultdict(list)
    for i, q in preguntas.items():
        if q["extra"]["atribuida_a_examen_real"]:
            for a in q["extra"]["anios_en_fuente"] or [None]:
                apariciones[i].append({"fuente": q["extra"]["grupo_fuente"], "anio": a, "via": "publicada"})

    stats, sueltas = collections.Counter(), []
    for f in cfg["fuentes"]:
        pos = collections.Counter()
        for r in leer(raw / "completas" / f["archivo"]):
            pos[r["seccion"]] += 1
            rid = f"{prefijos.get((f['codigo'], r['seccion']), '?')}{pos[r['seccion']]:03d}"
            if rid in preguntas:
                stats[f["codigo"], "publicada"] += 1
                continue
            if not r.get("enunciado"):
                stats[f["codigo"], "ilegible"] += 1
                continue
            anios = [int(y) for y in re.findall(r"20\d\d", r.get("origen") or str(r.get("anio") or ""))] or [None]
            # Se verifica la equivalencia con enunciado y alternativas; no se confía en `match`.
            mejor = mas_parecida(r, palabras)
            if es_equivalente(mejor):
                stats[f["codigo"], "equivalente"] += 1
                for a in anios:
                    apariciones[mejor[2]].append({"fuente": f["nombre"], "anio": a, "via": rid})
            else:
                stats[f["codigo"], "suelta"] += 1
                sueltas.append({"rid": rid, "seccion": r["seccion"], "anio": anios, "enunciado": r["enunciado"],
                                "opciones": r.get("opciones") or [], "resp": r.get("resp"), "parecida": mejor[2],
                                "sim": [round(x, 2) for x in mejor[:2]],
                                **resumen([{"fuente": f["nombre"], "anio": a} for a in anios], cfg)})
    salida = {"preguntas": {i: {"apariciones": aps, **resumen(aps, cfg)} for i, aps in apariciones.items()},
              "sueltas": sueltas}
    return salida, stats


def main(argv=None):
    ap = argparse.ArgumentParser(description="Cruza las fuentes y alinea los años.")
    ap.add_argument("--base", type=pathlib.Path, default=ROOT, help="carpeta con config/ y data/")
    base = ap.parse_args(argv).base
    salida, stats = cruzar(base)
    destino = base / "data/proc/apariciones.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    for (codigo, tipo), n in sorted(stats.items()):
        print(f"{codigo}: {n} {tipo}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
