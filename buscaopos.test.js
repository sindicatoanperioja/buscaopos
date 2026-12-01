// Pruebas de la pieza común. Uso: node --test
const { test } = require("node:test");
const assert = require("node:assert/strict");
const B = require("./buscaopos.js");

const HOY = "2026-12-01T10:00:00";

test("situación: lo no convocado es previsto", () => {
  assert.equal(B.situacion({ estado: "previsto", anio: 2027 }, HOY), "previsto");
});

test("situación: convocada con plazo abierto", () => {
  assert.equal(B.situacion({ estado: "convocada", anio: 2027, fin_plazo: "2026-12-17" }, HOY), "convocada");
  assert.equal(B.situacion({ estado: "convocada", anio: 2027, fin_plazo: "2026-12-01" }, HOY), "convocada", "el último día sigue abierta");
});

test("situación: pasa a cerrada al acabar el plazo o si el año ya pasó", () => {
  assert.equal(B.situacion({ estado: "convocada", anio: 2027, fin_plazo: "2026-11-16" }, HOY), "cerrada");
  assert.equal(B.situacion({ estado: "convocada", anio: 2025 }, HOY), "cerrada");
  assert.equal(B.situacion({ estado: "cerrada", anio: 2027 }, HOY), "cerrada");
});

test("días hasta una fecha", () => {
  assert.equal(B.diasHasta("2026-12-02", HOY), 1);
  assert.equal(B.diasHasta("2026-11-30", HOY), -1);
});

test("números siempre con punto de miles", () => {
  assert.equal(B.numero(1140), "1.140");
  assert.equal(B.numero(17078), "17.078");
  assert.equal(B.numero(999), "999");
  assert.equal(B.numero(0), "0");
  assert.equal(B.numero(1234567), "1.234.567");
});

test("fechas corta y larga", () => {
  assert.equal(B.fecha("2026-12-02"), "2 dic 2026");
  assert.equal(B.fecha("2026-12-02", { anio: false }), "2 dic");
  assert.equal(B.fecha("2026-09-05", { larga: true }), "5 de septiembre de 2026");
});

test("escape de HTML, comillas incluidas", () => {
  assert.equal(B.esc(`<a href="x">O'Neil & co</a>`), "&lt;a href=&quot;x&quot;&gt;O&#39;Neil &amp; co&lt;/a&gt;");
  assert.equal(B.esc(null), "");
});

test("normalizar y slug", () => {
  assert.equal(B.norm("Castilla y León"), "castilla y leon");
  assert.equal(B.slug("Navarra (euskera)"), "navarra-euskera");
});

test("color de cada año, también después de 2027", () => {
  assert.equal(B.colorAnio(2022), "var(--a0)");
  assert.equal(B.colorAnio(2028), "var(--a6)");
  assert.equal(B.colorAnio(2031), "var(--a0)", "a partir del noveno año se repite");
});

test("enlace al buscador con filtros", () => {
  assert.equal(B.enlaceBuscador({ anio: 2027, ccaa: ["navarra-castellano", "navarra-euskera"] }),
    "index.html?anio=2027&ccaa=navarra-castellano,navarra-euskera");
  assert.equal(B.enlaceBuscador({ q: "rioja, matemáticas" }), "index.html?q=rioja%2C%20matem%C3%A1ticas");
  assert.equal(B.enlaceBuscador({}), "index.html");
});

test("cargar: usa los datos de plazas.js si están", async () => {
  globalThis.BUSCAOPOS_DATOS = { plazas: [1] };
  assert.deepEqual(await B.cargar(), { plazas: [1] });
  delete globalThis.BUSCAOPOS_DATOS;
});

test("cargar: si no, los pide al servidor (plan B)", async () => {
  const antes = globalThis.fetch;
  globalThis.fetch = async (ruta) => ({ ok: true, json: async () => ({ ruta, plazas: [] }) });
  assert.deepEqual(await B.cargar(), { ruta: "datos/plazas.json", plazas: [] });
  globalThis.fetch = async () => ({ ok: false, status: 404 });
  await assert.rejects(B.cargar(), /404/);
  globalThis.fetch = antes;
});

// ---------- Formato ligero ----------
const LIGERO = {
  formato: "compacto",
  cuerpos: { "0597": ["Maestros", "Maestros"] },
  requisitos: ["Hay que acreditar el C1 de catalán."],
  convocatorias: [{ tipo: "ordinaria", procedimiento: "concurso_oposicion", normativa: "RD 276/2007",
    inicio_plazo: "2026-11-19", fin_plazo: "2026-12-02", fecha_examen: null, observaciones: "Resolución EDF/4211/2026",
    enlace: "https://web.gencat.cat/x" }],
  plazas: [
    { id: "a", anio: 2027, lista: "Cataluña", lista_id: "cataluna", cuerpo: "0597", codigo: "032", especialidad: "Inglés",
      plazas: 60, estado: "convocada", requisito_linguistico: "Catalán C1", conv: 0, req: 0, nota: "Código PAN" },
    { id: "b", anio: 2027, lista: "Navarra (euskera)", lista_id: "navarra-euskera", plazas: 10, estado: "previsto",
      fase: "Anuncio, sin documento", fuentes: ["https://bon.navarra.es"] },
  ],
};

test("expandir: monta la plaza completa con su convocatoria", () => {
  const [a, b] = B.expandir(LIGERO);
  assert.equal(a.comunidad, "Cataluña");
  assert.equal(a.cuerpo_nombre, "Maestros");
  assert.equal(a.fin_plazo, "2026-12-02");
  assert.equal(a.observaciones, "Código PAN. Resolución EDF/4211/2026.");
  assert.deepEqual(a.fuentes, ["https://web.gencat.cat/x"]);
  assert.equal(a.requisito_detalle, "Hay que acreditar el C1 de catalán.");
  assert.equal(b.comunidad, "Navarra");
  assert.equal(b.tipo, "ordinaria");
  assert.equal(b.cuerpo, null);
  assert.deepEqual(b.fuentes, ["https://bon.navarra.es"]);
  assert.equal(Object.keys(a).length, 26, "los 26 campos del esquema");
});

test("expandir: si ya vienen completas, no las toca", () => {
  const plazas = [{ id: "x" }];
  assert.equal(B.expandir({ plazas }), plazas);
});

test("expandir en la página da lo mismo que en Python con los datos reales", (t) => {
  const { execFileSync } = require("node:child_process");
  const fs = require("node:fs");
  const path = require("node:path");
  const fichero = path.join(__dirname, "datos", "plazas.json");
  let python;
  try {
    python = execFileSync("python", [path.join(__dirname, "herramientas", "compacto.py"), fichero], { maxBuffer: 64 * 1024 * 1024 });
  } catch {
    t.skip("No hay Python");
    return;
  }
  const datos = JSON.parse(fs.readFileSync(fichero, "utf-8"));
  assert.deepEqual(B.expandir(datos), JSON.parse(python.toString("utf-8")).plazas);
});
