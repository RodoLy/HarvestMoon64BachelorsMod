"""Cómo se ve la cama el día en que nace el bebé, comparado con el juego original.

Pinta el parto y la noche: sin mods, con cada una de las cinco esposas; con los
mods, casado con un rival, jugando con Claire y con el chico (opción «Pregnancy»).
Comprueba que:
  - el bebé está en el sitio y en la postura del original;
  - la cara de quien da a luz cae donde la de ellas, medida desde la del bebé;
  - se le ve la cara: que no la tapa la cobija;
  - Claire lleva la imagen sin el brazo detrás de la cabeza.
Las fotos quedan en la carpeta, para mirarlas: que algo quede bonito no lo dice una
prueba.

Uso (desde la raíz del repositorio; unos 20 s):
  python3 -B herramientas/prueba_cama.py <decomp> <partida> <carpeta>
Con MOD_ELF=<otro.elf> prueba otra versión del mod.
"""
import ctypes
import multiprocessing
import re
import struct
import sys
import tempfile

import hijos_diario
import prueba_juego as p
from ejecutor import CARGA, NOMBRE, Juego, compila

ESPOSAS = ["maria", "popuri", "elli", "ann", "karen"]
NACE = [4, 11, 18, 25, 32]
CASOS = [("", e, None) for e in ESPOSAS] + [("mods", "kai", 1), ("mods", "gray", 2)]
CERCA = 2.5  # píxeles del juego; entre las cinco esposas hay hasta 2,4

DECOMP, PARTIDA, CARPETA = sys.argv[1:4]
MODS = [p.GRANJERA, p.ELF]


def con_esposa(j, esposa):
    k = ESPOSAS.index(esposa)
    with tempfile.TemporaryDirectory() as t:
        hijos_diario.main(PARTIDA, f"{t}/p.bin", "4", "kai", callado=True)
        d = bytearray(open(f"{t}/p.bin", "rb").read())
    s = d[0x3000:0x4000]
    s[0x480:0x480 + 48] = bytes([60] * 48)  # los rivales, sin ganas de casarse esa mañana
    s[0xE6], s[0x480 + k] = k, 255
    s[0xFFE:] = struct.pack(">H", hijos_diario.suma(s))
    d[0x3000:0x4000] = s
    j.sram[:] = bytes(d[:len(j.sram)])
    j.abre_diario(4)
    p.cura(j)
    p.sigue(j, p.libre, "el primer día en casa")
    p.acuesta(j)
    p.sigue(j, lambda j: j.escena == NACE[k] and j.pantalla == p.JUEGO, "la mañana del parto", 3000, cada=10**9)
    j.p8("gHour", 15)
    j.llama("setSpawnPoint", p.CASA)
    j.llama("setMainLoopCallbackFunctionIndex", CARGA)
    n = len(j.dichos)
    p.sigue(j, lambda j: 176 in p.numeros(j, n) and p.tranquilo(j) and not j.llama("checkEntityPaused", 0), "nacido", 9000)
    j.pon("entities", struct.pack(">3f", -128, 0, -144), 0x28)  # el jugador, donde la escena de la noche
    j.avanza(90)


def con_rival(j, rival, quien):
    p.CON_ELLA, p.base = True, j
    p.empieza(DECOMP, PARTIDA, rival, quien)
    j.L.opcion(b"hijos", 1)
    p.acuesta(j)
    p.sigue(j, lambda j: j.escena == 11 and j.pantalla == p.JUEGO, "el parto")
    j.avanza(90)
    j.foto(f"{CARPETA}/{rival}_manana.png")
    n = len(j.dichos)
    p.sigue(j, lambda j: 177 in p.numeros(j, n), "nacido", 9000)
    j.avanza(60)
    ve = mira(j, 0, f"{rival}_nacido")
    p.sigue(j, lambda j: j.pantalla == NOMBRE, "el nombre", 9000)
    p.bautiza(j)
    p.sigue(j, lambda j: j.escena == 12 and 312 in p.numeros(j, n), "la noche", 6000, cada=10**9)
    j.avanza(60)
    assert mira(j, 0, f"{rival}_noche") == ve, "de noche no se ve igual que al nacer"
    return ve


def cara(foto, duenno, j, e):
    """Centro y tamaño de la mancha de piel más grande de ese personaje, en píxeles del juego."""
    suyas = [j.u32("entities", 0x6C * e + 4 * b) & 0x1FFFFFFF for b in (0, 1)]
    piel = set()
    for y in range(0, 960, 2):
        for x in range(0, 1280, 2):
            if any(s <= duenno[1280 * y + x] < s + 0x1000 for s in suyas):
                r, g, b = foto[y][3 * x:3 * x + 3]
                if r > 150 and r - b > 45 and 15 < r - g < 90 and g - b > 12:
                    piel.add((x, y))
    mejor = []
    while piel:
        mancha = [piel.pop()]
        for x, y in mancha:
            for q in ((x + 2, y), (x - 2, y), (x, y + 2), (x, y - 2)):
                if q in piel:
                    piel.remove(q)
                    mancha.append(q)
        mejor = max(mejor, mancha, key=len)
    n = len(mejor)
    assert n, f"no se le ve la cara a {e}"
    return sum(x for x, _ in mejor) / n / 4, sum(y for _, y in mejor) / n / 4, n // 4


def mira(j, quien, nombre):
    """Lo que se compara: el bebé, y la cara de quien da a luz contando desde la suya."""
    foto = j.foto(f"{CARPETA}/{nombre}.png")
    j.L.duennos.restype = ctypes.POINTER(ctypes.c_uint32)
    duenno = j.L.duennos()[:1280 * 960]
    (x, y, n), (bx, by, _) = cara(foto, duenno, j, quien), cara(foto, duenno, j, 25)
    return p.esta(j, 25), (round(x - bx, 1), round(y - by, 1)), n


def imagen_puesta(j):
    """Si lo que se dibuja de Claire es la imagen de claire_acostada.h."""
    t = open("mod/src/claire_acostada.h", encoding="utf-8").read()
    desde = int(re.search(r"ACOSTADA_DESDE (\d+)", t)[1])
    datos = bytes(map(int, re.findall(r"\d+", t[t.index("{") + 1:])))
    # El dibujo del jugador (globalSprites, de 0xCC bytes) en el búfer que se está pintando.
    dibujo = j.u32("globalSprites", 0xCC * j.u16("entities", 0x52) + 0x14 + 4 * j.u32("gGraphicsBufferIndex"))
    return j.lee(dibujo + 8 + desde, len(datos)) == datos


def uno(caso):
    mods, quien, juega = caso
    try:
        j = JUEGO
        if mods:
            ve = con_rival(j, quien, juega)
            assert imagen_puesta(j) == (juega == 1), "la imagen de la cama no es la suya"
        else:
            con_esposa(j, quien)
            ve = mira(j, 22, quien)
        return caso, ve
    except Exception as x:  # que se vean todos los que fallan
        return caso, f"{type(x).__name__}: {x}"


def juego(mods, cola):
    global JUEGO
    casos = [c for c in CASOS if bool(c[0]) == mods]
    try:
        JUEGO = Juego(DECOMP, MODS if mods else None, open(PARTIDA, "rb").read(), pinta=True)
    except Exception as x:  # si no arranca, que no espere nadie
        for c in casos:
            cola.put((c, f"no arranca: {type(x).__name__}: {x}"))
        return
    with multiprocessing.get_context("fork").Pool(3, maxtasksperchild=1) as v:
        for r in v.imap_unordered(uno, casos, chunksize=1):
            cola.put(r)


if __name__ == "__main__":
    compila()
    fork = multiprocessing.get_context("fork")
    cola = fork.Queue()
    dos = [fork.Process(target=juego, args=(m, cola)) for m in (False, True)]
    for d in dos:
        d.start()
    ve = dict((c[1], v) for c, v in (cola.get(timeout=150) for _ in CASOS))
    for d in dos:
        d.join()
    for q, v in ve.items():
        print(f"{q:7} {v}")
    mal = [q for q, v in ve.items() if isinstance(v, str)]
    if not mal:
        cx, cy = (sum(ve[e][1][i] for e in ESPOSAS) / 5 for i in (0, 1))
        mal = [q for _, q, juega in CASOS if juega and (
            ve[q][0] != ve["maria"][0] or max(abs(ve[q][1][0] - cx), abs(ve[q][1][1] - cy)) > CERCA
            or ve[q][2] < 0.75 * min(ve[e][2] for e in ESPOSAS))]
        mal += [e for e in ESPOSAS if ve[e][0] != ve["maria"][0]]
        print(f"las esposas, de media: {cx:.1f}, {cy:.1f} desde el bebé")
    print(f"{len(CASOS)} casos, {len(mal)} mal {mal or ''}")
    sys.exit(bool(mal))
