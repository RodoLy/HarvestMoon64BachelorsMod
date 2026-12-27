"""Prepara un diario para probar el baile de la Fiesta de la Cosecha.

Lo abre el martes 12 de otoño a las 6 de la mañana, con sol, casado con quien se
diga (255 de amistad) y sin bebé en camino. Lo demás del diario y los otros
bloques quedan igual byte a byte.

    python3 cosecha_diario.py ENTRADA.bin SALIDA.bin DIARIO PAREJA chico|chica
"""
import struct
import sys

import hijos_diario as h

OTONO = 3
REY = 0x44  # quién encuentra la moneda del pastel: el juego lo sortea la noche del 11, y aquí se abre ya el 12
MARCA = 0x2F0  # la del mod de la granjera: 'G' y 1 la chica o 2 el chico


def main(entrada, salida, diario, pareja, quien):
    h.main(entrada, salida, diario, pareja, callado=True)
    datos = bytearray(open(salida, "rb").read())
    a = (int(diario) - 1) * h.BLOQUE
    s = datos[a:a + h.BLOQUE]
    # estación, día de la semana y del mes; sol hoy y mañana; mañana es otoño; sin espera de bebé
    for sitio, v in {0x11: OTONO, 0x12: 2, 0x13: 12, 0x24: 1, 0x25: 1, 0x2C: OTONO, h.ESPERA: 0, REY: 1 if pareja.lower() != "harris" else 2}.items():
        s[sitio] = v
    h.bit(s, h.SUCESOS, h.WIFE_PREGNANT, 0)
    s[MARCA:MARCA + 2] = 0x47, {"chica": 1, "chico": 2}[quien]
    struct.pack_into(">H", s, h.BLOQUE - 2, h.suma(s))
    datos[a:a + h.BLOQUE] = s
    open(salida, "wb").write(datos)
    print(f"Diario {diario}: {quien} con {pareja.capitalize()}, martes 12 de otoño")


if __name__ == "__main__":
    main(*sys.argv[1:6])
