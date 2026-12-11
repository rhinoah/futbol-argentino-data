# futbol-argentino-data

Un dataset abierto con los partidos del fútbol argentino desde 1985: la Primera
División, el ascenso y las copas nacionales. Sale de Wikipedia en español —y de
RSSSF donde Wikipedia no publica los partidos o no les pone día— y se actualiza solo,
todos los días.

```python
import pandas as pd, glob
df = pd.concat(map(pd.read_csv, sorted(glob.glob("data/partidos-*.csv"))))
```

```
date,time,home_team,away_team,home_score,away_score,home_pens,away_pens,tournament,season,phase,group,matchday,venue,neutral,source,status
2026-01-22,17:00,Aldosivi,Defensa y Justicia,0,0,,,Primera Division - Apertura,2026,zonas,Interzonal,Fecha 1,José María Minella,false,https://es.wikipedia.org/wiki/Anexo:Torneo_Apertura_2026_(Argentina),
```

## Qué tiene

**50 560 partidos**, del 17 de febrero de 1985 a hoy, entre **220 clubes** y en **171
torneos**. Todos tienen fecha y marcador. Hay un archivo por temporada, de
`data/partidos-1985.csv` a `data/partidos-2026.csv`, y la actualización diaria sólo
toca el del año en curso.

| competencia | `tournament` | desde | filas |
|---|---|---|---:|
| Primera División | `Primera Division`, `Primera Division - Apertura`, `- Clausura`, … | Nacional 1985 | 15 934 |
| Copa de la Liga | `Copa de la Liga` | 2020, hasta 2024 | 921 |
| Primera Nacional (ex B Nacional) | `Primera Nacional` | 2007-08 | 9 279 |
| Primera B | `Primera B` | 2010-11 | 6 226 |
| Primera C | `Primera C` | 2008-09 | 7 114 |
| Torneo Argentino A | `Torneo Argentino A` | 2004-05, hasta 2013-14 | 3 835 |
| Torneo Federal A | `Torneo Federal A` | 2014 | 6 380 |
| Copa Argentina | `Copa Argentina` | 2011-12 | 871 |

Lo que todavía no está: de 1985 a 1991-92 la Primera División tiene sólo la liga y el
Nacional 1985 —faltan las liguillas, los desempates y las finales—, no hay Primera D, y
antes de 1985 no hay nada. El plan sigue hacia atrás, era por era, hasta 1933; lo que
falta en cada una, medido, está en [`TODO.md`](TODO.md).

Dos cosas a tener en cuenta al usarlo:

- **19 partidos aparecen dos veces.** Son promociones y definiciones de ascenso entre
  clubes de dos categorías, que están en el torneo de cada una.
  `df.drop_duplicates(["date", "home_team", "away_team"])` deja los 50 541 partidos
  distintos.
- **`season` es la temporada, no el año del partido.** La 2016-17 lleva `season=2016`,
  y sus partidos van de agosto de 2016 a junio de 2017. La fecha real está en `date`.

Aparte, en [`data/sin-fecha/`](data/sin-fecha/) hay 6 filas: los partidos que el
Federal A 2024 le dio por perdidos a Sansinena cuando abandonó el torneo. No se jugaron, y
por eso no tienen día.

## Por qué existe

Para selecciones existe
[martj42/international_results](https://github.com/martj42/international_results).
Para los clubes argentinos no encontré nada equivalente que siga vivo:
openfootball dejó de actualizar la Argentina en 2025, footballcsv frenó en 2024, y las
APIs comerciales tienen los datos pero prohíben redistribuirlos. La AFA publica
resultados, pero sin histórico y sin licencia para republicarlos.

Wikipedia en español es la única fuente que cubre el ascenso argentino con una licencia
abierta (CC BY-SA), que permite exactamente lo que hace falta: tomar, transformar y
volver a publicar. Por eso este repo es, más que nada, un parser de wikitexto.

## De dónde sale cada dato

- **Wikipedia en español** pone casi todo: los clubes, los marcadores, las jornadas, las
  horas y las canchas. El 80,6 % de las filas no nombra ninguna otra fuente.
- **[RSSSF](https://www.rsssf.org/)** pone el partido entero donde Wikipedia publica
  sólo la tabla de posiciones —la Primera División de 1985-86 al Clausura 1991, el
  Argentino A de 2006-07 a 2009-10—, y el día donde Wikipedia publica los partidos sin
  fecha.
- **Unas pocas fuentes menores** —worldfootball, el blog de José Carluccio, la prensa
  del día— ponen casi siempre sólo una fecha.

La columna `source` de cada fila lleva la URL de la página de Wikipedia de su torneo y,
si otra fuente puso algo, la nombra después de un ` + `. Así la atribución viaja con el
dato.

## Las columnas

Siete se llaman igual que en martj42, a propósito: el código que ya lee aquel dataset lee
este casi sin cambios.

| columna | qué trae |
|---|---|
| `date` `time` | la fecha (`2026-01-22`) y la hora local (`17:00`); la hora puede faltar, sobre todo antes de 1997 |
| `home_team` `away_team` | los clubes, con un solo nombre por club ([`fad/equipos.py`](fad/equipos.py)) |
| `home_score` `away_score` | el marcador de los 90 minutos, más el alargue si hubo |
| `home_pens` `away_pens` | la tanda de penales; vacía si no hubo |
| `tournament` `season` | la competencia y la temporada |
| `phase` `group` `matchday` | `zonas` o `eliminacion`, la zona, y la fecha o la ronda |
| `venue` | la cancha, con un solo nombre por cancha ([`fad/canchas.py`](fad/canchas.py)) |
| `neutral` | si se jugó en cancha neutral, según el reglamento de la competencia |
| `source` | de dónde sale la fila |
| `status` | vacía si ninguna fuente dice otra cosa; `suspendido`, `escritorio` o `no disputado` si el marcador no salió de un partido jugado entero |

Qué afirma cada una y qué no está en [`docs/esquema.md`](docs/esquema.md).

## Cómo se arma

`build.py` baja la página de Wikipedia de cada torneo, lee sus tablas y plantillas y
escribe un CSV por temporada. Lo difícil no es leer, sino darse cuenta cuando se lee
mal: un parser de wikitexto mal escrito no tira un error, sino que publica algo
plausible y equivocado. Por eso cada torneo se valida antes de escribirse:

- **contra la tabla de posiciones de la misma página**, donde la hay: los partidos de
  cada club tienen que sumar exactamente los jugados y los goles que publica la tabla;
- **contra el cuadro de llaves**, en las eliminatorias;
- **contra un padrón de clubes y otro de canchas**: un club que no está en el padrón
  frena el build, y una cancha escrita de dos formas da un aviso;
- **contra el calendario**: un club no juega dos días seguidos, y una ronda no cae un
  año corrida.

Cuando las fuentes se contradicen y hay que elegir, la decisión se escribe a mano en
[`fad/correcciones.py`](fad/correcciones.py), una por una y cada una con su testigo: la
cita de la fuente que la sostiene. Como control de afuera, el 11/10/2026 los 168
partidos del Clausura 2026 que tenía el repo coincidían, los 168, con el feed oficial de
la AFA.

**Se actualiza solo.** Todos los días, una GitHub Action corre la suite, rearma los
torneos en curso y commitea lo que cambió. Si el build encuentra un error grave o el
dataset se achica, no escribe nada y queda el CSV del día anterior. Los torneos terminados
no se vuelven a bajar.

**Tests.** Hay 1788 tests y un mutation testing propio, [`mutar.py`](mutar.py), que rompe
el código a propósito de 1048 maneras y exige que algún test lo note. Las dos cosas
corren en el CI en cada push.

La historia de cada problema que apareció, y de cómo se resolvió, está en
[`docs/bitacora.md`](docs/bitacora.md).

## Cómo se corre

```bash
python build.py              # baja, parsea, valida y escribe data/partidos-AAAA.csv
python build.py --dry-run    # parsea y valida, sin escribir
python build.py --sin-cache  # vuelve a pedirle a Wikipedia las páginas de los torneos en curso
python build.py --rehacer    # vuelve a parsear todo, incluso los torneos terminados
pytest                       # la suite
python mutar.py              # el mutation testing
```

No tiene dependencias: alcanza con Python 3.11+ y la biblioteca estándar. En Windows hace
falta además `pip install tzdata`, y la suite pide `pytest`.

## Licencias

El código está bajo licencia [MIT](LICENSE). Los datos, bajo
[CC BY-SA 4.0](LICENSE-DATOS.md), la licencia que heredan de Wikipedia.
[`LICENSE-DATOS.md`](LICENSE-DATOS.md) explica qué se toma de cada fuente y con qué
condición, y reconoce a cada autor de RSSSF por su nombre.

## Para seguir leyendo

- [`docs/esquema.md`](docs/esquema.md): cada columna en detalle, qué afirma y qué no.
- [`docs/fuentes.md`](docs/fuentes.md): por qué Wikipedia y no la AFA, qué pone cada
  fuente y cómo se la reconoce.
- [`docs/bitacora.md`](docs/bitacora.md): los problemas que aparecieron, en orden, y
  cómo se resolvió cada uno.
- [`TODO.md`](TODO.md): lo que falta, era por era.
