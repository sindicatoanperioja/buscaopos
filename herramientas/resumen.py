"""Resumen por comunidad y año, calculado a partir de las filas de plazas.

Las filas mandan: el total de una comunidad es la suma de sus filas y su estado es el
más avanzado de entre ellas. Lo único que se escribe a mano por comunidad es la nota
de datos/notas_ccaa.csv, que no lleva cifras ni estados.

Lo usan generar_datos.py (resumen generado y tabla del documento de situación) y
generar_excel.py (estado de cada fila y hoja de notas).
"""

CUERPOS_CORTO = {
    "0510": "Inspección",
    "0511": "Catedráticos de Secundaria",
    "0512": "Catedráticos de EOI",
    "0513": "Catedráticos de Artes Plásticas",
    "0590": "Secundaria",
    "0591": "Profesores Técnicos de FP",
    "0592": "Escuelas Oficiales de Idiomas",
    "0593": "Catedráticos de Música",
    "0594": "Música y Artes Escénicas",
    "0595": "Artes Plásticas y Diseño",
    "0596": "Maestros de Taller",
    "0597": "Maestros",
    "0598": "FP (sectores singulares)",
}

# De más a menos avanzado. Son los estados de los CSV.
ORDEN_ESTADOS = ["Convocada - plazo cerrado", "Convocada", "Acordada en mesa", "Acordada",
                 "OEP publicada", "Borrador", "Anuncio", "Sin datos"]
_RANGO = {e.lower(): i for i, e in enumerate(ORDEN_ESTADOS)}

# Cómo se llama cada estado en la tabla del documento de situación
FASE_TABLA = {"Convocada - plazo cerrado": "Convocatoria", "Convocada": "Convocatoria",
              "Acordada en mesa": "Acordada en mesa", "Acordada": "Acordada", "OEP publicada": "OEP",
              "Borrador": "Borrador", "Anuncio": "Anuncio", "Sin datos": "Sin datos"}


def entero(valor):
    valor = (valor or "").strip().replace(".", "")
    return int(valor) if valor.isdigit() else None


def comunidad(fila):
    """'Navarra (euskera)' -> 'Navarra'."""
    return fila.split(" (")[0]


def estado_normalizado(valor):
    clave = (valor or "").strip().lower()
    if clave not in _RANGO:
        raise ValueError(f"Estado desconocido: {valor!r}")
    return ORDEN_ESTADOS[_RANGO[clave]]


def estado_mas_avanzado(estados):
    """El estado más avanzado de una lista de estados de CSV ('Sin datos' si está vacía)."""
    normalizados = [estado_normalizado(e) for e in estados]
    return min(normalizados, key=lambda e: _RANGO[e.lower()]) if normalizados else "Sin datos"


def resumir(filas, por="comunidad", cuerpos=None):
    """Agrupa filas de plazas (dicts con fila, anio, estado, cuerpo, plazas).

    por="comunidad" junta las dos listas de Navarra; por="fila" las deja separadas.
    cuerpos: conjunto de códigos de cuerpo para quedarse solo con esos (None = todos).
    Devuelve {(clave, anio): {"plazas", "estado", "cuerpos", "filas"}} con anio como int.
    """
    grupos = {}
    for f in filas:
        if "superada" in f["fila"]:
            continue
        cu = (f.get("cuerpo") or "").strip().zfill(4) if (f.get("cuerpo") or "").strip() else ""
        if cuerpos is not None and cu not in cuerpos:
            continue
        clave = comunidad(f["fila"]) if por == "comunidad" else f["fila"]
        g = grupos.setdefault((clave, int(f["anio"])), {"plazas": 0, "estados": [], "cuerpos": set(), "filas": 0})
        g["plazas"] += entero(f.get("plazas")) or 0
        g["estados"].append(f["estado"])
        if cu:
            g["cuerpos"].add(cu)
        g["filas"] += 1
    return {k: {"plazas": g["plazas"], "estado": estado_mas_avanzado(g["estados"]),
                "cuerpos": [CUERPOS_CORTO.get(c, c) for c in sorted(g["cuerpos"])], "filas": g["filas"]}
            for k, g in grupos.items()}


def validar(filas, notas):
    """Errores que impiden generar: estados desconocidos y notas de comunidad sin filas."""
    errores = []
    for f in filas:
        try:
            estado_normalizado(f["estado"])
        except ValueError as e:
            errores.append(f"{f['fila']} {f['anio']}: {e}")
    con_filas = {(comunidad(f["fila"]), str(f["anio"])) for f in filas}
    for n in notas:
        if (n["comunidad"], str(n["anio"])) not in con_filas:
            errores.append(f"Nota de {n['comunidad']} {n['anio']} sin ninguna fila de plazas")
    return errores


def tabla_situacion(resumen, anios=(2025, 2027)):
    """Tabla markdown con la cifra más alta de cada comunidad entre los años dados (si empatan, la del más reciente)."""
    mejor = {}
    for (ccaa, anio), r in resumen.items():
        if anio not in anios or not r["plazas"]:
            continue
        actual = mejor.get(ccaa)
        if actual is None or (r["plazas"], anio) > (actual[1]["plazas"], actual[0]):
            mejor[ccaa] = (anio, r)
    filas = sorted(mejor.items(), key=lambda x: (-x[1][1]["plazas"], x[0]))
    lineas = ["| Comunidad | Plazas | Año | Fase |", "|---|---|---|---|"]
    for ccaa, (anio, r) in filas:
        lineas.append(f"| {ccaa} | {miles(r['plazas'])} | {anio} | {FASE_TABLA[r['estado']]} |")
    return "\n".join(lineas)


def miles(n):
    return f"{n:,}".replace(",", ".")
