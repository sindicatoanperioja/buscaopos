# Buscaopos

Comparativa de las oposiciones docentes de todas las comunidades autónomas: cuántas plazas convoca cada una, de qué cuerpos y especialidades, y en qué punto está el proceso. Lo mantiene ANPE La Rioja.

Buscador: https://sindicatoanperioja.github.io/buscaopos/

## Carpetas

- `index.html`: el buscador de plazas (una sola página, sin servidor). Filtra por año, comunidad, cuerpo, especialidad y estado, y la dirección guarda los filtros para poder compartir la búsqueda.
- `datos/`: los datos en CSV, separados por `;` y en UTF-8.
  - `notas_ccaa.csv`: una nota por comunidad y año (qué documento es, de cuándo, qué falta). Sin cifras ni estados, porque se calculan. Es lo único que se escribe a mano por comunidad.
  - `plazas_convocadas.csv`: convocatorias oficiales de 2023 a 2026, una fila por comunidad, cuerpo, especialidad e idioma.
  - `plazas_especialidad_2027.csv`: previsión y convocatorias de 2027, con el mismo formato.
  - `exenciones_idioma.csv`: especialidades exentas del requisito de lengua en una convocatoria.
  - `especialidades.csv`: catálogo de cuerpos y especialidades con su código.
  - `navarra_2027_turnos.csv`: Navarra 2027 por turno (libre, reserva y acceso).
  - `convocatorias.csv`: datos comunes de cada convocatoria (plazo de inscripción, fecha de las pruebas, normativa, requisito de idioma, concurso de méritos o concurso-oposición).
  - `requisitos_linguisticos.csv`: lengua cooficial que exige cada comunidad.
  - `plazas.json` y `plazas.js`: lo que leen el buscador y el calendario, en formato ligero (cada convocatoria una sola vez; ver `documentacion/esquema-datos.md`). Se generan, no se editan a mano.
  - `resumen_ccaa.csv`: total, estado (el más avanzado) y cuerpos de cada comunidad y año. Se genera a partir de las filas de plazas; no se edita a mano.
- `documentacion/`: notas por comunidad, fuentes consultadas y el formato de los datos del buscador (`esquema-datos.md`) y notas sobre las convocatorias de 2022 a 2026 (`convocatorias-2022-2026.md`).
- `herramientas/`: scripts para generar los datos del buscador y la Excel comparativa a partir de los CSV.
- `calendario.html`: calendario por comunidad y gráficos de plazas. Lee los mismos datos que el buscador.
- `buscaopos.js` y `comun.css`: la pieza común de las dos páginas. En `buscaopos.js` están la carga de datos (con plan B), la situación de cada plaza (Prevista, Convocada o Plazo cerrado), los números con punto de miles, las fechas, los colores de cada año y el enlace al buscador con filtros; en `comun.css`, la paleta de colores. Si una regla sirve para las dos páginas, va aquí y no copiada en cada una. Al cambiar uno de estos ficheros hay que cambiar también la fecha de `?v=` con la que lo cargan las dos páginas.
- `img/`: logo.

## Estados

| Estado | Qué significa |
|---|---|
| Convocada | Convocatoria publicada en el boletín oficial |
| Acordada | Reparto acordado o aprobado en Mesa Sectorial |
| OEP publicada | Oferta de empleo en el boletín, sin convocatoria ni reparto por especialidad |
| Borrador | Propuesta presentada en mesa, sin acuerdo |
| Anuncio | Declaración del gobierno, sin documento |

Estos son los estados de los CSV y de la Excel. Si una comunidad tiene filas en varios estados, el resumen toma el más avanzado (Convocada, Acordada, OEP publicada, Borrador, Anuncio). El buscador los reduce a tres: Previstas (todo lo que no está convocado, OEP incluidas), Convocadas y Convocadas con el plazo cerrado.

Navarra va en dos filas, castellano y euskera, porque son listas separadas.

## Actualizar el buscador

Después de cambiar cualquier CSV:

```
python herramientas/generar_datos.py
```

El total de cada comunidad es siempre la suma de sus filas: no hay totales escritos a mano. Un total sin reparto se mete como una fila del cuerpo (o sin cuerpo), y un anuncio con cifra aproximada, como una fila con estado Anuncio y la nota "Cifra aproximada". El generador también escribe `datos/resumen_ccaa.csv` y la tabla de `documentacion/situacion-por-comunidades.md`, y se para si hay un estado que no conoce o una nota de comunidad sin filas.

Pruebas del resumen:

```
python -m unittest discover -s herramientas
```

Pruebas de la pieza común de las páginas (Node, sin instalar nada):

```
node --test
```

## Generar la Excel

```
python herramientas/generar_excel.py salida/plazas_especialidad_2027.xlsx
```

Necesita Python 3 con `openpyxl`.
