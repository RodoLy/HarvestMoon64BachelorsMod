"""Juega enteros los sucesos de corazón en el emulador propio (ejecutor.py), con los
dos mods puestos: cada escena, cada respuesta, la visita al enfermo y cuándo no salen.

Uso (desde la raíz del repositorio):
  python3 -B herramientas/prueba_corazon.py <decomp> <partida> [caso...] [--solo] [--chico] [--fotos <carpeta>]
Con --fotos deja una de cada frase, en el momento en que ya se lee entera.
"""
import multiprocessing
import os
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
LUGAR = [[FARM, LIBRARY, ROAD, 1, FARM], [1, FARM, BARN, FARM, FARM], [FARM, BAKERY, M1, FARM, 1], [FARM, M2, BEACH, FARM, FARM], [FARM, VINES, CELLAR, FARM, FARM]]
HORA = [[13, 13, 13, 18, 8], [13, 8, 9, 18, 10], [13, 10, 10, 17, 10], [13, 10, 10, 18, 8], [13, 10, 10, 19, 13]]
DIA = [[1, 0, 2, 0, 3], [0, 1, 1, 1, 2], [2, 3, 1, 6, 3], [2, 4, 2, 5, 1], [1, 2, 3, 4, 4]]  # domingo 0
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


def suceso(k, n, respuesta=0):
    def juega():
        j = prepara(k, n, AMISTAD[n], DIA[k][n])
        foto = con_fotos(j, f"{p.RIVALES[k]}_{NOMBRES[n]}{respuesta or ''}")
        antes, dia, dichos = j.u8("npcAffection", 6 + k), j.u8("gDayOfMonth"), len(j.dichos)
        p.ve(j, LUGAR[k][n], HORA[k][n])
        p.sigue(j, lambda j: j.escena == 540 + 10 * k + n, "que empiece", 300)
        cada = 30 if FOTOS else 12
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
        assert (j.u8("npcAffection", 6 + k) > antes) == bool(visto), "la amistad"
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


DICE_ENFERMO = ["S—sorry", "they rest", "ginger", "hunters", "Are you OK"]
NO_SALE = {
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


def lluvia(j):
    j.p8("gWeather", 2)
    return j


def otro_hoy(j):
    """Con Harris ya ha salido; Kai también podría, pero es uno al día."""
    p.ve(j, FARM, 13)
    p.sigue(j, lambda j: j.escena == 540, "el de Harris", 300)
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


CASOS = {f"{NOMBRES[n]}{r or ''}_{p.RIVALES[k]}": suceso(k, n, r) for n in range(5) for k in range(5) for r in ((0, 1) if n in (2, 3) else (0,))}
CASOS.update({f"enfermo_{p.RIVALES[k]}": enfermo(k) for k in range(5)})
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
