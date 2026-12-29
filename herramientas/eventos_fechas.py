"""Las fechas señaladas de los cinco y lo que solo les pasaba a las chicas: su banco.

Se escriben con las piezas de eventos_corazon.py y van en otro banco, que se carga igual.
Trece por chico; fechas.h dice cuándo sale cada una:
  0 cumple      tu cumpleaños: viene a la granja y te trae algo
  1 gracias     Acción de Gracias: lo mismo, con su dulce
  2 pide_fuegos      te invita a ver los fuegos; si dices que sí, sigue la 3
  3 fuegos           de noche, juntos; con ella acaba el día, como las que siguen
  4 pide_estrellas   lo mismo, la Noche de las Estrellas
  5 estrellas
  6 pide_alba        y el primer amanecer del año
  7 alba
  8 tobillo     se tuerce el tobillo y le ayudas
  9 malo        trabaja resfriado y le ayudas
  10 vuelve     ya casados: se ha ido de casa y vas a buscarlo
  11 manana     esperáis un bebé y aún no lo sabéis: te levantas mal
  12 noticia    y la partera os lo dice, donde a las esposas (pueblo 2, 500 a 504)
El número de la escena es 3000 + 20 * chico + el de la lista: el juego no llega.

Los fuegos, las bengalas y el amanecer son los del juego (rancho 654, montaña 304 y
pueblo 2, 16_11F358): los mismos dibujos, sonidos, colores y tiempos.

Uso (desde la raíz del repositorio):
  python3 -B herramientas/eventos_fechas.py <decomp> <salida.cutscene> <simbolos.txt>
"""
from eventos_corazon import (ANIMACIONES, COMUN, CORAZON_ROJO, E, GOTA, N, NO, O, P, S, SE, SO, SORPRESA, SUDOR, TARTA, TE, VINO, Escena, escribe, llega)
from textos_fechas import FECHAS

LECHE, UVAS, NUEZ, PASTEL, BENGALA = 20, 26, 29, 7, 142
CUMPLE, GRACIAS, PIDE_FUEGOS, FUEGOS, PIDE_ESTRELLAS, ESTRELLAS, PIDE_ALBA, ALBA, TOBILLO, MALO, VUELVE, MANANA, NOTICIA = range(13)
CUANTAS = 13
HASTA = {CUMPLE: 17, GRACIAS: 17, PIDE_FUEGOS: 17, PIDE_ESTRELLAS: 17, PIDE_ALBA: 19}
HARRIS, GRAY, JEFF, CLIFF, KAI = range(5)
NOCHE = 80  # la luz de las escenas de noche del juego


class Fecha(Escena):
    textos = FECHAS

    def __init__(self, k, n):
        super().__init__(k, n)
        self.nombre = f"{self.quien.lower()}_f{n}"

    def numero(self):
        return 3000 + 20 * self.k + self.n

    def hasta(self):
        return HASTA[self.n]

    def pregunta(self, si, no):
        """Aquí el sí va siempre arriba."""
        k, self.k = self.k, HARRIS
        super().pregunta(si, no)
        self.k = k

    def miras_arriba(self, lado):
        self.tu(f"SET_ENTITY_ANIMATION {P}LOOKING_UP_1_{lado}", "WAIT_ENTITY_ANIMATION", f"SET_ENTITY_ANIMATION {P}LOOKING_UP_2_{lado}")

    def bengala(self, ejecutor, entidad, de, alto=10, delante=20):
        self(f"SPAWN_EXECUTOR {ejecutor}, " + self.rama(["SET_SHADOW_FLAGS 93, 255", f"SETUP_ENTITY {entidad}, ENTITY_ASSET_STATIC_ITEM, 1",
                                                      f"SET_ENTITY_ANIMATIONS {entidad}, 0, 0, 0, 0, 0, 0", "SET_BEHAVIOR_FLAGS 0", "SET_RGBA 255, 255, 255, 255",
                                                      f"SET_ENTITY_TRACKING_TARGET {de}, 0, {alto}, {delante}, 255", f"SET_ENTITY_ANIMATION {BENGALA}"]))


def trae(k, n, clave, que, como="EATING"):
    """El cumpleaños y Acción de Gracias: llega, te lo da y te lo comes."""
    e = Fecha(k, n)
    llega(e, manos_libres=True)
    e.di(*(f"{clave}_{t}" for t in ("hola", "da") if f"{clave}_{t}" in e.dichos))
    e.te_coge()
    e.da(que)
    e.comes(como)
    e.di(f"{clave}_come")
    if n == CUMPLE:  # desde 160 ellas traen algo mejor; él te lo cuenta
        e(f"BRANCH_U8_VAR_WITHIN_RANGE 0, 159, npcAffection[{e.quien.upper()}], .{e.nombre}_ya")
        e.di("cumple_mas")
        e.bocadillo(CORAZON_ROJO, tuyo=True)
        e.amistad(3)
        e(f".{e.nombre}_ya:")
    e.amistad(5)
    e.hecho()
    e.se_va(adios=f"{clave}_adios")
    return e


def pide(k, n, clave):
    e = Fecha(k, n)
    llega(e)

    def si():
        e.amistad(5)
        e.di(f"{clave}_si")
        e.hecho()
        e.funde()

    def no():
        e.di(f"{clave}_no")
        e.se_va()
    e.pregunta(si, no)
    return e


def fuegos(k, tu, el, mirando, lado, bengala_suya):
    """mirando: hacia dónde los ven los dos; bengala_suya: la postura de él con la bengala."""
    e = Fecha(k, FUEGOS)
    e.jugador(*tu, mirando)
    e.el(*el, mirando)
    hacia_ti = E if tu[0] > el[0] else O if tu[0] < el[0] else S if tu[1] > el[1] else N
    e.espera(60)
    e.mira(hacia_ti)
    e.tu_miras((hacia_ti + 4) % 8)
    e.di("fuegos_antes")
    e.mira(mirando)
    e.miras_arriba(lado)
    e.espera(45)
    e("SET_AUDIO_SEQUENCE 1, _fireworksSfxSegmentRomStart, _fireworksSfxSegmentRomEnd", "SET_AUDIO_SEQUENCE_VOLUME 1, 128, 128", "SPAWN_EXECUTOR 40, .fuegos")
    e.espera(120)
    e.di("fuegos_mira")
    e("IDLE_WHILE_SEQUENCE_PLAYING 1", "SET_OTHER_EXECUTOR_PTR 40, .fuegos_se_apagan")
    e.espera(40)
    e.mira(hacia_ti)
    e.tu_miras((hacia_ti + 4) % 8)
    e.di("fuegos_acaba")
    # Las bengalas: agachados, como en las de ellas.
    e.pasa_un_rato()
    e.tu(f"SET_ENTITY_ANIMATION {P}CROUCHING_1_{lado}", "WAIT_ENTITY_ANIMATION", f"SET_ENTITY_ANIMATION {P}CROUCHING_2_{lado}")
    e.mira(mirando)
    if bengala_suya is not None:
        e.pose(bengala_suya)
    e.bengala(32, 40, 0)
    e.bengala(33, 39, 30, *((10, 20) if bengala_suya is not None else (34, 16)))
    e.y_vuelve(NOCHE)
    for _ in range(8):
        e("SET_SFX 93, 128")
        e.espera(9)
    e.di("fuegos_bengala")
    e.espera(60)
    e.amistad(8)
    e.funde()
    return e


def estrellas(k, tu, el, mirando, lado=None, te=False):
    e = Fecha(k, ESTRELLAS)
    e.jugador(*tu, mirando)
    e.el(*el, mirando)
    hacia_ti = E if tu[0] > el[0] else O if tu[0] < el[0] else S if tu[1] > el[1] else N
    e.espera(60)
    e.mira(hacia_ti)
    e.tu_miras((hacia_ti + 4) % 8)
    e.di("estrellas_camino")
    if te:
        e.di("estrellas_te")
        e.da(TE)
        e.comes("DRINKING")
        e.tu_miras((hacia_ti + 4) % 8)
        e.di("estrellas_cielo")
        e.mira(mirando)
        e.espera(60)
        e.mira(hacia_ti)
    else:
        e.mira(mirando)
        e.miras_arriba(lado) if lado else e.tu_miras(mirando)
        e.espera(90)
        e.di("estrellas_cielo")
        e.espera(60)
        e.mira(hacia_ti)
        e.tu_miras((hacia_ti + 4) % 8)
        e.bocadillo(GOTA)
    e.di("estrellas_deseo")
    e.espera(20)
    e.amistad(8)
    e.funde()
    return e


def alba(k):
    """Arriba del todo de la Montaña de la Luna, donde va el juego con las chicas."""
    e = Fecha(k, ALBA)
    e.jugador(-128, -160, E)
    e.el(-80, -160, O)
    e("SET_AUDIO_SEQUENCE 0, _newYearSunriseSegmentRomStart, _newYearSunriseSegmentRomEnd", "SET_AUDIO_SEQUENCE_VOLUME 0, 128, 8")
    e.espera(60)
    e.di("alba_frio")
    e.mira(N)
    e.tu_miras(N)
    e("UPDATE_GLOBAL_RGBA 0, 0, 0, 0, 8", "WAIT_RGBA_FINISHED", "SET_COORDINATES -32, 0, -480")
    e.tu("SET_COORDINATES -64, 0, -480", "SET_ASSET_ROTATION 4")
    e.espera(FUNDE)
    e.y_vuelve(NOCHE)
    e.espera(60)
    e("UPDATE_GLOBAL_RGBA 0, 0, 0, 0, 16", "WAIT_RGBA_FINISHED", "SPAWN_EXECUTOR 16, .sale_el_sol")
    e.espera(230)
    e.mira(O)
    e.tu_miras(E)
    e.y_vuelve(128)
    e.di("alba_sol")
    e.espera(30)
    e.di("alba_cartas")
    e.espera(20)
    e.amistad(8)
    e.funde()
    return e


FUNDE = 20


def en_apuros(k, n, clave, tu, el, mirando, postura, luz=255, anda=E):
    """El tobillo y el resfriado: te lo encuentras y eliges cómo ayudarle.
    tu: x, z, hacia dónde andas y cuánto; anda: hacia dónde se lo lleva quien le ayuda."""
    e = Fecha(k, n)
    x, z, hacia, pasos = tu
    e.jugador(x, z, hacia, "SET_WAIT_FRAMES 30", f"ENTITY_WALK {pasos}, DIRECTION_{'S SW W NW N NE E SE'.split()[hacia]}, 2")
    e.el(*el, mirando)
    if (k, n) == (HARRIS, TOBILLO):  # viene corriendo con el correo
        e.espera(36)
        e.anda(19, E, 4)
        e.bocadillo(SORPRESA, cuanto=30)
        e.pose(postura)
    else:
        if postura is not None:
            e.pose(postura)
        e.espera(44 + pasos)
    e.bocadillo(SORPRESA if n == TOBILLO else SUDOR, tuyo=n == TOBILLO)
    if n == MALO:
        e.mira((hacia + 4) % 8)

    def luego():
        e.mira((hacia + 4) % 8)
        e.tu_miras(hacia)
        if luz:
            e.y_vuelve(luz)
        e.espera(20)
        e.di(f"{clave}_gracias")
        e.bocadillo(CORAZON_ROJO, tuyo=True)
        e.hecho()
        e.funde()

    def a():
        e.amistad(8)
        e.mira((hacia + 4) % 8)
        e.di(f"{clave}_a")
        if n == TOBILLO:  # os vais juntos, despacio
            e.tu(f"ENTITY_WALK 40, DIRECTION_{'S SW W NW N NE E SE'.split()[anda]}, 1")
            e.anda(40, anda, 1)
        if luz:
            e.pasa_un_rato()
        luego()

    def b():
        e.amistad(5 if n == TOBILLO else 8)
        if n == MALO:
            e.mira((hacia + 4) % 8)
        e.di(f"{clave}_b")
        if n == TOBILLO:  # corres a por alguien
            e.tu(f"ENTITY_WALK 24, DIRECTION_{'S SW W NW N NE E SE'.split()[(hacia + 4) % 8]}, 4")
            e.espera(24)
        if luz:
            e.pasa_un_rato()
            if n == TOBILLO:
                e.tu(f"ENTITY_WALK 24, DIRECTION_{'S SW W NW N NE E SE'.split()[hacia]}, 4")
                e.espera(26)
        luego()
    e.pregunta(a, b)
    return e


def vuelve(k, tu, el, mirando, postura=None):
    """Se ha ido de casa; si le pides que vuelva, os vais juntos y acaba el día."""
    e = Fecha(k, VUELVE)
    x, z, hacia, pasos = tu
    e.jugador(x, z, hacia, "SET_WAIT_FRAMES 30", f"ENTITY_WALK {pasos}, DIRECTION_{'S SW W NW N NE E SE'.split()[hacia]}, 2")
    e.el(*el, mirando)
    if postura is not None:
        e.pose(postura)
    e.espera(54 + pasos)
    e.mira((hacia + 4) % 8)

    def si():
        e.espera(20)
        e.di("vuelve_pena")
        e.bocadillo(GOTA)
        e.di("vuelve_si")
        e.bocadillo(CORAZON_ROJO, tuyo=True)
        e.hecho()
        e.funde()

    def no():
        e.di("vuelve_no")
        e.mira(mirando)
        e.espera(20)
        e.funde()
    e.pregunta(si, no)
    return e


def manana(k):
    """Recién levantada, junto a la cama; él ya está en pie y se acerca."""
    e = Fecha(k, MANANA)
    e.jugador(*LEVANTADA, S)
    e.el(-28, -76, S)
    e.espera(70)
    e.bocadillo(SUDOR, tuyo=True)
    e.di("partera_mal")
    e.mira(O)
    e.bocadillo(SORPRESA, cuanto=30)
    e.anda(20, O, 2)
    e.mira(O)
    e.tu_miras(E)
    e.di("partera_vamos")
    e.hecho()
    e.funde()
    return e


def noticia(k):
    """Con las esposas lo ves de lejos, y ella habla con la partera; aquí, en su sitio estás tú."""
    e = Fecha(k, NOTICIA)

    def partera(n):
        e(f"INIT_MESSAGE_BOX_TYPE1 0, VILLAGE_2_CUTSCENES_TEXT_INDEX, {n}", "WAIT_MESSAGE_BOX_CLOSED 0", "RESET_MESSAGE_BOX_AVATAR 0")
    e.jugador(-44, 0, O)
    e.el(-4, 0, O)
    e.animal("MIDWIFE", -80, 0, E, 0)
    e.espera(80)
    partera(3)
    e.bocadillo(SORPRESA, tuyo=True)
    e.tu_miras(E)
    e.espera(20)
    e.di("partera_bebe")
    e.bocadillo(CORAZON_ROJO)
    e.tu_miras(O)
    partera(0)
    e.espera(20)
    e.amistad(5)
    e.hecho()
    e.funde()
    return e


LEVANTADA = (-108, -76)

# Dónde: los sitios de cada uno (fechas.h pone por dónde se entra).
ESCENAS = [
    trae(HARRIS, CUMPLE, "cumple", TARTA), trae(HARRIS, GRACIAS, "gracias", TARTA),
    trae(GRAY, CUMPLE, "cumple", LECHE, "DRINKING"), trae(GRAY, GRACIAS, "gracias", PASTEL),
    trae(JEFF, CUMPLE, "cumple", TARTA), trae(JEFF, GRACIAS, "gracias", TARTA),
    trae(CLIFF, CUMPLE, "cumple", UVAS), trae(CLIFF, GRACIAS, "gracias", NUEZ),
    trae(KAI, CUMPLE, "cumple", VINO, "DRINKING"), trae(KAI, GRACIAS, "gracias", PASTEL),
    *(pide(k, n, c) for k in range(5) for n, c in ((PIDE_FUEGOS, "fuegos"), (PIDE_ESTRELLAS, "estrellas"), (PIDE_ALBA, "alba"))),
    fuegos(HARRIS, (-240, -32), (-240, -72), SE, "SE", None),
    fuegos(GRAY, (256, 112), (216, 112), S, "SW", 24),
    fuegos(JEFF, (320, 200), (280, 200), S, "SW", 24),
    fuegos(CLIFF, (40, 0), (0, 0), S, "SW", 24),
    fuegos(KAI, (320, 60), (280, 60), S, "SW", 28),
    estrellas(HARRIS, (56, -2), (16, -2), S, "SW"),
    estrellas(GRAY, (200, -80), (160, -80), S, "SW"),
    estrellas(JEFF, (48, 16), (8, 16), S, te=True),
    estrellas(CLIFF, (24, 0), (-16, 0), N),
    estrellas(KAI, (-240, -32), (-240, -72), SE, "SE"),
    *(alba(k) for k in range(5)),
    en_apuros(HARRIS, TOBILLO, "tobillo", (128, -2, O, 36), (-60, -2), E, 32),
    en_apuros(GRAY, TOBILLO, "tobillo", (168, -440, S, 40), (168, -320), S, 24, anda=S),
    en_apuros(JEFF, TOBILLO, "tobillo", (-52, -112, O, 26), (-144, -112), S, 24),
    en_apuros(CLIFF, TOBILLO, "tobillo", (-112, 192, O, 22), (-196, 192), S, 24),
    en_apuros(KAI, TOBILLO, "tobillo", (120, -32, O, 24), (32, -32), S, 38),
    en_apuros(HARRIS, MALO, "malo", (464, -48, O, 24), (376, -48), S, None, luz=0),
    en_apuros(GRAY, MALO, "malo", (16, -16, O, 36), (-96, -16), O, None),
    en_apuros(JEFF, MALO, "malo", (48, 64, N, 24), (48, -24), O, None),
    en_apuros(CLIFF, MALO, "malo", (-140, -128, O, 24), (-228, -128), S, 24),
    en_apuros(KAI, MALO, "malo", (64, -16, O, 20), (-16, -16), N, None),
    vuelve(HARRIS, (128, -2, O, 36), (16, -2), O),
    vuelve(GRAY, (16, -16, O, 36), (-96, -16), O),
    vuelve(JEFF, (48, 64, N, 24), (48, -24), O),
    vuelve(CLIFF, (-140, -128, O, 24), (-228, -128), S, 24),
    vuelve(KAI, (64, -16, O, 20), (-16, -16), N),
    *(f(k) for k in range(5) for f in (manana, noticia)),
]


def pantalla(que, x, y, escala, *mas):
    """Un dibujo de toda la pantalla, como los pone el juego."""
    return [f"DMA_SPRITE 128, 0, _{que}TextureSegmentRomStart, _{que}TextureSegmentRomEnd, _{que}AssetsIndexSegmentRomStart, _{que}AssetsIndexSegmentRomEnd, 0, 0, "
            + ("0x8028B930" if que == "funeralIntro" else "0x80299650") + ", 0, 0x8028DD50, 0x80290550, 0x80293A50, 0x80293C50",
            "SET_ANIM_DATA_PTR_WITH_FLAG .un_dibujo", f"SET_COORDINATES {x}, {y}, 254", f"SET_SPRITE_SCALE {escala}, {escala}, 0", *mas,
            "SET_RGBA 0, 0, 0, 0", "SET_WAIT_FRAMES 1"]


def color(c, v):
    return [f"UPDATE_RGBA {c}, 36, 255", "WAIT_RGBA_FINISHED", f"UPDATE_RGBA {c}, 0, {v}", "WAIT_RGBA_FINISHED"]


AMARILLO, ROJO, AZUL, NARANJA_, VERDE = "255, 255, 0", "255, 0, 0", "0, 0, 255", "255, 128, 0", "0, 255, 0"
FUEGOS_Y_SOL = "".join(l + "\n" if l.startswith(".") or not l else f"    {l}\n" for l in [
    ".fuegos:", *pantalla("funeralIntro", 0, 0, 20, "SET_SPRITE_RENDERING_LAYER 2"),
    *(x for c, v in ((AMARILLO, 8), (ROJO, 10), (AZUL, 12), (NARANJA_, 12), (AZUL, 12), (VERDE, 12)) for x in color(c, v)),
    ".fuegos_siguen:", *(x for c in (AMARILLO, VERDE, ROJO, AZUL, NARANJA_) for x in color(c, 16)), "EXECUTE_SUBROUTINE .fuegos_siguen",
    ".fuegos_se_apagan:", "UPDATE_RGBA 0, 0, 0, 0, 3", "WAIT_RGBA_FINISHED", "DEACTIVATE_SELF", "",
    ".sale_el_sol:", *pantalla("moonMountainBackground", 0, 120, 2),
    "UPDATE_RGBA 80, 80, 80, 80, 16", "SET_FRAME_DELTA 0, -1, 0, 60", "UPDATE_RGBA 128, 128, 128, 128, 2", "SET_FRAME_DELTA 0, -1, 0, 60",
    "WAIT_RGBA_FINISHED", "SET_WAIT_FRAMES 30", "UPDATE_RGBA 0, 0, 0, 0, 16", "WAIT_RGBA_FINISHED", "DEACTIVATE_SELF", "",
    ".un_dibujo:", ".anim_frame 0, 0xFE, (0, 0, 0), 255, 0", ".anim_end", ""])

if __name__ == "__main__":
    escribe(ESCENAS, CUANTAS, FECHAS, COMUN + FUEGOS_Y_SOL,
            [f"_{q}Segment{r}" for q in ("fireworksSfx", "newYearSunrise") for r in ("RomStart", "RomEnd")] +
            [f"_{q}{t}Segment{r}" for q in ("funeralIntro", "moonMountainBackground") for t in ("Texture", "AssetsIndex") for r in ("RomStart", "RomEnd")])
