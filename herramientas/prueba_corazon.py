"""Juega enteros los sucesos de corazón en el emulador propio (ejecutor.py), con los
dos mods puestos: cada escena, cada respuesta, la visita al enfermo y cuándo no salen.
En las visitas de la granja, además: que sigas suelto mientras espera, que la escena
empiece desde cualquier lado y que, si no vas, se marche a su hora y vuelva otro día.

Uso (desde la raíz del repositorio):
  python3 -B herramientas/prueba_corazon.py <decomp> <partida> [caso...] [--solo] [--chico] [--fotos <carpeta>]
Con --fotos deja una de cada frase, en el momento en que ya se lee entera.
"""
import multiprocessing
import os
import struct
import sys

sys.path.insert(0, "herramientas")
FOTOS = sys.argv[sys.argv.index("--fotos") + 1] if "--fotos" in sys.argv else None
CADA = int(os.environ.get("CADA", 70))
GRANDES = "GRANDES" in os.environ  # las fotos, a 1280 x 960
CHICO = "--chico" in sys.argv
import prueba_juego as p  # noqa: E402
from ejecutor import Juego, png  # noqa: E402

NOMBRES = ["regalo", "propio", "confianza", "salida", "declara"]
AMISTAD = [80, 130, 155, 175, 195]
VISTO = 384
FARM, LIBRARY, ROAD, BARN, BAKERY, M1, M2, BEACH, VINES, CELLAR = 0, 100, 20, 79, 89, 27, 31, 40, 46, 83
RANCHO, CALLE = 41, 53  # por el camino, y al salir de la panadería
LUGAR = [[FARM, LIBRARY, ROAD, 1, FARM], [1, FARM, BARN, FARM, RANCHO], [FARM, BAKERY, M1, FARM, CALLE], [FARM, M2, BEACH, FARM, M1], [FARM, VINES, CELLAR, FARM, VINES]]
HORA = [[13, 13, 13, 18, 8], [13, 8, 9, 18, 14], [13, 10, 10, 17, 10], [13, 10, 10, 18, 10], [13, 10, 10, 19, 13]]
DIA = [[1, 0, 2, 0, 3], [0, 1, 1, 1, 2], [2, 3, 1, 6, 3], [2, 4, 2, 5, 5], [1, 2, 3, 4, 4]]  # domingo 0
SALIDA = [35, 43, 96, 37, 39]
MARRIED, HAVE_BABY, ENGAGED, PREGNANT, CASADA, CLIFF_GONE, CLIFF_ARRIVED = 0, 1, 15, 31, 26, 45, 65  # lifeEventBits; CASADA: Maria con Harris
FATIGA, PERRO = 0x71, 0x1F  # gPlayer.fatigueCounter y el DOG_ACTIVE de dogInfo


def prepara(k, vistos, amistad, dia=None):
    j = p.empieza(DECOMP, PARTIDA, p.RIVALES[k], 2 if CHICO else 1)
    for b in (MARRIED, HAVE_BABY, ENGAGED, PREGNANT, 66, *range(CASADA, CASADA + 5), 45, 46, 47):
        j.llama("clearLifeEventBit", b)
    for b in (*range(150, 216), CLIFF_ARRIVED):  # que no se cruce ninguna del juego
        j.llama("setLifeEventBit", b)
    for x in range(5):
        j.p8("npcAffection", 20, x)
        j.p8("npcAffection", 20, 6 + x)
    j.p8("npcAffection", amistad, 6 + k)
    for n in range(vistos):
        j.llama("setLifeEventBit", VISTO + 8 * k + n)
    j.p8("gWife", 255)
    j.p8("gSeason", 1)
    j.p8("gWeather", 1)
    if dia is not None:
        j.p8("gDayOfWeek", dia)
        j.p8("gDayOfMonth", 10 + dia)
    j.p8("dogInfo", 1, PERRO)
    return j


def con_fotos(j, nombre):
    """Una foto por página de texto, cuando ha acabado de escribirse."""
    if not FOTOS:
        return None
    os.makedirs(FOTOS, exist_ok=True)
    e = {"n": 0, "llena": False, "nada": 0}

    def mira(j):  # la página está entera (END_REACHED o WAITING_WITH_ICON), o hay un menú
        llena = bool(j.u32("messageBoxes", 0xA4) & 0x1008) or p.menu(j)
        callan = not j.u32("messageBoxes", 0xA4) & 2 or bool(j.u32("messageBoxes", 0xA4) & 4)
        e["nada"] = e["nada"] + 1 if callan else 0  # y lo que hacen entre frase y frase
        if llena and not e["llena"] or e["nada"] % CADA == CADA - 1:
            filas = j.foto() if GRANDES else []
            for fila in [] if GRANDES else j.foto()[::4]:  # al tamaño de la tele: pinta cuatro veces más grande
                pequena = bytearray(len(fila) // 4)
                for c in range(3):
                    pequena[c::3] = fila[c::12]
                filas.append(bytes(pequena))
            png(f"{FOTOS}/{nombre}_{e['n']:02d}.png", filas)
            e["n"] += 1
        e["llena"] = llena
    return mira


ESPERA = (-344.0, 152.0)  # delante de la puerta
EN_EL_MONTE = (0.0, 0.0)  # Cliff, para declararse
EN_EL_VINEDO = (320.0, 28.0)  # Kai
DESDE = [(0, 1), (1, 0), (0, -1), (-1, 0), (0, -1)]  # de qué lado le hablas a cada uno
EL = 30


def donde(j, e):
    return j.f32("entities", 0x6C * e + 0x28), j.f32("entities", 0x6C * e + 0x30)


def esperando(j):
    x, z = donde(j, EL)
    return min(abs(x - a) + abs(z - b) for a, b in (ESPERA, EN_EL_MONTE, EN_EL_VINEDO)) < 8 and p.espera_que_le_hablen(j) == EL


def toca_a(j, dx, dz):
    """Llegas andando por ese lado, con la palanca, y tocas A hasta que te hace caso (o no)."""
    j.avanza(12)
    y, lejos = j.f32("entities", 0x2C), 48
    ahi = donde(j, EL)
    desde = ahi[0] + lejos * dx, ahi[1] + lejos * dz

    def ponte():
        j.pon("entities", struct.pack(">3f", desde[0], y, desde[1]), 0x28)
        j.avanza(4)

    def acerca(palanca):  # cuánto te acercas en unos pasos
        ponte()
        for _ in range(6):
            j.fotograma(0, *palanca)
        x, z = p.jugador(j)
        return -(x - desde[0]) * dx - (z - desde[1]) * dz - abs((x - desde[0]) * dz) - abs((z - desde[1]) * dx)
    palancas = [(0, 70), (50, 50), (70, 0), (50, -50), (0, -70), (-50, -50), (-70, 0), (-50, 50)]
    mejor = max(palancas, key=acerca)
    ponte()
    for i in range(60):
        j.fotograma(p.A if i % 6 == 5 else 0, *mejor)
        if not esperando(j):
            return


def le_hablas(j, k, foto):
    """Te saluda de lejos, espera, y mientras tanto andas; luego vas y le hablas."""
    p.sigue(j, esperando, "que espere en la puerta", 3000, siempre=foto)
    assert not j.u32("gCutsceneCompletionFlags") & 0x40000001
    (x, z), hora = donde(j, EL), j.u8("gHour")
    j.avanza(60)  # que acabe de abrirse la pantalla
    j.p8("gHour", hora)
    j.p8("gMinutes", 0)
    z += 58  # lejos de la salida
    j.pon("entities", struct.pack(">3f", x, j.f32("entities", 0x6C * EL + 0x2C), z), 0x28)
    j.avanza(4)
    for _ in range(12):
        j.fotograma(0, 0, 70)
    assert p.jugador(j) != (x, z), "no te puedes mover mientras espera"
    m = j.u8("gMinutes")
    j.avanza(200)
    assert j.u8("gMinutes") != m, "el reloj, parado"
    j.p8("gHour", hora)
    j.p8("gMinutes", 0)
    if foto:
        for _ in range(CADA):
            foto(j)
    toca_a(j, *DESDE[k])
    assert j.escena is not None and not esperando(j), f"no te hace caso: {j}, {p.jugador(j)}, él {donde(j, EL)}, {j.ejecutor(1)}, haces {j.u16('gPlayer', 0x64)}, {j.dichos[-1][4]}"
    j.p8("gHour", hora)
    j.p8("gMinutes", 0)


def suceso(k, n, respuesta=0):
    def juega():
        j = prepara(k, n, AMISTAD[n], DIA[k][n])
        foto = con_fotos(j, f"{p.RIVALES[k]}_{NOMBRES[n]}{respuesta or ''}")
        antes, dia, dichos = j.u8("npcAffection", 6 + k), j.u8("gDayOfMonth"), len(j.dichos)
        p.ve(j, LUGAR[k][n], HORA[k][n])
        p.sigue(j, lambda j: j.escena == 540 + 10 * k + n, "que empiece", 300)
        cada = 30 if FOTOS else 12
        visita = n in (0, 3) or n == 4 and k in (0, 3, 4)
        if visita:
            le_hablas(j, k, foto)
        p.sigue(j, lambda j: j.escena != 540 + 10 * k + n, "que acabe", 20000, elige=(respuesta,), siempre=foto, cada=cada)
        if n == 3 and respuesta == 0:
            p.sigue(j, lambda j: j.escena == 545 + 10 * k, "llegar", 1000)
            assert j.u8("gHour") == 20
            p.sigue(j, lambda j: j.escena != 545 + 10 * k, "la noche", 20000, siempre=foto, cada=cada)
            p.sigue(j, lambda j: p.libre(j) and j.u8("gDayOfMonth") == dia + 1, "el día siguiente", 6000)
        else:
            p.sigue(j, p.libre, "seguir jugando", 1500)
            assert j.u8("gDayOfMonth") == dia and j.u8("gHour") == (17 if (k, n) == (0, 1) else HORA[k][n]), j
        visto = j.bit("lifeEventBits", VISTO + 8 * k + n)
        assert visto == (0 if n == 3 and respuesta else 1), f"visto {visto}"
        quiere = n == 4 and respuesta == (1 if k == 3 else 0) or n < 3 or n == 3 and not respuesta
        assert (j.u8("npcAffection", 6 + k) > antes) == quiere, "la amistad"
        x, z = p.jugador(j)
        for _ in range(40):
            j.fotograma(0, 0, 70)
        assert p.jugador(j) != (x, z), "no te puedes mover"
        p.ve(j, LUGAR[k][n], HORA[k][n])
        p.sigue(j, p.libre, "volver a entrar el mismo día", 1500)
        frases = [d[4] for d in j.dichos[dichos:]]
        if "--guion" in sys.argv:
            print("\n".join([f"## {p.RIVALES[k]} {n} {NOMBRES[n]}, respuesta {respuesta}", *frases]), flush=True)
        return len(frases)
    return juega


def enfermo(k, chica=0):
    """Con más amistad que ellas viene él; si una te aprecia más, viene ella."""
    def juega():
        j = prepara(k, 0, 125)
        j.p8("npcAffection", chica, 0)
        foto = con_fotos(j, f"{p.RIVALES[k]}_enfermo")
        j.p8("gPlayer", 100, FATIGA)
        n = len(j.dichos)
        p.acuesta(j)
        p.sigue(j, lambda j: j.escena in (3, 0), "la visita", 6000)
        p.sigue(j, p.libre, "el día siguiente", 20000, siempre=foto, cada=30 if FOTOS else 12)
        dice = " ".join(d[4] for d in j.dichos[n:])
        assert (DICE_ENFERMO[k] in dice) == (chica == 0), dice
        return dice[:60]
    return juega


def no_vas(k, n):
    """Se marcha a su hora sin que cuente, y al día siguiente viene otra vez."""
    def juega():
        j = prepara(k, n, AMISTAD[n], DIA[k][n])
        escena = 540 + 10 * k + n
        p.ve(j, LUGAR[k][n], HORA[k][n])
        p.sigue(j, esperando, "que espere", 3000)
        hasta = HASTA[k][n]
        j.p8("gHour", hasta)
        j.p8("gMinutes", 50)
        p.sigue(j, lambda j: j.u8("gHour") > hasta or j.escena != escena, "la hora", 6000)
        assert j.escena == escena and j.u8("gHour") == hasta + 1, "se ha ido antes de tiempo"
        p.sigue(j, p.libre, "que se vaya", 1500)
        assert not j.bit("lifeEventBits", VISTO + 8 * k + n), "cuenta como visto"
        assert j.u8("npcAffection", 6 + k) == AMISTAD[n]
        p.ve(j, LUGAR[k][n], HORA[k][n])
        p.sigue(j, p.libre, "volver el mismo día", 1500)
        j.llama("resetDailyBits")
        p.ve(j, LUGAR[k][n], HORA[k][n])
        p.sigue(j, lambda j: j.escena == escena, "que vuelva otro día", 300)
        return "se va y vuelve"
    return juega


def entras_en_casa():
    """Si dejas la granja mientras espera, no se queda nada a medias."""
    j = prepara(0, 0, 100, 1)
    p.ve(j, FARM, 13)
    p.sigue(j, esperando, "que espere", 3000)
    p.ve(j, CASA, 13)
    p.sigue(j, p.libre, "entrar", 1500)
    p.ve(j, FARM, 13)
    p.sigue(j, p.libre, "salir", 1500)
    assert not j.bit("lifeEventBits", VISTO)
    return "ya no está"


def con_algo_en_las_manos():
    """No te da nada hasta que lo sueltes, como en las visitas del juego."""
    j = prepara(0, 0, 100, 1)
    p.ve(j, FARM, 13)
    p.sigue(j, esperando, "que espere", 3000)
    j.p8("gItemBeingHeld", 5)
    n = len(j.dichos)
    toca_a(j, 0, 1)
    j.avanza(20)
    assert len(j.dichos) == n and esperando(j), "te habla"
    j.p8("gItemBeingHeld", 255)
    j.pon("entities", struct.pack(">3f", ESPERA[0], j.f32("entities", 0x2C), ESPERA[1] + 60), 0x28)
    le_hablas(j, 0, None)
    p.sigue(j, p.libre, "que acabe", 5000)
    assert j.bit("lifeEventBits", VISTO)
    return "espera"


CASA = 58
HASTA = [[16, 0, 0, 19, 11], [16, 0, 0, 19, 0], [16, 0, 0, 19, 0], [16, 0, 0, 19, 16], [16, 0, 0, 19, 16]]
DICE_ENFERMO = ["S—sorry", "they rest", "ginger", "hunters", "Are you OK"]
NO_SALE = {
    "Gray, un jueves": lambda: (prepara(1, 4, 200, 4), RANCHO, 14),
    "Gray, saliendo de la tienda": lambda: (prepara(1, 4, 200, 2), 43, 14),
    "Jeff, llegando por la calle": lambda: (prepara(2, 4, 200, 3), 50, 10),
    "Cliff, un miércoles": lambda: (prepara(3, 4, 200, 3), M1, 10),
    "Kai, en invierno": lambda: (invierno(prepara(4, 4, 200, 4)), VINES, 13),
    "Gray, en la granja": lambda: (prepara(1, 4, 200, 2), FARM, 10),
    "poca amistad": lambda: (prepara(0, 0, 79, 1), FARM, 13),
    "sin el anterior": lambda: (prepara(0, 0, 200, 0), LIBRARY, 13),
    "a deshora": lambda: (prepara(0, 0, 100, 1), FARM, 10),
    "apagado": lambda: (apagado(prepara(0, 0, 100, 1)), FARM, 13),
    "ya visto hoy otro": lambda: (otro_hoy(prepara(0, 0, 100, 1)), FARM, 13),
    "con lluvia": lambda: (lluvia(prepara(0, 0, 100, 1)), FARM, 13),
    "casado": lambda: (con_bit(prepara(0, 0, 100, 1), MARRIED), FARM, 13),
    "prometido": lambda: (con_bit(prepara(0, 0, 100, 1), ENGAGED), FARM, 13),
    "él con su chica": lambda: (con_bit(prepara(0, 0, 100, 1), CASADA), FARM, 13),
    "Cliff se ha ido": lambda: (con_bit(prepara(3, 0, 100, 1), CLIFF_GONE), FARM, 13),
}

def apagado(j):
    j.L.opcion(b"corazon", 1)
    return j


def invierno(j):
    j.p8("gSeason", 4)
    return j


def lluvia(j):
    j.p8("gWeather", 2)
    return j


def otro_hoy(j):
    """Con Harris ya ha salido; Kai también podría, pero es uno al día."""
    p.ve(j, FARM, 13)
    le_hablas(j, 0, None)
    p.sigue(j, p.libre, "que acabe", 5000)
    j.p8("npcAffection", 100, 10)
    return j


def con_bit(j, b):
    j.llama("setLifeEventBit", b)
    return j


def no_sale(que):
    def juega():
        j, sitio, hora = NO_SALE[que]()
        p.ve(j, sitio, hora)
        p.sigue(j, lambda j: p.libre(j) or (j.escena or 0) >= 540, "entrar", 1500)
        assert j.escena is None, j.escena
        return "nada"
    return juega


def al_cargar_otra_vez():
    """El límite de uno al día se olvida al volver a cargar la partida."""
    j = otro_hoy(prepara(0, 0, 100, 1))
    j.llama("resetDailyBits")  # lo hace el juego al cargar y cada mañana
    p.ve(j, FARM, 13)
    p.sigue(j, lambda j: j.escena == 580, "el de Kai", 300)
    return "sale"


CASOS = {f"{NOMBRES[n]}{r or ''}_{p.RIVALES[k]}": suceso(k, n, r) for n in range(5) for k in range(5) for r in ((0, 1) if n in (2, 3, 4) else (0,))}
CASOS.update({f"enfermo_{p.RIVALES[k]}": enfermo(k) for k in range(5)})
CASOS.update({f"no vas_{NOMBRES[n]}_{p.RIVALES[k]}": no_vas(k, n) for n in (0, 3, 4) for k in range(5) if HASTA[k][n]})
CASOS["entras en casa"] = entras_en_casa
CASOS["con algo en las manos"] = con_algo_en_las_manos
CASOS["enfermo_ella"] = enfermo(0, 135)
CASOS["al cargar otra vez"] = al_cargar_otra_vez
CASOS.update({f"no: {q}": no_sale(q) for q in NO_SALE})


def prueba(caso):
    try:
        return f"{caso}: bien ({CASOS[caso]()})", 0
    except (p.Fallo, AssertionError) as e:
        return f"{caso}: MAL: {e}", 1


def main():
    global DECOMP, PARTIDA
    DECOMP, PARTIDA = sys.argv[1:3]
    resto = [a for i, a in enumerate(sys.argv[3:], 3) if not a.startswith("--") and sys.argv[i - 1] != "--fotos"]
    casos = [c for c in CASOS if not resto or any(r in c for r in resto)]
    p.base = Juego(DECOMP, [p.GRANJERA, p.ELF] if p.CON_ELLA else p.ELF, open(PARTIDA, "rb").read(), pinta=bool(FOTOS))
    mal = 0
    with multiprocessing.get_context("fork").Pool(min(int(os.environ.get("PROCESOS", 6)), len(casos)), maxtasksperchild=1) as v:
        for texto, m in v.imap_unordered(prueba, casos, chunksize=1):
            mal += m
            print(texto, flush=True)
    print(f"{len(casos)} casos {'con la granjera' if p.CON_ELLA else 'sin la granjera'}, mal: {mal}")
    sys.exit(mal != 0)


if __name__ == "__main__":
    main()
