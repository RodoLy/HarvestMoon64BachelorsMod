"""El juego de verdad con el mod dentro, sin abrirlo: para probar escenas enteras.

Carga el código del juego de la ROM y el mod compilado (mod.elf) en el intérprete de
ejecutor.c, abre un diario de una copia del guardado y avanza fotograma a fotograma
con el mismo orden que mainLoop (src/mainLoop.c). No suena, ni pinta nada si no se le
pide (pinta=True y luego foto()): se mira la memoria (en qué pantalla está, qué escena
y qué texto hay, dónde está cada uno).

Solo en WSL (usa gcc). Lo usa prueba_juego.py:

    j = Juego(decomp, "mod/build/mod.elf", open(guardado, "rb").read(), hijos=1)

y con varios mods a la vez, una lista en el orden en que los carga el juego (mods.json).
Debajo de los mods van los parches que Harvest Moon 64: Recompiled lleva dentro
(tmp/parches.elf, de parches_juego.sh): sin ellos el emulador es el cartucho, no el juego
que se instala, y se le escapan fallos como el de Claire en la 0.2.2.
    j.abre_diario(4)
    j.avanza(300)
"""
import ctypes
import functools
import os
import re
import struct
import subprocess
import sys
import tempfile
import types
import zlib

AQUI = os.path.dirname(os.path.abspath(__file__))
FOTOGRAMA = ("resetBitmaps updateAudio resetSceneNodeCounter updateCutsceneExecutors updateEntities updateMapController "
             "updateMapGraphics updateNumberSprites updateSprites dmaSprites updateBitmaps updateMessageBox updateDialogues rand").split()
# El de Recompiled (patches/main.c).
FOTOGRAMA_RECOMPILED = ("update_intro_visual_scale resetBitmaps updateAudio resetSceneNodeCounter updateCutsceneExecutors updateEntities "
                        "updateMapController updateMapGraphics updateNumberSprites update_2d_widescreen_sprite_flags updateSprites dmaSprites "
                        "updateBitmaps updateMessageBox updateDialogues").split()
PARCHES = os.path.join(AQUI, "../tmp/parches.elf")
# Lo que de esos parches hace aquí el emulador: el mando, los hilos y el bucle principal.
SIN_PARCHE = {"nuContInit", "nuContDataGetExAll", "readControllerData", "nuGfxTaskAllEndWait", "func_80026284", "handleGraphicsUpdate",
              "gfxBufferSwap", "mainLoop"}
# Los números son los de imita() en ejecutor.c.
CERO, LEE_ROM, LEE_SRAM, PON_SRAM, MANDO_INI, MANDO, OPCION, CANCION, EFECTO, SUENA, PARA, PARA_TODO, TIEMPO, FISICA, UNO, PRIMERO, ELIGE_CANCION = range(1, 18)
IMITA = {"nuPiReadRom": LEE_ROM, "sramLoad": LEE_SRAM, "sramWrite": PON_SRAM, "nuContInit": MANDO_INI, "nuContDataGetExAll": MANDO,
         "nuAuStlSeqPlayerPlay2": CANCION, "nuAuStlSeqPlayerPlay": CANCION, "nuAuStlSeqPlayerDataSet": ELIGE_CANCION, "nuAuStlSndPlayerPlay": EFECTO, "nuAuStlSndPlayerPlay2": EFECTO,
         "MusHandleAsk": SUENA, "MusHandleStop": PARA, "MusStop": PARA_TODO, "osGetTime": TIEMPO, "osGetCount": TIEMPO,
         "osVirtualToPhysical": FISICA}
# Solo dibujan (devuelven la lista de dibujo que les dan): sin ellas va el doble de rápido.
# La prueba que sí las usa todas es la que pinta, prueba_cama.py.
DIBUJA = {"prepareTileTextures": PRIMERO, "appendTileToDL": PRIMERO, "setupMessageBoxScissor": PRIMERO, "renderMessageBoxLine": PRIMERO,
          "addMessageCharSceneNode": CERO, "processMapSceneNode": CERO,
          "buildMapDisplayList": PRIMERO, "generateBitmapDisplayList": PRIMERO, "renderGroundObject": PRIMERO}
SISTEMA = re.compile(r"^(nu[A-Z]|os[A-Z]|__os|al[A-Z]|Mus[A-Z]|__Mus|gfxRetrace|drawFrame)")
PRIMERA_CANCION = 0xFD8510  # todo lo que va detrás en la ROM son canciones
PROPIAS = {"allocateThrownItemSlot", "allocateGroundItemSlot", "albumScreenCallback"}
A, B, START, ARRIBA, ABAJO = 0x8000, 0x4000, 0x1000, 0x0800, 0x0400
# src/mainLoop.h: en qué anda el bucle principal
JUEGO, CARGA, SALIR, FIN_DE_DIA, NOMBRE = 1, 2, 6, 13, 0x34
PANTALLAS = {1: "jugando", 2: "carga", 3: "sueño", 4: "luces", 5: "abre", 6: "sale", 7: "a la pantalla", 9: "diálogo", 10: "caja",
             11: "fin de escena", 12: "elegir", 13: "fin del día", 14: "fin del día 2", 15: "espera sonido", 16: "fin de fiesta",
             17: "fin de fiesta 2", 0x32: "título", 0x33: "carga el nombre", 0x34: "nombre"}


@functools.lru_cache(None)
def simbolos(syms):
    t = open(f"{syms}/hm64.us.syms.toml", encoding="utf-8").read()
    f = {m[1]: int(m[2], 16) for m in re.finditer(r'name = "([^"]+)", vram = (0x[0-9A-F]+), size', t)}
    t = open(f"{syms}/hm64.us.datasyms.toml", encoding="utf-8").read()
    d = {m[1]: int(m[2], 16) for m in re.finditer(r'name = "([^"]+)", vram = (0x[0-9A-F]+) ', t)}
    return f, d


@functools.lru_cache(None)
def canciones(syms, rom):
    """{dirección en la ROM: fotogramas que dura}"""
    d = simbolos(syms)[1]
    return {a: dura(rom[a:d[n.replace("RomStart", "RomEnd")]]) for n, a in d.items() if n.endswith("SegmentRomStart") and a >= PRIMERA_CANCION}


def dura(cancion):
    """Fotogramas que dura una canción, o -1 si no acaba nunca: se leen sus notas
    como lib/libmus/src/player.c (cada escena que espera a que acabe un sonido
    espera esto). Las notas de cada canal van en 1/256 de tiempo; el sonido y el
    bucle principal avanzan los dos 60 veces por segundo (mainLoopUpdateInterval)."""
    u32 = lambda a: struct.unpack_from(">I", cancion, a)[0]
    # Bytes que lleva detrás cada orden, desde 0x80; las de lista vacía van aparte.
    lleva = dict(enumerate([0, None, 1, 0, 7, None, 2, 1, 3, 3, 0, None, 0, 1, 0, 1, None, 0, 0, 0, 0, None, None, 3, 0, 0, 0, 1, 1, 0, 1,
                            0, 1, None, 1, 2, 2, 2, 1, None, 1, 1], 0x80))
    canales = [u32(u32(4) + 4 * i) for i in range(u32(0))]
    fin, tempo = [], None
    ritmo = []  # (tiempo, tempo) que pone cualquiera de los canales
    for canal in canales:
        if not canal:
            continue
        p, t, fijo, suelta, vel, vueltas, vistos = canal, 0, 0, False, False, [], set()
        while True:
            o = cancion[p]
            p += 1
            if o < 0x80:
                p += vel
                if fijo and not suelta:
                    n = fijo
                else:
                    n = cancion[p]
                    p += 1
                    if n & 0x80:
                        n = (n & 0x7F) << 8 | cancion[p]
                        p += 1
                    suelta = False
                if n == 0x7FFF:
                    t = None
                    break
                t += n * 256
                continue
            if o == 0x80:
                break
            if o in (0x81, 0x90, 0xA7):
                p += 2 if cancion[p] & 0x80 else 1
            elif o == 0x85:
                ritmo.append((t, cancion[p] * 256 * 96 // 120 // 60))
                p += 1
            elif o == 0x8B:
                fijo = cancion[p]
                p += 1
                if fijo & 0x80:
                    fijo = (fijo & 0x7F) << 8 | cancion[p]
                    p += 1
            elif o == 0x95:
                vueltas.append([cancion[p], p + 1])
                p += 1
            elif o == 0x96:
                if vueltas[-1][0] == 0xFF:
                    t = None
                    break
                vueltas[-1][0] -= 1
                if vueltas[-1][0]:
                    p = vueltas[-1][1]
                else:
                    vueltas.pop()
            elif o == 0xA1:
                a = canal + (cancion[p] << 8 | cancion[p + 1])
                if a in vistos:
                    t = None
                    break
                vistos.add(a)
                p = a
            else:
                suelta |= o == 0x8C
                vel = o == 0x99 or vel and o != 0x9A
                p += lleva[o]
        if t is None:
            return -1
        fin.append(t)
    # A cada tramo, su tempo (al empezar, 96*256/60).
    falta, antes, tempo, cuadros = max(fin, default=0), 0, 96 * 256 // 60, 0
    for t, r in sorted(ritmo):
        cuadros += (min(t, falta) - antes) / tempo
        antes, tempo = min(t, falta), r
    return int(cuadros + (falta - antes) / tempo) + 2


def compila():
    so = os.path.join(tempfile.gettempdir(), "ejecutor_hm64.so")
    c = os.path.join(AQUI, "ejecutor.c")
    if not os.path.exists(so) or os.path.getmtime(so) < max(map(os.path.getmtime, (c, os.path.join(AQUI, "pintor.c")))):
        nuevo = f"{so}.{os.getpid()}"
        subprocess.run(["gcc", "-O3", "-shared", "-fPIC", "-o", nuevo, c, "-lm"], check=True)
        os.replace(nuevo, so)
    return so


class Fallo(Exception):
    pass


def png(ruta, filas):
    """filas: los bytes RGB de cada una."""
    trozo = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    with open(ruta, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", len(filas[0]) // 3, len(filas), 8, 2, 0, 0, 0))
                + trozo(b"IDAT", zlib.compress(b"".join(b"\0" + x for x in filas), 6)) + trozo(b"IEND", b""))


def lector(decomp):
    """El de textos de la decomp, que no necesita numpy para esto."""
    sys.path.insert(0, f"{decomp}/tools")
    try:
        import numpy  # noqa: F401
    except ImportError:
        m = types.ModuleType("numpy")
        m.ndarray = object
        sys.modules["numpy"] = m
    from libhm64.text import extractor
    return next(v for v in vars(extractor).values() if isinstance(v, type) and hasattr(v, "decode_and_format"))()


class Juego:
    def __init__(self, decomp, elf, guardado, syms=os.path.join(AQUI, "../mod/HarvestMoon64RecompSyms"), pinta=False, parches=PARCHES, **opciones):
        self.fun, self.dat = simbolos(syms)
        L = self.L = ctypes.CDLL(compila())
        L.prepara.restype = ctypes.c_void_p
        L.guardado.restype = ctypes.c_void_p
        L.que_fallo.restype = ctypes.c_char_p
        L.traza.restype = ctypes.POINTER(ctypes.c_uint32)
        L.llama.restype = ctypes.c_uint32
        L.llama.argtypes = [ctypes.c_uint32] * 5 + [ctypes.c_uint64]
        rom = open(f"{decomp}/baserom.us.z64", "rb").read()
        base = L.prepara(rom, len(rom))
        self.ram = (ctypes.c_ubyte * 0x2000000).from_address(base)
        self.sram = (ctypes.c_ubyte * 0x8000).from_address(L.guardado())
        self.sram[:] = guardado[:0x8000]
        self.pon(0x80025C50, rom[0x1050:0x1050 + 0xFE570])
        self.p32(0x80000300, 1)  # osTvType: NTSC
        imita = IMITA if pinta else {**IMITA, **DIBUJA}
        for n, a in self.fun.items():
            if n in imita:
                L.pon_imita(a, imita[n])
            elif SISTEMA.match(n) and n not in PROPIAS:
                L.pon_imita(a, CERO)
        for a, v in canciones(syms, rom).items():
            L.cancion(a, v)
        for k, v in {"boda_rival": 0, "hijos": 0, "corazon": 0, "textos": 0, **opciones}.items():
            L.opcion(k.encode(), v)
        self.ganchos, self.mod, self.propias, mas = {}, {}, {}, 0
        self.parches = parches
        if parches:
            assert os.path.exists(parches), "falta tmp/parches.elf: bash herramientas/parches_juego.sh <HarvestMoon64Recomp> mod/hm64-decomp tmp/parches.elf"
            self.carga_mod(parches)
            L.pon_imita(self.fun["drawFrame"], 0)  # el suyo solo hace la lista: lo usa foto()
            for n in () if pinta else DIBUJA.keys() & self.mod.keys():  # entre ellos se llaman sin pasar por la del juego
                self.p32(self.mod[n], 0x03E00008)  # jr $ra
                self.p32(self.mod[n] + 4, 0x00801021 if DIBUJA[n] == PRIMERO else 0x00001021)  # move $v0, $a0 | $zero
        for x in [elf] if isinstance(elf, str) else elf or []:
            mas = self.carga_mod(x, mas)
        self.lector = lector(decomp)
        self.fotogramas = 0
        self.dichos = []  # (fotograma, caja, banco, número, texto que sale)
        self.antes = 0
        L.pon_traza(self.fun["initializeMessageBox"])
        L.pon_traza(self.fun["nuGfxTaskStart"])
        self.bufer = (self.dat["gGraphicsBufferIndex"] & 0x1FFFFFFF) + 3
        orden = [{**self.fun, **self.mod}[f] for f in (FOTOGRAMA_RECOMPILED if parches else FOTOGRAMA)]
        L.fotograma.restype = ctypes.c_uint32
        L.fotograma.argtypes = [ctypes.c_uint64]
        L.pon_orden(self.fun["readControllerData"], self.dat["mainLoopCallbacksTable"], self.dat["mainLoopCallbackCurrentIndex"],
                    (ctypes.c_uint32 * len(orden))(*orden), len(orden))
        self.llama("initializeEngine")
        self.llama("initializeAll")

    # --- memoria ---
    def dir(self, x, mas=0):
        return (x if isinstance(x, int) else self.dat[x] if x in self.dat else self.fun[x]) + mas

    def lee(self, x, n, mas=0):
        a = self.dir(x, mas) & 0x1FFFFFFF
        return bytes(self.ram[a:a + n])

    def pon(self, x, b, mas=0):
        a = self.dir(x, mas) & 0x1FFFFFFF
        self.ram[a:a + len(b)] = b

    def u8(self, x, mas=0): return self.lee(x, 1, mas)[0]
    def u16(self, x, mas=0): return struct.unpack(">H", self.lee(x, 2, mas))[0]
    def u32(self, x, mas=0): return struct.unpack(">I", self.lee(x, 4, mas))[0]
    def f32(self, x, mas=0): return struct.unpack(">f", self.lee(x, 4, mas))[0]
    def p8(self, x, v, mas=0): self.pon(x, bytes([v]), mas)
    def p16(self, x, v, mas=0): self.pon(x, struct.pack(">H", v), mas)
    def p32(self, x, v, mas=0): self.pon(x, struct.pack(">I", v), mas)

    # --- el mod ---
    def carga_mod(self, ruta, mas=0):
        """Lo pone en memoria «mas» bytes detrás de donde se enlazó (todos los mods se
        enlazan en la misma dirección) y da el sitio del siguiente."""
        assert mas & 0xFFFF == 0
        e = open(ruta, "rb").read()
        shoff, = struct.unpack_from(">I", e, 32)
        n, ist = struct.unpack_from(">HH", e, 48)
        sec = [list(struct.unpack_from(">10I", e, shoff + 40 * i)) for i in range(n)]
        cad = lambda t, o: e[sec[t][4] + o:e.index(b"\0", sec[t][4] + o)].decode()
        for s in sec:
            s.append(cad(ist, s[0]))
        tabla = next(s for s in sec if s[1] == 2)
        sim = [struct.unpack_from(">IIIBBH", e, tabla[4] + 16 * i) for i in range(tabla[5] // 16)]
        nombre = lambda s: cad(tabla[6], s[0])
        for s in sec:  # las que van a memoria
            if s[2] & 2 and s[1] == 1:
                self.pon(s[3] + mas, e[s[4]:s[4] + s[5]])
        for s in sec:
            if s[1] != 9 or not sec[s[7]][2] & 2:
                continue
            rel = [struct.unpack_from(">II", e, s[4] + i) for i in range(0, s[5], 8)]
            for i, (donde, info) in enumerate(rel):
                x = sim[info >> 8]
                t = info & 255
                donde += mas
                w = self.u32(donde & ~3)
                if x[5] == 0xFFF1 and x[1] >> 24 == 0x8F:  # una función del .exe, en los parches de Recompiled
                    assert t == 4, f"reubicación {t} de {nombre(x)}"
                    self.p32(donde, w & 0xFC000000 | self.propia(nombre(x)) >> 2 & 0x3FFFFFF)
                    continue
                if x[5] != 0:  # del propio mod: el enlazador ya lo dejó puesto; solo hay que moverlo
                    if t == 2:
                        self.p32(donde, w + mas & 0xFFFFFFFF)
                    elif t == 4:
                        self.p32(donde, w & 0xFC000000 | (w & 0x3FFFFFF) + (mas >> 2) & 0x3FFFFFF)
                    elif t == 5:
                        self.p32(donde, w & 0xFFFF0000 | (w & 0xFFFF) + (mas >> 16) & 0xFFFF)
                    elif t != 6:
                        raise Fallo(f"reubicación {t}")
                    continue
                # La segunda pantalla de Android no está en parches.elf (parches_juego.sh).
                v = self.propia(nombre(x)) if nombre(x) == "hm64_dualscreen_update" else self.dir(nombre(x))
                if t == 2:
                    self.p32(donde, w + v & 0xFFFFFFFF)
                elif t == 4:
                    self.p32(donde, w & 0xFC000000 | ((w & 0x3FFFFFF) + (v >> 2) & 0x3FFFFFF))
                elif t == 6:
                    self.p32(donde, w & 0xFFFF0000 | (w + v & 0xFFFF))
                elif t == 5:
                    bajo = next(self.u32(d + mas) for d, f in rel[i + 1:] if f == info + 1)  # su otra mitad, aún sin tocar
                    b = (bajo & 0xFFFF) - (0x10000 if bajo & 0x8000 else 0)
                    alto = ((w & 0xFFFF) << 16) + b + v
                    self.p32(donde, w & 0xFFFF0000 | (alto + 0x8000 >> 16 & 0xFFFF))
                else:
                    raise Fallo(f"reubicación {t}")
        for x in sim:
            if x[3] & 15 != 2 or not x[5] or x[5] >= len(sec) or ruta == self.parches and nombre(x) in SIN_PARCHE:
                continue
            s, n, a = sec[x[5]][10], nombre(x), x[1] + mas
            if s.startswith(".recomp_import."):
                self.p32(a, 0xFFFFFFFF)
                self.p32(a + 4, OPCION if n == "recomp_get_config_u32" else CERO)
            elif s.startswith(".recomp_hook_return."):
                self.L.pon_salida(self.fun[s[20:]], a)
                self.ganchos.setdefault(s[20:], []).append(n)
            elif s.startswith(".recomp_hook."):
                self.L.pon_entrada(self.fun[s[13:]], a)
                self.ganchos.setdefault(s[13:], []).append(n)
            elif s in (".recomp_patch", ".recomp_force_patch"):
                assert "parche" not in self.ganchos.get(n, []), f"dos mods reemplazan {n}"
                self.L.pon_parche(self.fun[n], a)
                self.ganchos.setdefault(n, []).append("parche")
        self.mod.update({nombre(x): x[1] + mas for x in sim if x[5]})
        fin = max(s[3] + s[5] for s in sec if s[2] & 2) + mas
        assert fin & 0x1FFFFFFF < len(self.ram), "no cabe"
        return mas + (fin - 0x81000000 - mas + 0xFFFF & ~0xFFFF)

    def propia(self, n):
        """Una función que en el juego pone el .exe: aquí, dos instrucciones que devuelven lo justo."""
        if n not in self.propias:
            a = self.propias[n] = 0x80FF0000 + 8 * len(self.propias)
            self.p32(a, 0x03E00008)  # jr $ra
            # La proporción de la pantalla, la que pide (mov.s $f0, $f12: 4:3); las demás, 0 (move $v0, $zero).
            self.p32(a + 4, 0x46006006 if n == "recomp_get_target_aspect_ratio" else 0x00001021)
        return self.propias[n]

    # --- marcha ---
    def llama(self, f, *a, maximo=80_000_000):  # máximo de saltos
        a = list(a) + [0] * (4 - len(a))
        v = self.L.llama(self.dir(f), *[x & 0xFFFFFFFF for x in a], maximo)
        if self.L.que_fallo():
            self.queja(f)
        return v

    def queja(self, f):
        q = self.L.que_fallo().decode()
        self.L.borra_fallo()
        raise Fallo(f"{f}: {q} [{self.cerca(int(re.search(' en ([0-9A-F]{8})', q)[1], 16))}] ({self})")

    def cerca(self, a):
        t = {**self.fun, **getattr(self, "mod", {})}
        n = max((x for x in t if t[x] <= a), key=lambda x: t[x], default="?")
        return f"{n}+0x{a - t.get(n, 0):X}"

    def fotograma(self, botones=0, x=0, y=0):
        self.L.mando(botones, x, y)
        self.ram[self.bufer] ^= 1  # drawFrame: se pinta un búfer mientras se prepara el otro
        f = self.L.fotograma(80_000_000)
        self.fotogramas += 1
        if f:
            self.queja(self.cerca(f))
        if self.L.cuantas_trazas() != self.antes:
            self.apunta()

    def apunta(self):
        n = self.L.cuantas_trazas()
        for i in range(self.antes, n):
            t = self.L.traza(i)
            if t[0] == self.fun["initializeMessageBox"]:
                self.dichos.append((self.fotogramas, t[1] & 0xFFFF, t[2] & 0xFFFF, t[3] & 0xFFFF, self.texto(t[1] & 0xFFFF)))
        self.antes = n

    def texto(self, caja=0):
        """Lo que hay puesto en esa caja de texto, en una línea; las páginas, separadas por //."""
        crudo = self.lee(self.u32("messageBoxes", caja * self.CAJA), 0x400)
        x = re.split(r"\[TEXTEND\]|\[BLOCK_END:|\[WORD:", self.lector.decode_and_format(crudo))[0].replace("[WAIT_WITH_ICON]", " // ")
        return re.sub(r"\s+", " ", re.sub(r"\[CHARACTER_AVATAR:(\w+)\]", r"<\1> ", x)).strip()

    def avanza(self, n, botones=0, hasta=None):
        """n fotogramas; con hasta(j), para en cuanto se cumple y dice si se cumplió."""
        for _ in range(n):
            if hasta and hasta(self):
                return True
            self.fotograma(botones)
        return bool(hasta and hasta(self))

    def pulsa(self, b=A, espera=6):
        self.fotograma(b)
        self.avanza(espera)

    def abre_diario(self, n):
        self.p8("gCurrentGameIndex", n - 1)
        if not self.llama("loadGameFromSram", n - 1, 0):
            raise Fallo(f"el diario {n} no se abre")
        self.llama("startGame")

    # --- qué se ve ---
    def foto(self, ruta=None, recorte=(0, 0, 320, 240)):
        """El fotograma como sale en la tele, cuatro veces más grande (hace falta pinta=True).
        Lo pinta pintor.c con las listas que prepara el juego en drawFrame."""
        i = self.u32("gGraphicsBufferIndex")
        self.p32("nuGfxZBuffer", 0x80000400)  # solo cuenta que sean distintos
        self.p32("nuGfxCfb_ptr", 0x80100000)
        if self.parches:  # una sola lista, la que le da a nuGfxTaskStart
            self.llama("drawFrame")
            self.p32("gGraphicsBufferIndex", i)
            listas = [self.L.traza(self.L.cuantas_trazas() - 1)[1]]
        else:
            for f in ("startGfxTask", "renderScene", "doViewportGfxTask"):
                self.llama(f)
            listas = [self.dir("initGfxList", i * 0x100), self.dir("sceneGraphDisplayList", i * 0x2800), self.dir("viewportGfxList", i * 0x100)]
        self.L.pinta.restype = ctypes.POINTER(ctypes.c_ubyte)
        p = self.L.pinta((ctypes.c_uint32 * len(listas))(*listas), len(listas))
        if self.L.que_fallo():
            self.queja("pinta")
        x0, y0, x1, y1 = (4 * v for v in recorte)
        filas = [ctypes.string_at(ctypes.addressof(p.contents) + 3 * (1280 * y + x0), 3 * (x1 - x0)) for y in range(y0, y1)]
        if ruta:
            png(ruta, filas)
        return filas

    CAJA = 0xA8  # sizeof(MessageBox)
    @property
    def pantalla(self): return self.u16("mainLoopCallbackCurrentIndex")
    @property
    def escena(self): return self.u16("gCutsceneIndex") if self.u32("gCutsceneFlags") & 1 else None

    def bit(self, tabla, n): return self.u32(tabla, 4 * (n // 32)) >> n % 32 & 1

    def ejecutor(self, i):
        b = "cutsceneExecutors"
        return dict(ptr=self.u32(b, i * 0x70), flags=self.u16(b, i * 0x70 + 0x6C), espera=self.u16(b, i * 0x70 + 0x66))

    def __str__(self):
        return (f"fotograma {self.fotogramas}, {PANTALLAS.get(self.pantalla, self.pantalla)}, escena {self.escena}, mapa {self.u8('gBaseMapIndex')}, "
                f"estación {self.u8('gSeason')} día {self.u8('gDayOfMonth')} {self.u8('gHour')}:{self.u8('gMinutes'):02}")
