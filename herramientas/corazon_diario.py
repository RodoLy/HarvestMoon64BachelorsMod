"""Prepara un diario para ver los sucesos de corazón: uno distinto con cada chico.

Mete en el diario que se diga el Diario 4 soltero de otra copia (jueves 11 de
primavera, con Claire) y deja a cada uno en un suceso, con la amistad justa:
  jueves, al salir de casa: Harris, el último; viernes, de 12 a 4 en la granja:
  Jeff, el primero; sábado, de 5 a 7 de la tarde en la granja: Kai, la salida;
  domingo, de 9 a 4 en la Montaña 2: Cliff, el segundo; lunes, de 8 a 11 en el
  establo del rancho: Gray, el tercero.
Los otros bloques del archivo quedan igual byte a byte.

    python3 corazon_diario.py ENTRADA.bin SOLTERO.bin SALIDA.bin [diario]
"""
import struct
import sys

import hijos_diario as h

VISTO, CLIFF_ARRIVED = 384, 65
TOCA = {"harris": (4, 200), "gray": (2, 160), "jeff": (0, 85), "cliff": (1, 135), "kai": (3, 180)}


def main(entrada, soltero, salida, diario="4"):
    datos = bytearray(open(entrada, "rb").read())
    s = bytearray(open(soltero, "rb").read()[3 * h.BLOQUE:4 * h.BLOQUE])
    assert s[:16] == h.FIRMA and struct.unpack_from(">H", s, h.BLOQUE - 2)[0] == h.suma(s)
    assert (s[0x11], s[0x12], s[0x13]) == (1, 4, 11), "no es el jueves 11 de primavera"
    assert not struct.unpack_from(">I", s, h.SUCESOS)[0] & (1 << h.MARRIED | 1 << h.ENGAGED), "no está soltero"
    s[0x24] = s[0x25] = 1  # sol hoy y mañana
    for quien, (vistos, amistad) in TOCA.items():
        k = h.RIVALES[quien]
        s[h.AMISTAD + k] = amistad
        h.bit(s, h.HABLADO, h.SIN_PRESENTAR[k], 0)
        for n in range(5):
            h.bit(s, h.SUCESOS, VISTO + 8 * (k - 6) + n, n < vistos)
    h.bit(s, h.SUCESOS, CLIFF_ARRIVED, 1)
    struct.pack_into(">H", s, h.BLOQUE - 2, h.suma(s))
    a = (int(diario) - 1) * h.BLOQUE
    datos[a:a + h.BLOQUE] = s
    open(salida, "wb").write(datos)
    print(f"Diario {diario}: jueves 11 de primavera, soltera")


if __name__ == "__main__":
    main(*sys.argv[1:5])
