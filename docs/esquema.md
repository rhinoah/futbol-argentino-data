# El esquema

Qué trae cada columna de `data/partidos-AAAA.csv`, qué afirma y qué no. El
resumen está en el [README](../README.md#las-columnas).

Siete columnas se llaman igual que en martj42 —`date`, `home_team`, `away_team`,
`home_score`, `away_score`, `tournament` y `neutral`—, a propósito: el código que ya
lee aquel dataset por nombre de columna lee este casi sin tocar nada. El orden no es
el mismo: acá `time` va segunda.

| columna | qué trae |
|---|---|
| `date` `time` | ISO (`2026-01-22`) y hora local, `HH:MM` (`09:00`). Un día que no existe en el calendario no se publica: si la página escribe un `31 de noviembre` en un torneo en curso, la fila queda afuera hasta que la corrija, y en uno terminado el build frena. La hora que la página escribe `14.00`, `9:00` o `15::00` se reescribe `HH:MM`; la que no se entiende, como un `18:5`, se publica como figura y el build avisa. Donde la página y la programación de la AFA dan horas distintas y ninguna fuente dice a qué hora empezó el partido, va la de la programación: tres partidos de eliminación, uno de 2012 y dos de 2013 |
| `home_team` `away_team` | los equipos |
| `home_score` `away_score` | el marcador de los 90 (más alargue si hubo) |
| `home_pens` `away_pens` | la tanda de penales, vacío si no hubo. En una serie de ida y vuelta va en la vuelta, que es donde se pateó, y esa vuelta no tiene por qué haber terminado empatada: lo que empató es el global. En la Primera División 1988-89 la llevan también los partidos de **liga**: ese campeonato definía cada empate por penales, con un punto más para el que ganaba la tanda. Son 131; al empate que falta (`Rosario Central 1-1 Instituto`) la fuente no le publica la tanda |
| `tournament` `season` | `Primera Division - Apertura`, `Copa Argentina`, `2026` |
| | ojo: `season` es la **temporada**, no el año del partido. La 2016-17 lleva `season=2016` y sus partidos van de agosto de 2016 a junio de 2017. La fecha real está en `date`. Dos salvedades: la Copa Argentina lleva el año en que se definió (la 2016-17 es `season=2017`), y `season=2016` junta dos campeonatos en cinco categorías —el corto de 2016 y el 2016-17—. Para separar un torneo de otro usá la URL de Wikipedia de `source` (lo que va antes del primer ` + `), no `tournament` + `season`. |
| `phase` | `zonas` o `eliminacion` |
| `group` | `Zona A`, `Zona B`, `Interzonal` |
| `matchday` | `Fecha 7`, o la ronda: `Dieciseisavos`, `Semifinales`, `Segunda etapa`. En una serie de ida y vuelta de Wikipedia las dos patas llevan la misma ronda —si la tabla rotula sólo la pata (`Partidos de ida`) o lo que trae (`Partidos`), la ronda es la que dice el encabezado de arriba o el título de la sección—, y cuál es la ida lo dice `date`. Un partido suelto que no es de ningún cuadro —un desempate, una promoción— lleva el título de su sección tal como lo escribe la página: `Partido por la permanencia`, `Desempate del primer puesto` |
| `venue` | el estadio, tal como figura, con el nombre de [`fad/canchas.py`](../fad/canchas.py) donde la página lo escribe distinto en tildes, mayúsculas, comillas o un `Estadio` adelante, o lo llama por otro nombre que según los enlaces de Wikipedia es la misma cancha; en un partido escrito dos veces que cada página escribe distinto, como figura en una de las dos; donde la página pone otro y la prensa de esos días dice dónde se jugó, el de la prensa (109 filas, en `fad/correcciones.py`) |
| `neutral` | si se jugó en cancha neutral — ver abajo |
| `source` | la URL de la página de Wikipedia del torneo; si otra fuente puso la fecha o el partido, va detrás de un ` + `, y si fueron dos, las dos |
| `status` | de dónde salió el marcador: vacío, `suspendido`, `escritorio` o `no disputado` — ver abajo |

Pueden venir vacías, además de los penales: `time` (11 313 filas) y `venue`
(10 229), sobre todo en las capas viejas —antes de 1997 no hay ni una hora ni una
cancha—, y `group`, cuando el torneo o la fase no tiene zonas —toda la eliminación va sin él— (30 526).
`matchday` no va vacío en ninguna. En las filas que salen de RSSSF los rótulos quedaron en inglés:
`Zone 1` o `Group A` en `group` (1 239 filas del Argentino A) y
`Semifinals - First leg` en `matchday` (127).

Sobre **`time`**: es la hora a la que se jugó el partido **ese día**. Cuando una nota de
la página dice que se jugó otro día que el programado —«Suspendido por lluvia. Se jugó
el 29 de julio, a partir de las 15:00»—, el día y la hora salen de esa misma oración: «a
la misma hora» es la del programado, y si la oración no da ninguna, `time` queda vacía.
Nunca se publica la hora del programado para un partido que se jugó otro día. Son 367
filas de tabla: 317 toman la hora de la nota (192 distinta de la de la celda), 45
conservan la de la celda porque la nota dice «a la misma hora» y 5 quedan vacías; y 8
plantillas `{{Partido}}`, que la toman de su nota. Una nota que es un plan —en futuro,
«Se jugará el 2 de septiembre…», o en presente, «Se juega el miércoles 3 de octubre…»—
no mueve el día, porque un plan no es un hecho, pero dice que el día de la celda no hubo
partido, y vacía su hora. Las cuatro del catálogo cuyo plan no es el día de la fila se
cumplieron: van como `Dia`, con la hora de la nota y un testigo de afuera del día. Una `Dia` que
pasa de día un partido cuya página no trae nota —`River Plate 1-3 Banfield`, Copa de la
Liga 2020, de las 21:15 del domingo a las 21 del martes— declara la hora con su testigo.
Un partido que empezó un día y se completó otro conserva la hora en que empezó. Y si la
nota repite el día que ya dice la celda, la hora de la nota manda: `Crucero del Norte
0-1 Rosario Central` (B Nacional 2012-13) decía las 11:00 del domingo de la lluvia, y
la nota, «se disputó el 21 de noviembre, a partir de las 18:30».

Sobre **`neutral`**: sale del **reglamento de la competencia**, no de comparar el
estadio contra el de cada club. La Copa Argentina se juega a partido único en
cancha neutral y su propia página lo dice ronda por ronda, así que ahí el dato se
puede afirmar. En las ligas es `false` salvo en 140 partidos —143 filas, porque tres
están escritos dos veces—: finales, desempates, reducidos, definiciones de ascenso y
descenso, y la eliminación del Nacional 1985. La página lo dice de tres maneras (ver
[la bitácora](bitacora.md#neutral-dejó-de-ser-del-torneo)): rotulando la tabla «Equipo 1 / Equipo 2»
en vez de «Local / Visitante» (43 partidos); con una frase en la sección del partido,
cuando lo escribe con la plantilla `{{Partido}}` (27), o con una frase que vale para
varias rondas a la vez, que no se puede leer por regla y va declarada partido por
partido en `fad/correcciones.py`, citada y con un testigo de afuera (70; en nueve no
hay frase y lo dicen la prensa o la ficha del partido). La declaración sirve también
para el otro lado: seis partidos del Nacional 1985 que la frase de su sección da de
local salen `false`, aunque la regla lea «neutral» en esa sección. Alcanza con que una
de las dos copias de un partido diga que fue en cancha neutral.
El `false` tiene este alcance exacto: *el partido se jugó donde dice el fixture*. **No detecta mudanzas puntuales** — un partido de
liga que se muda de cancha sigue figurando `false`. Prefiero decir eso y
documentarlo antes que deducir la localía con un padrón de estadios que todavía
no existe.

Sobre **`status`**: un partido puede terminar de otra forma que jugándose
completo. Se suspende por incidentes, o se juega entero y después un tribunal
cambia el resultado por una inclusión indebida. Hasta que existió esta columna, esas filas salían con
un marcador **indistinguible de uno jugado en cancha**.

| valor | qué afirma | filas |
|---|---|---:|
| vacío | **nada.** La página no dijo otra cosa. No certifica que se jugaran los 90: dice que nadie dijo lo contrario | 50 435 |
| `suspendido` | la fuente dice que el partido **no llegó al final** | 103 |
| `escritorio` | el partido **sí terminó** y el número publicado lo puso un fallo | 16 |
| `no disputado` | el partido **no empezó nunca** y el número lo puso un fallo; cuenta para la tabla. El día es el del programado: el `Instituto 0-1 San Lorenzo` de la 1987-88 lo dice RSSSF, y cinco de 2013 a 2025, como el `Colón 0-1 Atlético de Rafaela` del Inicial 2013, una nota de su página. Esos cinco conservan también la hora y la cancha programadas, que es lo que publica la página: no son las de un partido que se jugó. Los seis de `sin-fecha/` no tienen día | 6 |

**El eje no es el que parece.** Lo natural sería distinguir "el tribunal ratificó
el marcador de la cancha" de "el tribunal lo cambió", y no se puede: la fuente no
lo dice de forma decidible. La misma fórmula sostiene los tres casos —

- ratificando: *«Suspendido a los 39' […] con el resultado 1 a 1. Se dio por finalizado.»*
- cambiándolo: *«decidió darlo por terminado con resultado 4-0»*, sobre una cancha que iba 4-1
- y cambiándolo **distinto para cada club**: *«Se dio por finalizado, dándolo por perdido a Deportivo Español y empatado a Sacachispas.»*

Se clasificaron 53 casos a mano, con la página entera a la vista y sin apuro, y
**dos de las tres correcciones que hizo la verificación cruzaron justamente esa
frontera**. Un parser que corre solo todos los días la decidiría por
keyword. Así que el eje es el único que la fuente marca siempre y sin ambigüedad:
**¿el partido llegó al final?**

**El default es la parte peligrosa.** Vacío significa "la página no dijo nada", y
nunca puede pasar a significar "dijo algo que no supe leer" — si eso ocurriera,
las casi 50 mil filas vacías dejarían de ser una ausencia y pasarían a ser una
afirmación sin verificar. Por eso una fila que menciona un fallo y no se puede
clasificar **no queda callada**: emite un aviso, salvo que su `status` ya esté puesto a
mano con un testigo. Hoy son cero.

**Y cuando la página no lo dice, va a mano.** Hay partidos que no llegaron al final y
cuya página publica el marcador sin ninguna nota, y partidos jugados enteros cuya nota
dice «suspendido» por otra cosa: la fecha postergada antes de empezar o el jugador que
estaba suspendido. Ninguna regla los distingue, así que se declaran uno por uno en
`correcciones.ESTADOS`, cada uno con su testigo: el renglón de RSSSF con su dirección o la
nota de la propia página. Son **22**. Diecinueve pasan a `suspendido`: diez de la Primera
de 1991 a 1997, ocho de 2005 a 2024 que RSSSF da cortados con el marcador que quedó
(`[Suspended in 88'; not continued]`) y el `San Martín (T) 0-2 Alumni (VM)` del Argentino
A 2011-12. Tres quedan vacíos porque se jugaron enteros, como el `Arsenal 3-0 Newell's`
de 2015: la AFA se lo dio a Newell's por un jugador suspendido y después revocó el fallo.
El marcador no cambia en ninguno. Eran 23: la semifinal `Sportivo Patria 0-3 Villa Mitre`
del Argentino A 2005-06, que entra de RSSSF, la lee ahora el lector de llaves, que
aprendió a seguir una nota partida en dos renglones.

## Los que la columna no arregla

Catorce partidos terminaron con **un resultado distinto para cada club**. El
Clausura 2005 es el más claro: Almagro–Boca se suspendió a los 64' con Almagro
ganando 3-2, y el Tribunal se lo dio por perdido **a los dos** —0-2 para Almagro,
2-3 para Boca—. La celda del wikitexto trae los dos marcadores (`0 - 2<br>3 - 2`)
y el parser se quedaba con el primero: **el CSV publicaba a Boca ganando 2-0 un
partido que Boca también perdió.**

Una fila tiene un `home_score` y un `away_score`: cualquier par de números afirma
un solo resultado. No es una limitación del parser sino del esquema, así que esos
catorce **no entran**, y el build los nombra uno por uno con su cita cada vez que
reparsea su página (`python build.py --rehacer`). Nueve de los catorce entraban, o
iban a entrar, con un marcador que no valía para los dos: ocho con el resultado de uno
solo de los clubes y uno —La Florida–Sportivo Patria— con el 2-2 de la cancha, que no fue
el de ninguno. Los otros cinco ni siquiera tienen un marcador que leer.

## Leer un CSV de antes

Agregar una columna rompe a quien lee el archivo anterior, y el que lo lee es el
propio `build.py`: reusa los torneos terminados leyendo el CSV publicado. Así que
`dataset.leer` acepta un encabezado al que sólo le falten columnas **del final**
y las completa vacías. Cualquier otra diferencia —columnas de más, reordenadas,
renombradas— sigue siendo un error: un CSV corrupto no se lee «lo mejor posible»,
se rechaza.

## Los partidos escritos dos veces

Diecinueve partidos de promoción y de definición de ascenso entre clubes de dos
categorías están una vez en cada torneo.
`df.drop_duplicates(["date", "home_team", "away_team"])` deja los 50 541 partidos
distintos. Las dos copias de cada uno dicen lo mismo en todo lo que describe al
partido —fecha, hora, marcador, penales, cancha, `neutral` y `status`— y difieren sólo
en lo que es de cada torneo. Lo que una página no trae se toma de la otra, y donde las
dos escriben distinto decide una declaración en `fad/correcciones.py`: una hora, con un
testigo de afuera; la grafía de una cancha o de una ronda, eligiendo la de una de las
dos páginas.

## Los que no tienen fecha

En [`data/sin-fecha/`](../data/sin-fecha/) quedan **6 filas, y ninguna espera una
fecha**: son los partidos que el Torneo Federal A 2024 le dio por perdidos a Sansinena
cuando desertó, y llevan `status = no disputado`. Eran 2 345 partidos sin día y eran
seis temporadas enteras; hoy no queda ninguno esperando el suyo. Van separados
justamente para que el dataset principal pueda seguir prometiendo una fecha en cada
fila.
