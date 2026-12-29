"""Juega enteras las escenas de casados: la tarta de Acción de Gracias, que te cuide si
caes en cama, la partera, y que se vaya de casa y vayas a buscarlo.

Uso (desde la raíz del repositorio):
  python3 -B herramientas/prueba_casados.py <decomp> <partida> [caso...] [--solo] [--chico] [--fotos <carpeta>]
"""
import re
import struct
import sys

sys.path.insert(0, "herramientas")
import prueba_corazon as c  # noqa: E402
import prueba_juego as p  # noqa: E402
import textos_fechas as t  # noqa: E402

CASA, COCINA, PUEBLO_2 = p.CASA, p.COCINA, p.PUEBLO_2
SE_FUE, AVISADO = 217, 500
SUYO = [(20, 13), (79, 10), (89, 10), (69, 10), (c.CELLAR, 10)]


def casa(k, amistad, bebe=False, espera=False):
    j = p.empieza(c.DECOMP, c.PARTIDA, p.RIVALES[k], 2 if c.CHICO else 1)
    p.vida(j, WIFE_PREGNANT=espera)
    if bebe:
        p.con_bebe(j, 20)
    j.p8("npcAffection", 33, 1)
    j.p8("npcAffection", amistad, 6 + k)
    j.p8("gSeason", 1)
    j.p8("gDayOfMonth", 12)
    j.p8("gWeather", 1)
    j.p8("gPlayerBirthdaySeason", 2)
    j.p8("anniversarySeason", 2)
    j.p8("babyBirthdaySeason", 2)
    j.llama("resetDailyBits")
    j.llama("setDailyEventBit", 47)  # END_OF_DAY_CUTSCENES_HANDLED: el día ya ha empezado
    return j


def principio(x):
    return re.sub(r"\[.*?\]", "", x[1]).replace("’", "'").strip("\n ").split("\n")[0].strip()


def dice(j, desde, *frases):
    todo = " ".join(d[4] for d in j.dichos[desde:]).replace("\n", " ").replace("’", "'")
    for f in frases:
        assert principio(f) in todo, (principio(f), todo[-400:])


def igual(j, k):
    assert (j.u8("gWife"), j.u8("npcAffection", 1)) == (6 + k, 33), ("Popuri", j.u8("gWife"), j.u8("npcAffection", 1))


CADA = lambda: 30 if c.FOTOS else 12


def al_lado(j, e, foto):
    """Le hablas; para las fotos, además te pones a su lado."""
    if foto:
        x, y, z = struct.unpack(">3f", j.lee("entities", 12, 0x6C * e + 0x28))
        j.pon("entities", struct.pack(">3f", x, j.f32("entities", 0x2C), z + 28), 0x28)
        j.p8("entities", 4, 0x67)
        j.avanza(40)
    p.habla(j, e)


def tarta(k):
    def juega():
        j = casa(k, 200)
        foto = c.con_fotos(j, f"tarta_{p.RIVALES[k]}")
        j.p8("gSeason", 4)
        j.p8("gDayOfMonth", 10)
        p.ve(j, COCINA, 16)
        p.sigue(j, p.libre, "la cocina a las 16")
        p.ve(j, COCINA, 18)
        p.sigue(j, lambda j: j.escena == 53, "la tarta", 300, siempre=foto)
        igual(j, k)
        listo = lambda j: p.tranquilo(j) and p.espera_que_le_hablen(j) is not None
        for frase in (t.TARTA_DA, t.TARTA_COME, t.TARTA_COME):
            p.sigue(j, listo, "que espere", 1500, siempre=foto, cada=CADA())
            n = len(j.dichos)
            al_lado(j, 22, foto)
            p.sigue(j, listo, "que acabe de hablar", 3000, siempre=foto, cada=CADA())
            dice(j, n, frase[k])
        p.ve(j, CASA, 19)
        p.sigue(j, p.libre, "salir")
        p.ve(j, COCINA, 19)
        p.sigue(j, p.libre, "volver")
        assert j.escena is None
        return "tarta"
    return juega


def cuida(k, amistad=150):
    def juega():
        j = casa(k, amistad)
        foto = c.con_fotos(j, f"cuida_{p.RIVALES[k]}")
        j.p8("gPlayer", 100, c.FATIGA)
        n = len(j.dichos)
        p.acuesta(j)
        viene = amistad >= 121
        p.sigue(j, lambda j: j.escena in (3,) if viene else j.escena in (0, 51), "caer en cama", 6000)
        p.sigue(j, p.libre, "el día siguiente", 20000, siempre=foto, cada=CADA())
        if viene:
            dice(j, n, t.CUIDA[k], t.CUIDA_ADIOS[k])
        igual(j, k)
        return f"amistad {j.u8('npcAffection', 6 + k)}"
    return juega


def partera(k):
    def juega():
        j = casa(k, 200, espera=True)
        foto = c.con_fotos(j, f"partera_{p.RIVALES[k]}")
        j.p8("gWifePregnancyCounter", 8)
        j.p8("npcAffection", 200, p.MIDWIFE)
        p.acuesta(j)
        p.sigue(j, p.libre, "el noveno día")
        assert j.u8("gWifePregnancyCounter") == 9
        j.p8("gWeather", 1)
        antes = j.u8("npcAffection", 6 + k)
        p.ve(j, PUEBLO_2, 10)
        if c.CHICO:  # con el chico viene la Diosa: nadie se lo dice
            p.sigue(j, p.libre, "el pueblo", 900)
            assert j.escena is None
            return "nada"
        p.sigue(j, lambda j: j.escena == 501, "la partera", 900)
        igual(j, k)
        listo = lambda j: p.tranquilo(j) and p.espera_que_le_hablen(j) is not None
        p.sigue(j, listo, "que espere", 900, siempre=foto, cada=CADA())
        n = len(j.dichos)
        al_lado(j, 37, foto)
        p.sigue(j, listo, "que te lo diga", 3000, siempre=foto, cada=CADA())
        dice(j, n, t.PARTERA_DICE[k])
        assert "it seems you got" in " ".join(d[4] for d in j.dichos[n:]).replace("\n", " ")
        igual(j, k)
        assert j.u8("npcAffection", 6 + k) == antes + 5, (antes, j.u8("npcAffection", 6 + k))
        assert j.llama("checkSpecialDialogueBit", AVISADO)
        n = len(j.dichos)
        al_lado(j, 37, foto)  # después, sus frases de cada día
        p.sigue(j, listo, "hablarle otra vez", 3000, siempre=foto, cada=CADA())
        assert len(j.dichos) > n
        p.ve(j, PUEBLO_2, 11)
        p.sigue(j, p.libre, "volver", 1500)
        assert j.escena is None
        return j.dichos[-1][4][:50].replace("\n", " ")
    return juega


def lee_la_nota(j):
    """De pie, al lado de la mesa y mirando al papel."""
    j.pon("entities", struct.pack(">3f", -40, j.f32("entities", 0x2C), 40), 0x28)
    for _ in range(2):
        j.fotograma(0, 0, 70)
    n = len(j.dichos)
    for i in range(60):  # la escena mira el botón un fotograma sí y otro no
        j.fotograma(p.A if i % 7 == 6 else 0)
        if len(j.dichos) > n:
            return
    raise AssertionError(f"no hay manera de leer la nota: {p.jugador(j)}, {j.u8('cutsceneLevelInteractionIndex')}")


def se_va(k, bebe=False, no=False):
    def juega():
        j = casa(k, 100, bebe)
        foto = c.con_fotos(j, f"se_va{'_bebe' if bebe else ''}{'_no' if no else ''}_{p.RIVALES[k]}")
        p.ve(j, CASA, 9)
        p.sigue(j, p.libre, "con 100, se queda")
        assert j.escena is None and not j.bit("lifeEventBits", SE_FUE)
        p.acuesta(j)
        p.sigue(j, lambda j: j.escena == 47, "la nota", 6000, siempre=foto)
        j.avanza(60)
        igual(j, k)
        assert j.bit("lifeEventBits", SE_FUE) and j.u8("npcAffection", 6 + k) == 49, j.u8("npcAffection", 6 + k)
        n = len(j.dichos)
        lee_la_nota(j)
        listo = lambda j: p.tranquilo(j)
        for _ in range(c.CADA if foto else 0):
            foto(j)
        p.sigue(j, listo, "leer la nota", 3000, siempre=foto, cada=CADA())
        dice(j, n, (t.NOTA_BEBE if bebe else t.NOTA)[k])
        todo = " ".join(d[4] for d in j.dichos[n:]).replace("\n", " ")
        assert ("baby" in todo) == bebe, todo
        for hora in (7, 12, 18, 21, 23):  # ni en casa ni en ninguna parte
            p.ve(j, CASA, hora)
            p.sigue(j, p.libre, f"la casa a las {hora}")
            assert not j.u16("npcs", 0x28 * (6 + k) + 0x26) & 1, hora
            assert not j.u16("npcs", 0x28 * 5 + 0x26) & 1, f"el bebé, a las {hora}"
        sitio, hora = SUYO[k]
        n = len(j.dichos)
        p.ve(j, sitio, hora)
        p.sigue(j, lambda j: j.escena == 3000 + 20 * k + 10, "encontrarlo", 400)
        dia = j.u8("gDayOfMonth")
        clave = t.FECHAS[p.RIVALES[k].capitalize()]
        if no:
            p.sigue(j, p.libre, "decirle que no", 6000, siempre=foto, elige=(1,), cada=CADA())
            dice(j, n, t.PREGUNTAS["vuelve"][k], clave["vuelve_no"])
            assert j.escena is None and j.bit("lifeEventBits", SE_FUE)
            assert j.u16("npcs", 0x28 * (6 + k) + 0x26) & 4, "se ha esfumado"
            for _ in range(c.CADA if foto else 0):
                foto(j)
            n = len(j.dichos)  # y si le hablas otra vez
            al_lado(j, j.u16("npcs", 0x28 * (6 + k) + 0x18), foto)
            p.sigue(j, lambda j: p.libre(j) and p.tranquilo(j), "hablarle", 1500, siempre=foto, cada=CADA())
            dice(j, n, clave["vuelve_no"])
            p.ve(j, CASA, 12)
            p.sigue(j, p.libre, "irse", 1500)
            p.ve(j, sitio, hora)
            p.sigue(j, lambda j: j.escena == 3000 + 20 * k + 10, "volver a buscarlo", 1500)
            p.sigue(j, p.libre, "que acabe", 20000, elige=(0,), cada=12)
            assert not j.bit("lifeEventBits", SE_FUE)
            return "no y sí"
        p.sigue(j, lambda j: j.u8("gDayOfMonth") != dia and p.libre(j), "el día siguiente", 20000, siempre=foto, elige=(0,), cada=CADA())
        dice(j, n, t.PREGUNTAS["vuelve"][k], clave["vuelve_pena"], clave["vuelve_si"])
        assert not j.bit("lifeEventBits", SE_FUE)
        assert 119 <= j.u8("npcAffection", 6 + k) <= 125, j.u8("npcAffection", 6 + k)
        assert j.u16("npcs", 0x28 * (6 + k) + 0x26) & 1, "no está en casa"
        igual(j, k)
        return f"amistad {j.u8('npcAffection', 6 + k)}"
    return juega


def se_queda():
    """Esperando un bebé no se va."""
    j = casa(1, 60, espera=True)
    j.p8("gWifePregnancyCounter", 20)
    p.ve(j, CASA, 9)
    p.sigue(j, p.libre, "la casa")
    assert not j.bit("lifeEventBits", SE_FUE) and j.escena is None
    return "se queda"


CASOS = {}
for k in range(5):
    r = p.RIVALES[k]
    CASOS[f"tarta_{r}"] = tarta(k)
    CASOS[f"cuida_{r}"] = cuida(k)
    CASOS[f"partera_{r}"] = partera(k)
    CASOS[f"se va_{r}"] = se_va(k)
    CASOS[f"se va con el bebé_{r}"] = se_va(k, True)
    CASOS[f"se va y no_{r}"] = se_va(k, no=True)
CASOS["cuida no_gray"] = cuida(1, 110)
CASOS["esperando"] = se_queda

if __name__ == "__main__":
    c.CASOS = CASOS
    c.main()
