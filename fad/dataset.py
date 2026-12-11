#!/usr/bin/env python3
"""
fad/dataset.py
==============
El CSV: esquema, escritura y lectura.

El esquema sigue de cerca al de martj42/international_results, que es el que ya
usa medio mundo para selecciones — `date, home_team, away_team, home_score,
away_score, tournament` estan igual a proposito, para que el codigo que ya lee
aquel dataset lea este con cambios minimos. Lo agregado es lo que el futbol de
clubes necesita y aquel no tiene: penales, zona, jornada y temporada.

DOS DECISIONES QUE PARECEN DETALLES Y NO LO SON
-----------------------------------------------
1. **Las filas salen ordenadas.** Este archivo se va a regenerar solo todos los
   dias y a commitear. Si el orden depende de como Wikipedia acomodo las tablas,
   cada commit es un diff ilegible de miles de lineas movidas y no se ve que
   cambio de verdad. Ordenado por fecha, el diff de un dia son las filas de ese
   dia.
2. **`neutral` sale del reglamento de la competencia, no del estadio.** La Copa
   Argentina se juega a partido unico en cancha neutral y su pagina lo dice ronda
   por ronda, asi que ahi el dato se afirma con fundamento. En las ligas es
   `false` con el alcance que declara docs/esquema.md: el partido se jugo donde dice el
   fixture. NO detecta mudanzas puntuales -- un partido de liga que se muda de
   cancha sigue figurando `false`. Se prefirio decir eso y documentarlo antes que
   deducir la localia comparando el estadio contra un padron que todavia no
   existe.
"""
from __future__ import annotations

import csv
import os
import re
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path

from fad.parser import Partido

COLUMNAS = [
    "date", "time", "home_team", "away_team", "home_score", "away_score",
    "home_pens", "away_pens", "tournament", "season", "phase", "group",
    "matchday", "venue", "neutral", "source", "status",
]


# Lo que separa las dos fuentes en `source` cuando la fila usa las dos. Es una
# constante y no un literal suelto porque hay que ESCRIBIRLO y despues volver a
# LEERLO: `build.py` agrupa las filas guardadas por su pagina para reusar los
# torneos ya terminados, y si lee la cadena entera no encuentra ninguna.
#
# Y PUEDEN SER TRES: cuando el partido sale de una fuente y el dia se lo pone
# otra, `fechas.completar` nombra a las dos y el `source` trae dos separadores.
# La pagina es siempre lo que va antes del PRIMERO.
SEPARADOR = " + "


def pagina_de(fila) -> str:
    """La URL de Wikipedia de una fila, sin el credito de las otras fuentes.

    Existe por un bug que no rompia nada visible: los cuatro torneos cuya fecha
    viene de una segunda fuente llevan un `source` compuesto, y el reuso los
    buscaba por la URL pelada. No los encontraba NUNCA, asi que se reparseaban
    todos los dias y se le volvia a pedir la pagina al sitio de terceros -- justo
    lo que el `cerrado=True` estaba puesto para evitar. Y como el sitio hoy
    contesta 403, el build terminaba con esas cuatro temporadas en cero.
    """
    return fila["source"].split(SEPARADOR, 1)[0]


def a_fila(p: Partido, torneo: str, temporada: int, fuente: str,
           neutral: bool = False) -> dict:
    return {
        "date": p.fecha, "time": p.hora,
        "home_team": p.local, "away_team": p.visita,
        "home_score": p.goles_local, "away_score": p.goles_visita,
        # los penales van tal cual: el modulo csv escribe None como campo vacio
        "home_pens": p.penales_local,
        "away_pens": p.penales_visita,
        "tournament": torneo, "season": temporada,
        "phase": p.fase, "group": p.zona, "matchday": p.jornada,
        # El torneo dice si TODOS sus partidos son en cancha neutral (la Copa
        # Argentina lo es); el partido puede decirlo por si mismo cuando la pagina
        # rotula su tabla "Equipo 1 / Equipo 2" en vez de "Local / Visitante".
        # Gana el partido cuando opina, porque es el dato mas especifico.
        "venue": p.estadio,
        "neutral": str(neutral if p.neutral is None else p.neutral).lower(),
        # Si la fecha vino de otra fuente, las DOS quedan nombradas. La fila es
        # de Wikipedia salvo ese campo, y asi se lee. Cuando el partido tambien
        # vino de afuera el credito ya llega con las que haga falta: ver
        # `fechas.completar`.
        "source": fuente + SEPARADOR + p.fuente_fecha if p.fuente_fecha else fuente,
        # De donde salio el marcador. Vacio NO certifica nada: dice que la pagina
        # no dijo otra cosa. Ver `parser.status_de_la_fila`.
        "status": p.status,
    }


def _orden(fila: dict) -> tuple:
    return (fila["date"], fila["time"], fila["home_team"], fila["away_team"])


def escribir(filas: list[dict], destino: Path) -> int:
    """Escribe el CSV ordenado, de forma atomica. Devuelve cuantas filas."""
    filas = sorted(filas, key=_orden)
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(destino.suffix + ".tmp")
    # newline="" es obligatorio en Windows: sin eso el modulo csv escribe \r\r\n
    with tmp.open("w", encoding="utf-8", newline="") as f:
        # Final de linea EXPLICITO, y no el que csv elige por defecto (CRLF).
        # Este archivo lo escriben DOS maquinas -- la de quien desarrolla y el
        # runner de Linux que corre todos los dias -- y si cada una usa uno
        # distinto, git ve las 26 000 filas cambiadas aunque no haya cambiado un
        # solo dato. El primer commit automatico fue exactamente eso:
        # "+22271 -22271" y ninguna diferencia real.
        w = csv.DictWriter(f, fieldnames=COLUMNAS, extrasaction="raise",
                           lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    os.replace(tmp, destino)          # o esta el viejo entero o el nuevo entero
    return len(filas)


def regresiones(nuevas: list[dict], anteriores: list[dict],
                salvo: frozenset = frozenset(),
                descontar: dict | None = None) -> list[str]:
    """Torneos que perdieron partidos respecto del CSV que ya estaba.

    Existe por el modo de fallar de una tarea automatica, que no es explotar. Si
    manana Wikipedia reordena una pagina y el parser saca 40 partidos donde habia
    240, los 40 pueden ser correctos y coherentes entre si: ningun chequeo de
    `validar` los ve mal, porque mirados solos estan bien. Lo unico que delata
    esa perdida es compararla contra lo de ayer.

    Se cuenta POR TORNEO y no por partido: durante un torneo en curso los
    partidos se reprograman todo el tiempo y cambian de fecha, asi que
    compararlos uno a uno da bajas y altas todos los dias. La cantidad, en
    cambio, solo baja cuando se perdio algo de verdad.
    """
    def por_torneo(filas):
        cuenta: dict[tuple, int] = {}
        for f in filas:
            # `str(...)` no es decorativo: las filas recien armadas traen
            # `season` como entero y las leidas del CSV como texto, asi que
            # ("Primera Division", 2016) y ("Primera Division", "2016") no se
            # cruzaban. Con eso, TODOS los torneos figuraban desaparecidos y la
            # guarda frenaba cada build. Un chequeo que salta siempre es igual de
            # inutil que uno que no salta nunca, y encima parece que anda.
            clave = (f["tournament"], str(f["season"]))
            cuenta[clave] = cuenta.get(clave, 0) + 1
        return cuenta

    antes, ahora = por_torneo(anteriores), por_torneo(nuevas)
    avisos = []
    for clave, cuantos in sorted(antes.items()):
        tenia_ahora = ahora.get(clave, 0)
        # `salvo` existe para UNA cosa: en `sin-fecha/` una baja no es una perdida
        # si el dataset principal crecio para el mismo torneo, porque entonces esos
        # partidos no se fueron a ningun lado -- consiguieron fecha y se mudaron.
        # Quien sabe eso es el que tiene las dos carpetas a la vista, o sea
        # `build.py`, asi que la decision se pasa desde afuera en vez de adivinarla
        # aca.
        #
        # `descontar` es por cuantas filas, no por torneo: las que el build saco a
        # proposito, por un dia que no existe (ver `build.sin_fechas_que_no_existen`).
        # Esa baja no es una perdida. Se descuentan todas las que se sacaron, hayan
        # estado publicadas o no, asi que una perdida del mismo tamanio en el mismo
        # torneo y el mismo dia no se veria; cualquier otra, si. La guarda esta para
        # las grandes: una pagina que cambio de forma y se lee por la mitad.
        if (tenia_ahora + (descontar or {}).get(clave, 0) < cuantos
                and clave not in salvo):
            torneo, temporada = clave
            avisos.append(f"{torneo} {temporada}: tenia {cuantos} partidos y ahora "
                          f"{tenia_ahora}" + ("  (DESAPARECIO)" if not tenia_ahora else ""))
    return avisos


_RUIDO_CLUB = {"club", "atletico", "atlantico", "social", "deportivo", "sportivo",
               "asociacion", "de", "del", "la", "el", "y", "los", "las"}


def _nucleo(nombre: str) -> str:
    """El nombre sin el desambiguador, que es lo que dos clubes confundibles comparten.

    "Estudiantes (LP)" y "Estudiantes (BA)" son el mismo nucleo; "Racing Club" y
    "Racing (C)" tambien, porque uno arranca con el otro.
    """
    s = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return " ".join(s.split())


def _confundibles(a: str, b: str) -> bool:
    """Si los dos nombres podrian ser el mismo club escrito de dos formas."""
    x, y = _nucleo(a), _nucleo(b)
    if not x or not y:
        return False
    if x == y:
        return True
    return (x.startswith(y + " ") or y.startswith(x + " ")
            or x.endswith(" " + y) or y.endswith(" " + x))


# Clubes que jugaron de local en la cancha de otro, verificado con prensa.
#
# Un chequeo que grita todos los dias por algo que ya se miro deja de leerse, y
# ahi se pierde el unico aviso que importaba. Pero silenciar es peligroso, asi que
# se pide lo mismo que en `correcciones.py`: la evidencia escrita y citada. La
# regla que se uso en los dos es la misma -- una cronica ANTERIOR al partido que
# nombre el estadio, porque una nota previa no puede haber copiado de Wikipedia.
#
# Un alquiler verificado no cuenta como casa del club: no se lo silencia despues,
# directamente no entra al recuento. Es lo correcto y ademas es lo mas conservador
# -- si ese club tuviera OTRO problema en esa cancha, seguiria apareciendo.
#
# Y una entrada que deja de hacer falta SE SACA. Aca hubo dos, y la de Huracan
# Las Heras en el Malvinas Argentinas quedo inerte cuando el Desempate de 2014
# paso a marcarse neutral: la pareja que hacia saltar el aviso desaparecio sola.
# Una entrada que no silencia nada hoy no es gratis -- es un permiso abierto para
# tapar el aviso de manana. La evidencia de esa queda en docs/bitacora.md y en el
# historial; la lista se queda solo con lo que sostiene algo.
ALQUILERES = {
    ("Centenario", "Argentino de Quilmes"):
        "Primera C 2018-19, Fecha 19 contra Berazategui. El Centenario es de "
        "Quilmes AC, que en 2018 jugaba la Primera Nacional. Solo Ascenso, cuatro "
        "dias ANTES del partido: 'El Mate sera local en un estadio de primer nivel "
        "como el Centenario, la cancha de Quilmes'. Y el presidente de Argentino, "
        "Cesar Sosa, en El Sol de Quilmes: 'Hemos hecho un esfuerzo enorme para "
        "poder llevar el partido al estadio de Quilmes'. "
        "https://www.soloascenso.com.ar/notas/berazategui/clasico-con-visitantes/128095",
}


def casas_compartidas(filas: list[dict]) -> list[str]:
    """Dos clubes de nombre confundible que juegan de local en la misma cancha.

    Es la contracara de `regresiones`: los dos miran el dataset ENTERO porque lo
    que buscan es invisible desde una pagina sola. Un club mal atribuido no rompe
    ninguna regla del fixture -- juega sus partidos, gana y pierde, no se repite
    en una fecha --, asi que ningun chequeo de `validar` lo puede ver. Y adentro
    de su pagina es perfectamente coherente: el falso "Estudiantes (LP)" de la
    Primera B 2015 jugaba SIEMPRE en Ciudad de Caseros. La mentira solo se ve
    comparando contra el resto.

    La cancha es el testigo, y el dataset ya la traia. Los dos errores de
    atribucion que apareceron en este repo se ven de una:

        Ciudad de Caseros   Estudiantes (BA) (248)  vs  Estudiantes (LP) (21)
        Miguel Sancho       Racing Club (119)       vs  Racing (C) (19)

    Se compara la cancha por cadena EXACTA a proposito. Intentar unificar
    "Coloso Marcelo Bielsa" con "Coloso del Parque", o las tres grafias de
    Kolbowsky, es un pozo sin fondo y no hace falta: dos clubes distintos que
    aparecen bajo el MISMO string son sospechosos justamente porque comparten la
    grafia, que es lo que pasa cuando en realidad son uno.

    Lo que deja el aviso casi sin ruido es la condicion de los nombres.
    Compartir estadio es normal -- Argentinos y Chacarita, los municipales de
    provincia --, pero compartirlo ADEMAS de llamarse igual es la firma del
    error. Medido sobre el dataset: 8 avisos sin esa condicion, 2 con ella, y los
    2 eran los dos bugs.

    No es grave y no frena el build: un club puede alquilar la cancha de otro, y
    de hecho pasa. Lo que dice el aviso es "mira esto", no "esto esta mal".
    """
    de_local: dict[str, Counter] = {}
    for f in filas:
        if str(f.get("neutral", "")).lower() == "true" or not str(f.get("venue", "")).strip():
            continue
        cancha = str(f["venue"]).strip()
        if (cancha, f["home_team"]) in ALQUILERES:
            continue        # verificado con prensa: no dice nada sobre su casa
        de_local.setdefault(cancha, Counter())[f["home_team"]] += 1
    avisos = []
    for cancha, clubes in sorted(de_local.items()):
        nombres = sorted(clubes)
        for i, a in enumerate(nombres):
            for b in nombres[i + 1:]:
                if _confundibles(a, b):
                    na, nb = clubes[a], clubes[b]
                    avisos.append(
                        f"{cancha}: juegan de local {a} ({na} partido"
                        f"{'' if na == 1 else 's'}) y {b} ({nb}). Se llaman parecido "
                        f"y comparten cancha: puede ser un alquiler, o puede ser el "
                        f"mismo club escrito de dos formas")
    return avisos


# En que division juega cada torneo. Dos torneos del MISMO nivel en una temporada
# son normales -- el Apertura y el Clausura son los dos de Primera --, y un salto
# de UN nivel tambien: la temporada argentina cruza dos anios calendario, asi que
# un club que asciende en junio figura en las dos categorias del mismo anio.
#
# Las copas quedan afuera a proposito: la Copa Argentina cruza divisiones por
# diseno y ahi un club de Primera C contra uno de Primera no dice nada raro.
_NIVEL = {
    "Primera Division": 1, "Primera Division - Apertura": 1,
    "Primera Division - Clausura": 1, "Primera Division - Inicial": 1,
    "Primera Division - Final": 1, "Copa de la Liga": 1,
    "Primera Nacional": 2,
    "Primera B": 3, "Torneo Argentino A": 3, "Torneo Federal A": 3,
    "Primera C": 4,
    "Primera D": 5,
}


def categorias_incompatibles(filas: list[dict]) -> list[str]:
    """Un club en dos divisiones que no se pueden encadenar, la misma temporada.

    Otro chequeo de dataset entero, que no mira nombres ni canchas: mira DONDE
    juega cada club. Un club mal atribuido termina jugando torneos que su club de
    verdad nunca jugo, y eso se ve sin saber nada de futbol.

    Lo que hace que esto no sea ruido es el SALTO. Un club aparece en dos
    categorias el mismo anio todo el tiempo, porque la temporada argentina cruza
    dos anios calendario: el que desciende en junio juega el Clausura en Primera
    y desde agosto la Primera Nacional, y las dos filas dicen el mismo anio. Eso
    es un salto de uno y es normal -- son 45 de los 46 casos del dataset.

    Dos niveles no se puede. Para ir de Primera a Primera B en un anio calendario
    habria que descender dos veces, y no hay calendario donde eso entre. El unico
    caso que aparecio fue Estudiantes de La Plata en la Primera B 2015, que era
    Estudiantes de Caseros mal atribuido por una tilde.
    """
    por_club: dict[str, dict[str, set]] = {}
    for f in filas:
        n = _NIVEL.get(f["tournament"])
        if n is None:
            continue
        for lado in ("home_team", "away_team"):
            por_club.setdefault(f[lado], {}).setdefault(str(f["season"]), set()).add(
                (n, f["tournament"]))
    avisos = []
    for club, temporadas in sorted(por_club.items()):
        for temporada, tors in sorted(temporadas.items()):
            niveles = {n for n, _ in tors}
            if max(niveles) - min(niveles) < 2:
                continue
            cuales = ", ".join(t for _, t in sorted(tors))
            avisos.append(
                f"{club} figura en {temporada} jugando {cuales}. Entre esas hay "
                f"{max(niveles) - min(niveles)} divisiones de diferencia, y en un "
                f"anio calendario no se baja ni se sube mas de una: casi seguro "
                f"que uno de los dos es otro club con el mismo nombre")
    return avisos


# --------------------------------------------------------------------------
# los partidos escritos dos veces
# --------------------------------------------------------------------------
# Una promocion entre divisiones o una definicion de ascenso la publican las
# paginas de las DOS divisiones, y entra una vez en cada torneo. Las dos filas se
# quedan -- cada torneo tiene que tener sus partidos --, pero describen UN partido,
# y lo que dicen de el no puede depender de por cual pagina se lo lea.
#
# Lo que es de cada torneo (tournament, season, phase, group, matchday, source) no
# se toca. La fecha y los equipos son la clave, asi que coinciden por definicion.
_SE_COMPLETAN = ("time", "venue", "status")      # vacio = "esta pagina no lo dijo"
# La RONDA es de cada torneo, pero una `Copia` la puede unificar. Cada pagina nombra
# el partido desde su categoria -- "Promocion por el ascenso a la Primera B
# Metropolitana" en la de la C, "Promocion por la permanencia en la Primera B" en la
# de la B -- y las dos tienen razon: en 5 de las 15 copias difieren, y eso no es un
# desacuerdo que avisar. Se toca solo cuando hay una declaracion, y con su regla:
# el valor tiene que ser uno de los que publican las paginas.
_SOLO_SI_SE_DECLARA = ("matchday",)
_MARCADOR = ("home_score", "away_score")
_TANDA = ("home_pens", "away_pens")


def _valor(v) -> str:
    """Las filas reusadas del CSV traen texto; las recien armadas, enteros y None."""
    return "" if v is None else str(v).strip()


def copias(filas: list[dict]) -> dict[tuple, list[dict]]:
    """{(fecha, local, visitante): filas} de los partidos que publican dos paginas.

    Un club no juega dos veces el mismo dia de local contra el mismo rival, asi que
    esa clave alcanza. Dos filas con la misma clave y de la MISMA pagina no son
    esto: son un partido leido dos veces, y de eso se ocupa `validar.sin_duplicados`.
    """
    por_clave: dict[tuple, list[dict]] = {}
    for f in filas:
        if _valor(f.get("date")):
            por_clave.setdefault((f["date"], f["home_team"], f["away_team"]), []).append(f)
    return {k: fs for k, fs in por_clave.items()
            if len(fs) > 1 and len({pagina_de(f) for f in fs}) == len(fs)}


def reconciliar_copias(filas: list[dict], declaradas=(),
                       leidas: frozenset = frozenset()) -> list[str]:
    """Hace que las copias de un partido digan lo mismo. Devuelve avisos.

    * `neutral`: alcanza con que una copia lo diga. Es la regla del parser -- solo
      se MARCA, nunca se desmarca -- llevada de la tabla al partido.
    * `time`, `venue`, `status`: vacio quiere decir que esa pagina no lo dijo, asi
      que se completa con lo que dice la otra.
    * Dos horas o dos canchas distintas NO se eligen solas: las resuelve una
      `Copia` de `correcciones.COPIAS`, o quedan como estan y se avisa.
    * `matchday` no se completa ni se avisa: cada pagina nombra la ronda desde su
      categoria. Lo unifica solo una `Copia` (ver `_SOLO_SI_SE_DECLARA`).
    * El marcador y la tanda no se tocan nunca. Si la tanda difiere, se avisa. Si
      difiere el MARCADOR no se toca nada del grupo: la clave es lo unico que dice
      que las dos filas son el mismo partido, y el marcador es el unico control.
      Con otro marcador puede no serlo, y una fila con el de la cancha terminaria
      rotulada `escritorio` por la otra.

    `leidas` son las paginas que se parsearon en esta corrida. Una copia releida y
    otra reusada del CSV NO se completan una con la otra: lo de la reusada puede
    haber salido de una version vieja de la pagina que hoy se relee, y copiarselo
    de vuelta la dejaria diciendo algo que ya no publica nadie. Cada una sigue a
    su pagina y se avisa. Pasa solo si uno de los dos torneos sigue en curso: los
    dos se cierran juntos, o se corre --rehacer.

    Por la misma razon, que una declaracion "ya no hace falta" solo se puede
    afirmar con las dos paginas recien leidas: en el CSV las copias coinciden
    justamente POR la declaracion.

    NINGUN AVISO ES GRAVE, a proposito: esto corre todos los dias, y que una pagina
    en curso cambie la hora de un partido no puede dejar sin actualizar al resto
    del dataset. Lo que frena es el test sobre lo publicado, que mira solo los
    torneos cerrados.
    """
    avisos, usadas = [], set()
    for clave, fs in sorted(copias(filas).items()):
        nombre = f"{clave[1]} - {clave[2]} del {clave[0]}"
        suyas = {d.campo: d for d in declaradas if (d.fecha, d.local, d.visita) == clave}
        usadas |= set(suyas.values())
        for campo in _MARCADOR + _TANDA:
            distintos = sorted({_valor(f[campo]) for f in fs})
            if len(distintos) > 1:
                avisos.append(f"{nombre}: las paginas publican distinto `{campo}` "
                              f"({' / '.join(distintos)}). No se toca")
        if any(len({_valor(f[c]) for f in fs}) > 1 for c in _MARCADOR):
            avisos.append(f"{nombre}: con otro marcador pueden no ser el mismo partido. "
                          f"No se unifica nada")
            continue

        releidas = [pagina_de(f) in leidas for f in fs]
        if any(releidas) and not all(releidas):
            difieren = [c for c in ("neutral",) + _SE_COMPLETAN
                        if len({_valor(f[c]) for f in fs}) > 1]
            avisos.append(
                f"{nombre}: una copia se releyo y la otra salio del CSV, que puede "
                f"traer lo de una version vieja de la otra pagina. No se completan una "
                f"con la otra" + (f" y difieren en {', '.join(difieren)}" if difieren
                                  else "") +
                ": los dos torneos se cierran juntos, o se corre --rehacer")
            continue

        if any(_valor(f["neutral"]).lower() == "true" for f in fs):
            for f in fs:
                f["neutral"] = "true"

        for campo in _SE_COMPLETAN + tuple(c for c in _SOLO_SI_SE_DECLARA if c in suyas):
            valores = {_valor(f[campo]) for f in fs} - {""}
            d = suyas.get(campo)
            if d and d.valor not in valores:
                avisos.append(f"{nombre}: la declaracion dice `{campo}` = {d.valor!r} y "
                              f"las paginas publican {sorted(valores)}: no se aplica")
                continue
            if d:
                if len(valores) == 1 and all(releidas):
                    avisos.append(f"{nombre}: las paginas ya coinciden en `{campo}`, la "
                                  f"declaracion sobra: sacala de fad/correcciones.py")
                valores = {d.valor}
            if len(valores) == 1:
                (unico,) = valores
                for f in fs:
                    f[campo] = unico
            elif len(valores) > 1:
                avisos.append(f"{nombre}: las paginas publican distinto `{campo}` "
                              f"({' / '.join(sorted(valores))}) y no hay declaracion")
    for d in declaradas:
        if d not in usadas:
            avisos.append(f"la declaracion de `{d.campo}` de {d.local} - {d.visita} del "
                          f"{d.fecha} no encuentra las dos copias: sacala de "
                          f"fad/correcciones.py")
    return avisos


# --------------------------------------------------------------------------
# nadie juega dos dias seguidos
# --------------------------------------------------------------------------
def dias_seguidos(filas: list[dict]) -> list[str]:
    """Un club con dos partidos distintos el mismo dia o en dias seguidos.

    El tercer chequeo de dataset entero, y el que mira CUANDO juega cada club. Un
    club no juega dos dias seguidos, asi que una de las dos fechas esta mal: la
    fila, la pagina o la segunda fuente que la puso. Va sobre el dataset entero y
    no por pagina porque un club juega mas de un torneo a la vez -- la liga y la
    Copa Argentina --, y dos paginas no se ven entre si.

    El umbral es un dia y no se puede correr. Sobre lo publicado, a un dia hay dos
    pares -- Belgrano el 5 y el 6 de mayo de 1994, Gimnasia y Esgrima (LP) el 23 y
    el 24 de mayo de 1999 --, y los dos son fechas que ya estaban anotadas como
    sospechosas. A dos dias hay 117: con ese umbral, el aviso de todos los dias
    serian 119 renglones y no lo leeria nadie.

    UN PARTIDO ESCRITO DOS VECES SE CUENTA UNA. Una promocion la publican las
    paginas de las dos divisiones -- son las `copias` --, y sin saltearla los dos
    clubes quedan jugando dos partidos el mismo dia: eran 30 avisos de mentira, dos
    por cada una de las 15. Una fila sin fecha, o con una que no existe, no se puede
    restar y se saltea.

    No es grave, como los otros dos: una fecha dudosa no es razon para frenar la
    actualizacion de todo lo demas. Dice "mira esto".
    """
    escritos_dos_veces = copias(filas)
    por_club: dict[str, list[tuple]] = {}
    for f in filas:
        clave = (f["date"], f["home_team"], f["away_team"])
        if clave in escritos_dos_veces and escritos_dos_veces[clave][0] is not f:
            continue          # la otra copia del mismo partido
        try:
            dia = date.fromisoformat(_valor(f.get("date")))
        except ValueError:
            continue
        for club in (f["home_team"], f["away_team"]):
            por_club.setdefault(club, []).append((dia, f))

    def partido(f) -> str:
        return (f"{f['date']} {f['home_team']} {f['home_score']}-{f['away_score']} "
                f"{f['away_team']} ({f['tournament']} {f['season']}"
                f"{', ' + f['matchday'] if _valor(f.get('matchday')) else ''})")

    avisos = []
    for club, suyos in sorted(por_club.items()):
        suyos.sort(key=lambda x: x[0])
        for (antes, a), (despues, b) in zip(suyos, suyos[1:]):
            dias = (despues - antes).days
            if dias <= 1:
                cuando = "el mismo dia" if not dias else "en dias seguidos"
                avisos.append(
                    f"{club} juega dos partidos {cuando}: {partido(a)} y {partido(b)}. "
                    f"Un club no juega dos dias seguidos, asi que una de las dos fechas "
                    f"esta mal")
    return avisos


PATRON = "partidos-*.csv"


def archivo_de(temporada) -> str:
    return f"partidos-{temporada}.csv"


def escribir_por_temporada(filas: list[dict], carpeta: Path) -> dict[str, int]:
    """Un archivo por temporada. Devuelve {archivo: filas} de los que CAMBIARON.

    Partido en varios archivos y no en uno solo porque una temporada terminada no
    se toca nunca mas: 2004 quedo como quedo. Un archivo que no se reescribe no
    se puede corromper -- hoy, un bug al escribir se llevaba puesto el historico
    entero aunque nadie lo hubiera reparseado -- y el diff diario pasa a tocar un
    solo archivo, el del anio en curso, en vez de las 27 000 filas.

    Se reescribe solo el que cambio de contenido. Eso es lo que hace que git no
    vea nada cuando no paso nada.
    """
    por_anio: dict[str, list[dict]] = {}
    for f in filas:
        por_anio.setdefault(str(f["season"]), []).append(f)

    cambiados = {}
    for temporada, suyas in sorted(por_anio.items()):
        destino = carpeta / archivo_de(temporada)
        nuevo = _serializar(sorted(suyas, key=_orden))
        if destino.exists() and destino.read_bytes() == nuevo:
            continue
        carpeta.mkdir(parents=True, exist_ok=True)
        tmp = destino.with_suffix(destino.suffix + ".tmp")
        tmp.write_bytes(nuevo)
        os.replace(tmp, destino)
        cambiados[destino.name] = len(suyas)

    # Una temporada que se queda SIN filas no aparece en `por_anio`, asi que sin
    # esto su archivo viejo sobrevive intacto y sigue publicando lo que ya no
    # esta. Paso de verdad: al sacar La Florida - Sportivo Patria, el unico
    # partido sin fecha que le quedaba al Argentino A 2005-06, `sin-fecha/` se
    # quedaba con la fila igual y el build informaba "sin cambios".
    #
    # Se BORRA el archivo en vez de dejarlo con solo el encabezado: una carpeta
    # de partidos no tiene por que tener un archivo que no trae ninguno.
    for viejo in sorted(carpeta.glob("partidos-*.csv")) if carpeta.exists() else []:
        if viejo.name not in {archivo_de(t) for t in por_anio}:
            viejo.unlink()
            cambiados[viejo.name] = 0
    return cambiados


def leer_carpeta(carpeta: Path) -> list[dict]:
    """Todas las temporadas juntas, en orden."""
    filas = [f for archivo in sorted(carpeta.glob(PATRON)) for f in leer(archivo)]
    return sorted(filas, key=_orden)


def _serializar(filas: list[dict]) -> bytes:
    import io
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=COLUMNAS, extrasaction="raise",
                       lineterminator="\n")
    w.writeheader()
    w.writerows(filas)
    return buf.getvalue().encode("utf-8")


def read_anterior(origen: Path) -> list[dict]:
    """El CSV que ya estaba, o vacio si es la primera vez.

    Un clon nuevo no tiene contra que comparar, y eso no es un error.
    """
    return leer(origen) if origen.exists() else []


def leer(origen: Path) -> list[dict]:
    with origen.open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    if not filas:
        return filas
    tiene = list(filas[0])
    # Un archivo escrito por una version ANTERIOR es legible mientras le falten
    # solo columnas del FINAL: es exactamente lo que pasa el dia que se agrega
    # una. Se completan vacias y se sigue. Cualquier otra diferencia -- columnas
    # de mas, reordenadas, renombradas -- sigue siendo un error, que es para lo
    # que esta el chequeo: un CSV corrupto no se lee "lo mejor posible".
    #
    # La alternativa era exigir que el dataset se regenere entero al agregar una
    # columna, y no sirve: `build.py` REUSA los torneos terminados leyendo este
    # mismo archivo, asi que el build de todos los dias moriria hasta que alguien
    # corriera un `--rehacer` a mano, y mientras tanto no habria dataset.
    if tiene != COLUMNAS:
        if tiene != COLUMNAS[:len(tiene)]:
            raise ValueError(f"{origen.name}: el encabezado no es el esperado.\n"
                             f"  esperado: {COLUMNAS}\n  encontrado: {tiene}")
        for f_ in filas:
            for c in COLUMNAS[len(tiene):]:
                f_[c] = ""
    return filas
