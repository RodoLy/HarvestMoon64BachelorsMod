"""Ejecuta las escenas de la llegada del bebé (banco_hijos.h, tal como lo pone
el mod detrás del banco de la casa) y la fiebre del bebé con cada marido, a
todas las horas, siguiendo las reglas de src/system/cutscene.c.

Comprueba qué se dice y en qué orden, quién sale y dónde, qué amistades suben,
que el jugador no desaparece al acabar, que la casa no se descarga antes de salir
y que siempre se llega al final. La partida entera, con la pantalla del nombre y
la noche, la juega prueba_juego.py.

Uso: python prueba_hijos.py <decomp>
"""
import re, struct, sys
from multiprocessing import Pool
from motor_escenas import carga, ejecuta, u16, u32
R, SYM = carga(sys.argv[1])
AM, CASA = SYM["npcAffection"], (0x109920, 0x10EA80)
H = open("mod/src/banco_hijos.h", encoding="utf8").read()
SITIO = int(re.search(r"_SITIO (0x\w+)", H)[1], 16)
DATOS = bytes(int(x, 16) for x in re.search(r"= \{\n(.*?)\n\};", H, re.S)[1].replace(",", " ").split())
ENTRADAS = [(int(a, 16), int(b, 16)) for a, b in re.findall(r"\{ (0x\w+), (0x\w+) \}", H.split("_entradas")[1])]
PARTERA = 22
PARTO = [168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178]


def banco(ella):
    """Lo mismo que preparar_hijos() en pretendientes.c."""
    d = bytearray(R[CASA[0]:CASA[1]]) + DATOS
    assert SITIO == CASA[1] - CASA[0] and len(ENTRADAS) == 5
    for i in (0, 1):
        (a, va), (b, vb) = ENTRADAS[i], ENTRADAS[2 + i]
        d[b:b+2] = struct.pack(">H", vb if ella else a + va - b)
    # El quinto dice dónde está el SET_COORDINATES de la cama, que el mod cambia si juega el chico.
    cama = sum(ENTRADAS[4]) & 0xFFFF
    assert struct.unpack(">H3h", d[cama:cama + 8]) == (2, -191, 15, -173), d[cama:cama + 8].hex()
    return d


def corre(ella, escena, m, hora, estacion=1, habla=lambda c, e, mem: False):
    mem = {SYM["gWife"]: m, SYM["gCutsceneIndex"]: escena, SYM["gHour"]: hora, SYM["gSeason"]: estacion}
    h = ejecuta(banco(ella), 0, mem, 0, habla)
    return h, mem


def raros(h):
    return [x for x in h if x[0].startswith("AVISO") or x[0] in ("ERROR", "BUCLE")]


def textos(h):
    return [x[3] if x[2] == 64 else (x[2], x[3]) for x in h if x[0] == "texto"]


def mira(ella, escena, m, hora, h, mem, quiere):
    """Lo que tiene que cumplir cualquier escena acabada."""
    mal = [f"raro {raros(h)}"] if raros(h) else []
    if h[-1][0] != "FIN": return mal + [f"no acaba: {h[-3:]}"]
    if textos(h) != quiere: mal.append(f"textos {textos(h)}")
    suyos = [x for x in h if x[0] == "pone" and x[1] == 22]
    if {x[2] for x in suyos} != {m + 1}: mal.append(f"sale otro: {suyos}")
    if not any(x[0] == "pone" and x[1] == 0 for x in h) : mal.append("falta quien juega")
    sube = {x[1]: x[2] for x in h if x[0] == "sube"}
    espera = {} if escena == 12 else {SYM["gHappiness"]: 30, AM + m: 8, **({AM + PARTERA: 5} if ella else {})}
    if sube != espera: mal.append(f"sube {sube}")
    if escena == 11 and mem[SYM["gHour"]] < 6: mal.append("se saltaría la pantalla del nombre")
    # Con ella, de la mañana se pasa a las 15; de 0 a 6, a las 23 para los dos.
    if escena == 11 and mem[SYM["gHour"]] != (23 if hora < 6 else max(hora, 15)): mal.append(f"hora {mem[SYM['gHour']]}")
    if ("quita", 16) in h: mal.append("descarga la casa: se quedaría colgado al salir")
    if escena == 11 and ("quita", 4 if ella else 5) in h: mal.append("quita a quien juega")
    banderas = h[-1][1]
    if escena == 11 and banderas & (1 << 10 | 1 << 15 | 1 << 31) != (1 << 10 | 1 << 15): mal.append(f"banderas {banderas:#x}")
    if escena == 12 and not banderas >> 31 & 1: mal.append("sin bit 31")
    return mal


def caso(a):
    ella, m, hora = a; mal = []; n = 0
    de_dia = 6 <= hora <= 14
    if ella or not de_dia:  # con el chico, de día la escena no sale
        h, mem = corre(ella, 11, m, hora); n += 1
        dicen = [251, 164] * de_dia + PARTO if ella else [567, 177, 164, 254, (SYMB, 251), 178]
        mal += [f"{'ella' if ella else 'él'} {m} {hora} h: {x}" for x in mira(ella, 11, m, hora, h, mem, dicen)]
    for estacion in range(1, 5):
        h, mem = corre(ella, 12, m, 23, estacion); n += 1
        mal += [f"noche {'ella' if ella else 'él'} {m} estación {estacion}: {x}" for x in mira(ella, 12, m, 23, h, mem, [312])]
    return n, mal


def fiebre(a):
    """La 23 de Elli con los cambios de festivales.h: la misma historia, con él."""
    m, respuesta, edad = a
    cab = open("mod/src/festivales.h", encoding="utf8").read()
    d = bytearray(R[CASA[0]:CASA[1]]); base = bytearray(d)
    for o, t, v in re.findall(r"\{ 0x([0-9A-F]+), (\w+), (\d+) \}", re.search(r"cambios_casa\[\d+\] = (.*);", cab)[1]):
        o = int(o, 16)
        if t == "DIBUJO": assert u16(d, o) == 3; d[o:o+2] = struct.pack(">H", m + 1)
        elif t == "AMISTAD": assert u32(d, o) == AM + 2; d[o:o+4] = struct.pack(">I", AM + m)
        else: assert 0, t
    mem = lambda: {SYM["gWife"]: m, SYM["gCutsceneIndex"]: 23, SYM["gHour"]: 6, SYM["gBabyAge"]: edad}
    h, b = (ejecuta(x, 0, mem(), respuesta, lambda c, e, mm: False) for x in (d, base))
    b = [("pone", x[1], m + 1, *x[3:]) if x[0] == "pone" and x[2] == 3 else ("sube", AM + m, x[2]) if x[0] == "sube" and x[1] == AM + 2 else x for x in b]
    mal = []
    # Si os apañáis solos, el original también lanza el ejecutor 5 estando en marcha.
    if h[-1][0] != "FIN" or raros(h) != raros(b): mal.append(f"fiebre {m} {respuesta}: {raros(h)} {h[-2:]}")
    if h != b: mal.append(f"fiebre {m} {respuesta}: no sale igual que con Elli")
    if textos(h) != [31] + [[209, 354, 211], [212, 354, 213], [353]][respuesta] and textos(h)[1:] != [[209, 354, 211], [212, 354, 213], [353]][respuesta]: mal.append(f"fiebre {m} {respuesta}: textos {textos(h)}")
    return 1, mal


SYMB = int(re.search(r"#define MOUNTAIN_CUTSCENES_TEXT_INDEX (\d+)", open(sys.argv[1] + "/src/assetIndices/texts.h", encoding="utf8").read())[1])
if __name__ == "__main__":
    if "-v" in sys.argv:
        for ella, escena in ((1, 11), (1, 12), (0, 11), (0, 12)):
            print("--", "ella" if ella else "él", escena); [print("  ", x) for x in corre(ella, escena, 6, 20)[0]]
    with Pool() as p:
        r = p.map(caso, [(e, m, h) for e in (1, 0) for m in [*range(6, 11)] + [*range(5)] * (not e) for h in range(24)], chunksize=4)
        r += p.map(fiebre, [(m, q, edad) for m in range(6, 11) for q in range(3) for edad in (30, 119)])
    for _, mal in r:
        for x in mal: print("MAL", x)
    print(sum(x[0] for x in r), "casos;", sum(len(x[1]) for x in r), "mal")
