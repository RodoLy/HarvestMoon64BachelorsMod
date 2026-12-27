"""Monta el dibujo de dormir de cada rival con sus propios dibujos del juego.

Ninguno de los cinco tiene uno. Se hace como el del jugador dormido: la cabeza
inclinada, los ojos cerrados y solo el pecho, porque lo demás va bajo la manta.
  - Kai: su dibujo recostado con los ojos cerrados (40), sin las piernas;
  - Gray, Jeff y Cliff: un dibujo suyo de pie con los ojos cerrados de su
    dibujo tocando la ocarina, inclinado;
  - Harris: su dibujo de pie (la visera ya le tapa los ojos), inclinado.
No se pinta nada a mano: todos los colores salen de la paleta del personaje.

Uso: python dormir_rivales.py <decomp> <baserom.us.z64> <salida.png> [<salida.h>]
"""
import math, struct, sys, zlib
from pathlib import Path

DEC, ROM = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(DEC / "tools"))
import types
sys.modules.setdefault("numpy", types.ModuleType("numpy"))
from libhm64.common import rom
from libhm64.sprites import addresses

# base: dibujo de pie; ojos: (dibujo, x0, y0, x1, y1) que se copia encima;
# cuello: primera fila por debajo de la cabeza; de ahí para abajo solo queda lo
# que cae en el círculo «pecho» (x, y, radio), que es lo que asoma de la manta.
# giro: grados a la derecha.
RIVALES = {
    "harris": dict(base=37, ojos=None, cuello=28, pecho=(14, 29, 8), giro=50),
    "gray": dict(base=47, ojos=(40, 10, 19, 15, 23), cuello=26, pecho=(15, 27, 8), giro=50),
    "jeff": dict(base=16, ojos=(38, 10, 15, 16, 21), cuello=25, pecho=(15, 26, 8), giro=50),
    "cliff": dict(base=15, ojos=(43, 9, 12, 17, 19), cuello=25, pecho=(17, 26, 8), giro=50),
    "kai": dict(base=40, ojos=None, cuello=None, pecho=(24, 21, 7), giro=0),
}
# Kai ya está inclinado: debajo de la cabeza es a la izquierda de esta línea.
def bajo_cabeza(r, c, x, y):
    return y >= c["cuello"] if c["cuello"] else y > 14 and (x < 17 or y > 20 + (x - 20) * 0.45)
ANCHO, ALTO = 40, 40
S = 8  # aumento para girar


def datos(r):
    info = addresses.get_sprite_by_label(r)
    A = addresses.get_asset_offsets(info.addr_index)
    off = addresses.get_spritesheet_offsets(info)
    pb = info.addr_base + A[1]
    ps = [rom.read_u32_be(pb + 4 * i) for i in range(rom.read_u32_be(pb) // 4)]
    s2p = rom.read_bytes(info.addr_base + A[3], info.addr_base + A[4])[4:]
    def paleta(n):
        fin = ps[n + 1] if n + 1 < len(ps) else A[2] - A[1]
        b = rom.read_bytes(pb + ps[n] + 4, pb + fin)
        o = []
        for j in range(0, len(b) - 1, 2):
            v = b[j] << 8 | b[j + 1]
            c = [(v >> s & 31) for s in (11, 6, 1)]
            o.append(tuple(k << 3 | k >> 2 for k in c) if v & 1 else None)
        return o[:256]
    def dibujo(i):
        a = info.addr_base + off[i]
        w, h = rom.read_s16_le(a + 4), rom.read_s16_le(a + 6)
        assert rom.read_u8(a + 3) != 0x10
        d = rom.read_bytes(a + 8, a + 8 + w * h)
        p = paleta(s2p[i])
        return w, h, [[p[d[y * w + x]] for x in range(w)] for y in range(h)], s2p[i]
    return paleta, dibujo


def doble(g):
    """Aumento x2 que respeta los bordes (Scale2x)."""
    h, w = len(g), len(g[0]); o = [[None] * (2 * w) for _ in range(2 * h)]
    for y in range(h):
        for x in range(w):
            e = g[y][x]; b = g[y - 1][x] if y else e; n = g[y + 1][x] if y < h - 1 else e
            d = g[y][x - 1] if x else e; f = g[y][x + 1] if x < w - 1 else e
            v = [e] * 4
            if b != n and d != f:
                v = [d if d == b else e, f if b == f else e, d if d == n else e, f if n == f else e]
            o[2*y][2*x], o[2*y][2*x+1], o[2*y+1][2*x], o[2*y+1][2*x+1] = v
    return o


def monta(r):
    c = RIVALES[r]; paleta, dibujo = datos(r)
    w, h, g, np = dibujo(c["base"]); pal = paleta(np)
    if c["ojos"]:
        i, x0, y0, x1, y1 = c["ojos"]; _, _, q, _ = dibujo(i)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if g[y][x] and q[y][x]: g[y][x] = q[y][x]
    for y in range(h):
        for x in range(w):
            px, py, pr = c["pecho"]
            if bajo_cabeza(r, c, x, y) and (x - px) ** 2 + (y - py) ** 2 > pr * pr: g[y][x] = None
    if c["giro"]:
        b = doble(doble(doble(g))); H, W = len(b), len(b[0]); t = math.radians(c["giro"])
        ys = [y for y in range(h) if any(g[y])]; cx, cy = W / 2, (ys[0] + ys[-1] + 1) / 2 * S
        o = [[None] * ANCHO for _ in range(ALTO)]
        for y in range(ALTO):
            for x in range(ANCHO):
                m = []
                for j in range(4):
                    for i in range(4):
                        X = (x + (i + .5) / 4 - ANCHO / 2) * S; Y = (y + (j + .5) / 4 - ALTO / 2) * S
                        u = int(cx + X * math.cos(t) + Y * math.sin(t)); v = int(cy - X * math.sin(t) + Y * math.cos(t))
                        p = b[v][u] if 0 <= u < W and 0 <= v < H else None
                        if p: m.append(p)
                if len(m) >= 8:
                    # El color suyo más parecido a la media, sin mezclar.
                    e = tuple(sum(p[k] for p in m) / len(m) for k in range(3))
                    o[y][x] = min(m, key=lambda p: sum((a - b) ** 2 for a, b in zip(p, e)))
        g = o
    # A la paleta del personaje.
    vivos = [(i, p) for i, p in enumerate(pal) if p]
    vacio = next(i for i, p in enumerate(pal) if p is None)
    idx = [[vacio if p is None else min(vivos, key=lambda q: sum((a - b) ** 2 for a, b in zip(p, q[1])))[0] for p in f] for f in g]
    # Huecos encerrados: se rellenan con el color de su izquierda.
    H, W = len(idx), len(idx[0]); fuera = {(x, y) for y in range(H) for x in range(W) if (x in (0, W - 1) or y in (0, H - 1)) and idx[y][x] == vacio}
    cola = list(fuera)
    while cola:
        x, y = cola.pop()
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= q[0] < W and 0 <= q[1] < H and q not in fuera and idx[q[1]][q[0]] == vacio: fuera.add(q); cola.append(q)
    for y in range(H):
        for x in range(W):
            if idx[y][x] == vacio and (x, y) not in fuera: idx[y][x] = idx[y][x - 1]
    # Recorte al dibujo, con el ancho en múltiplo de 8.
    xs = [x for f in idx for x, v in enumerate(f) if v != vacio]; yy = [y for y, f in enumerate(idx) if any(v != vacio for v in f)]
    x0, x1, y0, y1 = min(xs), max(xs) + 1, yy[0], yy[-1] + 1
    a = (x1 - x0 + 7) // 8 * 8; al = (y1 - y0 + 7) // 8 * 8
    f = [[idx[y][x] if y < y1 and x < min(x1, len(idx[0])) else vacio for x in range(x0, x0 + a)] for y in range(y0, y0 + al)]
    return a, al, f, pal, np, x1 - x0


def png(ruta, W, H, filas):
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    Path(ruta).write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
                           ch(b"IDAT", zlib.compress(b"".join(b"\0" + bytes(f) for f in filas), 9)) + ch(b"IEND", b""))


# El mod mete el dibujo en el lugar del primer fotograma de la animación 15 (la
# de aplaudir, que en casa no usa): el mismo número en los cinco, con la paleta
# 0 y sitio de sobra. Colocado como las esposas en la cama: el borde derecho de
# la cabeza a +17 del punto de la cama y el de arriba a -14.
ANIM = 15

def anfitrion(r):
    info = addresses.get_sprite_by_label(r); A = addresses.get_asset_offsets(info.addr_index)
    base = info.addr_base + A[2]
    a = base + rom.read_u32_be(base + 4 * ANIM)
    assert rom.read_u8(a + 8) == 1 and rom.read_u8(a + 9) == 0  # un solo trozo
    i = rom.read_u8(a + 12) | rom.read_u8(a + 13) << 8
    off = addresses.get_spritesheet_offsets(info)
    return i, rom.read_u8(info.addr_base + A[3] + 4 + i), off[i + 1] - off[i]

def cab(ruta, todo):
    o = ["// Generado por herramientas/dormir_rivales.py: cada rival dormido.", "",
         "typedef struct { u16 dibujo; u8 ancho; u8 alto; s16 anclaX; s16 anclaY; const u8* datos; } DormirRival;", ""]
    t = []
    for r, (w, h, f, pal, np, bw) in todo.items():
        i, p, tam = anfitrion(r)
        assert p == np and w * h + 8 <= tam, (r, i, p, np, tam)
        o.append(f"static const u8 dormir_{r}[{w * h}] = {{" + ",".join(str(v) for l in f for v in l) + "};")
        t.append(f"    {{ {i}, {w}, {h}, {17 - bw + w // 2}, {h // 2 - 14}, dormir_{r} }},")
    o += ["", f"#define DORMIR_ANIM {ANIM}", "static const DormirRival dormirRival[5] = {"] + t + ["};", ""]
    Path(ruta).write_text("\n".join(o), encoding="utf-8", newline="\n")
    print("\n".join(t))


def main():
    rom.set_rom_path(ROM)
    todo = {r: monta(r) for r in RIVALES}
    Z = 9; W = sum(t[0] + 3 for t in todo.values()) * Z; H = 44 * Z
    c = [bytearray(b"\x50\x70\x50" * W) for _ in range(H)]; ox = 1
    for r, (w, h, f, pal, np, bw) in todo.items():
        print(r, w, h, "paleta", np)
        for y in range(h):
            for x in range(w):
                p = pal[f[y][x]]
                if p:
                    for q in range(Z): c[(y + 1) * Z + q][(ox + x) * Z * 3:(ox + x + 1) * Z * 3] = bytes(p) * Z
        ox += w + 3
    png(sys.argv[3], W, H, c)
    if len(sys.argv) > 4:
        cab(sys.argv[4], todo)


if __name__ == "__main__":
    main()
