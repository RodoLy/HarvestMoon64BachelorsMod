"""Prepara un diario para ver la cena del aniversario: hoy es el aniversario y hay cocina.

Se abre al día siguiente del que tenía, con sol: el 12 de otoño es la Fiesta de la
Cosecha y no da tiempo. No cambia con quién estás casado. Los otros bloques quedan igual byte a byte.

    python3 cena_diario.py ENTRADA.bin SALIDA.bin DIARIO
"""
import struct
import sys

import hijos_diario as h

ESTACION, SEMANA, DIA, TIEMPO, ANIVERSARIO = 0x11, 0x12, 0x13, 0x24, 0x50  # y 0x51 (src/buffers/sramBuffer.h)
HAVE_KITCHEN = 16


def main(entrada, salida, diario):
    datos = bytearray(open(entrada, "rb").read())
    a = (int(diario) - 1) * h.BLOQUE
    s = datos[a:a + h.BLOQUE]
    assert s[DIA] < 30
    s[DIA], s[SEMANA], s[TIEMPO], s[TIEMPO + 1] = s[DIA] + 1, (s[SEMANA] + 1) % 7, 1, 1
    s[ANIVERSARIO], s[ANIVERSARIO + 1] = s[ESTACION], s[DIA]
    h.bit(s, h.SUCESOS, HAVE_KITCHEN, 1)
    struct.pack_into(">H", s, h.BLOQUE - 2, h.suma(s))
    datos[a:a + h.BLOQUE] = s
    open(salida, "wb").write(datos)
    print(f"Diario {diario}: aniversario hoy, estación {s[ESTACION]} día {s[DIA]}, pareja {s[0xE6]}, casados {s[0xE8]} días")


if __name__ == "__main__":
    main(*sys.argv[1:4])
