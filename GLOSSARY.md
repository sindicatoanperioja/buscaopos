# Glosario

Palabras con un significado fijo en Buscaopos. Valen para los CSV, el código, la documentación y las conversaciones.

**Año**: el de celebración de las pruebas, no el de publicación de la convocatoria. En un concurso de méritos sin pruebas, el del fin del plazo de solicitudes. La convocatoria catalana publicada en octubre de 2025 que se examina en 2026 es de 2026.

**Fila de plazas**: una línea de `plazas_convocadas.csv` o `plazas_especialidad_2027.csv`: comunidad (o lista, en Navarra), año, estado, cuerpo, especialidad y plazas. Puede no tener especialidad (total de un cuerpo) ni cuerpo (total de la comunidad). Es la única fuente de cifras.

**Total de una comunidad**: la suma de sus filas de plazas de ese año. Nunca se escribe a mano.

**Estado de una fila**: Convocada, Convocada - plazo cerrado, Acordada en mesa, Acordada, OEP publicada, Borrador, Anuncio o Sin datos.

**Estado de una comunidad**: el más avanzado entre los de sus filas de ese año, en ese orden. Lo calcula `herramientas/resumen.py`.

**Nota de comunidad**: el texto de `datos/notas_ccaa.csv` para una comunidad y un año. Dice de qué documento sale el dato, de cuándo es y qué falta. No lleva cifras ni estados, porque se calculan.

**Cifra aproximada**: un anuncio con número redondo ("unas 1.500"). Va como fila de plazas con estado Anuncio y la nota "Cifra aproximada".

**Lista**: en Navarra, castellano y euskera son dos listas separadas y van en dos filas, como si fueran dos comunidades. Al resumir por comunidad se juntan.

**Previstas, Convocadas, Convocadas con plazo cerrado**: los tres estados que ve el usuario del buscador. Previstas es todo lo no convocado; el detalle se guarda en `fase`.
