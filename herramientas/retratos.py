"""Guarda en PNG los retratos de la caja de texto del juego, para hoja_frases.py.

Cada código [CHARACTER_AVATAR:HARRIS_2] es una animación del banco
characterAvatars; aquí se guarda su primer dibujo, sin tocar, con transparencia.

Uso (desde la raíz del repositorio):
  python herramientas/retratos.py <decomp> <baserom.us.z64> <carpeta>
"""
import re
import struct
import sys
import types
import zlib
from pathlib import Path

D, ROM, SALIDA = (Path(x) for x in sys.argv[1:4])
sys.path.insert(0, str(D / "tools"))
if "numpy" not in sys.modules:
    sys.modules["numpy"] = types.SimpleNamespace(ndarray=object)
from libhm64.common import rom
from libhm64.sprites import addresses

rom.set_rom_path(ROM)
R = ROM.read_bytes()
CARPETA = D / "src/data/animation/characterAvatars"
VALOR = {m[1]: int(m[2], 0) for m in re.finditer(r"#define (\w+)\s+(\d+|0x[0-9A-Fa-f]+)", (CARPETA / "characterAvatars.h").read_text(encoding="utf-8"))}
t = (CARPETA / "characterAvatars.inc.c").read_text(encoding="utf-8")
t = t[t.index("characterAvatarCodesToAnimations[]"):]
t = re.sub(r"/\*.*?\*/|//[^\n]*", "", t[t.index("{") + 1:t.index("}")], flags=re.S)
ANIMACION = [VALOR[x] if x in VALOR else int(x, 0) for x in (y.strip() for y in t.split(",")) if x]

info = addresses.get_sprite_by_label("characterAvatars")
A = addresses.get_asset_offsets(info.addr_index)
dibujos = addresses.get_spritesheet_offsets(info)
paletas, animaciones = info.addr_base + A[1], info.addr_base + A[2]
paleta_de = rom.read_bytes(info.addr_base + A[3], info.addr_base + A[4])[4:]
be32 = lambda o: struct.unpack_from(">I", R, o)[0]
le16 = lambda o: struct.unpack_from("<H", R, o)[0]


def paleta(n):
    a = paletas + be32(paletas + 4 * n) + 4
    sal = []
    for v in struct.unpack_from(">256H", R, a):
        c = [v >> s & 31 for s in (11, 6, 1)]
        sal.append(bytes(k << 3 | k >> 2 for k in c) + b"\xff" if v & 1 else b"\0\0\0\0")
    return sal


def retrato(codigo):
    a = animaciones + be32(animaciones + 4 * ANIMACION[codigo])
    n = le16(a + 8 + 4)  # primer dibujo del primer fotograma
    a = info.addr_base + dibujos[n]
    w, h = le16(a + 4), le16(a + 6)
    if R[a + 3] == 0x10:
        d = [v for b in R[a + 8:a + 8 + (w * h + 1) // 2] for v in (b >> 4, b & 15)]
    else:
        d = R[a + 8:a + 8 + w * h]
    p = paleta(paleta_de[n])
    return w, h, [b"".join(p[d[y * w + x]] for x in range(w)) for y in range(h)]


def png(ruta, w, h, filas):
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                     + ch(b"IDAT", zlib.compress(b"".join(b"\0" + f for f in filas), 9)) + ch(b"IEND", b""))


SALIDA.mkdir(parents=True, exist_ok=True)
n = 0
for nombre, codigo in VALOR.items():
    m = re.fullmatch(r"DIALOGUE_AVATARS_(\w+_\d+)", nombre)
    if m and codigo < len(ANIMACION):
        png(SALIDA / f"{m[1]}.png", *retrato(codigo))
        n += 1
print("retratos:", n)
