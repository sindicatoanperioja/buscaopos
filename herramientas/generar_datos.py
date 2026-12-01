"""Genera los datos del buscador (datos/plazas.json y datos/plazas.js) a partir de los CSV,
el resumen por comunidad (datos/resumen_ccaa.csv) y la tabla del documento de situación.

Uso: python herramientas/generar_datos.py

Cada registro es una "plaza" en el sentido del buscador: un año, una comunidad (o lista,
en Navarra), un cuerpo y una especialidad con su número de plazas. Las filas sin
especialidad son totales de comunidad o de cuerpo que aún no tienen reparto.
El formato es el que tendrá que devolver el backend; está descrito en
documentacion/esquema-datos.md.
"""
import csv
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

import compacto
from resumen import CUERPOS_CORTO, resumir, tabla_situacion, validar

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"

CUERPOS = {
    "0510": "Inspectores de Educación",
    "0511": "Catedráticos de Enseñanza Secundaria",
    "0512": "Catedráticos de Escuelas Oficiales de Idiomas",
    "0513": "Catedráticos de Artes Plásticas y Diseño",
    "0591": "Profesores Técnicos de Formación Profesional",
    "0593": "Catedráticos de Música y Artes Escénicas",
}
# El buscador solo distingue tres estados. Anuncio, borrador, acuerdo en mesa y OEP son
# todos previsión de una convocatoria futura ("previsto"); lo que fue se guarda en "fase".
ESTADOS = {
    "convocada": ("convocada", None),
    "convocada - plazo cerrado": ("cerrada", None),
    "acordada": ("previsto", "Acordada"),
    "acordada en mesa": ("previsto", "Acordada en mesa sectorial"),
    "oep publicada": ("previsto", "Oferta de empleo publicada, sin convocar"),
    "borrador": ("previsto", "Borrador presentado en mesa"),
    "anuncio": ("previsto", "Anuncio, sin documento"),
    "sin datos": (None, None),
}


def leer(nombre):
    with open(DATOS / nombre, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def entero(valor):
    valor = (valor or "").strip().replace(".", "")
    return int(valor) if valor.isdigit() else None


def estado(valor):
    clave = ESTADOS.get((valor or "").strip().lower())
    if not clave:
        raise ValueError(f"Estado desconocido: {valor!r}")
    return clave


def cuerpo(codigo):
    codigo = (codigo or "").strip()
    if not codigo:
        return None
    return codigo.zfill(4)


catalogo = {}
por_nombre = {}  # (cuerpo, nombre normalizado) -> código, para convocatorias que no dan código
for r in leer("especialidades.csv"):
    CUERPOS.setdefault(r["cuerpo"], r["nombre_cuerpo"])
    if r["codigo_confirmado"].strip().lower() == "si":
        catalogo[(r["cuerpo"], r["codigo"].zfill(3))] = r["especialidad"]
        por_nombre[(r["cuerpo"], slug(r["especialidad"]))] = r["codigo"].zfill(3)

# La columna cuerpo puede llevar varios separados por comas, o ir vacía para todos.
# Un mismo año y cuerpo puede tener varias convocatorias (ordinaria y estabilización).
convocatorias = {}
for r in leer("convocatorias.csv"):
    for cu in (r["cuerpo"] or "").split(","):
        convocatorias.setdefault((r["fila"], r["anio"], cuerpo(cu)), []).append(r)


def datos_convocatoria(fila, anio, cu, fuentes):
    """Los datos comunes de la convocatoria: primero los del cuerpo, si no los de toda la comunidad.
    Si hay varias, la que tiene como enlace la primera fuente de la fila que coincida."""
    candidatas = convocatorias.get((fila, anio, cu)) or convocatorias.get((fila, anio, None)) or [{}]
    for f in fuentes:
        for c in candidatas:
            if c.get("enlace", "").strip() == f:
                return c
    return candidatas[0]


# Requisito de lengua cooficial por comunidad: se aplica a todas sus plazas, de cualquier año.
requisitos = {r["comunidad"]: r for r in leer("requisitos_linguisticos.csv")}
# Especialidades que una convocatoria deja fuera de ese requisito.
exenciones = {(r["comunidad"], r["anio"], r["cuerpo"], slug(r["especialidad"])) for r in leer("exenciones_idioma.csv")}


def comunidad(fila):
    return fila.split(" (")[0]


plazas = []
ids = set()


def anadir(reg):
    base = "-".join(str(x) for x in (reg["anio"], reg["lista_id"], reg["cuerpo"] or "todos",
                                     reg["codigo"] or slug(reg["especialidad"] or "sin-reparto")) )
    if reg["idioma"]:
        base += "-" + slug(reg["idioma"])
    rid, n = base, 2
    while rid in ids:
        rid, n = f"{base}-{n}", n + 1
    ids.add(rid)
    plazas.append({"id": rid, **reg})


def tipo(conv):
    """Ordinaria, estabilización con prueba (concurso-oposición) o sin prueba (concurso de méritos)."""
    if conv.get("tipo", "").strip().lower() != "estabilización":
        return "ordinaria"
    if conv.get("procedimiento", "").strip().lower() == "concurso de méritos":
        return "estabilizacion_sin_prueba"
    return "estabilizacion_prueba"


def registro(fila, anio, est_fase, cu, codigo, especialidad, idioma, plazas_n, nota, fuente,
             turnos=None, desglose=None):
    est, fase = est_fase
    fuentes = [x.strip() for x in (fuente or "").split("|") if x.strip()]
    conv = datos_convocatoria(fila, str(anio), cu, fuentes)
    codigo = codigo.zfill(3) if codigo else por_nombre.get((cu, slug(especialidad or "")), "")
    nombre = catalogo.get((cu, codigo)) or especialidad or ""
    exenta = (comunidad(fila), str(anio), cu, slug(especialidad or "")) in exenciones
    req_ccaa = {} if exenta else requisitos.get(comunidad(fila), {})
    requisito = None if exenta else req_ccaa.get("requisito") or conv.get("requisito_linguistico", "").strip()
    if not requisito and idioma and idioma.lower() != "castellano":
        requisito = idioma
    obs = [x for x in (nota, conv.get("observaciones", "").strip()) if x]
    propias = list(fuentes)
    if conv.get("enlace") and conv["enlace"] not in fuentes:
        fuentes.insert(0, conv["enlace"].strip())
    # Lo que necesita el formato ligero: la convocatoria y lo que es propio de la fila
    ligero = {"conv": conv if conv else None, "nota": nota or None, "fuentes": propias,
              "req": req_ccaa.get("detalle") or None}
    return {
        "_ligero": ligero,
        "anio": int(anio),
        "comunidad": comunidad(fila),
        "lista": fila,
        "lista_id": slug(fila),
        "cuerpo": cu,
        "cuerpo_nombre": CUERPOS.get(cu) if cu else None,
        "cuerpo_corto": CUERPOS_CORTO.get(cu) if cu else None,
        "codigo": codigo or None,
        "especialidad": nombre or None,
        "idioma": idioma or None,
        "plazas": plazas_n,
        "turnos": turnos,
        "desglose": desglose,
        "estado": est,
        "fase": fase,
        "tipo": tipo(conv),
        "normativa": conv.get("normativa", "").strip() or None,
        "inicio_plazo": conv.get("inicio_plazo", "").strip() or None,
        "fin_plazo": conv.get("fin_plazo", "").strip() or None,
        "fecha_examen": conv.get("fecha_examen", "").strip() or None,
        "requisito_linguistico": requisito or None,
        "requisito_detalle": req_ccaa.get("detalle") or None,
        "procedimiento": "concurso_meritos" if conv.get("procedimiento", "").strip().lower() == "concurso de méritos" else "concurso_oposicion",
        "observaciones": " ".join(o if o.endswith(".") else o + "." for o in obs) or None,
        "fuentes": fuentes,
    }


# Una fila por comunidad, cuerpo y especialidad: convocatorias ya celebradas y previsión de 2027
FICHEROS_PLAZAS = ["plazas_convocadas.csv", "plazas_especialidad_2027.csv"]
filas_plazas = [r for f in FICHEROS_PLAZAS if (DATOS / f).exists() for r in leer(f)]
for r in filas_plazas:
    if "superada" in r["fila"] or estado(r["estado"])[0] is None:
        continue
    turnos = None
    if any(r[k].strip() for k in ("libre", "reserva", "acceso")):
        turnos = {k: entero(r[k]) or 0 for k in ("libre", "reserva", "acceso")}
        # Lo que no es libre, discapacidad ni promoción son otras reservas (víctimas, etc.)
        otras = (entero(r["plazas"]) or 0) - sum(turnos.values())
        if otras > 0:
            turnos["otras"] = otras
    desglose = None
    if r["aprobadas"].strip() or r["extra"].strip():
        desglose = {"ordinarias": entero(r["aprobadas"]) or 0, "extraordinarias": entero(r["extra"]) or 0}
    n = entero(r["plazas"])
    anadir(registro(r["fila"], r["anio"], estado(r["estado"]), cuerpo(r["cuerpo"]), r["codigo"].strip(),
                    r["especialidad"].strip(), r["idioma"].strip(), n if n else None,
                    r["nota"].strip(), r["fuente"], turnos, desglose))

# Si una especialidad sin código se llama igual que otra que sí lo trae en otra convocatoria
# (y ese nombre solo tiene un código), se le pone ese código para que se agrupen al buscar.
codigos_vistos = {}
for p in plazas:
    if p["codigo"] and p["especialidad"]:
        codigos_vistos.setdefault((p["cuerpo"], slug(p["especialidad"])), set()).add(p["codigo"])
for p in plazas:
    if not p["codigo"] and p["especialidad"]:
        cods = codigos_vistos.get((p["cuerpo"], slug(p["especialidad"])), set())
        if len(cods) == 1:
            p["codigo"] = next(iter(cods))

# Formato ligero (herramientas/compacto.py): convocatorias, cuerpos y requisitos una sola vez.
convs, idx_conv, reqs, idx_req, cuerpos_usados = [], {}, [], {}, {}
plazas_ligeras = []
for p in plazas:
    lig = p.pop("_ligero")
    conv = lig["conv"]
    if conv is not None and id(conv) not in idx_conv:
        idx_conv[id(conv)] = len(convs)
        convs.append({"tipo": p["tipo"], "procedimiento": p["procedimiento"], "normativa": p["normativa"],
                      "inicio_plazo": p["inicio_plazo"], "fin_plazo": p["fin_plazo"], "fecha_examen": p["fecha_examen"],
                      "observaciones": conv.get("observaciones", "").strip() or None,
                      "enlace": conv.get("enlace", "").strip() or None})
    if lig["req"] is not None and lig["req"] not in idx_req:
        idx_req[lig["req"]] = len(reqs)
        reqs.append(lig["req"])
    if p["cuerpo"]:
        cuerpos_usados[p["cuerpo"]] = [p["cuerpo_nombre"], p["cuerpo_corto"]]
    ligera = {k: p[k] for k in compacto.CAMPOS_PROPIOS if p[k] is not None}
    if conv is not None:
        ligera["conv"] = idx_conv[id(conv)]
    if lig["nota"]:
        ligera["nota"] = lig["nota"]
    if lig["fuentes"]:
        ligera["fuentes"] = lig["fuentes"]
    if lig["req"] is not None:
        ligera["req"] = idx_req[lig["req"]]
    plazas_ligeras.append(ligera)

salida = {
    "generado": date.today().isoformat(),
    "formato": compacto.FORMATO,
    "cuerpos": dict(sorted(cuerpos_usados.items())),
    "requisitos": reqs,
    "convocatorias": convs,
    "plazas": plazas_ligeras,
}
# Comprobación: al volver a montar las plazas tiene que salir exactamente lo mismo
montadas = compacto.expandir(salida)
distintas = [a["id"] for a, b in zip(montadas, plazas) if a != b]
if len(montadas) != len(plazas) or distintas:
    sys.exit(f"El formato ligero pierde datos en {len(distintas)} plazas, por ejemplo {distintas[:3]}")
texto = compacto.texto(salida)
(DATOS / "plazas.json").write_text(texto + "\n", encoding="utf-8")
(DATOS / "plazas.js").write_text(
    "// Generado con herramientas/generar_datos.py. No editar a mano.\n"
    f"window.BUSCAOPOS_DATOS = {texto};\n", encoding="utf-8")

# Resumen por comunidad y año: se calcula de las filas; la nota es lo único escrito a mano.
notas = leer("notas_ccaa.csv")
errores = validar(filas_plazas, notas)
if errores:
    sys.exit("No se ha generado nada:\n- " + "\n- ".join(errores))
nota_de = {(n["comunidad"], int(n["anio"])): n["nota"].strip() for n in notas}
resumen = resumir(filas_plazas)
with open(DATOS / "resumen_ccaa.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["comunidad", "anio", "plazas", "estado", "cuerpos", "nota"])
    for (ccaa, anio), r in sorted(resumen.items()):
        w.writerow([ccaa, anio, r["plazas"] or "", r["estado"], ", ".join(r["cuerpos"]), nota_de.get((ccaa, anio), "")])

# Tabla del documento de situación, entre sus dos marcas
doc = RAIZ / "documentacion" / "situacion-por-comunidades.md"
texto_doc = doc.read_bytes().decode("utf-8")
ini, fin = "<!-- tabla generada: inicio -->", "<!-- tabla generada: fin -->"
a, b = texto_doc.index(ini) + len(ini), texto_doc.index(fin)
nl = "\r\n" if "\r\n" in texto_doc else "\n"
tabla = tabla_situacion(resumen).replace("\n", nl)
doc.write_bytes((texto_doc[:a] + nl + tabla + nl + texto_doc[b:]).encode("utf-8"))

for anio in sorted({p["anio"] for p in plazas}):
    print(anio, sum(1 for p in plazas if p["anio"] == anio), "registros,",
          sum(p["plazas"] or 0 for p in plazas if p["anio"] == anio), "plazas")
