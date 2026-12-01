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
  globalThis.fetch = async (ruta) => ({ ok: true, json: async () => ({ ruta }) });
  assert.deepEqual(await B.cargar(), { ruta: "datos/plazas.json" });
  globalThis.fetch = async () => ({ ok: false, status: 404 });
  await assert.rejects(B.cargar(), /404/);
  globalThis.fetch = antes;
});
