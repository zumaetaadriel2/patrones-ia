"""Genera un Word para que otra persona revise los patrones, o una hoja corta con las fijas.

Uso: python scripts/word.py ESPECIALIDAD [--base CARPETA] [--salida ARCHIVO]   (revisión)
     python scripts/word.py fijas [--base CARPETA] [--salida ARCHIVO]          (hoja para estudiar)
ESPECIALIDAD es el campo `salida` de config/essalud.json, por ejemplo cirugia.
Sin --salida escribe guias/essalud/revision-<especialidad>.docx o fijas.docx. No reemplaza un archivo que ya existe.
Requiere python-docx (pip install python-docx).
"""
import argparse, itertools, pathlib, re

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from guia import ROOT, cargar, fijas, limpio, lista, nivel

AZUL, GRIS, ROJO = RGBColor(0x1F, 0x3A, 0x5F), RGBColor(0x59, 0x59, 0x59), RGBColor(0x9C, 0x2A, 0x00)
ANCHOS = [Cm(1.9), Cm(9.6), Cm(2.3), Cm(4.2)]
ANCHOS_FIJAS = [Cm(7.4), Cm(7.6), Cm(3)]


def sombra(celda, color):
    s = OxmlElement("w:shd")
    for k, v in (("val", "clear"), ("color", "auto"), ("fill", color)):
        s.set(qn(f"w:{k}"), v)
    celda._tc.get_or_add_tcPr().append(s)


def marcar_fila(fila, etiqueta):
    fila._tr.get_or_add_trPr().append(OxmlElement(etiqueta))


def texto(parrafo, contenido, **fmt):
    r = parrafo.add_run(contenido)
    r.bold, r.italic = fmt.get("bold"), fmt.get("italic")
    if "size" in fmt:
        r.font.size = Pt(fmt["size"])
    if "color" in fmt:
        r.font.color.rgb = fmt["color"]
    return r


def campo(parrafo, codigo):
    for tipo in ("begin", None, "end"):
        r = texto(parrafo, "", size=9, color=GRIS)
        if tipo:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), tipo)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = codigo
        r._r.append(e)


def nueva_tabla(doc, titulos):
    t = doc.add_table(rows=1, cols=len(titulos), style="Table Grid")
    t.alignment, t.autofit = WD_TABLE_ALIGNMENT.CENTER, False
    for c, titulo in zip(t.rows[0].cells, titulos):
        texto(c.paragraphs[0], titulo, bold=True, size=10, color=RGBColor(255, 255, 255))
        sombra(c, "1F3A5F")
    marcar_fila(t.rows[0], "w:tblHeader")
    return t


def ajustar(t, anchos):
    for fila in t.rows:
        for celda, ancho in zip(fila.cells, anchos):
            celda.width = ancho
            for q in celda.paragraphs:
                q.paragraph_format.space_after = Pt(2)
    for col, ancho in zip(t.columns, anchos):
        col.width = ancho


def tabla(doc, patrones):
    t = nueva_tabla(doc, ("Código", "Pistas → Pensar en", "Cayó", "Revisión"))
    for p in patrones:
        fila = t.add_row()
        marcar_fila(fila, "w:cantSplit")
        a, b, c, d = fila.cells
        texto(a.paragraphs[0], p["id"], size=9, color=GRIS)
        texto(b.paragraphs[0], p["pistas"] + " → ")
        texto(b.paragraphs[0], p["respuesta"], bold=True, color=AZUL)
        if p["distincion"]:
            q = b.add_paragraph()
            texto(q, "Trampa: ", italic=True, size=10, color=GRIS)
            texto(q, limpio(p["distincion"]) + (" (escrita con IA, sin revisar)" if p.get("trampa_ia") else ""), size=10, color=GRIS)
        if p.get("marca"):
            texto(b.add_paragraph(), "Qué marcar: " + p["marca"], size=10, color=ROJO)
        aviso = [limpio(p["alerta"])] if p["alerta"] else []
        if p["ia"]:
            aviso.append("La clave la resolvió una IA; ninguna academia la traía.")
        if aviso:
            texto(b.add_paragraph(), "Revisar: " + " ".join(aviso), size=10, color=ROJO)
            sombra(b, "FDF1E7")
        if p.get("guia"):
            q = b.add_paragraph()
            texto(q, "Guía actual: ", bold=True, size=10, color=AZUL)
            texto(q, p["guia"], size=10)
        texto(c.paragraphs[0], nivel(p), size=10)
        texto(c.add_paragraph(), lista(p), size=9, color=GRIS)
        texto(d.paragraphs[0], "☐ Bien   ☐ Corregir", size=9)
        texto(d.add_paragraph(), " ", size=10)
    ajustar(t, ANCHOS)


def documento_vacio(titulo):
    """Documento con la página, los estilos y el pie ya puestos."""
    doc = Document()
    doc.core_properties.title = titulo
    doc.core_properties.author, doc.core_properties.language = "", "es-PE"
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = Cm(1.5)
    s.top_margin = s.bottom_margin = Cm(1.8)
    for nombre, tam, antes, despues in (("Normal", 11, 0, 6), ("Title", 22, 0, 6), ("Heading 1", 16, 16, 6), ("Heading 2", 13, 14, 6)):
        e = doc.styles[nombre]
        e.font.name, e.font.size = "Calibri", Pt(tam)
        fuentes = e.element.get_or_add_rPr().get_or_add_rFonts()
        for k in [k for k in fuentes.attrib if "Theme" in k]:
            del fuentes.attrib[k]
        fuentes.set(qn("w:eastAsia"), "Calibri")
        e.paragraph_format.space_before, e.paragraph_format.space_after = Pt(antes), Pt(despues)
        if nombre != "Normal":
            e.font.color.rgb, e.font.bold, e.paragraph_format.keep_with_next = AZUL, True, True
    idioma = OxmlElement("w:lang")
    idioma.set(qn("w:val"), "es-PE")
    doc.styles["Normal"].element.get_or_add_rPr().append(idioma)
    pie = s.footer.paragraphs[0]
    texto(pie, f"{titulo}  ·  Página ", size=9, color=GRIS)
    campo(pie, "PAGE")
    doc.add_paragraph(titulo, style="Title")
    return doc


def hoja_fijas(especialidades):
    """Hoja corta para estudiar: solo lo que se repitió, sin columna de revisión."""
    grupos = [(e["nombre"], fijas(e["patrones"])) for e in especialidades]
    doc = documento_vacio("Las fijas de EsSalud")
    doc.add_paragraph(f"{sum(len(g) for _, g in grupos)} patrones que cayeron en 2 exámenes o más, de "
                      f"{sum(len(e['patrones']) for e in especialidades)}. En cada especialidad van primero los más repetidos. "
                      "Que se hayan repetido no asegura que vuelvan a caer.")
    doc.add_paragraph("Las claves vienen de academias; ninguna es oficial. «IA» indica que ninguna academia traía la clave.")
    for nombre, grupo in grupos:
        if not grupo:
            continue
        doc.add_heading(f"{nombre} ({len(grupo)})", 1)
        t = nueva_tabla(doc, ("Pistas", "Pensar en", "Cayó"))
        for p in grupo:
            fila = t.add_row()
            marcar_fila(fila, "w:cantSplit")
            a, b, c = fila.cells
            texto(a.paragraphs[0], p["pistas"])
            texto(b.paragraphs[0], p["respuesta"], bold=True, color=AZUL)
            if p.get("marca"):
                texto(b.add_paragraph(), "Qué marcar: " + p["marca"], size=10, color=ROJO)
            if p["alerta"]:
                texto(b.add_paragraph(), "Clave dudosa: " + limpio(p["alerta"]), size=10, color=ROJO)
            if p.get("guia"):
                texto(b.add_paragraph(), "Guía actual: " + p["guia"], size=10, color=GRIS)
            texto(c.paragraphs[0], lista(p), size=9, color=GRIS)
            texto(c.add_paragraph(), p["id"] + (" · IA" if p["ia"] else ""), size=9, color=GRIS)
        ajustar(t, ANCHOS_FIJAS)
    return doc


def documento(esp):
    patrones = esp["patrones"]
    doc = documento_vacio(f"Patrones EsSalud: {esp['nombre']}")
    dudosos = [p for p in patrones if p["alerta"] or p["ia"]]
    top = sorted((p for p in patrones if nivel(p) == "★★★"), key=lambda p: -p["n"])
    doc.add_paragraph(f"{len(patrones)} patrones del tipo «pistas → pensar en tal respuesta», sacados de exámenes anteriores. "
                      "Necesitan una revisión médica antes de estudiarlos.")
    doc.add_heading("Cómo revisar", 1)
    for x in (f"Empieza por la parte 1: son los {len(dudosos)} patrones con clave dudosa o resuelta con IA.",
              "Marca «Bien» o «Corregir». Si hay que corregir, escribe la respuesta correcta en la misma celda o como comentario de Word.",
              "Fíjate en tres cosas: si la respuesta es correcta, si las pistas bastan para llegar a ella y si está vigente según la guía peruana.",
              "Si falta un patrón que suele caer, anótalo al final."):
        doc.add_paragraph(x, style="List Number")
    doc.add_heading("Qué significa cada marca", 1)
    for a, b in (("★★★", "cayó en 4 exámenes o más."), ("★★", "cayó en 2 o 3 exámenes."), ("★", "se vio una sola vez o no tiene año."),
                 ("2017?", "año no confirmado."), ("Fondo naranja", "clave dudosa, contradictoria o resuelta con IA."),
                 ("Guía actual", "lo que recomienda hoy una guía clínica cuando difiere de la clave.")):
        q = doc.add_paragraph(style="List Bullet")
        texto(q, a + ": ", bold=True)
        texto(q, b)
    doc.add_paragraph("Las claves vienen de academias; ninguna es oficial. Los años son aproximados, "
                      "por eso dos años seguidos cuentan como un solo examen.")
    doc.add_heading("Cómo pregunta EsSalud", 1)
    for x in esp["estilo_examen"]:
        q = doc.add_paragraph(style="List Bullet")
        for i, parte in enumerate(re.sub(r"^\d+\. ", "", x).replace(" %", "\u00a0%").split("**")):
            texto(q, parte, bold=bool(i % 2))
    if top:
        doc.add_heading("Los que más se repiten", 1)
        for p in top:
            q = doc.add_paragraph(style="List Bullet")
            texto(q, p["pistas"] + " → ")
            texto(q, p["respuesta"], bold=True, color=AZUL)
            texto(q, f" ({p['id']})", size=9, color=GRIS)
    doc.add_heading("Parte 1. Revisar primero", 1)
    tabla(doc, dudosos)
    doc.add_heading("Parte 2. El resto, por tema", 1).paragraph_format.page_break_before = True
    for tema, grupo in itertools.groupby((p for p in patrones if p not in dudosos), key=lambda p: p["tema"]):
        doc.add_heading(tema, 2)
        tabla(doc, list(grupo))
    doc.add_heading("Patrones que faltan", 1)
    doc.add_paragraph("Escribe aquí los que conozcas y no estén en la lista, con el formato pistas → respuesta.")
    for _ in range(5):
        doc.add_paragraph("", style="List Number 2")
    return doc


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Genera el Word de revisión.")
    ap.add_argument("especialidad", help="`fijas`, o el campo `salida` de la configuración, por ejemplo cirugia")
    ap.add_argument("--base", type=pathlib.Path, default=ROOT)
    ap.add_argument("--salida", type=pathlib.Path, help="otro archivo, para no pisar uno con anotaciones")
    args = ap.parse_args()
    base = args.base
    especialidades = {e["salida"]: e for e in cargar(base)[0]}
    if args.especialidad not in ("fijas", *especialidades):
        ap.error("opciones: fijas, " + ", ".join(especialidades))
    es_hoja = args.especialidad == "fijas"
    salida = args.salida or base / f"guias/essalud/{'fijas' if es_hoja else 'revision-' + args.especialidad}.docx"
    if salida.exists():
        ap.error(f"{salida} ya existe y puede tener anotaciones: usa --salida con otro nombre")
    salida.parent.mkdir(parents=True, exist_ok=True)
    doc = hoja_fijas(especialidades.values()) if es_hoja else documento(especialidades[args.especialidad])
    doc.save(salida)
    print(f"{args.especialidad} -> {salida}")
