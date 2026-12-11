# De dónde salen los datos

Por qué el dataset sale de Wikipedia, por qué no de la AFA, qué pone cada fuente
y cómo se la reconoce. La licencia y el reconocimiento a cada autor están en
[`LICENSE-DATOS.md`](../LICENSE-DATOS.md).

## Por qué

Para selecciones existe
[martj42/international_results](https://github.com/martj42/international_results),
que es excelente y tiene partidos desde 1872. Para el fútbol argentino de clubes
no encontré nada equivalente que siga vivo:

| fuente | estado |
|---|---|
| [openfootball/south-america](https://github.com/openfootball/south-america) (carpeta `argentina/`) | último dato real 05/2025, mientras la carpeta de Brasil sigue al día |
| [footballcsv](https://github.com/footballcsv) | frenado en 2024 |
| APIs comerciales | los datos están, pero los términos de uso **prohíben redistribuirlos** |
| **la AFA** | tiene resultados oficiales, pero **sin histórico** y sin licencia para republicar — ver abajo |

Lo que decide todo es la redistribución. Se puede *consultar* una API; no se
puede publicar un dataset con lo que devuelve. Wikipedia es la única fuente con
cobertura del ascenso argentino y una licencia abierta (CC BY-SA), que permite
exactamente lo que hace falta: tomar, transformar y volver a publicar. Donde
Wikipedia no publica los partidos entra [RSSSF](https://www.rsssf.org/), que no
tiene una licencia así pero autoriza a copiar sus archivos reconociendo al autor
— ver [`LICENSE-DATOS.md`](../LICENSE-DATOS.md).

De ahí que exista un parser de wikitexto en vez de un `requests.get`. Ese laburo
es el precio de poder compartir el resultado.

### ¿Y la AFA?

Es la pregunta obvia y la respuesta es interesante. Sí publica resultados, pero
no en `afa.com.ar` — ahí la sección "Fixture" son PDFs y los más nuevos son de
2024. Los datos vivos entran por un `<iframe>` desde otro host,
`info.afa.org.ar/deposito/html/v3/`, como fragmentos de HTML (no hay API JSON).
Están bien estructurados, con IDs de club estables, y traen cosas que Wikipedia
no tiene: **árbitro de cada partido**, horario y estado.

Tres cosas lo descartan como base del dataset:

1. **No hay histórico.** Es un archivo por competencia que se pisa. Hoy
   `primeraa` arranca el 23/07/2026: sólo el Clausura. El Apertura, que
   terminó en mayo, ya no está.
2. **Licencia.** El pie dice "Todos los derechos reservados" y no hay términos de
   uso publicados. El `robots.txt` de `afa.com.ar` sólo bloquea `/cache/` y el host del feed no publica ninguno, así que bajarlo no
   está prohibido — pero eso regula el crawleo, no la redistribución. Mismo
   callejón que las APIs comerciales. RSSSF, que sí es fuente de este dataset,
   también reserva todos los derechos; la diferencia es que en el mismo pie
   autoriza a copiar reconociendo al autor, y la AFA no autoriza nada.
3. **Ya tiene un canal abandonado**: Primera D quedó congelada en 2023.

Donde sí sirve es como **testigo**. El 12/08/2026, los 60 partidos que llevaba
jugados el Clausura 2026, bajados del feed oficial y cruzados contra lo que este
repo sacó de Wikipedia:

```
equipos: AFA 30, Wikipedia 30
60/60 coinciden exacto
marcador distinto : 0
```

Rehecho el 11/10/2026 con los 168 que el repo tenía ese día: 168 de 168.

## Fuentes y atribución

Las fuentes son dos, y van nombradas: **Wikipedia en español** y
**[RSSSF](https://www.rsssf.org/)**. Después hay unas pocas, menores, que casi
siempre ponen sólo una fecha. Qué se toma de cada una, con qué condición y a quién
se reconoce está en [`LICENSE-DATOS.md`](../LICENSE-DATOS.md).

**Wikipedia en español** es la fuente de casi todo: equipos, marcadores, jornadas,
estadios. **40 754 filas de 50 560** (80,6 %) no nombran ninguna otra fuente. El
dataset se publica bajo [CC BY-SA 4.0](../LICENSE-DATOS.md), que es la licencia que
esas filas heredan, y la columna `source` de cada fila lleva la URL exacta de la
página de Wikipedia de su torneo, así que la atribución viaja con el dato.

Las otras **9 806 filas** (19,4 %) nombran además una segunda fuente, y la usan para
una de tres cosas:

- **La fecha del calendario**, en 5 747. Wikipedia publica casi todos esos partidos
  sin día: la Primera División del Apertura 1991 al Clausura 1997 y trece temporadas
  del ascenso entre 2004-05 y 2012-13 usan tablas de tres columnas
  (`Local | Resultado | Visitante`) o dejan el día vacío. Seis son fechas sueltas de
  2014 a 2024: en cinco la página trae un día equivocado y en una deja la celda
  vacía. Otras cinco, de 2012-13 a 2025, son partidos que la página deja en un día en
  que no se jugaron, y el día sale de la prensa de ese día; en cuatro, también la
  hora: en tres la da la misma crónica, y en el otro, la nota de la página. Y dos son
  del Nacional 1985, la vuelta de una ronda que la página fecha tres días tarde: el día
  sale de la prensa de cada ciudad. El partido, los equipos, el marcador y la jornada
  siguen saliendo de Wikipedia.
- **El partido entero**, en 4 045. Once torneos tienen en Wikipedia la tabla de
  posiciones y no los resultados —la Primera División de 1985-86 al Clausura 1991
  (2 239 filas) y el Torneo Argentino A de 2006-07 a 2009-10 (1 673, fase final
  incluida)—, y 133
  partidos de fases finales del ascenso están sólo como cuadro. Ahí el partido sale
  de RSSSF; en los once torneos, la tabla de Wikipedia hace de árbitro.
- **El día y la localía**, en 14: el Reducido de la Primera C 2011-12, que también
  está sólo como cuadro y que RSSSF no trae. Los clubes y el marcador salen del
  cuadro de Wikipedia; el día y quién fue local, del blog de José Carluccio, y una
  llave entra sólo si el cuadro publica ese cruce con esos marcadores.

Son varias y no una porque ninguna cubre todo. **[RSSSF](https://www.rsssf.org/)**
es la principal (8 222 filas: el partido entero en 4 045 y el día en 4 177): la
Primera División de 1985 a 1997, el Argentino A viejo, la Primera C 2008-2011 y la
Primera B 2010-11. Sus archivos no son Creative Commons: el pie de cada uno
autoriza a copiarlo reconociendo a quien lo hizo, y ese reconocimiento, archivo
por archivo y con nombre, está en [`LICENSE-DATOS.md`](../LICENSE-DATOS.md).
**[worldfootball](https://www.worldfootball.net/)** tiene la Primera B Nacional
2007-2011 (1 519) pero su Primera B Metropolitana arranca en 2018/19 y no lista
Primera C ni el Argentino A. El [blog de José Carluccio](http://josecarluccio.blogspot.com/)
fecha 76 partidos y pone el día y la localía de otros 14, los del Reducido de la
Primera C 2011-12; y doce filas sueltas llevan cada una su propia cita. Sumados
dan 37 más que las 9 806 filas, porque 37 nombran dos.

El feed de ESPN, que llegó a poner 21 filas, se sacó en octubre de 2026: sus
condiciones de uso no autorizan a extraer contenido para armar una base de datos.
Las 21 siguen, con los mismos partidos y los mismos días. Cuatro tenían el día en
la propia página, escrito `24 septiembre` sin el «de»; tres salen de RSSSF, dos de
ellas detrás de un corchete sin cerrar; y las 14 del Reducido, del cuadro de
Wikipedia y del blog.

Sin esa segunda fuente esos torneos no entrarían: el esquema promete una fecha en
cada fila, y un torneo que Wikipedia publica sin día —o sin partidos— queda afuera
entero. La diferencia no es "peor calidad", es que el torneo no existe.

Con worldfootball el cruce no empareja por nombre. Dentro de una jornada, **un marcador que aparece
una sola vez de cada lado identifica el partido sin ambigüedad**, y de paso dice
quién es cada equipo: así se deduce el padrón de ids de la otra fuente sin
depender de cómo escriba los nombres. Con RSSSF el mapa de nombres va
escrito a mano, página por página: RSSSF escribe «Racing» o «Talleres» a secas, y
resolverlos por el padrón da el club equivocado. Después la fecha se copia sólo si las dos
fuentes coinciden en equipos, jornada **y marcador**. Los 9 partidos de worldfootball donde no
coincidían se resolvieron con un árbitro que no es ninguna de las dos (ver [la bitácora](bitacora.md#el-árbitro-la-tabla-de-posiciones)) — un partido que dos fuentes cuentan
distinto es información sobre los datos, no algo para tapar.

Cuando una fila usa esa segunda fuente, **su `source` nombra las dos**:

```
https://es.wikipedia.org/wiki/... + https://www.worldfootball.net/
```

Fila por fila, y sólo en las que de verdad la usaron. Nombrarla donde no se usó
sería tan incorrecto como omitirla donde sí.

Y la que usa dos nombra las tres. Son 37 filas: las llaves del Argentino A 2004-05
salen del archivo compacto de RSSSF, que publica las dos patas en un renglón con un
rango de fechas, y el día se lo puso un blog —el de José Carluccio a 36 y otro a la
que queda—. Primero va la fuente de la que sale el partido y después la que lo fechó:

```
https://es.wikipedia.org/wiki/Torneo_Argentino_A_2004-05 + https://www.rsssf.org/ + http://josecarluccio.blogspot.com/
```

La página de Wikipedia es siempre lo que va antes del primer ` + `. Hasta el 13 de
octubre de 2026 esas 37 nombraban sólo al blog: al fecharlas se pisaba el crédito de
quien había dado el partido.

### Un instante y una fecha disfrazada de instante

Cada partido de worldfootball trae un `data-datetime` en UTC. Parece un campo y son
dos cosas distintas, y confundirlas corrió **760 fechas un día entero**.

Cuando el sitio conoce la hora del partido, el instante es real y lo que vale es
la fecha **argentina**: `18:30Z` son las 15:30 de un sábado a la tarde. Cuando no
la conoce —el bloque dice `match-time-unknown`— `data-datetime` no es un instante:
es la **medianoche de ese día en Berlín**, que es donde vive el sitio. Se nota
porque en dos temporadas enteras toma **dos valores nada más**, `22:00Z` en verano
europeo y `23:00Z` en invierno. Restarle tres horas a una medianoche cae en el día
anterior.

Eso son las temporadas 2007-08 y 2008-09 completas. Y no fallaba: escribía una
fecha plausible, contigua a las demás, un día antes de la que el propio sitio
publica al lado del partido. Se vio comparando las 1 520 fechas calculadas contra
la fecha visible de la página: 0 % de coincidencia en esas dos, 100 % en las otras
dos.

De paso quedó al descubierto una premisa al revés. El código usaba UTC-3 fijo
"porque Argentina no tiene horario de verano desde 2009 y las temporadas que
interesan son anteriores". Las que tuvieron horario de verano son **justamente**
las anteriores a 2009 — 191 de estos partidos caen dentro de esas ventanas. Ahora
va con `zoneinfo`.

Sus términos limitan el uso a fines personales y no comerciales, y este proyecto
no tiene ninguno: es un dataset abierto hecho por gusto. **Si worldfootball pide
que se retire ese aporte, se retira** — los partidos seguirían estando, sin la
fecha, como estaban antes.

Lo mismo vale para RSSSF y para los autores de sus archivos: **si piden que se
retire lo suyo, o que el reconocimiento se escriba de otra manera, se hace**. Ahí
el costo es otro —en 4 045 filas RSSSF no pone la fecha sino el partido, y once
torneos saldrían enteros—, y está dicho en [`LICENSE-DATOS.md`](../LICENSE-DATOS.md).

El acceso es respetuoso por diseño: caché en disco para no volver a pedir lo
mismo —un archivo de RSSSF se baja una vez y no se vuelve a pedir—, pausa mínima
entre pedidos a Wikipedia y a worldfootball, y User-Agent identificado con el link
a este repositorio.
