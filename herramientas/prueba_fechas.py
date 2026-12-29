"""Juega enteras las fechas señaladas, el tobillo, el resfriado y el sueño de los cinco, con
las piezas de prueba_corazon.py: cada respuesta, cómo acaba el día y cuándo no salen.

Uso (desde la raíz del repositorio):
  python3 -B herramientas/prueba_fechas.py <decomp> <partida> [caso...] [--solo] [--chico] [--fotos <carpeta>]
"""
import sys

sys.path.insert(0, "herramientas")
import prueba_corazon as c  # noqa: E402
import prueba_juego as p  # noqa: E402
from prueba_corazon import BEACH, CELLAR, FARM, RANCHO, ROAD, VISTO, con_fotos, prepara, toca_a, le_hablas  # noqa: E402
from textos_fechas import FECHAS, PREGUNTAS  # noqa: E402

CUMPLE, GRACIAS, PIDE_FUEGOS, FUEGOS, PIDE_ESTRELLAS, ESTRELLAS, PIDE_ALBA, ALBA, TOBILLO, MALO = range(10)
# estación, día, hora, amistad
FECHA = {CUMPLE: (2, 25, 9, 120), GRACIAS: (4, 10, 10, 140), PIDE_FUEGOS: (2, 1, 9, 50), PIDE_ESTRELLAS: (4, 24, 11, 100), PIDE_ALBA: (4, 30, 14, 100)}
NOMBRE = {CUMPLE: "cumple", GRACIAS: "gracias", PIDE_FUEGOS: "fuegos", PIDE_ESTRELLAS: "estrellas", PIDE_ALBA: "alba", TOBILLO: "tobillo", MALO: "malo"}
NOCHES = {PIDE_FUEGOS: [39, 43, 53, 26, 46], PIDE_ESTRELLAS: [20, 72, 89, 95, 39], PIDE_ALBA: [38] * 5}
APURO = {TOBILLO: [(ROAD, 13, 2), (RANCHO, 13, 2), (26, 10, 1), (31, 10, 4), (46, 10, 2)],
         MALO: [(50, 10, 2), (79, 10, 2), (89, 10, 2), (69, 10, 2), (CELLAR, 10, 2)]}
GUARDA = 48  # FESTIVAL_DAY_CUTSCENE_GUARD, que el juego pone esos días


def en_fecha(j, n, amistad=None):
    est, dia, hora, _ = FECHA[n]
    j.p8("gSeason", est)
    j.p8("gDayOfMonth", dia)
    for b in (127, *((64,) if est != 4 else ())):  # Basil llega y el vino de Karen: van antes
        j.llama("setLifeEventBit", b)
    j.p8("gHarvestCoinFinder", 4)  # que Cliff no se vaya
    j.p8("gPlayerBirthdaySeason", 2 if n == CUMPLE else 3)
    if n != CUMPLE:
        j.llama("setDailyEventBit", GUARDA)
    return hora


def dichos(j, desde):
    return " ".join(d[4] for d in j.dichos[desde:]).replace("\n", " ")


def frase(k, clave):
    """El principio de lo que tiene que decir."""
    t = FECHAS[p.RIVALES[k].capitalize()][clave]
    if t[0] == "juego":
        return None
    import re
    return re.sub(r"\[.*?\]", "", t[1]).split("\n")[0].strip()


def debe_decir(j, desde, k, *claves):
    texto = dichos(j, desde)
    for clave in claves:
        f = frase(k, clave)
        assert f is None or f in texto, (clave, f, texto[-300:])


def fecha(k, n, respuesta=0, amistad=None):
    def juega():
        cuanto = amistad or FECHA[n][3]
        j = prepara(k, 0, cuanto, 2)
        hora = en_fecha(j, n)
        foto = con_fotos(j, f"{NOMBRE[n]}{respuesta or ''}{'_mas' if amistad else ''}_{p.RIVALES[k]}")
        desde = len(j.dichos)
        p.ve(j, FARM, hora)
        p.sigue(j, lambda j: j.escena == 3000 + 20 * k + n, "que salga", 300)
        le_hablas(j, k, foto)
        dia, antes = j.u8("gDayOfMonth"), j.u8("npcAffection", 6 + k)
        q = NOMBRE[n]
        if n in NOCHES and respuesta == 0:
            p.sigue(j, lambda j: j.escena == 3000 + 20 * k + n + 1, "la noche", 3000, siempre=foto, elige=(respuesta,), cada=30 if c.FOTOS else 12)
            assert j.u8("gHour") == 20, j.u8("gHour")
            p.sigue(j, lambda j: j.u8("gDayOfMonth") != dia and p.libre(j), "el día siguiente", 20000, siempre=foto, cada=30 if c.FOTOS else 12)
            debe_decir(j, desde, k, *(x for x in FECHAS[p.RIVALES[k].capitalize()] if x.startswith(q + "_") and x != q + "_no"))
            assert j.u8("npcAffection", 6 + k) >= cuanto + 12, (cuanto, j.u8("npcAffection", 6 + k))
        else:
            p.sigue(j, p.libre, "que acabe", 6000, siempre=foto, elige=(respuesta,), cada=30 if c.FOTOS else 12)
            assert j.u8("gDayOfMonth") == dia
            if n in NOCHES:
                debe_decir(j, desde, k, q + "_no")
            else:
                debe_decir(j, desde, k, q + "_da", q + "_come", q + "_adios")
                if n == CUMPLE:
                    assert (frase(k, "cumple_mas") in dichos(j, desde)) == (cuanto >= 160)
            # Una vez al día.
            p.ve(j, FARM, hora)
            p.sigue(j, p.libre, "volver a la granja", 1500)
            assert j.escena is None
        return f"amistad {j.u8('npcAffection', 6 + k)}"
    return juega


def apuro(k, n, respuesta=0):
    def juega():
        sitio, hora, dia = APURO[n][k]
        j = prepara(k, 5 if n == TOBILLO else 0, 185 if n == TOBILLO else 125, dia)
        if n == MALO:
            j.p8("gWeather", 2)
            if k != 0:
                j.llama("setLifeEventBit", VISTO + 8 * k)  # Gray en el establo
        foto = con_fotos(j, f"{NOMBRE[n]}{respuesta or ''}_{p.RIVALES[k]}")
        desde = len(j.dichos)
        p.ve(j, sitio, hora)
        p.sigue(j, lambda j: j.escena == 3000 + 20 * k + n, "que salga", 300)
        p.sigue(j, p.libre, "que acabe", 8000, siempre=foto, elige=(respuesta,), cada=30 if c.FOTOS else 12)
        debe_decir(j, desde, k, NOMBRE[n] + "_" + "ab"[respuesta], NOMBRE[n] + "_gracias")
        assert j.bit("lifeEventBits", VISTO + 8 * k + (6 if n == TOBILLO else 7)), "no cuenta como visto"
        assert j.u8("gHour") == hora + (2 if n == TOBILLO else 1), j.u8("gHour")
        j.llama("resetDailyBits")
        p.ve(j, sitio, hora)
        p.sigue(j, p.libre, "volver otro día", 1500)
        assert j.escena is None, j.escena
        return f"amistad {j.u8('npcAffection', 6 + k)}"
    return juega


def sueno(k, boda=False):
    def juega():
        j = prepara(k, 0, 165, 2)
        if boda:
            j.llama("setLifeEventBit", c.CASADA + (1 if k == 0 else 0))
        j.p8("npcAffection", 33, 0)
        foto = con_fotos(j, f"sueno_{p.RIVALES[k]}")
        desde = len(j.dichos)
        dia = j.u8("gDayOfMonth")
        p.acuesta(j)
        p.sigue(j, lambda j: j.u8("gDayOfMonth") != dia and p.libre(j), "el día siguiente", 20000, siempre=foto, cada=30 if c.FOTOS else 12)
        import re
        from textos_fechas import SUENOS
        principio = re.sub(r"\[.*?\]", "", SUENOS[k][1]).split("\n")[0].strip()
        assert principio in dichos(j, desde), dichos(j, desde)[:200]
        assert j.u8("npcAffection", 0) <= 33, j.u8("npcAffection", 0)
        assert not j.bit("lifeEventBits", 99) and j.bit("lifeEventBits", VISTO + 8 * k + 5)
        assert bool(j.bit("lifeEventBits", c.CASADA + (1 if k == 0 else 0))) == boda, "la boda de ellas"
        desde, dia = len(j.dichos), j.u8("gDayOfMonth")
        p.acuesta(j)
        p.sigue(j, lambda j: j.u8("gDayOfMonth") != dia and p.libre(j), "otra noche", 20000, cada=12)
        assert principio not in dichos(j, desde), "lo sueña otra vez"
        return "soñado"
    return juega


def nada(que):
    def juega():
        j, sitio, hora = NADA[que]()
        p.ve(j, sitio, hora)
        p.sigue(j, lambda j: p.libre(j) or (j.escena or 0) >= 3000, "entrar", 2500)
        assert (j.escena or 0) < 540, j.escena
        return "nada"
    return juega


def el_dia(n, k=0, amistad=255, **mas):
    j = prepara(k, 5, amistad, 2)
    hora = en_fecha(j, n)
    for b in mas.get("bits", []):
        j.llama("setLifeEventBit", b)
    if mas.get("apagado"):
        j.L.opcion(b"corazon", 1)
    return j, FARM, mas.get("hora", hora)


def ella_primero():
    """Si a una chica le toca venir a esa hora, viene ella; él, si vuelves a entrar."""
    j = prepara(4, 0, 200, 2)
    j.p8("npcAffection", 150, 0)
    hora = en_fecha(j, CUMPLE)
    p.ve(j, FARM, hora)
    j.avanza(30)
    assert j.escena is not None and j.escena < 540, j.escena
    return f"viene ella ({j.escena})"


NADA = {
    "casado": lambda: el_dia(PIDE_FUEGOS, bits=[c.MARRIED]),
    "prometido": lambda: el_dia(CUMPLE, bits=[c.ENGAGED]),
    "él con su chica": lambda: el_dia(GRACIAS, bits=[c.CASADA]),
    "apagado": lambda: el_dia(PIDE_ESTRELLAS, apagado=True),
    "poca amistad": lambda: el_dia(GRACIAS, 0, 139),
    "de noche": lambda: el_dia(PIDE_FUEGOS, hora=19),
    "antes de las doce": lambda: el_dia(PIDE_ALBA, hora=9),
}

QUIENES = range(5)
CASOS = {}
for n in FECHA:
    for k in QUIENES:
        CASOS[f"{NOMBRE[n]}_{p.RIVALES[k]}"] = fecha(k, n)
        if n in NOCHES:
            CASOS[f"{NOMBRE[n]} no_{p.RIVALES[k]}"] = fecha(k, n, 1)
        if n == CUMPLE:
            CASOS[f"cumple más_{p.RIVALES[k]}"] = fecha(k, n, 0, 170)
for n in APURO:
    for k in QUIENES:
        for r in (0, 1):
            CASOS[f"{NOMBRE[n]}{r or ''}_{p.RIVALES[k]}"] = apuro(k, n, r)
for k in QUIENES:
    CASOS[f"sueño_{p.RIVALES[k]}"] = sueno(k)
CASOS["sueño con una boda_Harris"] = sueno(0, True)
CASOS["ella primero"] = ella_primero
CASOS.update({f"no: {q}": nada(q) for q in NADA})

if __name__ == "__main__":
    c.CASOS = CASOS
    c.main()
