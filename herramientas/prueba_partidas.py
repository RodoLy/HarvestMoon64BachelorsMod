"""El mod solo funciona en las partidas empezadas con él (MARCA, pretendientes.c).

  vieja     una partida empezada sin los mods, con los cinco chicos a 240 de amistad:
            tiene que ser la misma con los mods que sin ellos (textos, amistades, lo que
            se ve y el diario guardado, byte a byte), también después de haber
            abierto antes una de las del mod
  nueva     una partida nueva: al guardarla lleva la marca, y al volver a abrirla el
            mod sigue puesto
  de_antes  una de una versión anterior a la 0.8.0, sin marca pero con un chico de
            pareja o con un suceso suyo visto: el mod sigue puesto

Uso (desde la raíz del repositorio):
  python3 -B herramientas/prueba_partidas.py <decomp> <partida.bin>
"""
import hashlib
import multiprocessing
import struct
import sys

import hijos_diario as d
import prueba_juego as p
from ejecutor import Fallo, Juego

MODS = {"sin mods": [], "Bachelors": [p.ELF], "Farm Girl": [p.GRANJERA], "los dos": [p.GRANJERA, p.ELF]}
SITIOS = (0, 100, 75, 40, 46, 97, 89)  # granja, biblioteca, rancho, playa, viñedo, plaza, panadería
VISTO_0 = 384
MARCAS = 0x2F0


def diario(partida, n=4, marca=None, **cosas):
    """El diario 4 sin rastro de los mods y con los cinco chicos a 240."""
    datos = bytearray(open(partida, "rb").read())[:0x8000]
    s = datos[(n - 1) * 0x1000:n * 0x1000]
    s[MARCAS:MARCAS + 16] = marca or bytes(16)
    for sitio, v in d.FECHA.items():
        s[sitio] = v
    s[0x13], s[0x12] = 11, 4  # un jueves sin fiesta cerca (el día 21 la hay a los dos días)
    s[d.PAREJA] = cosas.get("pareja", 0xFF)
    for k in range(5):
        s[d.AMISTAD + 6 + k] = 240
    for b in range(VISTO_0, VISTO_0 + 40):
        d.bit(s, d.SUCESOS, b, b == cosas.get("visto"))
    for b in (p.ENGAGED, p.WIFE_PREGNANT, p.HAVE_BABY):
        d.bit(s, d.SUCESOS, b, 0)
    d.bit(s, d.SUCESOS, p.MARRIED, "pareja" in cosas)
    s[0xFFE:] = struct.pack(">H", d.suma(s))
    datos[(n - 1) * 0x1000:n * 0x1000] = s
    return datos


def pasea(j, dias, visto):
    """Unos días por el pueblo; apunta todo lo que puede cambiar."""
    for dia in range(dias):
        for sitio in SITIOS:
            p.ve(j, sitio, 13)
            p.sigue(j, p.libre, f"día {dia}, sitio {sitio}", 6000)
            visto.append((dia, sitio, hashlib.md5(b"".join(j.foto())).hexdigest(), j.lee("npcAffection", 40).hex(), j.u8("gWife")))
            for e in range(6, 11):
                n = 0x28 * e
                if j.u16("npcs", n + 0x26) & 4:
                    p.habla(j, j.u16("npcs", n + 0x18))
                    p.sigue(j, lambda j: p.libre(j) and p.tranquilo(j), f"hablarle a {e}", 3000)
        visto.append(j.llama("checkBacheloretteReadyForMarriage") & 0xFF)
        p.acuesta(j)
        p.sigue(j, p.libre, f"mañana {dia + 1}", 9000)
    j.llama("saveGameToSram", 3)
    visto.append(bytes(j.sram[0x3000:0x4000]))
    visto.append([x[2:] for x in j.dichos])


def activos(j, mods):
    """Si cada mod se porta como puesto: Rick con la pluma, y quién juega."""
    for k in range(20):
        j.p8("npcAffection", 240 if 6 <= k < 11 else 0, k)
    return {"pluma": j.llama("checkBacheloretteReadyForMarriage") & 0xFF, "marcas": bytes(j.sram[0x3000 + MARCAS:0x3000 + MARCAS + 10]).hex()}


def variante(caso):
    nombre, prueba, decomp, partida = caso
    j = None
    try:
        j = Juego(decomp, MODS[nombre], bytes(diario(partida)), pinta=True)
        if prueba.startswith("vieja"):
            if prueba == "vieja2":  # antes se ha abierto una del mod
                j.sram[:] = bytes(diario(partida, marca=bytes.fromhex("47010000000000004201000000000000")))
                j.abre_diario(4)
                j.sram[:] = bytes(diario(partida))
            j.abre_diario(4)
            p.cura(j)
            p.sigue(j, p.libre, "el primer día")
            for k in range(6, 11):
                j.p8("npcAffection", 240, k)
            visto = []
            pasea(j, 2, visto)
            return nombre, prueba, visto
        if prueba == "nueva":
            j.abre_diario(4)
            j.llama("initializeNewGameState")
            j.llama("initializeGameVariables")
            j.llama("saveGameToSram", 3)
            r = [activos(j, nombre)]
            j.sram[0x2000:0x3000] = bytes(diario(partida)[0x3000:0x4000])
            j.abre_diario(3)
            r.append(activos(j, nombre))
            j.abre_diario(4)
            r.append(activos(j, nombre))
            return nombre, prueba, r
        r = []
        for cosas in ({"pareja": 8}, {"visto": VISTO_0 + 17}, {"pareja": 1}, {}):
            j.sram[:] = bytes(diario(partida, **cosas))
            j.abre_diario(4)
            r.append(activos(j, nombre)["pluma"])
        return nombre, prueba, r
    except (Fallo, AssertionError) as e:
        return nombre, prueba, f"MAL: {e} {j.dichos[-2:] if j else ''}"


def main():
    decomp, partida = sys.argv[1:3]
    casos = [(n, "vieja", decomp, partida) for n in MODS] + [(n, "vieja2", decomp, partida) for n in ("sin mods", "los dos")]
    casos += [(n, q, decomp, partida) for q in ("nueva", "de_antes") for n in ("Bachelors", "los dos")]
    with multiprocessing.get_context("fork").Pool(7, maxtasksperchild=1) as varios:
        r = {(n, q): v for n, q, v in varios.imap_unordered(variante, casos, chunksize=1)}
    mal = 0

    def mira(que, bien, detalle=""):
        nonlocal mal
        mal += not bien
        print(f"{que}: {'bien' if bien else 'MAL'} {'' if bien else detalle}")

    for q in "vieja", "vieja2":
        if isinstance(r["sin mods", q], str):
            sys.exit(r["sin mods", q])
    base = r["sin mods", "vieja"]
    print(f"sin mods: {len(base)} apuntes, {len(base[-1])} textos")
    for (n, q), v in r.items():
        if isinstance(v, str):
            mira(f"{n}, {q}", False, v)
        elif q.startswith("vieja") and n != "sin mods":
            base = r["sin mods", q]
            i = next((i for i, (a, b) in enumerate(zip(base, v)) if a != b), None)
            mira(f"{n}, {q}: igual que sin mods", v == base, f"apunte {i}: {str(base[i])[:300]} / {str(v[i])[:300]}" if i is not None else "")
        elif q == "nueva":
            marca = "42" if n == "Bachelors" else "47"
            mira(f"{n}, {q}: {v}", [x["pluma"] for x in v] == [1, 0, 1] and v[0]["marcas"][16:20] == "4201" and (n == "Bachelors" or v[0]["marcas"][:4] in ("4701", "4702")))
        elif q == "de_antes":
            mira(f"{n}, {q}: {v}", v == [1, 1, 0, 0])
    print("mal:", mal)
    sys.exit(mal != 0)


if __name__ == "__main__":
    main()
