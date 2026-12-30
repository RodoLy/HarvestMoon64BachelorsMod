"""Prepara una partida para probar la llegada del bebé con un marido.

Cambia un diario (por defecto, el 4) y deja:
  - casado con ese rival, o con una de las cinco chicas (por defecto, el de la partida, o Kai) y 255 de amistad;
  - la cuna en casa, que es lo que pide el juego, y la espera a un día de acabar:
    ese día él te lo cuenta al hablarle y, al siguiente, llega el bebé;
  - la fecha en domingo 21 de primavera con sol: el bebé llega el 22 y el 23 es la
    Fiesta de las Flores, para bailar con él;
  - los animales sanos y ninguno muerto: un funeral se lleva el día entero, y el
    bebé tendría que esperar.
El resto del diario y los demás bloques del archivo quedan igual byte a byte.

    python3 hijos_diario.py ENTRADA.bin SALIDA.bin [diario] [marido] [sin-cuna] [hoy]

Con «sin-cuna» no hay cuna en casa: así se ve cómo la trae la Diosa (solo adoptando).
Con «hoy» se abre ya el lunes 22, el día en que llega.
"""
import struct
import sys

BLOQUE = 0x1000
FIRMA = b"PACKINSOFT FARM2"
RIVALES = {"harris": 6, "gray": 7, "jeff": 8, "cliff": 9, "kai": 10}
CHICAS = {"maria": 0, "popuri": 1, "elli": 2, "ann": 3, "karen": 4}
# src/buffers/sramBuffer.h
FECHA = {0x11: 1, 0x12: 0, 0x13: 21, 0x24: 1, 0x25: 1, 0x2C: 1}  # estación, domingo, día 21; sol hoy y mañana; mañana es primavera
ANIVERSARIO = {0x50: 1, 0x51: 14}
PAREJA, EDAD_BEBE, CASADOS, ESPERA = 0xE6, 0xE7, 0xE8, 0xE9
AMISTAD = 0x480
SUCESOS, HABLADO = 0xF00, 0xF80  # u32 lifeEventBits[16] y specialDialogueBits[16]
MARRIED, HAVE_BABY, ENGAGED, HAVE_BABY_BED, WIFE_PREGNANT, ANIMAL_DIED = 0, 1, 15, 21, 31, 43
# Gallinas y animales: 0x20 bytes cada uno; cómo está y cuántos días lleva así.
ANIMALES, ESTADO, DIAS = [*range(0x600, 0x780, 0x20), *range(0x800, 0x900, 0x20)], 0x11, 0x13
MARRIED_DIALOGUE, AVISADO, ADOPTADO = 3, 500, 501  # la que deja la boda (gameStatus.h) y la de pretendientes.c
MARRIED_WIFE_DIALOGUE, CASADO_CON = 131, (125, 140, 141, 38, 33)  # y las de la boda con una de las cinco
# Sin presentar (*_INTRODUCTION_DIALOGUE): el juego los enciende al empezar y los apaga la primera vez que habláis.
SIN_PRESENTAR = {0: 0, 1: 188, 2: 189, 3: 190, 4: 191, 6: 192, 7: 193, 8: 194, 9: 195, 10: 196}
EMBARAZO_DE = 332  # WIFE_PREGNANT_MARIA_DIALOGUE y las cuatro que siguen; detrás, las cinco de tener un bebé


def suma(b):
    return sum(b[:BLOQUE - 2]) & 0xFFFF


def bit(b, tabla, n, v):
    p = tabla + 4 * (n // 32)
    x = struct.unpack_from(">I", b, p)[0]
    struct.pack_into(">I", b, p, x | 1 << n % 32 if v else x & ~(1 << n % 32) & 0xFFFFFFFF)


def main(entrada, salida, diario="4", marido="", cuna="", cuando="", callado=False):
    d = int(diario) - 1
    assert 0 <= d < 4, "diarios del 1 al 4"
    datos = bytearray(open(entrada, "rb").read())
    s = bytearray(datos[d * BLOQUE:(d + 1) * BLOQUE])
    assert s[:16] == FIRMA, "el Diario %s no tiene partida" % diario
    assert struct.unpack_from(">H", s, BLOQUE - 2)[0] == suma(s), "suma de control del Diario %s" % diario
    quien = {**RIVALES, **CHICAS}[marido.lower()] if marido else s[PAREJA] if s[PAREJA] in RIVALES.values() else RIVALES["kai"]
    for sitio, v in {**FECHA, **ANIVERSARIO, PAREJA: quien, EDAD_BEBE: 0, CASADOS: 30, ESPERA: 59, AMISTAD + quien: 255}.items():
        s[sitio] = v
    if cuando == "hoy":
        s[0x12], s[0x13], s[ESPERA] = 1, 22, 60
    for n, v in ((MARRIED, 1), (ENGAGED, 0), (HAVE_BABY_BED, cuna != "sin-cuna"), (WIFE_PREGNANT, 1), (HAVE_BABY, 0), (ANIMAL_DIED, 0)):
        bit(s, SUCESOS, n, v)
    for a in ANIMALES:
        s[a + ESTADO] = s[a + DIAS] = 0
    bit(s, HABLADO, MARRIED_DIALOGUE, 1)
    bit(s, HABLADO, SIN_PRESENTAR[quien], 0)
    for n in (AVISADO, ADOPTADO, *range(EMBARAZO_DE, EMBARAZO_DE + 10), MARRIED_WIFE_DIALOGUE, *CASADO_CON):
        bit(s, HABLADO, n, 0)
    if quien in CHICAS.values():
        bit(s, HABLADO, MARRIED_WIFE_DIALOGUE, 1)
        bit(s, HABLADO, CASADO_CON[quien], 1)
    s[0x2F8:0x2FA] = 0x42, 1  # empezada con el mod (MARCA, pretendientes.c)
    struct.pack_into(">H", s, BLOQUE - 2, suma(s))
    datos[d * BLOQUE:(d + 1) * BLOQUE] = s
    open(salida, "wb").write(datos)
    nombre = next(k for k, v in {**RIVALES, **CHICAS}.items() if v == quien).capitalize()
    if not callado:
        print("Diario %s: casado con %s, %s de primavera; el bebé llega el 22 y el 23 es la Fiesta de las Flores" % (diario, nombre, "lunes 22" if cuando == "hoy" else "domingo 21"))


if __name__ == "__main__":
    main(*sys.argv[1:7])
