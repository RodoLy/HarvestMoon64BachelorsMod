"""Los pasos de baile de un rival, en el DSL de escenas de la decomp. Los usan
baile_rivales.py (Fiesta de las Flores) y baile_cosecha.py (Fiesta de la Cosecha):
en las dos el jugador y las chicas bailan igual, y él hace de pareja igual que ellas.

Son los de Lillia y la mujer del alcalde (.dance_spin_phase3 y 4), que bailan
mirando hacia aquí, pero andando con los brazos por delante (ANIM_CARGA_ANDA de
pretendientes.c), que es como coge de las manos."""
ANDA, GESTO = 64, 16


def bucle(p, etiqueta):
    """p(*líneas) escribe instrucciones; etiqueta es la del propio bucle."""
    def paso(dx, dz, espera):
        p(f"SET_ENTITY_DIRECTIONAL_ANIMATION {ANDA}")
        if dx or dz:
            p(f"SET_FRAME_DELTA {dx}, 0, {dz}, 48")
        p(f"SET_WAIT_FRAMES {espera}")

    def vuelta(ultima=5):
        p("SET_ENTITY_DIRECTIONAL_ANIMATION 0")
        for d in (1, 2, 3, 4, 5, 6, 7, 0):
            p(f"SET_ASSET_ROTATION {d}", f"SET_WAIT_FRAMES {ultima if d == 0 else 3}")

    def saludo():  # lo que duran las palmas de Lillia
        p(f"SET_ENTITY_DIRECTIONAL_ANIMATION {GESTO}", "SET_WAIT_FRAMES 21", "SET_ENTITY_DIRECTIONAL_ANIMATION 0")

    paso(0, 0, 78); vuelta(); paso(0, 0, 78); vuelta()
    paso(0, -1, 24); vuelta(); paso(0, 1, 20); vuelta(3); saludo()
    paso(1, 0, 24); vuelta(); paso(-1, 0, 24); vuelta()
    paso(-1, 0, 24); vuelta(); paso(1, 0, 13); vuelta(3); saludo()
    p(f"EXECUTE_SUBROUTINE {etiqueta}")
