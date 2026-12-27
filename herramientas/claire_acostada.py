"""Claire acostada con su bebé, sin el brazo detrás de la cabeza.

En la cama se la dibuja dormida (PLAYER_ANIMATION_NAPPING_2, dibujo 90), que con
el mod de la granjera es su imagen de echar la siesta: la cara es la que hace
falta, sana y con los ojos cerrados como las esposas, pero tiene una mano detrás
de la cabeza. Su otra imagen acostada (dibujo 815) lleva los brazos a los lados,
aunque con cara de enferma. Las dos cabezas encajan píxel a píxel con 815 corrido
(1, 6): hasta la barbilla se deja la primera y de ahí para abajo va la segunda.
Las dos son del mod de la granjera; aquí no se dibuja nada.

A la segunda se le ve algo de piel entre el pelo, detrás del mechón: esos pocos
píxeles llevan los de pelo de justo debajo, siguiendo el mechón.

Escribe las filas que cambian, con los colores de la paleta del dibujo 90, y una
huella de las que había: pretendientes.c solo las pone si son esas mismas.

Uso (desde la raíz del repositorio):
  python3 -B herramientas/claire_acostada.py <granjera_data.h> <salida.h> [<vista.png>]
"""
import re
import struct
import sys
import zlib

SIESTA, TUMBADA = 90, 815
CORRIDO = (1, 6)   # de la siesta a la tumbada
BARBILLA = 31      # primera fila que ya no es de la siesta
# Piel entre el pelo, en la tumbada, y la fila de pelo de debajo de la que se rellena.
PIEL = {38: (33, 33), 39: (33, 33), 40: (32, 33), 41: (30, 33), 42: (29, 32)}
PELO = 43

t = open(sys.argv[1], encoding="utf-8").read()


def tabla(nombre, letra=None):
    m = re.search(rf"\b{nombre}\[\w+\][^{{]*\{{(.*?)\}};", t, re.S)
    n = [int(x, 0) for x in re.findall(r"-?0x[0-9A-Fa-f]+|-?\d+", m[1])]
    return bytes(x & 255 for x in n) if letra else n


mapa, sitio, tam, cual = (tabla(f"granjera_{n}") for n in ("map", "tex_offset", "tex_size", "tex_palette"))
texeles, paletas = tabla("granjera_tex", 1), tabla("granjera_palettes", 1)


def dibujo(n):
    """ancho, alto, índices y paleta (r, g, b o None si es transparente)"""
    e = mapa[n]
    d = texeles[sitio[e]:sitio[e] + tam[e]]
    w, h = struct.unpack_from("<hh", d, 4)
    p = struct.unpack(">256H", paletas[cual[e] * 516:][4:516])
    return w, h, [list(d[8 + y * w:8 + y * w + w]) for y in range(h)], [
        tuple((v >> k & 31) << 3 | (v >> k & 31) >> 2 for k in (11, 6, 1)) if v & 1 else None for v in p]


def es_pelo(c):
    return c is not None and c[1] >= c[0] - 9 and c[1] - c[2] > 30


w, h, arriba, pa = dibujo(SIESTA)
w2, h2, abajo, pb = dibujo(TUMBADA)
dx, dy = CORRIDO
fila = abajo[PELO]
for y, (x0, x1) in PIEL.items():
    baja = PELO - y
    for x in range(x0, x1 + 1):
        assert not es_pelo(pb[abajo[y][x]]), (x, y)
        de = x - round(baja * 0.9)
        while not es_pelo(pb[fila[de]]) or pb[fila[de]][0] > 160:  # el pelo en sombra, no el mechón claro
            de -= 1
        abajo[y][x] = fila[de]

nada = pa.index(None)


def huella(datos):  # la misma que hace pretendientes.c
    r = 0
    for x in datos:
        r = (r * 31 + x) & 0xFFFFFFFF
    return r


def cercano(c):
    if c is None:
        return nada
    return min((i for i in range(256) if pa[i]), key=lambda i: sum((a - b) ** 2 for a, b in zip(pa[i], c)))


antes = [f[:] for f in arriba]
peor = 0
for y in range(BARBILLA, h):
    for x in range(w):
        c = pb[abajo[y + dy][x + dx]] if y + dy < h2 and x + dx < w2 else None
        arriba[y][x] = cercano(c)
        if c:
            peor = max(peor, max(abs(a - b) for a, b in zip(c, pa[arriba[y][x]])))
ultima = max(y for y in range(h) if any(pa[i] for i in antes[y] + arriba[y]))
viejas = [i for f in antes[BARBILLA:ultima + 1] for i in f]
nuevas = [i for f in arriba[BARBILLA:ultima + 1] for i in f]

with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as f:
    f.write("/* Generado por herramientas/claire_acostada.py desde las imágenes del mod de la granjera. No editar. */\n")
    f.write(f"#define ACOSTADA_ANCHO {w}\n#define ACOSTADA_ALTO {h}\n#define ACOSTADA_DESDE {BARBILLA * w}\n")
    f.write(f"#define ACOSTADA_HUELLA {huella(viejas):#x}\n")
    f.write(f"static const u8 acostada[{len(nuevas)}] = {{\n")
    for k in range(0, len(nuevas), 28):
        f.write("    " + ", ".join(map(str, nuevas[k:k + 28])) + ",\n")
    f.write("};\n")
print(f"filas {BARBILLA} a {ultima}: {len(nuevas)} bytes; el color que más cambia, {peor} de 255")

if len(sys.argv) > 3:
    K, G = 12, 2
    tres = [(antes, pa), ([[abajo[y + dy][x + dx] if y + dy < h2 and x + dx < w2 else None for x in range(w)]
                           for y in range(h)], pb), (arriba, pa)]
    filas = []
    for y in range(12, h):
        r = b""
        for ind, p in tres:
            for x in range(w):
                c = p[ind[y][x]] if ind[y][x] is not None else None
                r += bytes(c or (150, 120, 90)) * K
            r += b"\xff\0\0" * G
        filas += [b"\0" + r] * K
    trozo = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    open(sys.argv[3], "wb").write(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(
        ">IIBBBBB", (w * K + G) * 3, len(filas), 8, 2, 0, 0, 0)) + trozo(b"IDAT", zlib.compress(b"".join(filas), 6)) + trozo(b"IEND", b""))
