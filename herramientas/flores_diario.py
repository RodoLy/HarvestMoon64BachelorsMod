"""Prepara un diario para ver el baile de la Fiesta de las Flores.

Se abre el martes 23 de primavera a las 6 de la mañana, con sol, casado con quien
se diga (255 de amistad) y sin bebé en camino. La diosa es Maria y el rey, Harris:
así tu pareja queda libre para bailar contigo. Lo demás del diario y los otros
bloques quedan igual byte a byte.

    python3 flores_diario.py ENTRADA.bin SALIDA.bin DIARIO PAREJA chico|chica [diosa|candidata]

Con «diosa» (solo con la chica, y con Farm Girl 1.0.5 o posterior) la Diosa es
Claire: segundo año, y 120 de amistad con el alcalde, Basil y Lillia. Sin ese mod
sale Maria, como en el juego. Con «candidata», lo mismo pero no gana: la Diosa es Maria.
"""
import struct
import sys

import hijos_diario as h
from cosecha_diario import MARCA

PRIMAVERA = 1
REY_COSECHA, DIOSA = 0x43, 0x45  # el juego elige a la diosa antes de la fiesta, y aquí se abre ya el 23

ANO, ORGANIZAN = 0x10, (11, 13, 14)  # el alcalde, Lillia y Basil


def main(entrada, salida, diario, pareja, quien, diosa=""):
    assert pareja.lower() not in ("maria", "harris"), "son la diosa y el rey"
    h.main(entrada, salida, diario, pareja, callado=True)
    datos = bytearray(open(salida, "rb").read())
    a = (int(diario) - 1) * h.BLOQUE
    s = datos[a:a + h.BLOQUE]
    for sitio, v in {0x11: PRIMAVERA, 0x12: 2, 0x13: 23, 0x24: 1, 0x25: 1, 0x2C: PRIMAVERA, h.ESPERA: 0,
                     REY_COSECHA: h.RIVALES["harris"], DIOSA: h.CHICAS["maria"]}.items():
        s[sitio] = v
    for r in h.RIVALES.values():  # con 255, tu marido de antes se casaría con su chica al día siguiente
        if r != s[h.PAREJA]:
            s[h.AMISTAD + r] = min(s[h.AMISTAD + r], 220)
    h.bit(s, h.SUCESOS, h.WIFE_PREGNANT, 0)
    s[MARCA:MARCA + 2] = 0x47, {"chica": 1, "chico": 2}[quien]
    s[MARCA + 2] = 0  # quién es la Diosa (HarvestMoon64FarmGirlMod/mod/src/diosa.c)
    if diosa:
        assert quien == "chica" and diosa in ("diosa", "candidata")
        s[MARCA + 2], s[ANO] = 5 if diosa == "diosa" else 0, max(s[ANO], 2)
        for n in ORGANIZAN:
            s[h.AMISTAD + n] = max(s[h.AMISTAD + n], 120)
    struct.pack_into(">H", s, h.BLOQUE - 2, h.suma(s))
    datos[a:a + h.BLOQUE] = s
    open(salida, "wb").write(datos)
    print(f"Diario {diario}: {quien} con {pareja.capitalize()}, martes 23 de primavera" + (", " + diosa if diosa else ""))


if __name__ == "__main__":
    main(*sys.argv[1:7])
