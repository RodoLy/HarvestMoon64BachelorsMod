"""Escribe mod/src/festivales.h: lo que el mod cambia en las escenas de pareja
del juego cuando tu pareja es un rival, y las frases suyas que no cuadran.

Las noches de pareja (bengalas, barcos, luna, noche estrellada y luciérnagas) y
el final del juego son los que el juego hace con Popuri de esposa. El mod carga
esas escenas igual y cambia en RAM estos datos:
  PAREJA     los dos bytes min/max de «si gWife es 1» -> tu marido
  DIBUJO     el personaje que se pone en escena -> tu marido
  AMISTAD    la amistad que sube o baja -> la suya
  POSE n     una pose de Popuri -> la pose n de él, según hacia dónde mire: 0 de
             pie; 16 se lleva la mano al pecho o a la barbilla; 56 los brazos
             por delante (ANIM_CARGA de pretendientes.c)
  ESPERA n   esperar a que acabe una de esas poses -> esperar n cuadros
  EJECUTOR   (luciérnagas) quien vuelve contigo -> su propio personaje
  SE_QUEDA   (luciérnagas) en vez de irse él antes del final, se va Popuri
  NO_VIENE   (final) no llega además como invitado
  VIENE      (Flores y Cosecha) va a la fiesta con cualquier amistad
  BRAZOS     (final) cómo va con el bebé en brazos
  NADIE_CAMBIA (Fiesta de las Flores) si tu pareja es un rival, el rey de la
             fiesta no te cede el baile con la diosa: así puedes bailar con él
  (cena)     tu cumpleaños, el del bebé y el aniversario: DIBUJO y POSE en la casa
  BESO       (final) el beso de Popuri: Cliff tiene el suyo con su ropa de cada
             día; los demás solo vestidos de boda, así que te abrazan
Cada punto se busca en la ROM y se comprueba que está las veces que debe.

Uso: python festivales.py <decomp> <baserom.us.z64> <salida.h>
"""
import struct, sys, types
from pathlib import Path

DEC, ROM = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(DEC / "tools"))
sys.modules.setdefault("numpy", types.SimpleNamespace(ndarray=object))
from libhm64.common import rom
from libhm64.text import addresses

R = ROM.read_bytes()
rom.set_rom_path(ROM)
GWIFE, AMISTAD = 0x802373E9, 0x801C3F90
BANCOS = {"granja": (0x100180, 0x109920), "monte": (0x10F980, 0x115310), "luciernagas": (0x136930, 0x1385E0),
          "final": (0x14B8F0, 0x150120), "flores": (0x12FE90, 0x134510), "cosecha": (0x13AFC0, 0x13D470), "casa": (0x109920, 0x10EA80), "pueblo2": (0x120910, 0x123000)}


def busca(banco, patron):
    a, z = BANCOS[banco]
    o, i = [], R.find(patron, a, z)
    while i >= 0:
        if i % 4 == 0:
            o.append(i - a)
        i = R.find(patron, i + 1, z)
    return o


h16 = lambda *v: struct.pack(">" + "H" * len(v), *v)
PAREJA = h16(20) + b"\x01\x01" + struct.pack(">I", GWIFE)
cambios = {}


def pon(banco, tipo, lista, cuantos, mas=0, valor=0):
    if len(lista) != cuantos:
        sys.exit(f"{banco} {tipo}: {len(lista)} sitios, esperaba {cuantos}")
    cambios.setdefault(banco, []).extend((x + mas, tipo, valor) for x in lista)


def amistad(banco):
    # UPDATE_U8_VALUE n, 255, npcAffection[POPURI]: la dirección va en +8.
    return [x for x in busca(banco, struct.pack(">I", AMISTAD + 1)) if R[BANCOS[banco][0] + x - 8:][:2] == h16(53)]


if __name__ == "__main__":
    pon("granja", "PAREJA", busca("granja", PAREJA), 8, 2)
    pon("granja", "DIBUJO", busca("granja", h16(47, 30, 2, 1)), 1, 4)
    am = amistad("granja"); pon("granja", "AMISTAD", am, len(am)); assert len(am) >= 3
    # Bengalas (240): .fireworks_fade_to_night, .fireworks_end_and_turn y
    # .fireworks_popuri_choice_yes. 37 pose, 38 pose según mire, 65 esperar a
    # que acabe, 12 cambiar de ejecutor.
    en = lambda x, d: R[0x100180 + x + d:][:4]
    mira = [x for x in busca("granja", h16(37, 52, 65)) if en(x, 16) == h16(37, 54)]
    gira = [x for x in busca("granja", h16(37, 52, 65)) if en(x, 8) == h16(38, 0) and en(x, 12) == h16(28, 16)]
    luz = [x for x in busca("granja", h16(38, 106, 65)) if en(x, 16) == h16(38, 25) and en(x, 20) == h16(90, 93)]
    pon("granja", "POSE", mira + [x + 16 for x in mira] + gira, 3)
    pon("granja", "ESPERA", mira + gira, 2, 4, 8)
    # Saca las bengalas como quien da un regalo (16, y espera) y sujeta la suya.
    pon("granja", "POSE", luz, 1, 0, 16)
    pon("granja", "POSE", luz, 1, 16, 56)
    # Barcos (251) y luna (252) con el bebé de menos de un mes: lo lleva en brazos
    # (.baby_anim_popuri, la única pose 122 que se pone así).
    pon("granja", "POSE", busca("granja", h16(38, 122)), 1, 0, 56)
    pon("monte", "PAREJA", busca("monte", PAREJA), 1, 2)
    dib = [x for x in busca("monte", h16(47)) if R[0x10F980 + x + 4:][:4] == h16(2, 1)]
    pon("monte", "DIBUJO", dib, 1, 4)
    am = amistad("monte"); pon("monte", "AMISTAD", am, len(am)); assert am
    # SET_ENTITY_ANIMATION 54, SET_WAIT_FRAMES 120, INIT_MESSAGE_BOX_TYPE1 0, x, 203
    pose = [x for x in busca("monte", h16(37, 54)) if R[0x10F980 + x + 6:][:2] == h16(120)
            and R[0x10F980 + x + 8:][:2] == h16(32) and R[0x10F980 + x + 14:][:2] == h16(203)]
    pon("monte", "POSE", pose, 1)
    # Luciérnagas: .close_married_dispatch y .popuri_close_wife_check (la de en
    # medio es Popuri hablando como esposa y no se toca).
    par = busca("luciernagas", PAREJA); assert len(par) == 3, par
    pon("luciernagas", "PAREJA", [par[0], par[2]], 2, 2)
    pon("luciernagas", "EJECUTOR", [x for x in busca("luciernagas", h16(12, 8))
                                      if R[0x136930 + x + 8:][:4] == h16(13, 7)], 1, 2)  # .close_popuri
    pon("luciernagas", "SE_QUEDA", busca("luciernagas", b"".join(h16(13, n) for n in range(12, 17))), 1, 2)

    # Final (1553): llega a la granja con el bebé, hace pasar a tu padre y, ya de
    # noche, te pregunta por tu abuelo.
    par = busca("final", PAREJA); assert len(par) == 4, par
    pon("final", "PAREJA", [par[0], par[2], par[3]], 3, 2)  # la segunda es Popuri de invitada
    for k in range(6, 11):
        pon("final", "NO_VIENE", busca("final", h16(20) + b"\xa0\xff" + struct.pack(">I", AMISTAD + k)), 1)
    llega = busca("final", h16(47, 24, 2, 1) + h16(15, 24, 0, 8, 0, 122, 132, 0))
    noche = busca("final", h16(47, 25, 2, 1) + h16(15, 25, 0, 8, 0, 122, 132, 0))
    pon("final", "DIBUJO", llega + noche, 2, 4)
    pon("final", "BRAZOS", llega + noche, 2, 8)
    beso = busca("final", h16(37, 142, 65)); assert len(beso) == 1
    # Lo de Popuri va de su primera pose (55) al beso.
    suyo = lambda *v: [x for x in busca("final", h16(*v)) if 0 < beso[0] - x < 0xC0]
    pon("final", "POSE", suyo(37, 55), 1)
    pon("final", "POSE", suyo(37, 53, 65), 1, 0, 16)
    pon("final", "BESO", beso, 1)

    # La fiebre del bebé (23, la de Elli): quien te despierta es tu marido, y la
    # amistad que sube si os apañáis solos es la suya (la otra es la del parto).
    pon("casa", "DIBUJO", busca("casa", h16(47, 22, 3, 1) + h16(15, 22, 0, 8, 0, 0, 0, 0)), 1, 4)
    cuida = [x for x in busca("casa", struct.pack(">I", AMISTAD + 2)) if R[0x109920 + x - 8:][:4] == h16(53, 8)
             and R[0x109920 + x + 4:][:4] == h16(11, 5)]  # SPAWN_EXECUTOR 5, .cs23_executor_5_player_exit
    pon("casa", "AMISTAD", cuida, 1)

    # Tu cumpleaños, el aniversario y el cumpleaños del bebé (13, 14 y 15, las de
    # Popuri): quien ha hecho la cena, y cómo tiene al bebé en brazos.
    pon("cena", "DIBUJO", busca("casa", h16(47, 22, 2, 1) + h16(15, 22, 0, 8, 0, 0, 0, 0)), 1, 4)
    sitio = h16(2) + struct.pack(">3h", -112, 0, -64)  # SET_COORDINATES, y mirar al este
    pon("cena", "POSE", [x + 12 for x in busca("casa", sitio) if R[0x109920 + x + 12:][:4] == h16(38, 122)], 3, 0, 56)

    # Se va de casa (47, la de Popuri): la nota se lee según con quién estás casado.
    con = lambda k: h16(20) + bytes([k, k]) + struct.pack(">I", GWIFE)
    nota = [x for x in busca("casa", PAREJA) if all(R[0x109920 + x + 12 * (k - 1):][:8] == con(k) for k in range(5))]
    pon("nota", "PAREJA", nota, 1, 2)
    pon("nota", "AMISTAD", [x for x in busca("casa", struct.pack(">I", AMISTAD + 1))
                            if R[0x109920 + x - 8:][:4] == struct.pack(">2h", 53, -50)], 1)

    # Con la partera (501, la de Popuri).
    aqui = lambda l: [x for x in l if 0x120D5C <= 0x120910 + x < 0x1210D8]
    pon("partera", "DIBUJO", aqui(busca("pueblo2", h16(47, 37, 2, 1))), 1, 4)
    pon("partera", "AMISTAD", aqui(busca("pueblo2", struct.pack(">I", AMISTAD + 1))), 1)
    pon("partera", "DIALOGO", [x for x in busca("pueblo2", h16(62, 0, 8, 0)) if 0x120910 + x == 0x121254 + 12], 1, 4)

    # «Si gSumGirlsWithHighAffection es 0 (nadie), nada»: siempre nada.
    pon("flores", "NADIE_CAMBIA", busca("flores", h16(20, 0) + struct.pack(">I", 0x80204FB0)), 5, 2)
    for banco, desde in (("flores", {6: 30, 7: 50, 8: 30, 9: 50, 10: 50}), ("cosecha", {7: 100, 9: 100, 10: 100})):
        for k, n in desde.items():
            pon(banco, "VIENE", busca(banco, h16(20) + bytes([n, 255]) + struct.pack(">I", AMISTAD + k)), 1)

    # Frases suyas de festival que hablan de su chica como si fuera a por ella:
    # dice en su lugar otra suya del mismo festival, leída de la ROM.
    CHOCAN = [("flowerFestival", "FLOWER_FESTIVAL_TEXT_INDEX", 0, {69: 67}),
              ("flowerFestival", "FLOWER_FESTIVAL_TEXT_INDEX", 2, {77: 81, 78: 76}),
              ("flowerFestival", "FLOWER_FESTIVAL_TEXT_INDEX", 3, {84: 86, 85: 82}),
              ("flowerFestival", "FLOWER_FESTIVAL_TEXT_INDEX", 4, {90: 92, 91: 89}),
              ("newYearFestival", "NEW_YEAR_FESTIVAL_TEXT_INDEX", 4, {42: 44})]
    s = ["/* Generado por herramientas/festivales.py (no editar a mano). */", "",
         "enum { " + ", ".join(["PAREJA", "DIBUJO", "AMISTAD", "POSE", "ESPERA", "EJECUTOR", "SE_QUEDA", "NO_VIENE", "BRAZOS", "BESO", "NADIE_CAMBIA", "VIENE", "DIALOGO"]) + " };",
         "typedef struct { u16 sitio; u8 tipo; u8 valor; } CambioEscena;", ""]
    for b, l in cambios.items():
        s.append(f"static const CambioEscena cambios_{b}[{len(l)}] = {{ " + ", ".join(f"{{ 0x{x:X}, {t}, {v} }}" for x, t, v in l) + " };")
        print(b, l)
    s += ["", "typedef struct { u16 banco; u16 mensaje; u8 rival; TextoPret texto; } FraseFestival;"]
    t = []
    for nombre, macro, k, m in CHOCAN:
        for viejo, nuevo in m.items():
            t.append(f"    {{ {macro}, {viejo}, {k}, {{ 0, {macro}, {nuevo}, 0 }} }},")
    s += [f"static const FraseFestival frasesFestival[{len(t)}] = {{"] + t + ["};", ""]
    Path(sys.argv[3]).write_text("\n".join(s), encoding="utf-8", newline="\n")
