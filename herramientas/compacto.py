"""Formato ligero de datos/plazas.json y plazas.js.

Las plazas completas (el formato de documentacion/esquema-datos.md) repiten en cada fila los
datos de su convocatoria, el nombre del cuerpo y la explicación del requisito de idioma.
Aquí esos datos van una sola vez, en tablas, y cada plaza dice a cuál pertenece. Al cargar,
buscaopos.js (expandir) vuelve a montar las plazas completas, así que las páginas no notan
la diferencia. expandir() de este fichero hace lo mismo en Python, para comprobar que no se
pierde nada.

Uso para ver las plazas completas: python herramientas/compacto.py datos/plazas.json
"""
import json
import sys

FORMATO = "compacto"
# Campos de la plaza completa, en su orden
ORDEN = ["id", "anio", "comunidad", "lista", "lista_id", "cuerpo", "cuerpo_nombre", "cuerpo_corto", "codigo",
         "especialidad", "idioma", "plazas", "turnos", "desglose", "estado", "fase", "tipo", "normativa",
         "inicio_plazo", "fin_plazo", "fecha_examen", "requisito_linguistico", "requisito_detalle",
         "procedimiento", "observaciones", "fuentes"]
# Lo que se guarda en la tabla de convocatorias
CAMPOS_CONVOCATORIA = ["tipo", "procedimiento", "normativa", "inicio_plazo", "fin_plazo", "fecha_examen",
                       "observaciones", "enlace"]
# Lo que guarda cada plaza tal cual
CAMPOS_PROPIOS = ["id", "anio", "lista", "lista_id", "cuerpo", "codigo", "especialidad", "idioma", "plazas",
                  "turnos", "desglose", "estado", "fase", "requisito_linguistico"]
SIN_CONVOCATORIA = {"tipo": "ordinaria", "procedimiento": "concurso_oposicion", "normativa": None,
                    "inicio_plazo": None, "fin_plazo": None, "fecha_examen": None, "observaciones": None,
                    "enlace": None}


def comunidad(lista):
    return lista.split(" (")[0]


def observaciones(nota, obs_convocatoria):
    partes = [o for o in (nota, obs_convocatoria) if o]
    return " ".join(o if o.endswith(".") else o + "." for o in partes) or None


def fuentes(propias, enlace):
    return ([enlace] if enlace and enlace not in propias else []) + list(propias)


def expandir(datos):
    """Plazas completas a partir del formato ligero (o las mismas plazas si ya vienen completas)."""
    if datos.get("formato") != FORMATO:
        return datos["plazas"]
    convs, cuerpos, reqs = datos["convocatorias"], datos["cuerpos"], datos["requisitos"]
    salida = []
    for p in datos["plazas"]:
        c = convs[p["conv"]] if p.get("conv") is not None else SIN_CONVOCATORIA
        cu = cuerpos.get(p["cuerpo"]) if p.get("cuerpo") else None
        completa = {k: p.get(k) for k in CAMPOS_PROPIOS}
        completa.update({
            "comunidad": comunidad(p["lista"]),
            "cuerpo_nombre": cu[0] if cu else None,
            "cuerpo_corto": cu[1] if cu else None,
            "tipo": c["tipo"], "normativa": c["normativa"], "inicio_plazo": c["inicio_plazo"],
            "fin_plazo": c["fin_plazo"], "fecha_examen": c["fecha_examen"], "procedimiento": c["procedimiento"],
            "requisito_detalle": reqs[p["req"]] if p.get("req") is not None else None,
            "observaciones": observaciones(p.get("nota"), c["observaciones"]),
            "fuentes": fuentes(p.get("fuentes") or [], c["enlace"]),
        })
        salida.append({k: completa[k] for k in ORDEN})
    return salida


def texto(datos):
    """JSON con una convocatoria y una plaza por línea, para que los cambios se lean en GitHub."""
    linea = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    cab = {k: v for k, v in datos.items() if k not in ("convocatorias", "plazas")}
    partes = [linea(cab)[:-1] + ","]
    for clave in ("convocatorias", "plazas"):
        filas = datos[clave]
        partes.append(f'"{clave}":[')
        partes += [linea(x) + ("," if i < len(filas) - 1 else "") for i, x in enumerate(filas)]
        partes.append("]," if clave == "convocatorias" else "]")
    partes.append("}")
    return "\n".join(partes)


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        contenido = f.read()
    if contenido.startswith("//"):
        contenido = contenido[contenido.index("=") + 1:].strip().rstrip(";")
    # En UTF-8 aunque la consola de Windows use otra codificación
    sys.stdout.buffer.write(json.dumps({"plazas": expandir(json.loads(contenido))}, ensure_ascii=False).encode("utf-8"))
