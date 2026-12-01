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
   *  Cuando haya servidor, basta con que esto devuelva el mismo formato. */
  async function cargar(ruta = "datos/plazas.json") {
    if (raiz.BUSCAOPOS_DATOS) return raiz.BUSCAOPOS_DATOS;
    const r = await fetch(ruta);
    if (!r.ok) throw new Error(`No se han podido cargar los datos (${r.status})`);
    return r.json();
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

  const Buscaopos = { MESES, MESES_CORTOS, ESTADOS, TIPOS, cargar, diasHasta, situacion, numero, fecha, esc, norm, slug, colorAnio, enlaceBuscador };
  if (typeof module !== "undefined" && module.exports) module.exports = Buscaopos;
  raiz.Buscaopos = Buscaopos;
})(typeof window !== "undefined" ? window : globalThis);
