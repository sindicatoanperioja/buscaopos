// Pieza común del buscador (index.html) y del calendario (calendario.html).
// Reglas que tienen que dar lo mismo en las dos páginas: cómo se cargan los datos,
// en qué situación está cada plaza, cómo se escriben números y fechas, los colores
// de cada año y el enlace al buscador con filtros. Si una regla se repite en las dos
// páginas, va aquí. Se carga con <script src="buscaopos.js?v=FECHA"> (cambiar la
// fecha al tocar este fichero) y también funciona en Node para las pruebas.
(function (raiz) {
  "use strict";

  const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre"];
  const MESES_CORTOS = MESES.map((m) => m.slice(0, 3));

  // Los tres estados que ve el usuario. Previstas reúne lo que aún no está convocado:
  // anuncios, propuestas en mesa, acuerdos y OEP.
  const ESTADOS = {
    convocada: { txt: "Convocadas", ayuda: "Publicadas en el boletín", orden: 1, color: "#3d7a62" },
    cerrada: { txt: "Convocadas, plazo cerrado", ayuda: "Ya no admiten inscripciones", orden: 2, color: "#94a3b8" },
    previsto: { txt: "Previstas", ayuda: "Anuncios, propuestas y ofertas sin convocar", orden: 3, color: "#5b9bce" },
  };

  // color: variable de comun.css para los gráficos
  const TIPOS = {
    ordinaria: { txt: "Ordinaria", ayuda: "RD 276/2007", color: "--t-ord" },
    estabilizacion_prueba: { txt: "Estabilización con prueba", ayuda: "Concurso-oposición, RD 270/2022", color: "--t-est" },
    estabilizacion_sin_prueba: { txt: "Estabilización sin prueba", ayuda: "Concurso de méritos, sin examen", color: "--t-sin" },
  };

  // Primer año con color propio en comun.css (--a0 a --a8); a partir del noveno se repite.
  const PRIMER_ANIO_COLOR = 2022;
  const COLORES_ANIO = 9;

  function hoySinHora(hoy) {
    const d = hoy ? new Date(hoy) : new Date();
    d.setHours(0, 0, 0, 0);
    return d;
  }

  /** Los datos de las dos páginas. Hoy vienen de datos/plazas.js; si no está, de datos/plazas.json.
   *  Siempre devuelve las plazas completas (documentacion/esquema-datos.md), aunque el fichero
   *  venga en formato ligero. Cuando haya servidor, puede devolver cualquiera de los dos. */
  async function cargar(ruta = "datos/plazas.json") {
    let datos = raiz.BUSCAOPOS_DATOS;
    if (!datos) {
      const r = await fetch(ruta);
      if (!r.ok) throw new Error(`No se han podido cargar los datos (${r.status})`);
      datos = await r.json();
    }
    return { ...datos, plazas: expandir(datos) };
  }

  // ---------- Formato ligero (lo escribe herramientas/compacto.py) ----------
  // Convocatorias, cuerpos y requisitos van una vez; cada plaza dice a cuál pertenece.
  const SIN_CONVOCATORIA = { tipo: "ordinaria", procedimiento: "concurso_oposicion", normativa: null, inicio_plazo: null,
    fin_plazo: null, fecha_examen: null, observaciones: null, enlace: null };

  /** Plazas completas a partir del formato ligero; si ya vienen completas, las devuelve tal cual. */
  function expandir(datos) {
    if (datos.formato !== "compacto") return datos.plazas;
    const { convocatorias, cuerpos, requisitos } = datos;
    return datos.plazas.map((p) => {
      const c = p.conv != null ? convocatorias[p.conv] : SIN_CONVOCATORIA;
      const cu = p.cuerpo ? cuerpos[p.cuerpo] : null;
      const propias = p.fuentes || [];
      const obs = [p.nota, c.observaciones].filter(Boolean).map((o) => (o.endsWith(".") ? o : o + "."));
      const v = (k) => (p[k] === undefined ? null : p[k]);
      return {
        id: p.id, anio: p.anio, comunidad: p.lista.split(" (")[0], lista: p.lista, lista_id: p.lista_id,
        cuerpo: v("cuerpo"), cuerpo_nombre: cu ? cu[0] : null, cuerpo_corto: cu ? cu[1] : null,
        codigo: v("codigo"), especialidad: v("especialidad"), idioma: v("idioma"), plazas: v("plazas"),
        turnos: v("turnos"), desglose: v("desglose"), estado: v("estado"), fase: v("fase"),
        tipo: c.tipo, normativa: c.normativa, inicio_plazo: c.inicio_plazo, fin_plazo: c.fin_plazo,
        fecha_examen: c.fecha_examen, requisito_linguistico: v("requisito_linguistico"),
        requisito_detalle: p.req != null ? requisitos[p.req] : null, procedimiento: c.procedimiento,
        observaciones: obs.length ? obs.join(" ") : null,
        fuentes: (c.enlace && !propias.includes(c.enlace) ? [c.enlace] : []).concat(propias),
      };
    });
  }

  /** Días que faltan desde hoy hasta una fecha "AAAA-MM-DD" (negativo si ya pasó). */
  function diasHasta(iso, hoy) {
    return Math.round((new Date(iso + "T00:00:00") - hoySinHora(hoy)) / 864e5);
  }

  /** Situación de una plaza para el usuario: "previsto", "convocada" o "cerrada".
   *  Una convocada pasa a cerrada cuando acaba el plazo o cuando su año ya pasó. */
  function situacion(p, hoy) {
    if (p.estado === "cerrada") return "cerrada";
    if (p.estado !== "convocada") return "previsto";
    if (p.anio < hoySinHora(hoy).getFullYear()) return "cerrada";
    if (p.fin_plazo && diasHasta(p.fin_plazo, hoy) < 0) return "cerrada";
    return "convocada";
  }

  /** 1140 -> "1.140". Siempre con punto de miles, también con cuatro cifras. */
  function numero(n) {
    const signo = n < 0 ? "-" : "";
    return signo + String(Math.abs(Math.round(n))).replace(/\B(?=(\d{3})+$)/g, ".");
  }

  /** "2026-12-02" -> "2 dic 2026" (corta) o "2 de diciembre de 2026" (larga). Sin año si anio: false. */
  function fecha(iso, { larga = false, anio = true } = {}) {
    const [a, m, d] = iso.split("-").map(Number);
    if (larga) return anio ? `${d} de ${MESES[m - 1]} de ${a}` : `${d} de ${MESES[m - 1]}`;
    return anio ? `${d} ${MESES_CORTOS[m - 1]} ${a}` : `${d} ${MESES_CORTOS[m - 1]}`;
  }

  /** Texto seguro para meter en HTML. */
  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  /** Minúsculas y sin tildes, para comparar y buscar. */
  function norm(s) {
    return String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  }

  function slug(s) {
    return norm(s).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  }

  /** Color de un año para los gráficos: una variable de comun.css que cambia con el modo oscuro. */
  function colorAnio(anio) {
    const i = ((anio - PRIMER_ANIO_COLOR) % COLORES_ANIO + COLORES_ANIO) % COLORES_ANIO;
    return `var(--a${i})`;
  }

  /** Enlace al buscador con filtros: enlaceBuscador({ anio: 2027, ccaa: ["la-rioja"] }).
   *  Cada filtro admite un valor o una lista; las listas van separadas por comas, como las escribe el buscador. */
  function enlaceBuscador(filtros = {}, pagina = "index.html") {
    const partes = [];
    for (const [clave, valor] of Object.entries(filtros)) {
      const lista = (Array.isArray(valor) ? valor : [valor]).filter((v) => v !== undefined && v !== null && v !== "");
      if (lista.length) partes.push(`${clave}=${lista.map((v) => encodeURIComponent(v)).join(",")}`);
    }
    return partes.length ? `${pagina}?${partes.join("&")}` : pagina;
  }

  const Buscaopos = { MESES, MESES_CORTOS, ESTADOS, TIPOS, cargar, expandir, diasHasta, situacion, numero, fecha, esc, norm, slug, colorAnio, enlaceBuscador };
  if (typeof module !== "undefined" && module.exports) module.exports = Buscaopos;
  raiz.Buscaopos = Buscaopos;
})(typeof window !== "undefined" ? window : globalThis);
